"""Structure analytics on the factor data, then the stock-style classification and
the final screen.

    PCA                 how many independent dimensions the fundamentals really have -> variance-based pillar weights
    K-means             peer groups ("style boxes")
    Isolation forest    odd profiles worth a manual look ("earnings quality" red flags)
    Time series         persistence of growth, and a pooled forecast of research quality 3 years ahead
    Classification      cap tier, valuation label, style tags, rating
    Screen              under-hyped research universities, with a materials-science overlay

Usage: python src/analytics.py     (after model.py, backtest.py, collect_materials.py)
"""
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression
from sklearn.metrics import silhouette_score

from backtest import REGION
from model import FACTORS, PILLARS, DRAFT_WEIGHTS, rank_normal

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
PROC, RES, RAW = ROOT / "data" / "processed", ROOT / "results", ROOT / "data" / "raw"
pd.set_option("display.width", 250)


def pctl(s):
    return s.rank(pct=True)


# ----------------------------------------------------------------------------- PCA
def run_pca(live):
    X = live[["f_" + c for c in FACTORS]]
    X = X.fillna(X.median()).apply(rank_normal).fillna(0)
    pca = PCA().fit(X)
    ev = pca.explained_variance_ratio_
    k = int(np.searchsorted(np.cumsum(ev), 0.80) + 1)
    load = pd.DataFrame(pca.components_[:6].T, index=FACTORS, columns=[f"PC{i+1}" for i in range(6)])
    print("\n=== PCA of the 25 fundamental factors (2026 cross-section) ===")
    print("explained variance:", np.round(ev[:8], 3), f"-> {k} components reach 80%")
    for c in load.columns[:4]:
        top = load[c].abs().sort_values(ascending=False).head(5).index
        print(c, " ".join(f"{t}({load.loc[t, c]:+.2f})" for t in top))
    # variance-based weights: how much non-redundant information each pillar carries in the retained components
    comm = (load.iloc[:, :k if k <= 6 else 6] ** 2 * ev[:min(k, 6)]).sum(axis=1)
    fac2pil = {f: p for p, fs in PILLARS.items() for f in fs}
    w = comm.groupby(fac2pil).sum()
    w = 100 * w / w.sum()
    load.round(3).to_csv(RES / "pca_loadings.csv")
    return ev, k, w


# ----------------------------------------------------------------------------- clustering
def run_clusters(live):
    cols = ["P_" + p for p in PILLARS] + ["price_pct"]
    X = live[cols].fillna(0.5)
    Z = (X - X.mean()) / X.std()
    best = None
    for k in range(4, 9):
        km = KMeans(k, n_init=10, random_state=0).fit(Z)
        s = silhouette_score(Z, km.labels_, sample_size=1500, random_state=0)
        if best is None or s > best[0]:
            best = (s, k, km)
    s, k, km = best
    live["cluster"] = km.labels_
    cent = live.groupby("cluster")[cols + ["VG_mkt"]].mean()
    cent["n"] = live.groupby("cluster").size()
    names = {}
    for c, r in cent.iterrows():
        if r.price_pct > 0.85 and r.P_quality > 0.7:
            nm = "Blue chips: elite price, elite fundamentals"
        elif r.P_growth > 0.65 and r.P_quality < 0.5:
            nm = "Emerging growth: fast-growing, quality still building"
        elif r.P_quality > 0.6 and r.P_growth < 0.45:
            nm = "Mature quality: strong but slow-growing"
        elif r.P_scale > 0.6 and r.P_quality < 0.55:
            nm = "Volume players: large output, middling impact"
        elif r.price_pct < 0.3:
            nm = "Frontier / micro-cap"
        else:
            nm = "Core mid-market"
        if nm in names.values():
            nm += f" ({'higher' if r.price_pct > 0.5 else 'lower'} priced)"
        names[c] = nm
    live["cluster_name"] = live["cluster"].map(names)
    cent.insert(0, "name", pd.Series(names))
    print(f"\n=== K-means peer groups (k={k} by silhouette {s:.2f}) ===")
    print(cent.round(2).to_string())
    cent.round(3).to_csv(RES / "clusters.csv")
    return live


