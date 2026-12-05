"""Backtest and tune the index.

1. Point-in-time test: build signals with data published by end of year T0 only,
   then measure the "forward return" = change in market price (rank-normal score
   inside a fixed cohort) from T0+1 to T0+1+h.  One year is skipped between the
   signal and the return so that noise in the T0 price cannot fake a prediction.
2. Compare signals: the draft fixed-weight index, the fair-value gap, a naive
   contrarian (low price), momentum, single pillars.
3. Tune: learn factor weights from formations whose outcomes were known by 2019,
   test on the 2019 formation, then walk forward.
4. Bias audit: where did the 2019 predictions go wrong (by region / size)?

Usage: python src/backtest.py
"""
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import ElasticNetCV, RidgeCV

from model import FACTORS, PILLARS, rank_normal

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
PROC, RES = ROOT / "data" / "processed", ROOT / "results"
RES.mkdir(exist_ok=True)

REGION = {
    "US": "USA", "CA": "Anglo (ex-US)", "GB": "Anglo (ex-US)", "AU": "Anglo (ex-US)", "NZ": "Anglo (ex-US)", "IE": "Anglo (ex-US)",
    "CN": "China", "HK": "East Asia (ex-China)", "TW": "East Asia (ex-China)", "KR": "East Asia (ex-China)",
    "JP": "East Asia (ex-China)", "SG": "East Asia (ex-China)", "MO": "East Asia (ex-China)", "IN": "India",
    **{c: "Continental Europe" for c in "DE FR NL CH SE DK NO FI BE AT IT ES PT PL CZ GR HU IS LU EE SI SK LT LV RO BG HR RS CY MT".split()},
    **{c: "Middle East" for c in "SA AE QA IL TR IR EG KW OM JO LB BH IQ".split()},
}


def load():
    F = pd.read_csv(PROC / "factors.csv.gz", dtype={"ror": str}, keep_default_na=False, na_values=[""])
    F["region"] = F["iso2"].map(REGION).fillna("Rest of world")
    F["x_rep"] = F[["x_the_teaching", "x_the_research"]].mean(axis=1)
    return F


def forward_return(F, T0, h, skip=1):
    """Change in price, measured inside the cohort listed at both dates."""
    a = F[F["T"] == T0 + skip].set_index("ror")
    b = F[F["T"] == T0 + skip + h].set_index("ror")
    common = a.index.intersection(b.index)
    if len(common) < 100:
        return None
    out = pd.DataFrame(index=common)
    for name, var in [("R_the", "x_the_score"), ("R_rep", "x_rep")]:
        out[name] = rank_normal(b.loc[common, var]) - rank_normal(a.loc[common, var])
    q = common[a.loc[common, "x_qs_rank"].notna() & b.loc[common, "x_qs_rank"].notna()]
    if len(q) > 100:
        out.loc[q, "R_qs"] = rank_normal(-b.loc[q, "x_qs_rank"]) - rank_normal(-a.loc[q, "x_qs_rank"])
    out["R"] = out[["R_the", "R_rep"]].mean(axis=1)                        # main target: headline + reputation price
    out["R_fund"] = rank_normal(b.loc[common, "x_all_PP_top_10"]) - rank_normal(a.loc[common, "x_all_PP_top_10"])
    out["rank_base"] = a.loc[common, "x_the_score"].rank(ascending=False)
    out["rank_end"] = b.loc[common, "x_the_score"].rank(ascending=False)
    return out


def formation(F, T0, h, skip=1):
    r = forward_return(F, T0, h, skip)
    if r is None:
        return None
    d = F[F["T"] == T0].set_index("ror")
    d = d.join(r, how="inner")
    d["T0"] = T0
    return d


def ic(x, y):
    m = x.notna() & y.notna()
    if m.sum() < 30:
        return np.nan, np.nan, int(m.sum())
    r, p = spearmanr(x[m], y[m])
    return r, p, int(m.sum())


