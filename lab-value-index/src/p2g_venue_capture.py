"""Step P2g: does a PI's main journal belong to them?

Scanff, Naudet and colleagues ("A survey of biomedical journals to detect editorial bias and nepotistic behaviour",
PLOS Biology 2021, doi:10.1371/journal.pbio.3001133) measure a journal's Percentage of Papers by the Most Prolific
author (PPMP). Across 5,468 biomedical journals, articles 2015-2019, the median PPMP was 2.9% and the top 5% of
journals reached 10.6% or more. In the outlier sample the most prolific author sat on the editorial board in 61% of
the journals that published board lists, a quarter of them as editor-in-chief, and papers by prolific authors came
out markedly faster. Their framing is the one used here: a red flag for a human to look at, never a finding.

The index is exposed to this from the other side. A PI who publishes most of their work in a journal they effectively
control collects top-10% papers in a pool whose citation behaviour they help set, and both pillars of the score then
measure position rather than research. The size-decile and CIDRE checks look at citing *institutions*, so they cannot
see it.

So, for each sampled PI's most-used journal, ask one question of the journal: how concentrated is its authorship, and
how much of it is this PI's? One grouped call per distinct journal gives the journal's 2021-25 article count and its
most prolific author's share, and p2f already counted the PI's own corresponding-author papers there.

Two differences from Scanff et al., both of which make this conservative:
  - our PI's share is counted over papers where they are *corresponding* author, while the journal's own PPMP counts
    any authorship position, so a PI's share is understated relative to the PPMP it is compared against;
  - the window is 2021-2025 rather than 2015-2019, and short windows make small journals noisier.

Smaller journals reach a high PPMP more easily, which was the main criticism of the original measure, so journals
with fewer than MIN_JOURNAL articles in the window are reported separately rather than flagged.

No author other than our own pool's PIs is recorded: the journal's top author appears only as a count.

Input : interim/p2f_quality.jsonl (needs top_venue / top_venue_n), interim/pi_scores_prelim.parquet.
Output: interim/p2g_venue.jsonl (one row per journal), results/p2g_summary.txt (no names).
Usage : python src/p2g_venue_capture.py [--reserve 40]
"""
import argparse
import json

import pandas as pd

from config import INTERIM, RESULTS, openalex_key, read_jsonl
# the same budget-aware /works caller p2f uses; sharing it keeps one copy of the retry and reserve logic
from p2f_quality_robustness import S, STATE, Budget, get

PPMP_HIGH = 0.106      # Scanff et al.'s 95th percentile of journal PPMP
PPMP_MED = 0.029       # ... and its median
MIN_JOURNAL = 100      # articles 2021-25 below which a high PPMP says more about journal size than about capture
MIN_PI_SHARE = 0.20    # the journal must carry this much of the PI's own output before capture would matter


def sid(x):
    return (x or "").rsplit("/", 1)[-1] or None


