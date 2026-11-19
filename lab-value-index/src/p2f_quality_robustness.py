"""Step P2f: is the quality pillar (Q) measuring quality, or the field classification and the choice of venue?

Q is 50% share of top-10% papers, 30% log count of them and 20% share of top-1% papers, all from OpenAlex's
`citation_normalized_percentile`. Two published problems make that worth testing rather than trusting.

1. **Field classification.** The share-of-top-10% indicator is more sensitive to the choice of field classification
   than mean-normalised scores are, and switching classification can move a group's value by more than five
   percentage points (Waltman and van Eck's field-normalisation review, arXiv:1801.09985; van Eck et al. 2013 on the
   limited accuracy of field-normalised indicators at low aggregation levels). Ties at the threshold make an exact 10%
   cut impossible, so implementations differ. If Q reorders the shortlist when the indicator changes, Q is fragile.
   Test: recompute each sampled PI's quality from FWCI, which is mean-normalised, and see whether the ranking holds.

2. **Venue.** Hanson et al. ("The strain on scientific publishing", Quant. Sci. Stud. 2024, doi:10.1162/qss_a_00327)
   measure "impact inflation" and find it significantly higher at MDPI and Hindawi than at every other publisher in
   2022, attributing MDPI's mainly to within-journal self-citation that spiked across nearly all its journals, with
   most of its output in special issues. Our top 300 by gap is dominated by mid-tier institutions in China, exactly
   where that publishing is common. If top-ranked PIs publish far more in those venues than matched controls do, part
   of the gap is venue choice rather than research strength.

It also cross-checks the pipeline: the top-10% share recomputed here should match the p2a counts the index already
uses. A mismatch would mean the counts are wrong, which matters more than either question above.

Sample: the top 400 of the screen by valuation gap (the labs a decision would actually rest on) and 400 controls from
the middle of the screen, so the comparison is between PIs who all pass the same rules. One call per PI, paged for
prolific ones. Resumable; stops politely when the daily OpenAlex budget is nearly out.

Input : interim/pi_scores_prelim.parquet. Output: interim/p2f_quality.jsonl, results/p2f_summary.txt (no names).
Usage : python src/p2f_quality_robustness.py [--n-top 400] [--n-ctrl 400] [--reserve 40]
"""
import argparse
import json
import time

import numpy as np
import pandas as pd
import requests

from config import INTERIM, RESULTS, UA, openalex_key, read_jsonl

S = requests.Session()
S.headers["User-Agent"] = UA
STATE = {"remaining": None, "reserve": 40}
# publishers with the highest measured impact inflation in Hanson et al. 2024; Frontiers is included as a
# high-volume comparison, not because that paper singles it out
WATCH_PUB = {"MDPI": "mdpi", "Hindawi": "hindawi", "Frontiers": "frontiers"}


class Budget(Exception):
    pass


def get(params):
    if STATE["remaining"] is not None and STATE["remaining"] <= STATE["reserve"]:
        raise Budget()
    err = ""
    for attempt in range(6):
        try:
            r = S.get("https://api.openalex.org/works", params=params, timeout=(10, 90))
        except requests.RequestException as e:
            err = repr(e)[:200]
            time.sleep(min(60, 10 * (attempt + 1)))
            continue
        rem = r.headers.get("X-RateLimit-Remaining")
        if rem is not None:
            try:
                STATE["remaining"] = int(float(rem))
            except ValueError:
                pass
        if r.status_code == 429:
            if STATE["remaining"] is not None and STATE["remaining"] > STATE["reserve"] and attempt < 5:
                time.sleep(5 * (attempt + 1))
                continue
            raise Budget()
        if r.status_code == 200:
            return r.json()
        err = f"HTTP {r.status_code}: {r.text[:200]}"
        if r.status_code in (400, 403, 404):
            break
        time.sleep(min(60, 10 * (attempt + 1)))
    raise RuntimeError(f"failed ({err})")


def sample(u, n_top, n_ctrl):
    s = u[u.screen_ok].sort_values("gap_prelim", ascending=False)
    top = s.head(n_top).assign(grp="top")
    mid = s[(s.gap_prelim_pct >= 0.40) & (s.gap_prelim_pct <= 0.60)]
    ctrl = mid.sample(min(n_ctrl, len(mid)), random_state=7).assign(grp="control")
    return pd.concat([top, ctrl])


def papers(ids):
    out, cursor = [], "*"
    while cursor:
        d = get({"filter": "type:article,publication_year:2021-2025,corresponding_author_ids:" + "|".join(ids),
                 "select": "id,fwci,citation_normalized_percentile,primary_location,publication_year",
                 "per-page": 200, "cursor": cursor})
        out += d["results"]
        cursor = d["meta"].get("next_cursor") if d["results"] else None
    return out