def partial_t(d, sig, ret="R", control="MPS_z"):
    """t-stat of the signal after controlling for the starting price (pure mean reversion)."""
    m = d[[sig, ret, control]].dropna()
    if len(m) < 50:
        return np.nan
    X = np.column_stack([np.ones(len(m)), rank_normal(m[control]), rank_normal(m[sig])])
    y = m[ret].values
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    s2 = resid @ resid / (len(m) - 3)
    cov = s2 * np.linalg.inv(X.T @ X)
    return beta[2] / np.sqrt(cov[2, 2])


def quintile_spread(d, sig, ret="R"):
    m = d[[sig, ret]].dropna()
    if len(m) < 50:
        return np.nan
    q = pd.qcut(m[sig].rank(method="first"), 5, labels=False)
    means = m.groupby(q)[ret].mean()
    return means.iloc[-1] - means.iloc[0]


SIGNALS = {
    "VG_draft": "Draft index (fixed pillar weights) minus price",
    "VG_mkt": "Fair-value gap (market model, incl. scale)",
    "VG_stu": "Fair-value gap (size-free model)",
    "contrarian": "Naive: low price only",
    "mom_price3": "Price momentum (3y)",
    "P_quality": "Quality pillar", "P_growth": "Growth pillar", "P_scale": "Scale pillar", "P_talent": "Talent pillar",
    "P_resources": "Resources pillar", "P_network": "Network pillar", "P_outcomes": "Outcomes pillar", "P_macro": "Macro pillar",
}


def signal_table(F, years, h):
    rows = []
    for T0 in years:
        d = formation(F, T0, h)
        if d is None:
            continue
        d["contrarian"] = -d["MPS_z"]
        for s, label in SIGNALS.items():
            if s not in d or d[s].notna().sum() < 50:
                continue
            r, p, n = ic(d[s], d["R"])
            rows.append({"T0": T0, "h": h, "signal": s, "label": label, "n": n, "IC": r, "p": p,
                         "IC_rep_only": ic(d[s], d["R_rep"])[0],
                         "IC_qs": ic(d[s], d["R_qs"])[0] if "R_qs" in d else np.nan,
                         "IC_fund": ic(d[s], d["R_fund"])[0],
                         "Q5_minus_Q1": quintile_spread(d, s), "t_beyond_price": partial_t(d, s) if s != "contrarian" else np.nan})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- ML tuning
FEATS = (["f_" + c for c in FACTORS] + ["MPS_z", "p_the", "p_rep", "mom_price3", "mom_price1", "vol_price", "VG_mkt", "VG_stu"])
PILLAR_FEATS = ["P_" + k for k in PILLARS] + ["MPS_z", "mom_price3", "VG_mkt"]


def stack(F, years, h):
    parts = [formation(F, T0, h) for T0 in years]
    parts = [p for p in parts if p is not None]
    return pd.concat(parts) if parts else None


def prep(train, test, feats):
    med = train[feats].median()
    Xtr = train[feats].fillna(med).fillna(0)
    Xte = test[feats].fillna(med).fillna(0)
    mu, sd = Xtr.mean(), Xtr.std().replace(0, 1)
    return Xtr, Xte, (Xtr - mu) / sd, (Xte - mu) / sd


def models():
    return {
        "ridge": RidgeCV(alphas=np.logspace(0, 4, 25)),
        "elastic_net": ElasticNetCV(l1_ratio=[.2, .5, .8], cv=5, max_iter=5000, random_state=0),
        "random_forest": RandomForestRegressor(n_estimators=400, min_samples_leaf=15, max_features=0.4, n_jobs=-1, random_state=0),
        "gbm": HistGradientBoostingRegressor(max_depth=3, max_iter=200, learning_rate=0.04, l2_regularization=2.0,
                                             min_samples_leaf=25, random_state=0),
    }


def fit_predict(train, test, feats):
    """Each formation year's target is demeaned so models learn cross-sectional ranking, not year effects."""
    y = train["R"] - train.groupby("T0")["R"].transform("mean")
    Xtr, Xte, Ztr, Zte = prep(train, test, feats)
    preds, fitted = {}, {}
    for name, m in models().items():
        linear = name in ("ridge", "elastic_net")
        m.fit(Ztr if linear else Xtr, y)
        preds[name] = pd.Series(m.predict(Zte if linear else Xte), index=test.index)
        fitted[name] = m
    preds["ensemble"] = pd.concat([rank_normal(p) for p in preds.values()], axis=1).mean(axis=1)
    return preds, fitted, (Xtr, Xte, Ztr, Zte, y)