# ----------------------------------------------------------------------------- anomalies
def run_anomalies(live):
    cols = ["f_" + c for c in FACTORS] + ["price_pct"]
    X = live[cols].fillna(0.5)
    iso = IsolationForest(n_estimators=400, contamination=0.03, random_state=0).fit(X)
    live["anomaly_score"] = -iso.score_samples(X)
    live["flag_anomaly"] = iso.predict(X) == -1
    # rule-based "earnings quality" flags
    live["flag_star_dependence"] = (live["f_t_hici"] - live["f_q_pp10"] > 0.45) & (live["f_t_hici"] > 0.7)
    live["flag_volume_surge"] = (live["g_p"] > 0.12) & (live["f_q_pp10"] < 0.5)
    live["flag_noisy_quality"] = (live["x_all_PP_top_10_ub"] - live["x_all_PP_top_10_lb"]) > 0.05

    def why(r):
        z = (r[cols] - 0.5).astype(float)
        top = z.abs().sort_values(ascending=False).head(3).index
        return ", ".join(f"{t.replace('f_', '')} {'high' if z[t] > 0 else 'low'}" for t in top)
    a = live[live.flag_anomaly].sort_values("anomaly_score", ascending=False).head(25)
    a = a.assign(why=a.apply(why, axis=1))
    print("\n=== Isolation-forest anomalies (profiles unlike the rest; check before trusting their score) ===")
    print(a[["name", "country", "price_rank", "fair_rank_mkt", "why"]].head(15).to_string(index=False))
    print("rule flags: star-dependence", int(live.flag_star_dependence.sum()), "| volume surge", int(live.flag_volume_surge.sum()),
          "| noisy quality estimate", int(live.flag_noisy_quality.sum()))
    a[["name", "country", "price_rank", "fair_rank_mkt", "anomaly_score", "why"]].round(3).to_csv(RES / "anomalies.csv", index=False)
    return live


# ----------------------------------------------------------------------------- time series
def run_timeseries(F):
    F = F.sort_values(["ror", "T"])
    g = F.groupby("ror")
    out = {}
    # persistence of 3-year changes (non-overlapping windows)
    for var, label in [("x_all_PP_top_10", "quality (top-10% share)"), ("s_p", "output volume (log)"), ("MPS_z", "price")]:
        d = F[["ror", "T"]].copy()
        d["chg"] = F[var] - g[var].shift(3)
        d["next"] = g[var].shift(-3) - F[var]
        rs = [spearmanr(x.chg, x.next)[0] for _, x in d.dropna().groupby("T") if len(x) > 200]
        out[label] = float(np.mean(rs))
    print("\n=== Time series: does a 3-year trend continue over the next 3 years? (mean rank correlation) ===")
    for k, v in out.items():
        print(f"  {k:28s} {v:+.2f}  ({'momentum' if v > 0.05 else 'reversal' if v < -0.05 else 'no memory'})")
    # pooled forecast of quality 3 years ahead, tested out of sample on targets dated 2026
    d = F[["ror", "T", "x_all_PP_top_10", "x_all_P"]].copy()
    d["lag3"] = g["x_all_PP_top_10"].shift(3)
    d["trend"] = d["x_all_PP_top_10"] - d["lag3"]
    d["logP"] = np.log(d["x_all_P"].clip(lower=1))
    d["target"] = g["x_all_PP_top_10"].shift(-3)
    feats = ["x_all_PP_top_10", "trend", "logP"]
    tr = d[(d["T"] <= 2020)].dropna(subset=feats + ["target"])
    te = d[(d["T"] == 2023)].dropna(subset=feats + ["target"])
    m = LinearRegression().fit(tr[feats], tr["target"])
    pred = m.predict(te[feats])
    sse = ((te.target - pred) ** 2).sum()
    sse_rw = ((te.target - te["x_all_PP_top_10"]) ** 2).sum()
    out["forecast"] = {"coef_level": float(m.coef_[0]), "coef_trend": float(m.coef_[1]), "coef_logP": float(m.coef_[2]),
                       "intercept": float(m.intercept_), "oos_r2_vs_random_walk": float(1 - sse / sse_rw),
                       "oos_rank_corr_of_predicted_change": float(spearmanr(pred - te["x_all_PP_top_10"], te.target - te["x_all_PP_top_10"])[0])}
    print("  quality forecast 2023->2026: level coef %.2f, trend coef %+.2f; error %.0f%% lower than assuming no change; "
          "rank corr of predicted vs actual change %.2f" % (m.coef_[0], m.coef_[1], 100 * out["forecast"]["oos_r2_vs_random_walk"],
                                                            out["forecast"]["oos_rank_corr_of_predicted_change"]))
    m2 = LinearRegression().fit(d.dropna(subset=feats + ["target"])[feats], d.dropna(subset=feats + ["target"])["target"])
    last = d[d["T"] == d["T"].max()].dropna(subset=feats)
    fc = pd.Series(m2.predict(last[feats]), index=last["ror"], name="pp10_forecast_2029")
    return out, fc