def summarise(ws):
    n = len(ws)
    t10 = t1 = 0
    fw, pubs = [], []
    for w in ws:
        c = w.get("citation_normalized_percentile") or {}
        t10 += bool(c.get("is_in_top_10_percent"))
        t1 += bool(c.get("is_in_top_1_percent"))
        if w.get("fwci") is not None:
            fw.append(float(w["fwci"]))
        src = ((w.get("primary_location") or {}).get("source") or {})
        pubs.append((src.get("host_organization_name") or "unknown").lower())
    rec = {"n": n, "top10": t10, "top1": t1, "n_fwci": len(fw),
           "fwci_median": round(float(np.median(fw)), 3) if fw else None,
           "fwci_ge1": sum(x >= 1 for x in fw), "fwci_ge2": sum(x >= 2 for x in fw),
           "fwci_ge4": sum(x >= 4 for x in fw)}
    for name, token in WATCH_PUB.items():
        rec["pub_" + token] = sum(token in p for p in pubs)
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-top", type=int, default=400)
    ap.add_argument("--n-ctrl", type=int, default=400)
    ap.add_argument("--reserve", type=int, default=40)
    a = ap.parse_args(argv)
    STATE["reserve"], STATE["remaining"] = a.reserve, None
    key = openalex_key()
    S.params = {"api_key": key} if key else {}
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet")
    smp = sample(u, a.n_top, a.n_ctrl)
    path = INTERIM / "p2f_quality.jsonl"
    done = {d["key"] for d in read_jsonl(path)}
    todo = [r for r in smp.itertuples() if r.key not in done]
    print(f"sample: {len(smp)} PIs ({int((smp.grp == 'top').sum())} top, {int((smp.grp == 'control').sum())} control); "
          f"{len(todo)} to fetch", flush=True)
    try:
        with path.open("a", encoding="utf-8") as fh:
            for i, r in enumerate(todo):
                ws = papers([x.rsplit("/", 1)[-1] for x in r.ids])
                fh.write(json.dumps({"key": r.key, "grp": r.grp, **summarise(ws)}) + "\n")
                fh.flush()
                if i % 100 == 0:
                    print(f"  {i + 1}/{len(todo)} ({STATE['remaining']} calls left)", flush=True)
    except Budget:
        print(f"budget reserve reached; rerun after 00:05 UTC to continue ({len(done)} done)", flush=True)
    report(u, path)


def report(u, path):
    d = pd.DataFrame(read_jsonl(path)).drop_duplicates("key", keep="last")
    if d.empty:
        print("nothing fetched yet")
        return
    d = d.merge(u[["key", "ca_21_25", "top10_21_25", "share10_21_25", "Q", "gap_prelim", "country", "inst"]], on="key", how="left")
    d["share10_here"] = d.top10 / d.n.where(d.n > 0)
    d["share_fwci2"] = d.fwci_ge2 / d.n_fwci.where(d.n_fwci > 0)
    d["share_fwci1"] = d.fwci_ge1 / d.n_fwci.where(d.n_fwci > 0)
    for t in WATCH_PUB.values():
        d["sh_" + t] = d["pub_" + t] / d.n.where(d.n > 0)
    d["sh_watch"] = d[["sh_" + t for t in WATCH_PUB.values()]].sum(axis=1)
    lines = [f"PIs with data: {len(d)} ({d.grp.value_counts().to_dict()})"]
    # 0. pipeline cross-check
    agree = (d.top10 - d.top10_21_25).abs()
    lines.append(f"pipeline cross-check, top-10% count here vs p2a: identical for {(agree == 0).mean():.1%}, "
                 f"within 1 for {(agree <= 1).mean():.1%}; median absolute difference {agree.median():.0f} "
                 f"(paper counts identical for {(d.n == d.ca_21_25).mean():.1%})")
    # 1. does a mean-normalised indicator reorder the shortlist?
    ok = d.share_fwci2.notna() & d.share10_here.notna()
    sp = d.loc[ok, ["share10_here", "share_fwci2"]].corr(method="spearman").iloc[0, 1]
    sp2 = d.loc[ok, ["share10_here", "fwci_median"]].corr(method="spearman").iloc[0, 1]
    lines.append(f"indicator robustness: Spearman(share top-10%, share FWCI>=2) = {sp:.2f}; "
                 f"vs median FWCI = {sp2:.2f} (n={int(ok.sum())})")
    t = d[ok].sort_values("share10_here", ascending=False)
    k = max(int(0.25 * len(t)), 1)
    keep = len(set(t.head(k).key) & set(d[ok].sort_values("share_fwci2", ascending=False).head(k).key)) / k
    lines.append(f"  top quartile by the two indicators overlaps {keep:.0%}")
    # 2. venue mix, top vs control
    g = d.groupby("grp").agg(n=("key", "size"), watch=("sh_watch", "median"), mdpi=("sh_mdpi", "median"),
                             fwci=("fwci_median", "median"), s10=("share10_here", "median"))
    lines.append("venue and quality by group (medians):")
    lines.append(g.round(3).to_string())
    hi = d[d.sh_watch >= 0.30]
    lines.append(f"PIs with 30%+ of papers in MDPI/Hindawi/Frontiers: {len(hi)} ({len(hi) / len(d):.1%}); "
                 f"their median share top-10% {hi.share10_here.median():.3f} vs {d[d.sh_watch < 0.30].share10_here.median():.3f} "
                 f"for the rest; median FWCI {hi.fwci_median.median():.2f} vs {d[d.sh_watch < 0.30].fwci_median.median():.2f}")
    lines.append(f"correlation of watch-publisher share with share top-10%: "
                 f"{d[['sh_watch', 'share10_here']].corr(method='spearman').iloc[0, 1]:.2f}; with median FWCI: "
                 f"{d[['sh_watch', 'fwci_median']].corr(method='spearman').iloc[0, 1]:.2f}")
    (RESULTS / "p2f_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
