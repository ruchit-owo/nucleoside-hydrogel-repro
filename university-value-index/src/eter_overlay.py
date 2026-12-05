"""European overlay from ETER / EHESO Microdata (Europe only, so never part of the global price or fair value).

1. Builds per-university European metrics (funding, PhD intensity, EU projects, ERC grants, patents,
   Erasmus traineeships) as of the latest ETER year, joined on ROR.
2. Tests each metric the same way the global pillars were tested: values as known in 2019
   (ETER reference year <= 2017, since ETER publishes with a ~2-year lag) against the 2020 -> 2026
   re-rating of European universities, after removing what the tuned global model already predicted.
   The test is run within country (percentiles among national peers), because pooled across Europe the
   result is dominated by country-wide moves. A metric is kept if the within-country t >= 3, and the
   overlay score ranks each university against its national peers.
3. Writes results/eter_overlay_2026.csv, results/eter_backtest.csv and the 'EU' columns used by the report.

Usage: python -X utf8 src/eter_overlay.py      (after collect_eter.py and analytics.py)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC, RES = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "results"

ID = {"BAS.ETERID": "eter_id", "BAS.RORID": "ror", "BAS.INSTNAMEENGL": "eter_name", "BAS.REFYEAR": "year",
      "BAS.COUNTRY": "cc", "BAS.INSTCATSTAND": "category"}
RAWV = {"REV.CURRTOTAL.PPP": "rev_ppp", "REV.THIRDPARTYTOTAL.PPP": "third_ppp", "REV.THIRDPARTYPRIVATE.PPP": "private_ppp",
        "PERS.ACAFTETOTAL": "acad_fte", "PERS.TOTACAHC": "acad_hc", "RES.STUDISCED8TOTAL": "phd_students",
        "EUFP.PROJECTS": "eufp_projects", "EUFP.PROJECTSERC": "erc_grants", "EUFP.COORDINATIONS": "eufp_coord",
        "EUFP.COOPCOMPANY": "eufp_with_company", "PATPUBL.PATACADEP": "patents_eu", "PATPUBL.PATACADTRANS": "patents_trans",
        "ERA.OUTGOINGTRAINEE57": "trainees_out_57", "ERA.OUTGOINGTRAINEE8": "trainees_out_phd"}
INDV = {"IND.RES.PHDINTENSITY": "phd_intensity", "IND.PHDACASTAFFHC": "phd_per_acad", "IND.EUFPACASTAFFHC": "eufp_per_acad",
        "IND.ACAPATINTENSITY": "patent_intensity", "IND.REV.THIRD_n_TOTAL": "third_party_share",
        "IND.SHARETHIRDPARTYPRIVATE": "private_share", "IND.ERATRAINEE57NORM": "trainee_intensity_57",
        "IND.ERATRAINEE8NORM": "trainee_intensity_phd", "IND.RES.SHAREFORPHDSTUD": "foreign_phd_share",
        "IND.PERS.SHAREFORACA": "foreign_acad_share", "IND.STUDACASTAFFHC": "students_per_acad"}

# derived per-capita metrics tested and (if they pass) scored; sign = direction expected to be good
METRICS = {"budget_per_acad": +1, "third_party_share": +1, "private_share": +1, "phd_per_acad": +1, "eufp_per_acad": +1,
           "erc_per_100_acad": +1, "company_share_of_eufp": +1, "patents_per_100_acad": +1, "trainee_intensity_57": +1,
           "foreign_phd_share": +1, "foreign_acad_share": +1, "students_per_acad": -1}


def load():
    cols = list(ID) + list(RAWV) + list(INDV)
    df = pd.read_csv(RAW / "eter" / "eter_all.csv.gz", usecols=lambda c: c in cols, dtype=str)
    df = df.rename(columns={**ID, **RAWV, **INDV})
    for c in list(RAWV.values()) + list(INDV.values()):
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df["ror"] = df["ror"].str.extract(r"ror\.org/([0-9a-z]{9})")[0]
    return df.dropna(subset=["ror", "year"])


def derive(d):
    d = d.copy()
    a = d["acad_fte"].where(d["acad_fte"] > 0, d["acad_hc"]).where(lambda s: s > 0)
    d["budget_per_acad"] = d["rev_ppp"] / a
    d["third_party_share"] = d["third_party_share"].fillna(d["third_ppp"] / d["rev_ppp"])
    d["private_share"] = d["private_share"].fillna(d["private_ppp"] / d["third_ppp"])
    d["phd_per_acad"] = d["phd_per_acad"].fillna(d["phd_students"] / a)
    d["eufp_per_acad"] = d["eufp_per_acad"].fillna(d["eufp_projects"] / a)
    d["erc_per_100_acad"] = 100 * d["erc_grants"] / a
    d["company_share_of_eufp"] = d["eufp_with_company"] / d["eufp_projects"].where(d["eufp_projects"] >= 10)
    d["patents_per_100_acad"] = 100 * d[["patents_eu", "patents_trans"]].sum(axis=1, min_count=1) / a
    return d


def as_of(df, max_year):
    """Latest non-missing value of every column per university, using reference years <= max_year."""
    x = df[df["year"] <= max_year].sort_values(["ror", "year"])
    last = x.groupby("ror").last()          # .last() skips NaN per column
    last["data_year"] = x.groupby("ror")["year"].max()
    return derive(last.reset_index())


def residual(y, ctrl):
    """Rank of y after removing a linear fit on the (rank-transformed) control signals."""
    yr = y.rank()
    C = np.column_stack([np.ones(len(y))] + [ctrl[c].rank().values for c in ctrl])
    return yr - C @ np.linalg.lstsq(C, yr.values, rcond=None)[0]


def partial_ic(x, y, ctrl, group=None):
    """Spearman of x with y beyond the control signals. With `group` (country), both are converted to
    percentiles within each country first, so national shocks (e.g. the UK's post-2020 slide) and national
    traits (budget levels, share of foreign staff) cannot drive the result."""
    m = x.notna() & y.notna() & ctrl.notna().all(axis=1)
    if group is not None:
        m &= group.groupby(group).transform("size") >= 8
    if m.sum() < 40:
        return np.nan, np.nan, int(m.sum())
    res = pd.Series(residual(y[m], ctrl[m]), index=y[m].index)
    xs = x[m]
    if group is not None:
        g = group[m]
        xs = xs.groupby(g).rank(pct=True)
        res = res.groupby(g).rank(pct=True)
    rho = spearmanr(xs, res).correlation
    n = int(m.sum())
    return rho, rho * np.sqrt((n - 2) / max(1e-9, 1 - rho ** 2)), n


def main():
    df = load()
    print("ETER rows with a ROR:", len(df), " institutions:", df.ror.nunique(), " years:", int(df.year.min()), "-", int(df.year.max()))

    # ---- backtest: as known in 2019 vs 2020 -> 2026 re-rating, Europe only
    t = pd.read_csv(RES / "test_2019_predictions_vs_outcomes.csv", dtype={"ror": str})
    e19 = as_of(df, 2017)
    t = t.merge(e19[["ror", "cc"] + list(METRICS)], on="ror", how="inner")   # ETER covers Europe only, so this is the European subset
    ctrl = t[["pred_tuned", "VG_mkt"]]
    rows = []
    for m, sign in METRICS.items():
        raw_ic = spearmanr(t[m], t["R"], nan_policy="omit").correlation if t[m].notna().sum() >= 40 else np.nan
        pic, tt, n = partial_ic(sign * t[m], t["R"], ctrl)
        wic, wt, wn = partial_ic(sign * t[m], t["R"], ctrl, group=t["cc"])
        rows.append({"metric": m, "expected_sign": sign, "n": n, "ic_raw": raw_ic * sign if raw_ic == raw_ic else np.nan,
                     "ic_beyond_global_model": pic, "t_stat": tt, "n_within": wn, "ic_within_country": wic, "t_within_country": wt,
                     "kept": bool(wt == wt and wt >= 3)})
    bt = pd.DataFrame(rows).sort_values("t_within_country", ascending=False)
    print(f"\n=== ETER backtest: European universities, metrics as of 2019, outcome = 2020->2026 re-rating (n up to {len(t)}) ===")
    print("Pooled across Europe, and within country (both after removing what the tuned global model predicted).")
    print("Kept if the within-country t >= 3 (a stricter bar than 2, because 12 metrics are tested).")
    print(bt.round(3).to_string(index=False))
    bt.round(4).to_csv(RES / "eter_backtest.csv", index=False)
    kept = bt[bt.kept].metric.tolist()

    # composite check (note: the metrics were chosen on this same sample, so this is optimistic)
    if kept:
        comp = pd.concat([(METRICS[k] * t[k]).groupby(t["cc"]).rank(pct=True) for k in kept], axis=1).mean(axis=1)
        cic, ct, cn = partial_ic(comp, t["R"], ctrl, group=t["cc"])
        q = t.assign(comp=comp).dropna(subset=["comp"])
        q = q[q.groupby("cc").ror.transform("size") >= 8]
        q["res_pct"] = pd.Series(residual(q["R"], q[["pred_tuned", "VG_mkt"]]), index=q.index).groupby(q["cc"]).rank(pct=True)
        q["quint"] = pd.qcut(q["comp"].rank(method="first"), 5, labels=False)
        spread = q.groupby("quint")["R"].mean()
        print(f"\ncomposite of kept metrics, within country: rho={cic:.3f} t={ct:.2f} n={cn}; "
              f"mean 2020->2026 re-rating, top fifth {spread.iloc[-1]:+.3f} vs bottom fifth {spread.iloc[0]:+.3f}")
        # honest version: pick metrics on half the countries, score the composite on the other half, 200 random splits
        rng = np.random.default_rng(0)
        big = t[t.groupby("cc").ror.transform("size") >= 8]
        ccs = big.cc.unique()
        oos = []
        for _ in range(200):
            a = set(rng.choice(ccs, len(ccs) // 2, replace=False))
            tr, te = big[big.cc.isin(a)], big[~big.cc.isin(a)]
            pick = [m for m, sg in METRICS.items()
                    if (lambda r: r[1] == r[1] and r[1] >= 2)(partial_ic(sg * tr[m], tr["R"], tr[["pred_tuned", "VG_mkt"]], group=tr["cc"]))]
            if not pick:
                oos.append(0.0)
                continue
            c = pd.concat([(METRICS[k] * te[k]).groupby(te["cc"]).rank(pct=True) for k in pick], axis=1).mean(axis=1)
            oos.append(partial_ic(c, te["R"], te[["pred_tuned", "VG_mkt"]], group=te["cc"])[0])
        oos = np.array([o for o in oos if o == o])
        print(f"held-out countries (200 random halves): mean within-country IC {oos.mean():.3f}, "
              f"5th-95th percentile {np.percentile(oos, 5):.3f} to {np.percentile(oos, 95):.3f}, positive in {100 * (oos > 0).mean():.0f}% of splits")
        json.dump({"composite_within_country_ic_in_sample": cic, "t_in_sample": ct, "n": cn, "top_fifth_R": spread.iloc[-1],
                   "bottom_fifth_R": spread.iloc[0], "held_out_mean_ic": oos.mean(), "held_out_p5": np.percentile(oos, 5),
                   "held_out_p95": np.percentile(oos, 95), "held_out_share_positive": (oos > 0).mean()},
                  open(RES / "eter_composite_test.json", "w"), indent=1, default=float)

    # ---- live overlay
    now = as_of(df, 9999)
    live = pd.read_csv(PROC / "live_2026_full.csv.gz", dtype={"ror": str}, keep_default_na=False, na_values=[""])
    eu = live[["ror", "name", "country", "region", "cap_tier", "price_rank", "fair_rank_stu", "rating", "SVS", "VG_stu"] +
              [c for c in ["mat_n", "mat_share10", "qsm_rank", "VG_mat"] if c in live]].merge(now, on="ror", how="inner")
    for m, sign in METRICS.items():
        eu["pct_" + m] = (sign * eu[m]).groupby(eu["cc"]).rank(pct=True)     # against national peers
    score_cols = ["pct_" + m for m in (kept or [])]
    eu["EU_overlay"] = 100 * eu[score_cols].mean(axis=1) if score_cols else np.nan
    # funded-lab signal for an internship applicant: stated preference, not fitted
    eu["EU_funded_labs"] = 100 * eu[["pct_erc_per_100_acad", "pct_eufp_per_acad", "pct_company_share_of_eufp",
                                     "pct_budget_per_acad", "pct_trainee_intensity_57"]].mean(axis=1)
    out_cols = ["name", "country", "cap_tier", "price_rank", "fair_rank_stu", "rating", "SVS", "EU_overlay", "EU_funded_labs",
                "data_year", "budget_per_acad", "third_party_share", "private_share", "phd_per_acad", "eufp_projects", "erc_grants",
                "erc_per_100_acad", "eufp_per_acad", "company_share_of_eufp", "patents_per_100_acad", "trainee_intensity_57",
                "trainees_out_57", "foreign_phd_share", "foreign_acad_share", "students_per_acad", "ror"]
    out_cols += [c for c in ["mat_n", "mat_share10", "qsm_rank", "VG_mat"] if c in eu]
    eu.sort_values("SVS", ascending=False)[out_cols].round(4).to_csv(RES / "eter_overlay_2026.csv", index=False)
    eu[["ror", "EU_overlay", "EU_funded_labs", "erc_grants", "eufp_projects", "phd_per_acad", "data_year"]].to_csv(
        PROC / "eter_overlay.csv", index=False)   # read by analytics.py on its next run
    print(f"\nuniversities in the index matched to ETER: {len(eu)}")
    print("metrics kept for the overlay score:", kept or "none")
    scr = pd.read_csv(RES / "screen_materials_underhyped.csv", dtype={"ror": str})
    s = eu[eu.ror.isin(scr.ror)].sort_values("SVS", ascending=False)
    print("\n=== European universities on the materials screen, with ETER funding signals ===")
    print(s[["name", "country", "price_rank", "SVS", "EU_overlay", "EU_funded_labs", "erc_grants", "eufp_projects", "company_share_of_eufp",
             "budget_per_acad", "phd_per_acad", "data_year"]].head(40).round(2).to_string(index=False))
    json.dump({"n_matched": int(len(eu)), "kept": kept, "backtest_n": int(len(t))}, open(RES / "eter_summary.json", "w"), indent=1)


if __name__ == "__main__":
    main()