# ----------------------------------------------------------------------------- classification
def classify(live):
    pr = live["price_rank"]
    live["cap_tier"] = pd.cut(pr, [0, 25, 100, 300, 700, 1e6], labels=["Mega-cap", "Large-cap", "Mid-cap", "Small-cap", "Micro-cap"]).astype(str)
    vg = live["VG_mkt"]
    live["valuation"] = pd.cut(vg, [-9, -0.5, -0.2, 0.2, 0.5, 9],
                               labels=["Overvalued", "Slightly overvalued", "Fairly valued", "Slightly undervalued", "Undervalued"]).astype(str)
    hi_a = live["alpha_3y"] >= live["alpha_3y"].quantile(0.8)
    lo_a = live["alpha_3y"] <= live["alpha_3y"].quantile(0.3)

    def style(r):
        tags = []
        if r.VG_mkt >= 0.2 and r.P_quality >= 0.7 and r.price_rank > 25:
            tags.append("Hidden champion")
        if r.P_growth >= 0.7 and r.VG_mkt >= 0 and r.P_quality >= 0.5:
            tags.append("GARP")
        if r.VG_mkt >= 0.2 and r.P_growth <= 0.3 and r.alpha_lo:
            tags.append("Value trap risk")
        if r.VG_mkt <= -0.5:
            tags.append("Priced for perfection")
        if r.price_rank <= 100 and abs(r.VG_mkt) < 0.2:
            tags.append("Blue chip")
        if r.alpha_hi and r.P_growth >= 0.7:
            tags.append("Momentum growth")
        if r.P_quality >= 0.8 and r.P_growth <= 0.35:
            tags.append("Mature quality")
        return "; ".join(tags) if tags else "Core"
    live["alpha_hi"], live["alpha_lo"] = hi_a, lo_a
    live["style"] = live.apply(style, axis=1)
    # rating = expected re-rating (tuned model) blended with the size-free value gap
    comp = 0.6 * rank_normal(live["alpha_3y"]) + 0.4 * rank_normal(live["VG_stu"])
    q = pctl(comp)
    live["rating"] = pd.cut(q, [0, .1, .3, .7, .9, 1.0], labels=["Avoid", "Reduce", "Hold", "Accumulate", "Buy"], include_lowest=True).astype(str)
    return live


# ----------------------------------------------------------------------------- materials overlay + screen
def add_materials(live):
    p = RAW / "openalex" / "materials_by_university.csv"
    if not p.exists():
        print("materials overlay not collected yet")
        return live, False
    m = pd.read_csv(p, dtype={"ror": str})
    live = live.merge(m.drop(columns=["openalex_id"]), on="ror", how="left")
    live["mat_share10"] = np.where(live.mat_n >= 150, live.mat_top10 / live.mat_n, np.nan)
    live["soft_share10"] = np.where(live.soft_n >= 60, live.soft_top10 / live.soft_n, np.nan)
    live["mat_growth"] = np.log((live.mat_n + 1) / (live.mat_prev + 1)) / 6
    live = add_materials_valuation(live)
    return live, True


