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

The same works answer two further questions for no extra calls, because both live in fields we are already paging
through.

3. **Is the corresponding author the lab head?** The index treats corresponding authorship as the lab-leadership
   proxy. It is a weak one on its own: across group leaders in seven fields and eleven locations, the share who
   sign as corresponding author varies widely by field and country (Mattsson et al., Scientometrics 2013,
   doi:10.1007/s11192-013-1083-8), the corresponding author was the last author in only about a third of Scopus
   articles in 2020-21, and a supervisor may sign last while a student corresponds. So record where the PI sits in
   their own byline. A PI who is corresponding *and* first author on most of their papers is more likely a
   productive individual researcher, or a postdoc submitting their own work, than the head of a group.

4. **How much of the signal is group size?** Output rises with group size while output per member does not: across
   ~400 UK biology PIs, group size correlated 0.43 with five-year paper output but much more weakly with citations
   per year and journal impact factor (Cook, Grange and Eyre-Walker, PeerJ 2015, doi:10.7717/peerj.989). Q is 30%
   log count of top-10% papers, which is size-sensitive, so count distinct co-authors and authors per paper as a
   crude size proxy and see how much of the valuation gap tracks it.

It also cross-checks the pipeline: the top-10% share recomputed here should match the p2a counts the index already
uses. A mismatch would mean the counts are wrong, which matters more than either question above.

Sample: the top 400 of the screen by valuation gap (the labs a decision would actually rest on) and 400 controls from
the middle of the screen, so the comparison is between PIs who all pass the same rules. One call per PI, paged for
prolific ones. Resumable; stops politely when the daily OpenAlex budget is nearly out.

Input : interim/pi_scores_prelim.parquet. Output: interim/p2f_quality.jsonl, results/p2f_summary.txt (no names).
        The venue counts it stores are what p2g_venue_capture.py tests for journal capture.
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
                 "select": "id,fwci,citation_normalized_percentile,primary_location,publication_year,authorships",
                 "per-page": 200, "cursor": cursor})
        out += d["results"]
        cursor = d["meta"].get("next_cursor") if d["results"] else None
    return out


def summarise(ws, pi_ids):
    n = len(ws)
    t10 = t1 = 0
    fw, pubs = [], []
    pos = {"first": 0, "middle": 0, "last": 0}
    nau, coau, venues = [], set(), {}
    no_src = del_src = 0
    for w in ws:
        c = w.get("citation_normalized_percentile") or {}
        t10 += bool(c.get("is_in_top_10_percent"))
        t1 += bool(c.get("is_in_top_1_percent"))
        if w.get("fwci") is not None:
            fw.append(float(w["fwci"]))
        src = ((w.get("primary_location") or {}).get("source") or {})
        pubs.append((src.get("host_organization_name") or "unknown").lower())
        v = sid(src.get("id"))
        if v:
            venues[v] = venues.get(v, 0) + 1
        else:
            no_src += 1
        # Crossref-registered clones of real journals reach OpenAlex; when a source is withdrawn its works are
        # reattached to a placeholder named "Deleted Journal" (Retraction Watch 2024 on hijacked-journal scams;
        # OpenAlex community reports of that placeholder becoming the largest journal-type source)
        if "deleted journal" in (src.get("display_name") or "").lower():
            del_src += 1
        aus = w.get("authorships") or []
        nau.append(len(aus))
        for a in aus:
            aid = sid((a.get("author") or {}).get("id"))
            if aid in pi_ids:
                if a.get("author_position") in pos:
                    pos[a["author_position"]] += 1
            elif aid:
                coau.add(aid)
    top_v, top_v_n = max(venues.items(), key=lambda kv: kv[1]) if venues else (None, 0)
    rec = {"n": n, "top10": t10, "top1": t1, "n_fwci": len(fw),
           "pos_first": pos["first"], "pos_middle": pos["middle"], "pos_last": pos["last"],
           "n_authors_median": float(np.median(nau)) if nau else None,
           "n_authors_max": max(nau) if nau else None, "n_coauthors": len(coau),
           "n_venues": len(venues), "top_venue": top_v, "top_venue_n": top_v_n,
           "n_no_source": no_src, "n_deleted_source": del_src,
           "fwci_median": round(float(np.median(fw)), 3) if fw else None,
           "fwci_ge1": sum(x >= 1 for x in fw), "fwci_ge2": sum(x >= 2 for x in fw),
           "fwci_ge4": sum(x >= 4 for x in fw)}
    for name, token in WATCH_PUB.items():
        rec["pub_" + token] = sum(token in p for p in pubs)
    return rec


