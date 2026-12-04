"""P6: the backtest the draft report lacked.

The question PLAN section 7 asks is whether the fundamental score predicts future
quality *beyond past citations and beyond fame*. An index that only re-states last
decade's citations would be useless for choosing where to apply, and nothing measured
so far rules that out: every number in P2 and P3 describes the same window the score
is built from.

**What this can and cannot be.** PLAN asks for a walk-forward over formation years
2014, 2016 and 2018. The data store holds three fixed windows per PI (2011-15,
2016-20, 2021-25), so exactly one formation date is available: **2020**, with features
built only from 2011-20 and the outcome taken from 2021-25. One formation date is not
a walk-forward and it cannot show stability over time; it can still answer the central
question, which is why it is worth running.

Features at 2020, built the way p2_scores builds them, with the 2016-20 window
standing in for 2021-25:

  Q_2020  0.625 * within(share10_16_20) + 0.375 * within(log1p(top10_16_20))
          (p2_scores gives Q a third term, the top-1% share; no 2016-20 equivalent
          exists in the store, so the other two weights are renormalised rather than
          a zero being invented.)
  T_2020  mean of within(g_top10) and within(d_share), growth from 2011-15 to 2016-20.
          (p2_scores has a third term, citation acceleration; the citation windows in
          the store start in 2020, so it cannot be computed at this date.)
  FS_2020 = 0.6 Q_2020 + 0.4 T_2020, as in p2_scores.

Outcomes over 2021-25:
  O1_quality  share10_21_25, the smoothed share of top-10% papers.
  O1_lab      share of top-10% among papers that carry the current institution.
  O2_proxy    citation acceleration, log((cit_23_25 + 10) / (cit_20_22 + 10)). This is
              a *proxy* for the re-rating events PLAN wants (first Highly Cited listing,
              a major grant, an academy election). Those need Wikidata and funder APIs
              and are not in the store, so what is tested here is the cheap end of O2.

Honest about what leaks:
  - Institution and country are current, not 2020. A PI who moved is scored at the new
    place. The move recount (p2d) is a 2021-25 correction and does not reach back.
  - PS_prelim mixes the institution price with career citations that run past 2020, so
    the "beyond fame" test uses a PS rebuilt from citations up to 2020 only.
  - Career stage is recomputed from the activity windows as they stood in 2020.

No API calls. Reads the interim store, writes results/p6_backtest.csv and
results/p6_backtest.txt.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm, spearmanr

ROOT = pathlib.Path(__file__).resolve().parents[1]
INTERIM = pathlib.Path("D:/lab-value-index-data/interim")
RESULTS = ROOT / "results"

MIN_CA = 5          # corresponding-author papers needed in a window for it to carry a rate
FORMATION = 2020


def rn(s: pd.Series) -> pd.Series:
    """Rank-normal transform, the one p2_scores uses."""
    r = s.rank(method="average")
    return pd.Series(norm.ppf((r - 0.5) / s.notna().sum()), index=s.index)


def within(df: pd.DataFrame, col: str, by: str = "stage_2020") -> pd.Series:
    return df.groupby(by)[col].transform(rn)


def smoothed_share(top10: pd.Series, ca: pd.Series, k: float = 8.0) -> pd.Series:
    """Empirical-Bayes share, as p2_scores does it: shrink small counts to the pool rate."""
    p0 = top10.sum() / max(ca.sum(), 1)
    return (top10 + k * p0) / (ca + k)


def cites_to(year: int) -> pd.DataFrame:
    """Cumulative citations received up to and including `year`, from the bulk author file."""
    c = pd.read_parquet(INTERIM / "candidates.parquet", columns=["id", "counts_by_year"])
    out = []
    for r in c.itertuples():
        tot = 0
        for y in (r.counts_by_year if r.counts_by_year is not None else []):
            if (y.get("year") or 9999) <= year:
                tot += y.get("cited_by_count") or 0
        out.append((r.id, tot))
    return pd.DataFrame(out, columns=["id", f"cites_to_{year}"])


def ic(x: pd.Series, y: pd.Series) -> tuple[float, float, int]:
    m = x.notna() & y.notna()
    if m.sum() < 30:
        return (np.nan, np.nan, int(m.sum()))
    rho, p = spearmanr(x[m], y[m])
    return (float(rho), float(p), int(m.sum()))


def residual(y: pd.Series, x: pd.Series) -> pd.Series:
    """Residual of y after a rank-space linear fit on x. Used for 'beyond X' tests."""
    m = y.notna() & x.notna()
    ry, rx = y.rank(pct=True), x.rank(pct=True)
    b = np.polyfit(rx[m], ry[m], 1)
    out = pd.Series(np.nan, index=y.index)
    out[m] = ry[m] - np.polyval(b, rx[m])
    return out


def spread(score: pd.Series, outcome: pd.Series) -> tuple[float, float, float]:
    """Top-fifth minus bottom-fifth mean outcome, and each end."""
    m = score.notna() & outcome.notna()
    s, o = score[m], outcome[m]
    lo, hi = s.quantile(0.2), s.quantile(0.8)
    bot, top = o[s <= lo].mean(), o[s >= hi].mean()
    return float(top), float(bot), float(top - bot)


def build() -> pd.DataFrame:
    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet")

    # --- career stage as it stood in 2020, from the same activity test p2_scores uses.
    fy = u.first_year.where(~u.year_unreliable)
    u["stage_2020"] = np.select(
        [(u.ca_11_15 >= 3) & (fy <= 1990) & ~u.flag_merged, u.ca_11_15 >= 3, u.ca_16_20 >= 3],
        ["senior", "established", "early"], default="new")

    # --- features at 2020. Both windows need real evidence or the PI drops out.
    u["share10_11_15_bt"] = smoothed_share(u.top10_11_15, u.ca_11_15)
    u["share10_16_20_bt"] = smoothed_share(u.top10_16_20, u.ca_16_20)
    u["q_count_2020"] = np.log1p(u.top10_16_20)
    u["Q_2020"] = (0.625 * within(u, "share10_16_20_bt") + 0.375 * within(u, "q_count_2020"))
    u["g_top10_2020"] = np.log((u.top10_16_20 + 1) / (u.top10_11_15 + 1))
    u["d_share_2020"] = u.share10_16_20_bt - u.share10_11_15_bt
    u["T_2020"] = (within(u, "g_top10_2020") + within(u, "d_share_2020")) / 2
    u["FS_2020"] = 0.6 * u.Q_2020 + 0.4 * u.T_2020

    # --- perception at 2020: institution price (slow moving, taken as is) plus career
    #     citations up to 2020 only, so the "beyond fame" test is not reading the future.
    u = u.merge(cites_to(FORMATION), on="id", how="left")
    u["PS_2020"] = (within(u.assign(x=np.log1p(u[f"cites_to_{FORMATION}"])), "x")
                    + within(u.assign(x=u.inst_rep_raw.fillna(u.inst_rep_raw.median())), "x")) / 2
    u["gap_2020"] = within(u, "FS_2020") - within(u, "PS_2020")

    # --- outcomes over 2021-25.
    u["O1_quality"] = smoothed_share(u.top10_21_25, u.ca_21_25)
    u["O1_lab"] = smoothed_share(u.top10_lab_21_25, u.ca_lab_21_25)
    u["O2_cit_accel"] = np.log((u.cit_23_25 + 10) / (u.cit_20_22 + 10))

    # Cohort A carries both pre-2020 windows, so T_2020 exists for it. Cohort B was not
    # yet publishing in 2011-15: no trajectory term can be computed, and it is the cohort
    # the internship shortlist is actually made of, so it gets its own test rather than
    # being dropped for not fitting the feature set.
    base = (u.ca_16_20 >= MIN_CA) & (u.ca_21_25 >= MIN_CA) & ~u.flag_merged & u.status.eq("PI")
    u["cohort"] = np.where(u.ca_11_15 >= MIN_CA, "A established by 2015", "B new or early in 2020")
    return u[base].copy()


def report(d: pd.DataFrame, b: pd.DataFrame) -> list[str]:
    L: list[str] = []
    add = L.append
    add("P6 backtest: formation date 2020, outcome window 2021-25")
    add("")
    add(f"PIs with {MIN_CA}+ corresponding-author papers in all three windows, not merged: {len(d)}")
    add(f"stage in 2020: {d.stage_2020.value_counts().to_dict()}")
    add("")

    add("--- 1. Does the score predict future quality at all? (Spearman IC) ---")
    for name, col in [("FS_2020", "FS_2020"), ("  Q_2020 alone", "Q_2020"),
                      ("  T_2020 alone", "T_2020"),
                      ("past quality alone (share10_16_20)", "share10_16_20_bt"),
                      ("past count alone (log top10_16_20)", "q_count_2020"),
                      ("PS_2020 (fame)", "PS_2020")]:
        r, p, n = ic(d[col], d.O1_quality)
        add(f"  {name:38s} vs O1_quality   rho {r:+.3f}  p {p:.1e}  n {n}")
    add("")
    for name, col in [("FS_2020", "FS_2020"), ("gap_2020 (under-valuation)", "gap_2020"),
                      ("PS_2020 (fame)", "PS_2020")]:
        r, p, n = ic(d[col], d.O2_cit_accel)
        add(f"  {name:38s} vs O2_cit_accel rho {r:+.3f}  p {p:.1e}  n {n}")
    add("")

    add("--- 2. Beyond past quality and beyond fame ---")
    add("  Each line removes the control from BOTH the score and the outcome (rank space),")
    add("  then correlates what is left. A score that only re-states the control goes to zero.")
    for ctrl_name, ctrl in [("past quality", "share10_16_20_bt"), ("fame (PS_2020)", "PS_2020")]:
        for score in ["FS_2020", "Q_2020", "T_2020"]:
            r, p, n = ic(residual(d[score], d[ctrl]), residual(d.O1_quality, d[ctrl]))
            add(f"  {score:10s} vs O1_quality, both residual of {ctrl_name:15s} rho {r:+.3f}  p {p:.1e}  n {n}")
    add("")

    add("--- 3. Top fifth against bottom fifth, by FS_2020 ---")
    for oname, ocol in [("O1_quality", "O1_quality"), ("O1_lab", "O1_lab"),
                        ("O2_cit_accel", "O2_cit_accel")]:
        top, bot, dlt = spread(d.FS_2020, d[ocol])
        add(f"  {oname:14s} top fifth {top:+.3f}   bottom fifth {bot:+.3f}   spread {dlt:+.3f}")
    add("")
    add("  the same, ranked by the 2020 valuation gap (the stock-market test):")
    for oname, ocol in [("O1_quality", "O1_quality"), ("O2_cit_accel", "O2_cit_accel")]:
        top, bot, dlt = spread(d.gap_2020, d[ocol])
        add(f"  {oname:14s} top fifth {top:+.3f}   bottom fifth {bot:+.3f}   spread {dlt:+.3f}")
    add("")

    add("--- 4. Bias checks: is the IC the same for everyone? ---")
    for by, label in [("stage_2020", "career stage in 2020"), ("country", "country"),
                      ("inst_type", "institution type")]:
        add(f"  by {label}:")
        g = d.groupby(by)
        rows = []
        for k, sub in g:
            if len(sub) < 100:
                continue
            r, _, n = ic(sub.FS_2020, sub.O1_quality)
            rows.append((k, r, n))
        for k, r, n in sorted(rows, key=lambda t: -t[2])[:10]:
            add(f"    {str(k):28s} rho {r:+.3f}  n {n}")
    add("  by lab size (corresponding-author papers 2016-20, quartiles):")
    d = d.assign(size_q=pd.qcut(d.ca_16_20, 4, labels=["Q1 small", "Q2", "Q3", "Q4 large"],
                                duplicates="drop"))
    for k, sub in d.groupby("size_q", observed=True):
        r, _, n = ic(sub.FS_2020, sub.O1_quality)
        add(f"    {str(k):28s} rho {r:+.3f}  n {n}")
    add("")

    add("--- 5. What weight does the trajectory term earn? ---")
    add("  p2_scores sets FS = 0.6 Q + 0.4 T by judgement. Sweeping that weight against the")
    add("  outcome is the test PLAN section 7 asks for, and the rule it sets is explicit:")
    add("  a guard that lowers out-of-sample accuracy is dropped.")
    best = (-9, None)
    for w in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]:
        blend = (1 - w) * d.Q_2020 + w * d.T_2020
        r, _, _ = ic(blend, d.O1_quality)
        rr, _, _ = ic(residual(blend, d.share10_16_20_bt),
                      residual(d.O1_quality, d.share10_16_20_bt))
        mark = "   <- p2_scores" if abs(w - 0.4) < 1e-9 else ""
        add(f"    w(T) = {w:.1f}   IC {r:+.3f}   beyond past quality {rr:+.3f}{mark}")
        if r > best[0]:
            best = (r, w)
    add(f"  best plain IC at w(T) = {best[1]:.1f}")
    add("")

    add("--- 6. The cohort the shortlist is actually made of ---")
    add("  Everything above is cohort A: PIs already publishing as corresponding author in")
    add("  2011-15, so established or senior by 2020. The internship shortlist is dominated by")
    add("  new and early-career PIs, who have no 2011-15 window and therefore no T term at all.")
    add("  Cohort B is tested on Q_2020 and past quality only.")
    add(f"  cohort B: {len(b)} PIs, stage in 2020 {b.stage_2020.value_counts().to_dict()}")
    for name, col in [("Q_2020", "Q_2020"), ("past quality (share10_16_20)", "share10_16_20_bt"),
                      ("PS_2020 (fame)", "PS_2020"), ("gap_2020", "gap_2020")]:
        r, p, n = ic(b[col], b.O1_quality)
        add(f"    {name:34s} vs O1_quality   rho {r:+.3f}  p {p:.1e}  n {n}")
    r, _, n = ic(residual(b.Q_2020, b.share10_16_20_bt), residual(b.O1_quality, b.share10_16_20_bt))
    add(f"    Q_2020 beyond past quality (residual)      rho {r:+.3f}  n {n}")
    top, bot, dlt = spread(b.Q_2020, b.O1_quality)
    add(f"    top fifth {top:+.3f}  bottom fifth {bot:+.3f}  spread {dlt:+.3f}")
    add("")

    add("--- 5b. What this does not test ---")
    add("  One formation date, so nothing here shows stability across time.")
    add("  O2 is a citation-acceleration proxy, not the re-rating events PLAN section 7 names")
    add("  (first Highly Cited listing, major grant, academy election); those need Wikidata and")
    add("  funder APIs. O3 (trainee launches), O4 (later retractions) and O5 (industry outcomes)")
    add("  are not tested: O3 and O5 need the P7 enrichment at scale, and O4 would be circular,")
    add("  since the retraction flags and the retractions are read from the same snapshot.")
    add("  Institution and country are current, not 2020, so a PI who moved is scored at the")
    add("  new place.")
    return L


def main() -> int:
    full = build()
    d = full[full.cohort.str.startswith('A')].copy()
    b = full[full.cohort.str.startswith('B')].copy()
    L = report(d, b)
    out = RESULTS / "p6_backtest.txt"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    cols = ["key", "id", "display_name", "inst", "country", "stage_2020", "Q_2020", "T_2020",
            "FS_2020", "PS_2020", "gap_2020", "share10_16_20_bt", "O1_quality", "O1_lab",
            "O2_cit_accel", "ca_11_15", "ca_16_20", "ca_21_25", "cohort"]
    full[[c for c in cols if c in full.columns]].to_csv(RESULTS / "p6_backtest.csv", index=False)
    print("\n".join(L))
    print(f"\nwrote {out} and p6_backtest.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