def add_materials_valuation(live):
    """Sector-level valuation for materials science.
    Price       = QS Materials Science 2026 rank (unlisted = below every listed university)
    Fundamental = OpenAlex materials papers in the world top 10% (volume) and their share (quality), 2021-2024
    Gap         = rank-normal fundamental minus rank-normal price, within universities with 300+ materials papers.
    Also attaches QS Chemistry and Chemical Engineering ranks for reference."""
    p = PROC / "qs_subject_2026.csv"
    if not p.exists():
        return live
    s = pd.read_csv(p, dtype={"ror": str})
    for subj, pre in [("Materials Science", "qsm"), ("Chemistry", "qschem"), ("Engineering - Chemical", "qsche")]:
        x = s[s.subject == subj][["ror", "subj_rank", "subj_score"]].rename(columns={"subj_rank": pre + "_rank", "subj_score": pre + "_score"})
        live = live.drop(columns=[c for c in x.columns if c != "ror" and c in live]).merge(x, on="ror", how="left")
    # a university absent from every QS subject table (e.g. KAIST in 2026) is missing data, not "unlisted in materials"
    in_any_subject = live.ror.isin(s.ror)
    live["in_qs_subjects"] = in_any_subject
    el = (live.mat_n >= 300) & live.mat_share10.notna() & in_any_subject
    e = live[el]
    fund = 0.6 * rank_normal(np.log1p(e.mat_top10)) + 0.4 * rank_normal(e.mat_share10)
    price = rank_normal(-e.qsm_rank.fillna(10_000))
    live.loc[el, "mat_fund_z"] = rank_normal(fund)
    live.loc[el, "mat_price_z"] = price
    live.loc[el, "VG_mat"] = live.loc[el, "mat_fund_z"] - price
    live.loc[el, "mat_fund_rank"] = (-fund).rank()
    live["qsm_listed"] = live.qsm_rank.notna()
    # Earnings-quality guard, Web of Science version. ShanghaiRanking's Materials Science & Engineering table is a second,
    # independent database. Where OpenAlex puts a university's materials research more than 30 percentile points above
    # ShanghaiRanking, it gets no materials under-hype credit. Backtested (materials_backtest.py): unconfirmed top-fifth
    # calls gained nothing by 2026 while confirmed ones rose, and the guard raised the 2023 IC from 0.22 to about 0.26.
    # It replaces the earlier output-growth guard, which lowered the IC (fast growers confirmed by Web of Science were
    # genuinely re-rated); fast growth is still shown as a flag.
    live["flag_mat_unconfirmed"] = False
    pg = PROC / "gras_all.csv"
    if pg.exists():
        g = pd.read_csv(pg, dtype={"ror": str})
        g = g[(g.code == "AS0213") & (g.year == g[g.code == "AS0213"].year.max())].set_index("ror")["gras_rank"]
        live["gras_mat_rank"] = live.ror.map(g)
        gp = (-live.loc[el, "gras_mat_rank"].fillna(10_000)).rank(pct=True)
        live.loc[el, "flag_mat_unconfirmed"] = (fund.rank(pct=True) - gp) > 0.3
        live["flag_mat_unconfirmed"] = live["flag_mat_unconfirmed"].astype(bool)
        live.loc[live.flag_mat_unconfirmed & (live.VG_mat > 0), "VG_mat"] = 0.0
        print(f"materials under-hype credit withheld for {int(live.flag_mat_unconfirmed.sum())} universities not confirmed by "
              f"ShanghaiRanking (Web of Science)")
    chk = e[e.qsm_rank.notna()]
    rho = spearmanr(-chk.qsm_rank, fund[chk.index]).correlation
    print(f"\nmaterials sector: {int(el.sum())} universities with 300+ papers, {int(chk.shape[0])} of them in QS Materials Science;"
          f" rank correlation of QS materials rank with OpenAlex materials fundamentals = {rho:.2f}")
    strong_unlisted = live[el & ~live.qsm_listed & (live.mat_fund_rank <= 300)]
    print(f"universities with top-300 materials fundamentals that QS Materials Science does not list: {len(strong_unlisted)}")
    return live