def main():
    F = load()
    summary = {}

    # ---- 1/2. single-signal backtests
    t3 = signal_table(F, range(2012, 2023), 3)
    t6 = signal_table(F, [2019], 6)
    sig = pd.concat([t3, t6])
    sig.to_csv(RES / "backtest_signals.csv", index=False)
    piv = t3.pivot(index="signal", columns="T0", values="IC").round(3)
    piv["mean_IC"] = piv.mean(axis=1)
    piv["hit_years"] = (t3.pivot(index="signal", columns="T0", values="IC") > 0).mean(axis=1)
    print("\n=== Information coefficient (Spearman) of each signal vs 3-year forward price return, by formation year ===")
    print(piv.sort_values("mean_IC", ascending=False).to_string())
    print("\n=== The 2019 test: signals formed with 2019 data, outcome = price change 2020 -> 2026 ===")
    print(t6.set_index("signal")[["n", "IC", "p", "IC_rep_only", "IC_fund", "Q5_minus_Q1", "t_beyond_price"]].round(3).to_string())
    rob = t3.groupby("signal")[["IC", "IC_rep_only", "IC_qs", "IC_fund"]].mean().sort_values("IC", ascending=False)
    print("\n=== Robustness: mean 3y IC against different definitions of price (THE+reputation, reputation-heavy pillars only, QS rank) ===")
    print(rob.round(3).to_string())
    rob.round(4).to_csv(RES / "signal_robustness.csv")
    summary["signals_2019_h6"] = t6.set_index("signal")[["n", "IC", "p", "Q5_minus_Q1", "t_beyond_price"]].round(4).to_dict("index")
    summary["signals_mean_IC_h3"] = piv["mean_IC"].round(4).to_dict()

    # ---- 2b. the 2019 calls, by name
    d19 = formation(F, 2019, 6)
    d19["contrarian"] = -d19["MPS_z"]
    cols = ["name", "country", "price_rank", "fair_rank_mkt", "VG_mkt", "rank_base", "rank_end", "R", "R_fund"]
    liq = d19[d19["price_rank"] <= 600]
    calls = pd.concat([liq.nlargest(30, "VG_mkt").assign(call="undervalued in 2019"),
                       liq.nsmallest(30, "VG_mkt").assign(call="overvalued in 2019")])
    calls[["call"] + cols].round(2).to_csv(RES / "calls_2019.csv", index=False)
    for c in ("undervalued in 2019", "overvalued in 2019"):
        x = calls[calls.call == c]
        print(f"\n{c} (top 600 by price): mean return {x.R.mean():+.3f}, share that rose {100 * (x.R > 0).mean():.0f}%, "
              f"median THE-cohort rank {x.rank_base.median():.0f} -> {x.rank_end.median():.0f}")
        print(x[cols].round(2).head(12).to_string(index=False))
        summary[c] = {"mean_R": float(x.R.mean()), "share_rose": float((x.R > 0).mean()),
                      "median_rank_base": float(x.rank_base.median()), "median_rank_end": float(x.rank_end.median())}

    # ---- 4. bias audit of the untuned signal
    d19["pred_untuned"] = rank_normal(d19["VG_mkt"])
    d19["Rz"] = rank_normal(d19["R"])
    bias = d19.groupby("region").agg(n=("R", "size"), mean_VG=("VG_mkt", "mean"), mean_return=("R", "mean"),
                                     mean_fund_return=("R_fund", "mean"), macro=("P_macro", "mean"),
                                     growth=("P_growth", "mean"))
    print("\n=== Bias audit of the 2019 calls: average signal vs average realised return, by region ===")
    print(bias.round(3).sort_values("mean_return", ascending=False).to_string())
    bias.round(4).to_csv(RES / "bias_by_region_2019.csv")
    d19["size_bucket"] = pd.cut(d19["price_rank"], [0, 100, 300, 700, 5000], labels=["top 100", "101-300", "301-700", "700+"])
    bsz = d19.groupby("size_bucket", observed=True).apply(
        lambda g: pd.Series({"n": len(g), "IC_VG_mkt": ic(g["VG_mkt"], g["R"])[0], "IC_contrarian": ic(g["contrarian"], g["R"])[0],
                             "mean_return": g["R"].mean()}))
    print("\n=== Does the signal work in every price tier? (2019 formation, 6y) ===")
    print(bsz.round(3).to_string())
    bsz.round(4).to_csv(RES / "bias_by_tier_2019.csv")

    # ---- 3. tune on outcomes known by 2019, test on the 2019 formation
    train = stack(F, range(2012, 2016), 3)                 # returns end by T=2019 (THE 2020 edition, Sept 2019)
    rows, imp_rows = [], []
    for h in (3, 6):
        test = formation(F, 2019, h)
        test["contrarian"] = -test["MPS_z"]
        preds, fitted, (Xtr, Xte, Ztr, Zte, y) = fit_predict(train, test, FEATS)
        for name, p in preds.items():
            rows.append({"model": name, "test": f"2019 formation, {h}y", "n": len(test), "IC": ic(p, test["R"])[0],
                         "Q5_minus_Q1": quintile_spread(test.assign(s=p), "s"),
                         "t_beyond_price": partial_t(test.assign(s=p), "s")})
        for s in ("VG_mkt", "VG_draft", "contrarian"):
            rows.append({"model": "baseline: " + s, "test": f"2019 formation, {h}y", "n": len(test), "IC": ic(test[s], test["R"])[0],
                         "Q5_minus_Q1": quintile_spread(test, s), "t_beyond_price": partial_t(test, s) if s != "contrarian" else np.nan})
        if h == 6:
            test19, preds19 = test, preds
            coef = pd.Series(fitted["ridge"].coef_, index=FEATS).sort_values(key=abs, ascending=False)
            pi = permutation_importance(fitted["gbm"], Xte, test["R"] - test["R"].mean(), n_repeats=20, random_state=0,
                                        scoring=lambda est, X, yy: spearmanr(est.predict(X), yy)[0])
            imp = pd.DataFrame({"ridge_coef_trained_to_2019": coef, "gbm_perm_importance_on_2019_test":
                                pd.Series(pi.importances_mean, index=FEATS)}).sort_values("ridge_coef_trained_to_2019", key=abs, ascending=False)
            imp.round(4).to_csv(RES / "tuned_weights_2019.csv")
            print("\n=== Tuned weights learned from pre-2019 outcomes (standardised ridge coefficients; + raises expected re-rating) ===")
            print(imp.round(3).head(18).to_string())
    tune = pd.DataFrame(rows)
    print("\n=== Out-of-sample test of the tuned models (trained only on outcomes known by 2019) ===")
    print(tune.round(3).to_string(index=False))
    tune.round(4).to_csv(RES / "tuned_model_test.csv", index=False)
    summary["tuned_test"] = tune.round(4).to_dict("records")

    # bias after tuning
    test19 = test19.assign(pred_tuned=preds19["ensemble"])
    b2 = test19.groupby("region").agg(n=("R", "size"), pred_untuned=("VG_mkt", lambda s: rank_normal(test19["VG_mkt"]).loc[s.index].mean()),
                                      pred_tuned=("pred_tuned", "mean"), realised=("R", lambda s: rank_normal(test19["R"]).loc[s.index].mean()))
    b2["err_untuned"] = b2.pred_untuned - b2.realised
    b2["err_tuned"] = b2.pred_tuned - b2.realised
    print("\n=== Regional bias before / after tuning (prediction minus outcome, both as z-scores; 0 = unbiased) ===")
    print(b2.round(3).to_string())
    b2.round(4).to_csv(RES / "bias_before_after_tuning.csv")
    summary["bias_abs_mean"] = {"untuned": float(b2.err_untuned.abs().mean()), "tuned": float(b2.err_tuned.abs().mean())}
    test19[["name", "country", "region", "price_rank", "fair_rank_mkt", "VG_mkt", "VG_stu", "VG_draft", "pred_tuned", "R", "R_the",
            "R_rep", "R_fund", "rank_base", "rank_end", "MPS_z", "P_quality", "P_growth", "P_macro"]].round(4).to_csv(
        RES / "test_2019_predictions_vs_outcomes.csv")

    # ---- walk-forward: every formation year, trained only on outcomes already realised
    wf = []
    for T0 in range(2016, 2023):
        tr = stack(F, range(2012, T0 - 3), 3)
        te = formation(F, T0, 3)
        if tr is None or te is None:
            continue
        te["contrarian"] = -te["MPS_z"]
        preds, _, _ = fit_predict(tr, te, FEATS)
        row = {"T0": T0, "n_train": len(tr), "n_test": len(te)}
        for name, p in preds.items():
            row[name] = ic(p, te["R"])[0]
        for s in ("VG_mkt", "VG_draft", "contrarian"):
            row[s] = ic(te[s], te["R"])[0]
        wf.append(row)
    wf = pd.DataFrame(wf).set_index("T0")
    wf.loc["mean"] = wf.mean()
    print("\n=== Walk-forward IC (3y horizon; each year trained only on earlier, completed outcomes) ===")
    print(wf.round(3).to_string())
    wf.round(4).to_csv(RES / "walk_forward_ic.csv")
    summary["walk_forward_mean_ic"] = wf.loc["mean"].round(4).to_dict()

    # ---- pillar-level learned weights (interpretable "tuned UFAI")
    full = stack(F, range(2012, 2023), 3)
    y = full["R"] - full.groupby("T0")["R"].transform("mean")
    Z = full[PILLAR_FEATS].fillna(full[PILLAR_FEATS].median())
    Z = (Z - Z.mean()) / Z.std()
    r = RidgeCV(alphas=np.logspace(0, 4, 25)).fit(Z, y)
    pw = pd.Series(r.coef_, index=PILLAR_FEATS)
    by_year = {}
    for T0, g in full.groupby("T0"):
        Zg = g[PILLAR_FEATS].fillna(g[PILLAR_FEATS].median())
        Zg = (Zg - Zg.mean()) / Zg.std().replace(0, 1)
        by_year[T0] = pd.Series(RidgeCV(alphas=np.logspace(0, 4, 25)).fit(Zg.fillna(0), g["R"] - g["R"].mean()).coef_, index=PILLAR_FEATS)
    by_year = pd.DataFrame(by_year)
    pw = pd.DataFrame({"weight_all_years": pw, "mean_yearly": by_year.mean(axis=1), "sd_yearly": by_year.std(axis=1),
                       "share_years_same_sign": (np.sign(by_year).T == np.sign(by_year.mean(axis=1))).mean()})
    pw["t_stat"] = pw.mean_yearly / (pw.sd_yearly / np.sqrt(by_year.shape[1]))
    print("\n=== Pillar weights learned from all completed 3-year windows (Fama-MacBeth style: mean of yearly fits) ===")
    print(pw.round(3).to_string())
    pw.round(4).to_csv(RES / "pillar_weights_learned.csv")
    summary["pillar_weights"] = pw.round(4).to_dict("index")

    # ---- final live model: train on everything realised, predict the next 3 years from T=2026
    live = F[F["T"] == F["T"].max()].set_index("ror").copy()
    preds, fitted, _ = fit_predict(full, live, FEATS)
    live["alpha_3y"] = preds["ensemble"]
    live["alpha_ridge"] = rank_normal(preds["ridge"])
    live["alpha_gbm"] = rank_normal(preds["gbm"])
    live.reset_index().to_csv(PROC / "live_2026.csv.gz", index=False)
    coef = pd.Series(fitted["ridge"].coef_, index=FEATS).sort_values(key=abs, ascending=False)
    coef.round(4).to_csv(RES / "tuned_weights_live.csv", header=["ridge_coef"])
    print("\nlive model trained on", len(full), "university-windows; top ridge weights:")
    print(coef.head(12).round(3).to_string())
    json.dump(summary, open(RES / "backtest_summary.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