def sid(x):
    return (x or "").rsplit("/", 1)[-1] or None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-top", type=int, default=400)
    ap.add_argument("--n-ctrl", type=int, default=400)
    ap.add_argument("--reserve", type=int, default=40)
    ap.add_argument("--shortlist", action="store_true",
                    help="fetch the P9 shortlist instead of the top/control sample, so the "
                         "individual-researcher label of p2i covers the labs actually being "
                         "written to. Same cache, same fields, grp='shortlist'.")
    a = ap.parse_args(argv)
    STATE["reserve"], STATE["remaining"] = a.reserve, None
    key = openalex_key()
    S.params = {"api_key": key} if key else {}
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet")
    if a.shortlist:
        sl = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
        ids = set(sl[sl.shortlist].id)
        smp = u[u.id.isin(ids)].assign(grp="shortlist")
    else:
        smp = sample(u, a.n_top, a.n_ctrl)
    path = INTERIM / "p2f_quality.jsonl"
    done = {d["key"] for d in read_jsonl(path)}
    todo = [r for r in smp.itertuples() if r.key not in done]
    print(f"sample: {len(smp)} PIs ({int((smp.grp == 'top').sum())} top, {int((smp.grp == 'control').sum())} control); "
          f"{len(todo)} to fetch", flush=True)
    try:
        with path.open("a", encoding="utf-8") as fh:
            for i, r in enumerate(todo):
                ids = [x.rsplit("/", 1)[-1] for x in r.ids]
                ws = papers(ids)
                fh.write(json.dumps({"key": r.key, "grp": r.grp, **summarise(ws, set(ids))}) + "\n")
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
    # 3. is the corresponding author the lab head? (Mattsson et al. 2013; CA was the last author in only about a
    #    third of Scopus articles in 2020-21, so position is worth recording rather than assuming)
    d["n_pos"] = d.pos_first + d.pos_middle + d.pos_last
    for c in ("pos_first", "pos_middle", "pos_last"):
        d["sh_" + c] = d[c] / d.n_pos.where(d.n_pos > 0)
    okp = d.n_pos > 0
    lines.append("byline position on the PI's own corresponding-author papers (median share): "
                 f"last {d.loc[okp, 'sh_pos_last'].median():.2f}, middle {d.loc[okp, 'sh_pos_middle'].median():.2f}, "
                 f"first {d.loc[okp, 'sh_pos_first'].median():.2f} "
                 f"(n={int(okp.sum())}, position resolved on {d.n_pos.sum() / max(d.n.sum(), 1):.0%} of papers)")
    solo = okp & (d.sh_pos_first >= 0.70)
    lines.append(f"corresponding AND first author on 70%+ of papers: {int(solo.sum())} ({solo.mean():.1%}) "
                 f"- individual researchers or self-submitting postdocs rather than group heads; "
                 f"by group {d[solo].grp.value_counts().to_dict()}, by country {d[solo].country.value_counts().head(6).to_dict()}")
    lines.append(f"  their median share top-10% {d.loc[solo, 'share10_here'].median():.3f} vs "
                 f"{d.loc[okp & ~solo, 'share10_here'].median():.3f} for the rest; median distinct co-authors "
                 f"{d.loc[solo, 'n_coauthors'].median():.0f} vs {d.loc[okp & ~solo, 'n_coauthors'].median():.0f}")
    # 4. how much of the valuation gap is group size? (Cook et al. 2015: size tracks paper count far more than impact)
    lines.append(f"group-size proxy: median distinct co-authors 2021-25 {d.n_coauthors.median():.0f}, median authors "
                 f"per paper {d.n_authors_median.median():.1f}; by group {d.groupby('grp').n_coauthors.median().to_dict()}")
    lines.append(f"  Spearman(distinct co-authors, ...) gap {d[['n_coauthors', 'gap_prelim']].corr(method='spearman').iloc[0, 1]:.2f}, "
                 f"share top-10% {d[['n_coauthors', 'share10_here']].corr(method='spearman').iloc[0, 1]:.2f}, "
                 f"median FWCI {d[['n_coauthors', 'fwci_median']].corr(method='spearman').iloc[0, 1]:.2f}, "
                 f"paper count {d[['n_coauthors', 'n']].corr(method='spearman').iloc[0, 1]:.2f}")
    lines.append(f"venue records: {int((d.n_deleted_source > 0).sum())} PIs have 1+ paper in a withdrawn "
                 f'"Deleted Journal" placeholder ({d.n_deleted_source.sum():.0f} papers); '
                 f"{int((d.n_no_source > 0).sum())} PIs have 1+ paper with no venue at all "
                 f"({d.n_no_source.sum() / max(d.n.sum(), 1):.1%} of papers)")
    # 5. venue concentration: the PI side of the PPMP. p2g tests the journal side.
    d["venue_conc"] = d.top_venue_n / d.n.where(d.n > 0)
    lines.append(f"venue concentration: median share of papers in the single most-used journal {d.venue_conc.median():.2f}, "
                 f"90th percentile {d.venue_conc.quantile(0.90):.2f}; {int((d.venue_conc >= 0.30).sum())} PIs at 30%+ "
                 f"({(d.venue_conc >= 0.30).mean():.1%}), median distinct journals {d.n_venues.median():.0f}")
    (RESULTS / "p2f_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
