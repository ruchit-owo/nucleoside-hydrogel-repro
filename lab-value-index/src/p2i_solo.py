"""P2i: say which entries are individual researchers rather than labs.

Audit item 39. 1.9% of the p2f sample is corresponding author *and* first author on 70%
or more of their papers, with a median of 20 distinct co-authors against 72 for the rest.
That is a postdoc submitting their own work, or a researcher without a group, not a lab
head. Their measured quality is ordinary (0.364 against 0.385), so this is not an
integrity flag and nothing is excluded by it. It is a category error in what the index
claims to rank, and the audit said the fix belongs in the screener: name them.

The label, from the byline counts p2f already collects:

    individual   first-author share >= 0.70 on corresponding-author papers 2021-25
    small group  first-author share >= 0.40, or fewer than 25 distinct co-authors
    lab          everything else
    unmeasured   no byline data for this PI

`unmeasured` is a value, not a blank. Most of the pool has no byline data, and a screener
that silently showed "lab" for all of them would be making the same claim the audit
objected to, only invisibly.

Coverage is extended by running
    python p2f_quality_robustness.py --shortlist
which fetches the same fields for the P9 shortlist, about one call per PI.

No API calls here. Reads interim/p2f_quality.jsonl, writes interim/p2i_solo.jsonl and
results/p2i_solo.txt.
"""
from __future__ import annotations

import json
import sys

import pandas as pd

from config import INTERIM, RESULTS, read_jsonl

FIRST_SOLO = 0.70
FIRST_SMALL = 0.40
COAUTH_SMALL = 25


def label(r) -> str:
    n = r.get("n") or 0
    if not n:
        return "unmeasured"
    first = (r.get("pos_first") or 0) / n
    co = r.get("n_coauthors")
    if first >= FIRST_SOLO:
        return "individual"
    if first >= FIRST_SMALL or (co is not None and co < COAUTH_SMALL):
        return "small group"
    return "lab"


def main() -> int:
    rows = read_jsonl(INTERIM / "p2f_quality.jsonl")
    if not rows:
        sys.exit("p2f_quality.jsonl is empty; run p2f_quality_robustness.py first")
    d = pd.DataFrame(rows).drop_duplicates("key", keep="last")
    d["unit_type"] = [label(r) for r in d.to_dict("records")]
    d["first_share"] = (d.pos_first.fillna(0) / d.n.replace(0, pd.NA)).astype(float)

    out = d[["key", "grp", "n", "pos_first", "pos_last", "first_share", "n_coauthors",
             "unit_type"]]
    with (INTERIM / "p2i_solo.jsonl").open("w", encoding="utf-8") as fh:
        for rec in out.to_dict("records"):
            fh.write(json.dumps(rec) + "\n")

    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet",
                        columns=["key", "id", "stage", "screen_ok", "screen_early",
                                 "share10_21_25", "gap_prelim_pct"])
    m = d.merge(u, on="key", how="left")
    sl = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
    short_ids = set(sl[sl.shortlist].id)

    L = ["P2i: individual researchers, small groups and labs", ""]
    L.append(f"PIs with byline data: {len(d)}")
    L.append(f"labels: {json.dumps(d.unit_type.value_counts().to_dict())}")
    L.append(f"first-author share: median {d.first_share.median():.3f}, "
             f"90th {d.first_share.quantile(0.9):.3f}")
    L.append("")
    L.append("by label: quality and size, to show this is a category question and not a flag")
    for k, g in m.groupby("unit_type"):
        L.append(f"  {k:12s} n {len(g):4d}   median top-10% share {g.share10_21_25.median():.3f}   "
                 f"median co-authors {g.n_coauthors.median():5.0f}   "
                 f"median gap pct {g.gap_prelim_pct.median():.2f}")
    L.append("")
    cov = m[m.id.isin(short_ids)]
    L.append(f"of the {len(short_ids)} shortlisted labs, {len(cov)} have byline data")
    if len(cov):
        L.append(f"  their labels: {json.dumps(cov.unit_type.value_counts().to_dict())}")
    L.append(f"  the other {len(short_ids) - len(cov)} are 'unmeasured' in the screener until")
    L.append("  p2f_quality_robustness.py --shortlist has run (about one call per PI).")
    L.append("")
    L.append("--- limits ---")
    L.append("  Byline position is read from OpenAlex author_position, which is the order on the")
    L.append("  paper, not a statement about who did the work. Fields where authors are listed")
    L.append("  alphabetically would read as noise here; none of this pool's main fields do that.")
    L.append("  The thresholds are the audit's observed ones, not fitted: 70% first-author share")
    L.append("  is where section 26 drew the line, and the 25-co-author cut is the gap between")
    L.append("  that group's median of 20 and everyone else's 72.")

    txt = RESULTS / "p2i_solo.txt"
    txt.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\nwrote {txt}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