def venue_stats(vid, pool_ids):
    """The journal's article count, its most prolific author's count, and counts for our own pool's PIs only."""
    d = get({"filter": f"primary_location.source.id:{vid},type:article,publication_year:2021-2025",
             "group_by": "authorships.author.id", "per-page": 200})
    gs = d.get("group_by") or []
    counts = [g["count"] for g in gs]
    return {"venue": vid, "total": int(d["meta"]["count"]), "top_n": max(counts, default=0),
            "n_groups": len(gs),
            "pool": {sid(g["key"]): g["count"] for g in gs if sid(g["key"]) in pool_ids}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--reserve", type=int, default=40)
    a = ap.parse_args(argv)
    STATE["reserve"], STATE["remaining"] = a.reserve, None
    key = openalex_key()
    S.params = {"api_key": key} if key else {}

    f = pd.DataFrame(read_jsonl(INTERIM / "p2f_quality.jsonl"))
    if f.empty or "top_venue" not in f.columns:
        print("p2f has not written venue counts yet; run p2f first", flush=True)
        return False
    f = f.drop_duplicates("key", keep="last")
    f = f[f.top_venue.notna() & (f.n > 0)]
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet", columns=["key", "ids", "country", "inst", "screen_ok", "gap_prelim"])
    pool_ids = {sid(x) for row in u.ids.dropna() for x in row}

    path = INTERIM / "p2g_venue.jsonl"
    done = {d["venue"] for d in read_jsonl(path)}
    todo = [v for v in f.top_venue.unique() if v not in done]
    print(f"journals: {f.top_venue.nunique()} distinct main journals for {len(f)} PIs; {len(todo)} to fetch", flush=True)
    try:
        with path.open("a", encoding="utf-8") as fh:
            for i, v in enumerate(todo):
                fh.write(json.dumps(venue_stats(v, pool_ids)) + chr(10))
                fh.flush()
                if i % 50 == 0:
                    print(f"  {i + 1}/{len(todo)} ({STATE['remaining']} calls left)", flush=True)
    except Budget:
        print(f"budget reserve reached; rerun after 00:05 UTC to continue ({len(done)} done)", flush=True)
    return report(f, u, path)


def report(f, u, path):
    v = pd.DataFrame(read_jsonl(path)).drop_duplicates("venue", keep="last")
    if v.empty:
        print("nothing fetched yet")
        return False
    v["ppmp"] = v.top_n / v.total.where(v.total > 0)
    d = f.merge(v, left_on="top_venue", right_on="venue", how="inner").merge(u, on="key", how="left")
    # the PI's own corresponding-author share of that journal, and the share of their output it carries
    d["pi_share_journal"] = d.top_venue_n / d.total.where(d.total > 0)
    d["journal_share_pi"] = d.top_venue_n / d.n.where(d.n > 0)
    d["pool_max"] = [max((c for i, c in (p or {}).items()), default=0) for p in d.pool]
    big = d.total >= MIN_JOURNAL
    cap = (d.pi_share_journal >= PPMP_HIGH) & (d.journal_share_pi >= MIN_PI_SHARE) & big
    small = (d.pi_share_journal >= PPMP_HIGH) & (d.journal_share_pi >= MIN_PI_SHARE) & ~big

    lines = [f"journals measured: {len(v)} (articles 2021-25: median {v.total.median():.0f}, "
             f"{int((v.total < MIN_JOURNAL).sum())} under {MIN_JOURNAL}); PIs matched to one: {len(d)}",
             f"journal PPMP (most prolific author's share, any position): median {v.ppmp.median():.3f}, "
             f"90th {v.ppmp.quantile(0.90):.3f}, 99th {v.ppmp.quantile(0.99):.3f} "
             f"-- Scanff et al. report median {PPMP_MED} and a 95th percentile of {PPMP_HIGH} for 2015-19 biomedicine",
             f"journals at or above that 95th percentile: {int((v.ppmp >= PPMP_HIGH).sum())} ({(v.ppmp >= PPMP_HIGH).mean():.1%}); "
             f"restricted to journals with {MIN_JOURNAL}+ articles: "
             f"{int((v.ppmp[v.total >= MIN_JOURNAL] >= PPMP_HIGH).sum())}",
             "",
             f"the PI's own corresponding-author share of their main journal: median {d.pi_share_journal.median():.4f}, "
             f"90th {d.pi_share_journal.quantile(0.90):.4f}, max {d.pi_share_journal.max():.3f}",
             f"PIs who are themselves the journal's most prolific author (any position): "
             f"{int((d.pool_max >= d.top_n).sum())} of {len(d)}",
             f"capture flag ({PPMP_HIGH:.1%}+ of a journal with {MIN_JOURNAL}+ articles, and that journal carries "
             f"{MIN_PI_SHARE:.0%}+ of their own output): {int(cap.sum())} ({cap.mean():.1%}); "
             f"same pattern in journals too small to judge: {int(small.sum())}",
             f"  flagged by group {d[cap].grp.value_counts().to_dict()}, by country {d[cap].country.value_counts().head(6).to_dict()}",
             f"  in the screen and flagged: {int((cap & d.screen_ok.fillna(False)).sum())}",
             "",
             f"does publishing in a concentrated journal come with a higher measured share of top-10% papers? "
             f"Spearman(journal PPMP, PI's share top-10% here) = "
             f"{d[['ppmp', 'top10']].assign(sh=d.top10 / d.n)[['ppmp', 'sh']].corr(method='spearman').iloc[0, 1]:.2f}",
             f"median journal PPMP by group: {d.groupby('grp').ppmp.median().round(3).to_dict()}"]
    (RESULTS / "p2g_summary.txt").write_text(chr(10).join(lines) + chr(10), encoding="utf-8")
    print(chr(10).join(lines))
    keep = ["key", "grp", "venue", "total", "ppmp", "pi_share_journal", "journal_share_pi"]
    out = d[keep].assign(flag_venue_capture=cap, venue_small=small)
    out.to_json(INTERIM / "p2g_pi_venue.jsonl", orient="records", lines=True)
    return len(todo_left(f, v)) == 0


def todo_left(f, v):
    return [x for x in f.top_venue.unique() if x not in set(v.venue)]


if __name__ == "__main__":
    main()
