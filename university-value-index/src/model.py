"""Factor model: turn the as-of panel into stock-style factor exposures, a market
price (MPS), a fair value, and a valuation gap for every university and year.

Equity analogy used throughout
    price            -> Market Perception Score (headline rank + reputation-survey-heavy scores)
    earnings quality -> share of papers in the world top 10% / 1%, field-normalised impact
    earnings scale   -> number of top-10% papers
    earnings growth  -> growth in output and in top-10% share
    moat / talent    -> prize winners, highly cited researchers, Nature & Science papers
    balance sheet    -> staff per student, industry income, research per student
    network          -> international and industry co-authorship
    macro            -> national R&D intensity and its trend
    fair value       -> what the market usually pays for those fundamentals (cross-sectional regression)
    valuation gap    -> fair value minus price  (positive = under-hyped)

Usage: python src/model.py      (writes data/processed/factors.csv.gz)
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm as _norm
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import KFold, cross_val_predict

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"

# factor -> pillar. Every factor is "higher = better".
PILLARS = {
    "quality": ["q_pp10", "q_pp1", "q_mncs", "q_pse_pp10"],
    "scale": ["s_ptop10", "s_p"],
    "growth": ["g_p", "g_ptop10", "g_pp10", "g_mncs"],
    "talent": ["t_hici", "t_award", "t_ns", "t_pcp", "t_fac"],
    "resources": ["r_staff", "r_industry", "r_intensity"],
    "network": ["n_int", "n_ind"],
    "outcomes": ["o_edu", "o_emp"],
    "macro": ["m_rd", "m_rd_chg", "m_gdp"],
}
FACTORS = [f for fs in PILLARS.values() for f in fs]
INTRINSIC = [f for p in ("quality", "scale", "growth", "talent", "resources", "network", "outcomes") for f in PILLARS[p]]
NO_SCALE = [f for f in INTRINSIC if f not in PILLARS["scale"] and f not in ("t_award", "t_ns", "t_hici")]
# the weights proposed in the original UFAI draft, mapped onto the pillars that have data
DRAFT_WEIGHTS = {"quality": 30, "talent": 15, "resources": 15, "network": 10, "outcomes": 10, "growth": 5, "macro": 5}
GROWTH_LAG = 3


def pct(s):
    return s.rank(pct=True)


def top_segment_pct(s, n_universe):
    """Percentile of a value published only for the top slice of the universe, rescaled to the whole universe."""
    k = s.notna().sum()
    if k == 0:
        return s
    return 1 - (1 - s.rank(pct=True)) * (k / n_universe)


def rank_normal(s):
    r = s.rank(pct=True)
    n = r.notna().sum()
    return pd.Series(_norm.ppf((r * n - 0.5) / n), index=s.index)


def raw_factors(p):
    """Raw (unranked) factor values for every university-year."""
    p = p.sort_values(["ror", "T"]).copy()
    g = p.groupby("ror")
    lag = lambda c: g[c].shift(GROWTH_LAG)
    f = p[["ror", "T", "name", "country", "iso2"]].copy()
    f["q_pp10"], f["q_pp1"], f["q_mncs"], f["q_pse_pp10"] = p.all_PP_top_10, p.all_PP_top_1, p.all_MNCS, p.pse_PP_top_10
    f["s_ptop10"], f["s_p"] = np.log1p(p.all_P_top_10), np.log1p(p.all_P)
    f["g_p"] = (np.log(p.all_P.clip(lower=1)) - np.log(lag("all_P").clip(lower=1))) / GROWTH_LAG
    f["g_ptop10"] = (np.log1p(p.all_P_top_10) - np.log1p(lag("all_P_top_10"))) / GROWTH_LAG
    f["g_pp10"] = p.all_PP_top_10 - lag("all_PP_top_10")
    f["g_mncs"] = p.all_MNCS - lag("all_MNCS")
    f["t_hici"], f["t_ns"], f["t_pcp"] = p.arwu_hici, p.arwu_ns, p.arwu_pcp
    f["t_award"] = p.arwu_award.fillna(0) + 0.5 * p.arwu_alumni.fillna(0)
    f.loc[p.arwu_rank.isna(), "t_award"] = np.nan
    f["t_fac"] = -p.cwur_fac
    f["r_staff"] = -p.students_per_staff
    f["r_industry"] = p.the_industry
    f["r_intensity"] = np.log((p.all_P_top_10 + 1) / p.fte_students.clip(lower=500))
    f["n_int"], f["n_ind"] = p.all_PP_int_collab, p.all_PP_industry_collab
    f["o_edu"], f["o_emp"] = -p.cwur_edu, -p.cwur_emp
    f["m_rd"], f["m_rd_chg"], f["m_gdp"] = p.rd_pct_gdp, p.rd_pct_gdp_chg5, p.gdp_growth_5y
    # descriptors (not scored)
    for c in ["the_score", "the_rank", "the_teaching", "the_research", "the_citations", "the_intl", "qs_rank", "qs_ar",
              "qs_er", "arwu_rank", "cwur_rank", "wiki_views", "intl_students_pct", "fte_students", "students_per_staff",
              "all_P", "all_P_top_10", "all_PP_top_10", "all_PP_top_1", "all_MNCS", "all_PP_top_10_lb", "all_PP_top_10_ub",
              "pse_P", "pse_P_top_10", "pse_PP_top_10", "pse_MNCS", "bio_PP_top_10", "bio_P", "all_PP_int_collab",
              "all_PP_industry_collab", "arwu_hici", "arwu_award", "arwu_alumni", "arwu_pcp", "rd_pct_gdp", "gdp_pc_ppp"]:
        f["x_" + c] = p[c] if c in p else np.nan
    return f


def cross_section(f, T):
    """Percentile-rank every factor inside the listed universe of year T and build price + pillars."""
    d = f[(f["T"] == T) & f["x_the_score"].notna() & f["x_all_PP_top_10"].notna()].copy()
    n = len(d)
    if n < 100:
        return None
    # ---- price: reputation-heavy THE pillars, headline ranks, survey reputation, attention
    d["p_the"] = pct(d.x_the_score)
    d["p_rep"] = pct(d[["x_the_teaching", "x_the_research"]].mean(axis=1))
    d["p_qs"] = top_segment_pct(-d.x_qs_rank, n)
    d["p_qsar"] = top_segment_pct(d[["x_qs_ar", "x_qs_er"]].mean(axis=1), n)
    # attention ("trading volume"): kept out of the price so that price coverage is uniform; used as an overlay
    d["attention"] = pct(np.log1p(d.x_wiki_views))
    comps = ["p_the", "p_rep", "p_qs", "p_qsar"]
    raw_price = d[comps].mean(axis=1)
    d["MPS"] = 100 * pct(raw_price)                 # price as a percentile (0-100)
    d["MPS_z"] = rank_normal(raw_price)             # price on a normal scale, so the top is not squashed
    d["price_rank"] = raw_price.rank(ascending=False)
    d["n_price_inputs"] = d[comps].notna().sum(axis=1)
    # ---- fundamentals
    unranked_low = ["t_hici", "t_award", "t_ns", "t_fac", "o_edu", "o_emp"]  # absent from a table = below everyone in it
    for c in FACTORS:
        col = d[c]
        if c in unranked_low:
            col = col.fillna(col.min() - 1)
        d["f_" + c] = pct(col)
    for name, fs in PILLARS.items():
        d["P_" + name] = d[["f_" + c for c in fs]].mean(axis=1)
    return d


def fair_value(d, features, label):
    """Out-of-fold fair price: what the market pays, on average, for a given set of fundamentals."""
    X = d[["f_" + c for c in features]]
    X = X.fillna(X.median()).fillna(0.5)
    Xz = X.apply(rank_normal)
    y = d["MPS_z"].values
    cv = KFold(5, shuffle=True, random_state=0)
    ridge = RidgeCV(alphas=np.logspace(-1, 3, 20))
    oof_r = cross_val_predict(ridge, Xz, y, cv=cv)
    gbm = HistGradientBoostingRegressor(max_depth=3, max_iter=150, learning_rate=0.06, l2_regularization=1.0, random_state=0)
    oof_g = cross_val_predict(gbm, X, y, cv=cv)
    fair = pd.Series(0.5 * (oof_r + oof_g), index=d.index)
    # put fair value on the same scale as price: z-score, percentile (0-100) and implied rank
    d["fair_z_" + label] = rank_normal(fair)
    d["fair_" + label] = 100 * fair.rank(pct=True)
    d["fair_rank_" + label] = fair.rank(ascending=False)
    d["VG_" + label] = d["fair_z_" + label] - d["MPS_z"]          # valuation gap in z units; + = under-hyped
    d["rank_multiple_" + label] = d["price_rank"] / d["fair_rank_" + label]   # >1: priced below what fundamentals imply
    ridge.fit(Xz, y)
    coefs = pd.Series(ridge.coef_, index=features)
    r2 = 1 - ((y - fair.values) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return coefs, r2


def draft_score(d):
    w = pd.Series(DRAFT_WEIGHTS)
    P = d[["P_" + k for k in w.index]]
    P.columns = w.index
    num = (P * w).sum(axis=1, skipna=True)
    den = (P.notna() * w).sum(axis=1)
    return num / den


def build(panel=None):
    if panel is None:
        panel = pd.read_csv(PROC / "panel.csv.gz", dtype={"ror": str}, keep_default_na=False, na_values=[""])
    f = raw_factors(panel)
    out, coef_rows = [], []
    for T in sorted(f["T"].unique()):
        d = cross_section(f, T)
        if d is None:
            continue
        c1, r1 = fair_value(d, INTRINSIC, "mkt")       # incl. scale & prizes: "what the market pays for"
        c2, r2 = fair_value(d, NO_SCALE, "stu")        # size-free: research quality per head, the student's view
        ds = draft_score(d)
        d["FVS_draft"] = 100 * pct(ds)
        d["VG_draft"] = rank_normal(ds) - d["MPS_z"]
        out.append(d)
        coef_rows.append(c1.rename(T).to_frame().T.assign(model="mkt", r2=r1))
        coef_rows.append(c2.rename(T).to_frame().T.assign(model="stu", r2=r2))
        print(T, "listed:", len(d), " fair-value R2 mkt=%.2f stu=%.2f" % (r1, r2), flush=True)
    F = pd.concat(out).sort_values(["ror", "T"])
    g = F.groupby("ror")
    F["mom_price3"] = F["MPS_z"] - g["MPS_z"].shift(3)
    F["mom_price1"] = F["MPS_z"] - g["MPS_z"].shift(1)
    F["vol_price"] = g["p_the"].transform(lambda s: s.diff().rolling(4, min_periods=2).std()) * 100
    F.to_csv(PROC / "factors.csv.gz", index=False)
    coefs = pd.concat(coef_rows)
    coefs.index.name = "T"
    coefs.to_csv(PROC / "fair_value_coefs.csv")
    return F


if __name__ == "__main__":
    F = build()
    print(F.shape)
    last = F[F["T"] == F["T"].max()]
    cols = ["name", "country", "price_rank", "fair_rank_mkt", "fair_rank_stu", "VG_mkt", "VG_stu", "VG_draft"]
    print(last.sort_values("MPS", ascending=False)[cols].head(15).round(2).to_string())
    print(last.sort_values("VG_mkt", ascending=False)[cols].head(15).round(2).to_string())
    print(last.sort_values("VG_mkt")[cols].head(15).round(2).to_string())
    print(last[last.name.str.contains("Indian Institute of Science|ETH|Tsinghua|Weizmann|Pohang|Aalto", na=False)][cols].round(2).to_string())
