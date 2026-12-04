"""P6b: act on the backtest, and measure what acting costs.

p6_backtest found that the trajectory term T earns no weight. The sweep is monotone:
every increment of w(T) lowers both the plain IC against future quality and the part
that survives controlling for past quality, from +0.056 at w=0 to -0.038 at w=1. PLAN
section 7 pre-commits to the response: "Any guard that lowers out-of-sample accuracy is
dropped, as the growth guard was in the University Value Index."

Two honest qualifications before anything is changed:

1. **Only two of T's three terms were testable.** p2_scores builds T from growth in
   top-10% count, change in share, and citation acceleration. The citation windows in
   the store begin in 2020, so the 2020 formation date could test the first two only.
   The verdict therefore lands on two-thirds of T, and the weight is cut rather than
   zeroed: 0.4 -> 0.1.
2. **Regression to the mean is the likely mechanism, not a coding error.** T rewards
   recent growth, and growth mean-reverts; a lab that doubled its excellent output in
   2016-20 is more likely to fall back than to double again. That is a property of the
   measure, not of this implementation, which is why the fix is the weight.

This script does not re-run the pipeline. It recomputes FS, the valuation gap and the
screen from the stored Q and T, under the old and new weights, and reports what moves.
If the shortlist barely changes, the reweighting is cheap and should be taken; if it
changes a lot, that itself is worth knowing before anyone writes to a lab.

No API calls. Writes results/p6b_reweight.txt.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = pathlib.Path(__file__).resolve().parents[1]
INTERIM = pathlib.Path("D:/lab-value-index-data/interim")
RESULTS = ROOT / "results"

W_OLD = 0.4
W_NEW = 0.1
TOP_N = 370          # the size of the P9 internship shortlist


def rn(s):
    r = s.rank(method="average")
    return pd.Series(norm.ppf((r - 0.5) / s.notna().sum()), index=s.index)


def within(df, col, by="stage"):
    return df.groupby(by)[col].transform(rn)


def rescore(u: pd.DataFrame, w: float) -> pd.DataFrame:
    d = u.copy()
    d["FS"] = (1 - w) * d.Q + w * d["T"]
    d["gap"] = within(d, "FS") - within(d, "PS_prelim")
    d["FS_pct"] = d.groupby("stage").FS.rank(pct=True)
    d["gap_pct"] = d.groupby("stage").gap.rank(pct=True)
    return d


def main() -> int:
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet")
    u = u[u.status.eq("PI")].copy()
    old, new = rescore(u, W_OLD), rescore(u, W_NEW)

    L: list[str] = []
    add = L.append
    add("P6b: re-weighting the trajectory term after the backtest")
    add("")
    add(f"w(T) {W_OLD} -> {W_NEW}, on {len(u)} PIs with status PI")
    add("")

    add("--- how far anything moves ---")
    add(f"  Spearman(FS old, FS new)   {old.FS.corr(new.FS, method='spearman'):+.4f}")
    add(f"  Spearman(gap old, gap new) {old.gap.corr(new.gap, method='spearman'):+.4f}")
    moved = (new.FS_pct - old.FS_pct).abs()
    add(f"  FS percentile move: median {moved.median():.3f}, 90th {moved.quantile(0.9):.3f}, "
        f"max {moved.max():.3f}")
    add("")

    add("--- the screen (FS percentile at or above 0.75 within stage) ---")
    so, sn = old.FS_pct >= 0.75, new.FS_pct >= 0.75
    add(f"  old {int(so.sum())}, new {int(sn.sum())}, in both {int((so & sn).sum())}, "
        f"added {int((~so & sn).sum())}, dropped {int((so & ~sn).sum())}")
    add(f"  overlap of the two screens: {(so & sn).sum() / max(so.sum(), 1):.1%}")
    add("")

    add(f"--- the top {TOP_N} by valuation gap, which is what the shortlist ranks on ---")
    for label, frame in [("within the whole pool", u.index)]:
        to = set(old.nlargest(TOP_N, "gap").key)
        tn = set(new.nlargest(TOP_N, "gap").key)
        add(f"  {label}: {len(to & tn)} of {TOP_N} survive the reweighting "
            f"({len(to & tn) / TOP_N:.1%}); {len(tn - to)} are new")
    add("")

    add("--- who gains and who loses ---")
    u2 = new.assign(d_gap_pct=new.gap_pct - old.gap_pct)
    add("  mean change in gap percentile, by career stage:")
    for k, v in u2.groupby("stage").d_gap_pct.mean().sort_values().items():
        add(f"    {k:14s} {v:+.4f}")
    add("  by lab size (corresponding-author papers 2021-25, quartiles):")
    u2 = u2.assign(q=pd.qcut(u2.ca_21_25, 4, labels=["Q1 small", "Q2", "Q3", "Q4 large"],
                             duplicates="drop"))
    for k, v in u2.groupby("q", observed=True).d_gap_pct.mean().items():
        add(f"    {k:14s} {v:+.4f}")
    add("")

    add("--- what the reweighting does not fix ---")
    add("  The backtest's other two results stand and no weight change touches them.")
    add("  First, Q beats the index but barely beats its own simplest input: past quality")
    add("  alone scores IC 0.543 against 0.541 for Q, and what Q adds beyond it is +0.056.")
    add("  The index earns its keep on the margin, not on the headline correlation.")
    add("  Second, the valuation gap predicts citation acceleration at +0.048, which is")
    add("  not a working stock-market test. Until O2 is measured on real re-rating events")
    add("  (Highly Cited listings, major grants, academy elections) the under-valuation")
    add("  thesis is unvalidated, and the shortlist should be read as 'strong and")
    add("  reachable', not as 'the market has mispriced these labs'.")

    out = RESULTS / "p6b_reweight.txt"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
