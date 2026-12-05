"""Backtest of the materials-sector valuation gap against QS Materials Science 2023-2026.

Formation edition F (2023, 2024, 2025; published each spring) uses only what was known then:
    price        QS Materials Science rank in edition F (unlisted = below every listed university)
    fundamentals OpenAlex materials articles from F-5 .. F-2 (4-year window, like Leiden's T-2 lag):
                 0.6 x rank-normal(log top-10% papers) + 0.4 x rank-normal(top-10% share)
    gap          rank-normal(fundamentals) - price
    universe     300+ materials papers in the window and present in at least one QS subject table of edition F
Outcome: change in price from F to 2026 inside that universe (rank-normal, unlisted = bottom), plus two
robustness views: listed-to-listed rank change, and whether an unlisted university entered the list.
Caveat: OpenAlex "top 10%" uses citations counted today, so older windows are slightly better measured than
they were at the time (same caveat as the Leiden data).

Usage: python -X utf8 src/materials_backtest.py     (after build_panel.py and collect_materials.py)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, mannwhitneyu

from model import rank_normal

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC, RES = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "results"
WINDOWS = {2023: "2018_2021", 2024: "2019_2022", 2025: "2020_2023", 2026: None}
END = 2026


GRAS = None


def gras_score(ed):
    """ShanghaiRanking Materials Science & Engineering score from the edition published the autumn before QS
    edition `ed` (GRAS edition ed-1). Universities outside its top 500 get the bottom."""
    global GRAS
    if GRAS is None:
        p = PROC / "gras_all.csv"
        GRAS = pd.read_csv(p, dtype={"ror": str}) if p.exists() else pd.DataFrame()
    if GRAS.empty:
        return None
    g = GRAS[(GRAS.code == "AS0213") & (GRAS.year == ed - 1)].set_index("ror")
    # GRAS publishes a score only for the top ~200; below that use the band midpoint rank
    return -g["gras_rank"]


def snapshot(s, m, ed, w_share=0.4, source="openalex"):
    q = s[(s.edition == ed) & (s.subject == "Materials Science")][["ror", "subj_rank"]].rename(columns={"subj_rank": "qsm"})
    in_any = set(s[s.edition == ed].ror)
    if WINDOWS[ed]:
        n, t = m[f"mat_n_{WINDOWS[ed]}"], m[f"mat_top10_{WINDOWS[ed]}"]
        mid_gap = int(WINDOWS[ed][:4]) + 1.5 - 2016.5            # years between window midpoints (vs 2015-2018)
    else:
        n, t, mid_gap = m["mat_n"], m["mat_top10"], 6
    d = pd.DataFrame({"ror": m.ror, "n": n, "top10": t, "growth": np.log((n + 1) / (m.mat_prev + 1)) / mid_gap})
    d = d[(d.n >= 300) & d.ror.isin(in_any)].merge(q, on="ror", how="left")
    d["share"] = d.top10 / d.n
    oa = rank_normal((1 - w_share) * rank_normal(np.log1p(d.top10)) + w_share * rank_normal(d.share))
    gs = gras_score(ed)
    gr = rank_normal(gs.reindex(d.ror.values).fillna(-10_000).set_axis(d.index)) if gs is not None else oa
    d["fund_openalex"], d["fund_gras"] = oa, gr
    d["fund"] = {"openalex": oa, "gras": gr, "consensus": rank_normal(oa + gr)}[source]
    d["price"] = rank_normal(-d.qsm.fillna(10_000))
    d["gap"] = d.fund - d.price
    d["gap_guarded"] = np.where((d.growth > 0.12) & (d.gap > 0), 0.0, d.gap)   # earlier output-surge guard (kept for comparison)
    # Web of Science confirmation guard: no under-hype credit when OpenAlex ranks the university's materials research
    # far (> 30 percentile points) above ShanghaiRanking's Web of Science-based ranking from the same time
    d["unconfirmed"] = (d.fund_openalex.rank(pct=True) - d.fund_gras.rank(pct=True)) > 0.3
    d["gap_wos_guard"] = np.where(d.unconfirmed & (d.gap > 0), 0.0, d.gap)
    return d.set_index("ror")


def t_beyond(sig, price, R):
    X = np.column_stack([np.ones(len(R)), price.rank().values, sig.rank().values])
    y = R.rank().values
    b, res, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    s2 = e @ e / (len(y) - 3)
    se = np.sqrt(s2 * np.linalg.inv(X.T @ X)[2, 2])
    return b[2] / se


def main():
    s = pd.read_csv(PROC / "qs_subject_all.csv", dtype={"ror": str})
    m = pd.read_csv(RAW / "openalex" / "materials_by_university.csv", dtype={"ror": str})
    need = [f"mat_n_{w}" for w in WINDOWS.values() if w] + [f"mat_top10_{w}" for w in WINDOWS.values() if w]
    missing = [c for c in need if c not in m]
    if missing:
        raise SystemExit(f"historical windows not collected yet: {missing}")
    end_any = set(s[s.edition == END].ror)
    end_q = s[(s.edition == END) & (s.subject == "Materials Science")].set_index("ror")["subj_rank"]

    rows, detail, conf_rows = [], [], []
    for F in (2023, 2024, 2025):
        d = snapshot(s, m, F)
        d = d[d.index.isin(end_any)]                           # must still be visible to QS at the end
        d["qsm_end"] = end_q.reindex(d.index)
        d["price_end"] = rank_normal(-d.qsm_end.fillna(10_000))
        d["price_F"] = rank_normal(-d.qsm.fillna(10_000))      # re-normalised inside the surviving universe
        d["R"] = d.price_end - d.price_F
        h = END - F
        for sig in ["gap", "gap_guarded", "gap_wos_guard", "fund", "price"]:
            x = -d[sig] if sig == "price" else d[sig]
            ic = spearmanr(x, d.R).correlation
            q = pd.qcut(x.rank(method="first"), 5, labels=False)
            spread = d.R.groupby(q).mean()
            rows.append({"formation": F, "horizon_y": h, "signal": "contrarian (low price)" if sig == "price" else sig,
                         "n": len(d), "IC": ic, "Q5_minus_Q1": spread.iloc[-1] - spread.iloc[0],
                         "t_beyond_price": np.nan if sig == "price" else t_beyond(x, d.price_F, d.R)})
        # robustness 1: listed at both ends, rank change only
        b = d[d.qsm.notna() & d.qsm_end.notna()]
        rb = rank_normal(-b.qsm_end) - rank_normal(-b.qsm)
        rows.append({"formation": F, "horizon_y": h, "signal": "gap (listed both years, rank change)", "n": len(b),
                     "IC": spearmanr(b.gap, rb).correlation, "Q5_minus_Q1": np.nan,
                     "t_beyond_price": t_beyond(b.gap, rank_normal(-b.qsm), rb)})
        # robustness 2: unlisted at F -> listed by END?
        u = d[d.qsm.isna()]
        if u.qsm_end.notna().sum() >= 5 and u.qsm_end.isna().sum() >= 5:
            entered = u.qsm_end.notna()
            auc = mannwhitneyu(u.gap[entered], u.gap[~entered]).statistic / (entered.sum() * (~entered).sum())
            rows.append({"formation": F, "horizon_y": h, "signal": f"gap -> entered list (AUC, {int(entered.sum())} of {len(u)} entered)",
                         "n": len(u), "IC": auc, "Q5_minus_Q1": np.nan, "t_beyond_price": np.nan})
        # do unconfirmed under-rated calls do worse?
        top = d.gap.rank(pct=True) > 0.8
        conf_rows.append({"formation": F, "n_top_fifth_confirmed": int((top & ~d.unconfirmed).sum()),
                          "mean_R_confirmed": d.R[top & ~d.unconfirmed].mean(),
                          "n_top_fifth_unconfirmed": int((top & d.unconfirmed).sum()),
                          "mean_R_unconfirmed": d.R[top & d.unconfirmed].mean(),
                          "p_mannwhitney": mannwhitneyu(d.R[top & ~d.unconfirmed], d.R[top & d.unconfirmed]).pvalue})
        detail.append(d.assign(formation=F))

    out = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print("=== Materials-sector gap vs later QS Materials re-rating (to 2026) ===")
    print(out.round(3).to_string(index=False))
    out.round(4).to_csv(RES / "materials_backtest.csv", index=False)
    conf = pd.DataFrame(conf_rows)
    print("\n=== Top-fifth under-rated calls: confirmed vs not confirmed by Web of Science (ShanghaiRanking) ===")
    print(conf.round(4).to_string(index=False))
    conf.round(4).to_csv(RES / "materials_wos_confirmation.csv", index=False)

    # second analyst: ShanghaiRanking (Web of Science) instead of, or alongside, OpenAlex
    src_rows = []
    for F in (2023, 2024):
        for src in ("openalex", "gras", "consensus"):
            d = snapshot(s, m, F, source=src)
            d = d[d.index.isin(end_any)]
            qe = end_q.reindex(d.index)
            R = rank_normal(-qe.fillna(10_000)) - rank_normal(-d.qsm.fillna(10_000))
            b = d[d.qsm.notna() & qe.notna()]
            rb = rank_normal(-qe[b.index]) - rank_normal(-b.qsm)
            src_rows.append({"formation": F, "fundamentals": src, "n": len(d), "IC": spearmanr(d.gap, R).correlation,
                             "t_beyond_price": t_beyond(d.gap, rank_normal(-d.qsm.fillna(10_000)), R),
                             "IC_listed_both": spearmanr(b.gap, rb).correlation})
        agree = spearmanr(d.fund_openalex, d.fund_gras).correlation
        print(f"\nformation {F}: rank agreement of OpenAlex and ShanghaiRanking materials fundamentals = {agree:.2f}")
    src_df = pd.DataFrame(src_rows)
    print("\n=== Which fundamentals predict QS Materials re-rating best? ===")
    print(src_df.round(3).to_string(index=False))
    src_df.round(4).to_csv(RES / "materials_backtest_sources.csv", index=False)

    # sensitivity: weight on top-10% share vs volume in the fundamentals (2023 formation, 3 years)
    sens = []
    for w in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
        d = snapshot(s, m, 2023, w)
        d = d[d.index.isin(end_any)]
        R = rank_normal(-end_q.reindex(d.index).fillna(10_000)) - rank_normal(-d.qsm.fillna(10_000))
        sens.append({"weight_on_share": w, "IC": spearmanr(d.gap, R).correlation, "t_beyond_price": t_beyond(d.gap, rank_normal(-d.qsm.fillna(10_000)), R)})
    sens = pd.DataFrame(sens)
    print("\n=== Sensitivity, 2023 formation: weight on top-10% share (rest on volume of top-10% papers) ===")
    print(sens.round(3).to_string(index=False))
    sens.round(4).to_csv(RES / "materials_backtest_sensitivity.csv", index=False)

    # named calls from 2023
    d = detail[0]
    names = pd.read_csv(RAW / "openalex" / "institutions.csv", usecols=["ror", "oa_name", "country_code"], dtype=str)
    names = names.rename(columns={"oa_name": "name", "country_code": "country"}).drop_duplicates("ror").set_index("ror")
    d = d.join(names)
    lab = lambda v: "not listed" if v != v else (f"{int(v)}" if v == int(v) else f"~{int(v)}")
    calls = pd.concat([d.nlargest(15, "gap_wos_guard").assign(call="under-rated in 2023"), d.nsmallest(15, "gap").assign(call="over-rated in 2023")])
    calls["QS Materials 2023"] = calls.qsm.map(lab)
    calls["QS Materials 2026"] = calls.qsm_end.map(lab)
    calls = calls[["call", "name", "country", "QS Materials 2023", "QS Materials 2026", "n", "share", "gap", "R"]].round(3)
    print("\n=== 2023 calls and what happened ===")
    print(calls.to_string(index=False))
    calls.to_csv(RES / "materials_calls_2023.csv", index=False)
    head = out[(out.formation == 2023) & (out.signal == "gap_wos_guard")].iloc[0]
    json.dump({"headline_2023_3y": head.to_dict(), "pooled_mean_IC_gap_wos_guard": float(out[out.signal == "gap_wos_guard"].IC.mean())},
              open(RES / "materials_backtest_summary.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