def add_attention(live):
    """Wikipedia pageviews as 'trading volume'. Coverage is partial (the API throttles), so this is an
    overlay for the best-ranked universities only, never part of the price."""
    p = RAW / "wikipedia" / "pageviews_monthly.csv"
    if not p.exists():
        return live
    w = pd.read_csv(p, dtype={"ror": str, "month": str}).dropna(subset=["views"])
    v = w[w.month.str[:4].isin(["2025", "2026"])].groupby("ror")["views"].mean().rename("wiki_views_recent")
    live = live.merge(v.reset_index(), on="ror", how="left")
    cov = live["wiki_views_recent"].notna()
    live.loc[cov, "attention_rank"] = live.loc[cov, "wiki_views_recent"].rank(ascending=False)
    live.loc[cov, "fair_rank_in_covered"] = live.loc[cov, "fair_rank_mkt"].rank()
    live["quiet_ratio"] = live["attention_rank"] / live["fair_rank_in_covered"]   # >1: less attention than fundamentals imply
    q = live[cov].sort_values("quiet_ratio", ascending=False)
    print(f"\n=== Attention overlay ({int(cov.sum())} universities with Wikipedia data): strongest fundamentals, least attention ===")
    print(q[["name", "country", "price_rank", "fair_rank_mkt", "wiki_views_recent", "attention_rank", "fair_rank_in_covered", "quiet_ratio"]].head(20).round(1).to_string(index=False))
    q[["name", "country", "price_rank", "fair_rank_mkt", "wiki_views_recent", "attention_rank", "fair_rank_in_covered", "quiet_ratio"]].round(2).to_csv(RES / "attention_overlay.csv", index=False)
    return live


def student_value(live, has_mat):
    """Preference score for a research-master's / internship applicant in materials science.
    These weights are a stated preference (what the 'investor' wants), not fitted parameters."""
    if has_mat:
        fq = pctl(live["mat_share10"]).fillna(pctl(live["x_pse_PP_top_10"]) * 0.8)
        fs = pctl(np.log1p(live["mat_top10"]))
        soft = pctl(live["soft_share10"]).fillna(0.3)
    else:
        fq, fs, soft = pctl(live["x_pse_PP_top_10"]), pctl(np.log1p(live["x_pse_P_top_10"])), 0.5
    comp = {
        "field_quality": (0.30, fq),
        "field_depth": (0.15, fs),
        "soft_matter_quality": (0.10, soft),
        "under_hype": (0.08, pctl(live["VG_stu"])),
        # backtested: the 2023 materials gap predicted the 2023->2026 QS Materials re-rating (IC 0.22, t 7.3 beyond price)
        "materials_under_hype": (0.12, pctl(live["VG_mat"]).fillna(0.5) if "VG_mat" in live else 0.5),
        "expected_rerating": (0.10, pctl(live["alpha_3y"])),
        "research_intensity": (0.10, live[["f_r_intensity", "f_t_pcp", "f_r_staff"]].mean(axis=1)),
        "openness_to_intl": (0.05, pctl(live["x_intl_students_pct"]).fillna(0.5)),
    }
    live["SVS"] = 100 * sum(w * s for w, s in comp.values())
    for k, (w, s) in comp.items():
        live["svs_" + k] = s
    return live, {k: w for k, (w, _) in comp.items()}


def rank_label(v):
    """QS publishes bands below the top ~200; rank_mid stored the band midpoint."""
    if v != v:
        return "not listed"
    return f"{int(v)}" if v == int(v) else f"~{int(v)} (band)"   # band midpoints end in .5


def md_table(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(out)


def regional_tables(live, has_mat):
    """Shortlist per region: under-hyped (size-free gap > 0), outside the 30 biggest brands, materials quality above
    the world average, enough materials output to have several groups to choose from."""
    if not has_mat:
        return
    live["flags"] = (live["flag_volume_surge"].map({True: "output surge; ", False: ""}) +
                     live["flag_star_dependence"].map({True: "star-dependent; ", False: ""}) +
                     live["flag_anomaly"].map({True: "unusual profile; ", False: ""}) +
                     (live["mat_growth"] > 0.12).map({True: "materials output >12%/yr; ", False: ""}) +
                     live.get("flag_mat_unconfirmed", pd.Series(False, index=live.index)).map(
                         {True: "not confirmed by Web of Science; ", False: ""})).str.rstrip("; ").replace("", "none")
    cond = (live.price_rank > 30) & (live.VG_stu > 0) & (live.mat_n >= 300) & (live.mat_share10 >= 0.12)
    d = live[cond].copy()
    groups = {"Continental Europe": ["Continental Europe"], "UK, Ireland, Canada, Australia, New Zealand": ["Anglo (ex-US)"],
              "Japan, Korea, Singapore, Taiwan, Hong Kong": ["East Asia (ex-China)"], "USA": ["USA"], "Mainland China": ["China"],
              "Middle East, India and rest of world": ["Middle East", "India", "Rest of world"]}
    parts, allrows = [], []
    for title, regs in groups.items():
        g = d[d.region.isin(regs)].sort_values("SVS", ascending=False).head(10)
        t = pd.DataFrame({
            "University": g["name"], "Country": g["country"], "Tier": g["cap_tier"],
            "Price rank": g["price_rank"].round().astype(int), "Fundamentals rank": g["fair_rank_stu"].round().astype(int),
            "Materials papers 2021-24": g["mat_n"].round().astype(int), "In world top 10%": (100 * g["mat_share10"]).round(0).astype(int).astype(str) + "%",
            "Biomaterials + polymers in top 10%": [f"{100 * v:.0f}%" if v == v else "few papers" for v in g["soft_share10"]],
            "QS Materials rank": [rank_label(v) if ok else "not in 2026 subject file" for v, ok in
                                  zip(g.get("qsm_rank", pd.Series(np.nan, index=g.index)), g.get("in_qs_subjects", pd.Series(True, index=g.index)))],
            "Materials fundamentals rank": g.get("mat_fund_rank", pd.Series(np.nan, index=g.index)).round().astype("Int64"),
            **({"EU funding signal (vs national peers)": [f"{v:.0f}" if v == v else "n/a" for v in g["EU_overlay"]]}
               if "EU_overlay" in g and g["EU_overlay"].notna().any() else {}),
            "Rating": g["rating"], "Red flags": g["flags"]})
        parts.append(f"**{title}**\n\n" + md_table(t))
        allrows.append(g.assign(shortlist_region=title))
    (RES / "screen_by_region.md").write_text("\n\n".join(parts), encoding="utf-8")
    pd.concat(allrows).to_csv(RES / "screen_by_region.csv", index=False)
    cols = [c for c in ["name", "country", "region", "cap_tier", "valuation", "style", "rating", "SVS", "price_rank", "fair_rank_stu",
                        "fair_rank_mkt", "VG_stu", "VG_mkt", "alpha_3y", "mat_n", "mat_top10", "mat_share10", "soft_n", "soft_share10",
                        "mat_growth", "qsm_rank", "mat_fund_rank", "VG_mat", "qschem_rank", "qsche_rank",
                        "EU_overlay", "erc_grants", "eufp_projects", "phd_per_acad",
                        "x_intl_students_pct", "x_students_per_staff", "flags", "ror"] if c in d]
    d.sort_values("SVS", ascending=False)[cols].round(4).to_csv(RES / "screen_materials_underhyped.csv", index=False)   # full pool
    print("\nregional shortlist written:", sum(len(a) for a in allrows), "universities; pool", len(d))


def main():
    F = pd.read_csv(PROC / "factors.csv.gz", dtype={"ror": str}, keep_default_na=False, na_values=[""])
    live = pd.read_csv(PROC / "live_2026.csv.gz", dtype={"ror": str}, keep_default_na=False, na_values=[""])
    live["region"] = live["iso2"].map(REGION).fillna("Rest of world")
    live["price_pct"] = live["MPS"] / 100
    summary = {}

    ev, k, w_pca = run_pca(live)
    learned = pd.read_csv(RES / "pillar_weights_learned.csv", index_col=0)
    lrn = learned.loc[["P_" + p for p in PILLARS]]
    lrn.index = list(PILLARS)
    weights = pd.DataFrame({"draft_weight_%": pd.Series(DRAFT_WEIGHTS), "pca_variance_weight_%": w_pca.round(1),
                            "learned_predictive_weight": lrn["mean_yearly"], "learned_t_stat": lrn["t_stat"],
                            "share_years_same_sign": lrn["share_years_same_sign"]}).reindex(list(PILLARS))
    print("\n=== Three ways to weight the pillars ===")
    print(weights.round(2).to_string())
    weights.round(3).to_csv(RES / "pillar_weights_three_ways.csv")
    summary["pca"] = {"explained": [float(x) for x in ev[:8]], "n_components_80pct": k}

    live = run_clusters(live)
    live = run_anomalies(live)
    ts, fc = run_timeseries(F)
    summary["timeseries"] = ts
    live = live.merge(fc.reset_index(), on="ror", how="left")
    live["pp10_expected_change"] = live["pp10_forecast_2029"] - live["x_all_PP_top_10"]
    live = classify(live)
    live = add_attention(live)
    live, has_mat = add_materials(live)
    pe = PROC / "eter_overlay.csv"
    if pe.exists():   # European funding overlay from eter_overlay.py (Europe only; never part of price, fair value or SVS)
        live = live.merge(pd.read_csv(pe, dtype={"ror": str})[["ror", "EU_overlay", "erc_grants", "eufp_projects", "phd_per_acad"]],
                          on="ror", how="left")
    live, svs_w = student_value(live, has_mat)
    summary["svs_weights"] = svs_w

    print("\n=== Market map 2026: cap tier x valuation (number of universities) ===")
    order_v = ["Undervalued", "Slightly undervalued", "Fairly valued", "Slightly overvalued", "Overvalued"]
    order_c = ["Mega-cap", "Large-cap", "Mid-cap", "Small-cap", "Micro-cap"]
    mm = pd.crosstab(live.cap_tier, live.valuation).reindex(index=order_c, columns=order_v).fillna(0).astype(int)
    print(mm.to_string())
    mm.to_csv(RES / "market_map.csv")
    print("\nratings:", live.rating.value_counts().to_dict())
    print("styles:", live["style"].str.split("; ").explode().value_counts().to_dict())

    keep = ["name", "country", "region", "cap_tier", "valuation", "style", "rating", "price_rank", "fair_rank_mkt", "fair_rank_stu",
            "rank_multiple_mkt", "VG_mkt", "VG_stu", "alpha_3y", "SVS", "MPS", "P_quality", "P_scale", "P_growth", "P_talent",
            "P_resources", "P_network", "P_outcomes", "P_macro", "x_all_PP_top_10", "x_pse_PP_top_10", "pp10_expected_change",
            "x_the_rank", "x_arwu_rank", "x_cwur_rank", "x_intl_students_pct", "x_students_per_staff", "x_fte_students",
            "cluster_name", "flag_anomaly", "flag_star_dependence", "flag_volume_surge", "flag_noisy_quality", "mom_price3", "vol_price", "ror"]
    keep += [c for c in ["wiki_views_recent", "quiet_ratio"] if c in live]
    if has_mat:
        keep += ["mat_n", "mat_top10", "mat_share10", "soft_n", "soft_top10", "soft_share10", "mat_growth"]
        keep += [c for c in ["qsm_rank", "qsm_score", "mat_fund_rank", "VG_mat", "qschem_rank", "qsche_rank",
                             "gras_mat_rank", "flag_mat_unconfirmed"] if c in live]
    keep += [c for c in ["EU_overlay", "erc_grants", "eufp_projects", "phd_per_acad"] if c in live]
    out = live[keep].sort_values("price_rank")
    out.round(4).to_csv(RES / "university_scorecard_2026.csv", index=False)

    show = ["name", "country", "cap_tier", "price_rank", "fair_rank_stu", "valuation", "rating", "SVS"] + (["mat_n", "mat_share10", "soft_share10"] if has_mat else ["x_pse_PP_top_10"])
    cond = (live.price_rank > 30) & (live.VG_stu > 0)
    if has_mat:
        cond &= (live.mat_n >= 400) & (pctl(live.mat_share10) >= 0.6)
    scr = live[cond].sort_values("SVS", ascending=False)
    print("\n=== SCREEN: under-hyped research universities for materials science (outside the top 30 by price) ===")
    print(scr[show].head(60).round(3).to_string(index=False))
    scr[keep].round(4).to_csv(RES / "screen_materials_underhyped.csv", index=False)
    summary["screen_n"] = int(len(scr))
    print("\n=== For contrast: strongest brands whose price runs ahead of their fundamentals (top 300 by price) ===")
    ov = live[(live.price_rank <= 300)].nsmallest(25, "VG_mkt")
    print(ov[show + ["VG_mkt"]].round(3).to_string(index=False))
    ov[keep].round(4).to_csv(RES / "overvalued_top300.csv", index=False)
    regional_tables(live, has_mat)
    live.to_csv(PROC / "live_2026_full.csv.gz", index=False)
    json.dump(summary, open(RES / "analytics_summary.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
