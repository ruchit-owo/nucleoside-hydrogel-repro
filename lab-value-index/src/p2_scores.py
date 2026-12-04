"""Step P2 scoring (preliminary): quality (Q), trajectory (T), perception (PS) and the valuation gap for every PI.

Weights here are placeholders (FS = 0.6 Q + 0.4 T). The backtest (P6) replaces them with learned weights.
All percentiles are within career stage, so new PIs are compared with new PIs.

Inputs : D:/.../interim/pi_universe.parquet, candidates.parquet, p2a_counts.jsonl, institutions bulk file,
         ../university-value-index results (institution price).
Output : D:/.../interim/pi_scores_prelim.parquet ; results/p2_summary.txt (counts and checks, no names)
"""
import json

import duckdb
import numpy as np
import pandas as pd
from scipy.stats import norm

from config import BULK, INTERIM, RESULTS, ROOT, read_jsonl

UVI = ROOT.parent / "university-value-index"
# Sub-group check, calibrated on PIs researched by hand (DATA_AUDIT.md section 5): two known sub-group leads had a
# senior co-signer on 30% (h-index 26 higher) and 46% (48 higher) of their papers; two independent PIs 11% and 17%.
# Only four labelled cases, so treat this as provisional. A last-author check would sharpen it.
# Trajectory weight, set by the P6 backtest on 4 Dec 2026 and no longer a placeholder.
# Sweeping w(T) at the 2020 formation date against 2021-25 quality is monotone downward:
# IC +0.541 at w=0, +0.487 at the old w=0.4, +0.224 at w=1, and what survives controlling
# for past quality goes from +0.056 to -0.038. PLAN section 7 commits to dropping anything
# that lowers out-of-sample accuracy. It is cut to 0.1 rather than 0 because only two of
# T's three terms were testable: the citation windows in the store start in 2020, so
# citation acceleration could not be tested at that date. The remaining 0.1 is a stated
# judgement about an untested term, not a measured weight. See results/p6_backtest.txt.
W_T = 0.1

MERGED_YEAR = 1950       # a publishing span over 75 years is a record error, not a career
EPOCH_YEAR = 1970        # OpenAlex's missing-date default: 168 first years land on it against a trend of ~65
SUBGROUP_PCT = 0.80      # partner share in the top 20% for the PI's own corresponding-authorship convention (see main)
SUBGROUP_H_GAP = 20      # ... and the partner is clearly more senior (h-index at least 20 higher): leaves the screen
SUBGROUP_WATCH_GAP = 10  # 10-19 higher: shown as a watch, stays in the screen
COLLEAGUE_FLOOR = 0.05   # same-institution citing share needed before a within-size-bin outlier is flagged


def rn(s):
    """Rank-normal transform (ties averaged, NaN kept as NaN)."""
    r = s.rank(method="average")
    return pd.Series(norm.ppf((r - 0.5) / s.notna().sum()), index=s.index)


def within(df, col, by="stage"):
    return df.groupby(by)[col].transform(rn)


def cache(name, cols=()):
    """A p2d cache as a table keyed by PI; missing file or column -> NaN (check not run yet)."""
    p = INTERIM / name
    d = pd.DataFrame(read_jsonl(p)) if p.exists() else pd.DataFrame(columns=["key"])
    d = d.drop_duplicates("key", keep="last")
    for c in cols:
        if c not in d:
            d[c] = np.nan
    return d[["key", *cols]] if cols else d


def moves(con):
    """Year the PI first appears at their current institution (or its parents/children), and whether another
    institution appears in at least two years of 2016-22. Joined in 2021 or later with such a prior affiliation =
    moved inside the 2021-25 window, so part of that window's output belongs to the previous lab."""
    return con.execute(f"""
        WITH a AS (SELECT id, list_append(coalesce(main_inst.lineage, []), main_inst.id) AS mlin, unnest(affiliations) AS af
                   FROM read_parquet('{(INTERIM / 'candidates.parquet').as_posix()}')),
        b AS (SELECT id, af.years AS ys, list_has_any(list_append(coalesce(af.institution.lineage, []), af.institution.id), mlin) AS here FROM a)
        SELECT id, min(CASE WHEN here THEN list_min(ys) END) AS fy_here,
               bool_or(NOT here AND len(list_filter(ys, lambda y: y BETWEEN 2016 AND 2022)) >= 2) AS other_16_22
        FROM b GROUP BY id""").df()


def main():
    u = pd.read_parquet(INTERIM / "pi_universe.parquet")
    # --- counts per person (sum over merged OpenAlex records)
    cnt = {}
    for d in read_jsonl(INTERIM / "p2a_counts.jsonl"):
        for k, v in d["counts"].items():
            cnt.setdefault(d["metric"], {})[k] = v
    for m in ["top10_21_25", "ca_16_20", "top10_16_20", "top1_21_25", "ca_11_15", "top10_11_15"]:
        mp = cnt.get(m, {})
        u[m] = u["ids"].apply(lambda ids: sum(mp.get(i, 0) for i in ids))
    # --- yearly citations and works from the bulk author file (main record)
    con = duckdb.connect()
    cy = con.execute(f"""SELECT id,
        coalesce(list_sum(list_transform(list_filter(counts_by_year, lambda x: x.year BETWEEN 2023 AND 2025), lambda x: x.cited_by_count)),0) AS cit_23_25,
        coalesce(list_sum(list_transform(list_filter(counts_by_year, lambda x: x.year BETWEEN 2020 AND 2022), lambda x: x.cited_by_count)),0) AS cit_20_22,
        coalesce(list_max(list_transform(counts_by_year, lambda x: x.works_count)),0) AS max_works_year
        FROM read_parquet('{(INTERIM / 'candidates.parquet').as_posix()}')""").df()
    u = u.merge(cy, on="id", how="left")
    # --- a 50-year span was treated as one merged record. Measured against the labelled set in p2h, that flag
    #     fired on 8.2% of Meho and Akl's elite control group and 0% of their 14 named universities: it was
    #     selecting senior careers, not merged records. Among our 682 long-span PIs, those with a first paper from
    #     1950 on have a median 10-15 corresponding-author papers in 2021-25, which is a working lab; those from
    #     before 1940 include first years of 1862, 1900 and 1931, which no living active career can produce.
    #     So only a span over 75 years is treated as a data error; the rest stay in the screen with a watch.
    #     A second problem sits underneath it: first_year is contaminated by the Unix epoch. 168 records start in
    #     exactly 1970 where the neighbouring years hold 57 and 73, so roughly 100 of them are works with no date
    #     that defaulted to 1970-01-01. Among the "long careers" this flag surfaced were people who were children
    #     in 1970. That year is therefore read as missing, not as a career start, which matters twice over: stage is
    #     assigned from this year, and the valuation gap is ranked within stage, so a bogus 1970 put early-career
    #     people into the senior cohort and at the top of the gap ranking.
    u["year_unreliable"] = u.first_year == EPOCH_YEAR
    fy = u.first_year.where(~u.year_unreliable)
    u["flag_merged"] = fy < MERGED_YEAR
    u["long_span_watch"] = ((2025 - fy) > 50) & ~u.flag_merged

    # --- career stage from when the PI's own lab papers start. With no usable first year, stage falls to what the
    #     observed corresponding-author counts show, which is the evidence the other branches already use.
    u["stage"] = np.select(
        [(u.ca_11_15 >= 3) & (fy <= 1995) & ~u.flag_merged, u.ca_11_15 >= 3, u.ca_16_20 >= 3],
        ["senior", "established", "early"], default="new")
    # --- lab attribution (data guide 8.1). 15% of the shortlist pool joined their current institution in 2021 or
    #     later, and 22% of the top 300 by gap did: their 2021-25 papers partly come from the previous lab (often a
    #     postdoc in a famous group), while PS uses the new institution, so the gap was inflated. Where the p2d recount
    #     has run, quality uses only papers that carry the current institution. Trajectory (T) stays on career counts:
    #     it describes the person, and a part-window lab count would penalise moving.
    u = u.merge(moves(con), on="id", how="left")
    u["moved_21_25"] = (u.fy_here >= 2021) & u.other_16_22.fillna(False).astype(bool)
    u = u.merge(cache("p2d_moved.jsonl", ["ca_here_21_25", "top10_here_21_25"]), on="key", how="left")
    use = u.moved_21_25 & u.ca_here_21_25.notna()
    u["ca_lab_21_25"] = np.where(use, u.ca_here_21_25, u.ca_21_25)
    u["top10_lab_21_25"] = np.where(use, u.top10_here_21_25, u.top10_21_25)
    u["top1_lab_21_25"] = np.where(use, np.round(u.top1_21_25 * u.top10_here_21_25 / u.top10_21_25.clip(lower=1)), u.top1_21_25)
    u["attribution"] = np.select([use, u.moved_21_25], ["current lab only (moved)", "includes previous lab (moved, not recounted)"],
                                 "career = current lab")
    # --- quality: shrunk shares (empirical-Bayes toward the pooled rate; k = 8 papers of prior weight)
    k = 8.0
    for w in ["21_25", "16_20", "11_15"]:
        ca, t10 = (u.ca_lab_21_25, u.top10_lab_21_25) if w == "21_25" else (u[f"ca_{w}"], u[f"top10_{w}"])
        p0 = t10.sum() / max(ca.sum(), 1)
        u[f"share10_{w}"] = (t10 + k * p0) / (ca + k)
    p0c = u.top10_21_25.sum() / u.ca_21_25.sum()
    u["share10_career_21_25"] = (u.top10_21_25 + k * p0c) / (u.ca_21_25 + k)
    p1 = u.top1_lab_21_25.sum() / u.ca_lab_21_25.sum()
    u["share1_21_25"] = (u.top1_lab_21_25 + k * p1) / (u.ca_lab_21_25 + k)
    u["Q"] = (0.5 * within(u, "share10_21_25") + 0.3 * within(u.assign(x=np.log1p(u.top10_lab_21_25)), "x")
              + 0.2 * within(u, "share1_21_25"))
    # --- trajectory: growth of excellent output, change in share, citation acceleration (career counts, see above)
    #     Caveat (p2d audit): corresponding-author metadata covers ~75% of in-scope articles in 2016-20 and ~83% in
    #     2021-25, so every growth figure rises a little; ranking within stage removes the common part only.
    u["g_top10"] = np.log((u.top10_21_25 + 1) / (u.top10_16_20 + 1))
    u["d_share"] = u.share10_career_21_25 - u.share10_16_20
    u["g_cit"] = np.log((u.cit_23_25 + 10) / (u.cit_20_22 + 10))
    u["T"] = (within(u, "g_top10") + within(u, "d_share") + within(u, "g_cit")) / 3
    u["FS_prelim"] = (1 - W_T) * u["Q"] + W_T * u["T"]   # u.T would be the transpose
    # --- perception: PI fame (h-index within stage) + institution reputation
    sc = pd.read_csv(UVI / "results" / "university_scorecard_2026.csv")
    inst = pd.read_csv(UVI / "data" / "raw" / "openalex" / "institutions.csv", dtype=str)
    oa2ror = dict(zip("https://openalex.org/" + inst.openalex_id, inst.ror))
    price_pct = dict(zip(sc.ror, 1 - sc.price_rank.rank(pct=True)))          # 1 = most famous
    ih = con.execute(f"""SELECT id, summary_stats.h_index AS ih, works_count FROM read_parquet('{(BULK / 'institutions').as_posix()}/*.parquet')""").df()
    inst_works = dict(zip(ih.id, ih.works_count))
    ih = dict(zip(ih.id, ih.ih))

    def inst_rep(lin):
        lin = list(lin) if lin is not None else []
        for oid in lin:
            r = oa2ror.get(oid)
            if r in price_pct:
                return price_pct[r], "uvi"
        hs = [ih.get(oid) for oid in lin if ih.get(oid) is not None]
        return (max(hs), "h") if hs else (np.nan, "none")

    rep = u.inst_lineage.apply(inst_rep)
    u["inst_rep_raw"], u["inst_rep_src"] = rep.str[0], rep.str[1]
    # map institution h-index onto the UVI price scale with a quantile map fitted on institutions that have both
    both = u[u.inst_rep_src == "uvi"]
    hb = both.inst_lineage.apply(lambda lin: max([ih.get(o) for o in lin if ih.get(o) is not None] or [np.nan]))
    fit = pd.DataFrame({"h": hb, "p": both.inst_rep_raw}).dropna().sort_values("h")
    mask = u.inst_rep_src == "h"
    u.loc[mask, "inst_rep_raw"] = np.interp(u.loc[mask, "inst_rep_raw"], fit.h.values,
                                           fit.p.rolling(200, min_periods=20, center=True).median().bfill().ffill().values)
    u["PS_prelim"] = 0.5 * within(u, "h_index") + 0.5 * rn(u.inst_rep_raw)
    u["gap_prelim"] = within(u, "FS_prelim") - within(u, "PS_prelim")
    # --- integrity flags available at this stage
    # 72 papers in one calendar year is Ioannidis, Klavans and Boyack's hyperprolific threshold (Nature 2018,
    # doi:10.1038/d41586-018-06185-8; formalised in Ioannidis and Baas, PLoS Biol. 2019).  They stress it is not
    # evidence of wrongdoing, and in very large collaborations it is routine, so it is a flag for review.  Recent work
    # also uses a more conservative 40 a year, which we keep as a watch rather than an exclusion.
    u["flag_hyperprolific"] = u.max_works_year > 72
    u["prolific_watch"] = ~u.flag_hyperprolific & (u.max_works_year > 40)
    hi_vol = u.groupby("stage").ca_21_25.transform(lambda s: s > s.quantile(0.95))
    lo_q = u.groupby("stage").share10_21_25.transform(lambda s: s < s.quantile(0.20))
    u["flag_salami"] = hi_vol & lo_q
    # --- citation-ring guard from p2c (covers PIs with FS in the top 25% of their stage; NaN elsewhere)
    #     thresholds are provisional: trusted PIs sit at 4-8% concentration and ~5% self-citation
    cg = INTERIM / "p2c_cite.jsonl"
    if cg.exists():
        g = pd.DataFrame(read_jsonl(cg)).drop_duplicates("key", keep="last")
        u = u.merge(g, on="key", how="left")
    else:
        u["n_citing"] = u["self_n"] = u["top5_n"] = np.nan
    cited = u.n_citing.where(u.n_citing > 0)
    u["cite_conc"], u["self_cite"] = u.top5_n / cited, u.self_n / cited
    # Calibrated 2026-11-19: concentration falls mechanically with the number of citing works (median 23% at n<130,
    # 6% at n>1350), so a flat 15% cut flagged 32% of PIs, mostly small labs (68% of n<180).  Compare each PI with
    # PIs of similar citation volume instead: deciles of log(n_citing); flag the top 5% of concentration or of
    # self-citation within the decile, watch the 90-95% band.  Checked on 44 hand-researched PIs (8 -> 2 flagged).
    ok = u.cite_conc.notna() & (u.n_citing >= 50)
    u["cite_bin"] = np.nan
    u.loc[ok, "cite_bin"] = pd.qcut(np.log(u.loc[ok, "n_citing"]), 10, labels=False)
    u["conc_pct"] = u[ok].groupby("cite_bin").cite_conc.rank(pct=True)
    u["self_pct"] = u[ok].groupby("cite_bin").self_cite.rank(pct=True)
    u["flag_cite_ring"] = ok & ((u.conc_pct >= 0.95) | (u.self_pct >= 0.95))
    u["cite_watch"] = ok & ~u.flag_cite_ring & ((u.conc_pct >= 0.90) | (u.self_pct >= 0.90))
    # --- evidence tier (data guide section 7: a lab with sparse data must not look equivalent to a measured one).
    #     Before this, 93 of the top 300 by gap had < 10 lab papers in 2021-25: a few highly cited papers made them
    #     look exceptional. 6-9 papers is "thin": kept on a separate early-signal list, never ranked with measured labs.
    u["evidence"] = np.select([u.ca_lab_21_25 >= 10, u.ca_lab_21_25 >= 6], ["measured", "thin"], "too few")
    # --- p2d checks, run on the shortlist pool in gap order (NaN = not run yet for this PI)
    u = u.merge(cache("p2d_retract.jsonl", ["n_retracted", "n_retracted_ca"]), on="key", how="left")
    u["flag_retraction"] = u.n_retracted_ca >= 1          # shown for review; a retraction is not a finding of misconduct
    u = u.merge(cache("p2d_cocorr.jsonl", ["n_ca", "n_multi_ca", "partner_n", "partner_h", "partner_stage"]), on="key", how="left")
    u["partner_share"] = u.partner_n / u.n_ca.where(u.n_ca > 0)
    u["mca_rate"] = u.n_multi_ca / u.n_ca.where(u.n_ca > 0)   # any second corresponding author, not only the top partner
    hg = u.partner_h - u.h_index
    # Multiple corresponding authorship is a national convention, not a measure of dependence: Hu, Cai and Tian
    # (Scientometrics 2025, doi:10.1007/s11192-025-05462-4) find it unusually common in China, mostly within one
    # institution, and driven by the evaluation system.  Our own pool agrees: the median share of papers carrying a
    # second corresponding author is 83% in China against 27% in the US and 30% in India, so a flat 30% cut flagged
    # 15.4% of Chinese PIs and 1.8% of US ones.  Compare each PI with PIs under the same convention instead: the
    # percentile of partner_share within their own country where it has >= 40 measured PIs, else within the pooled
    # small-country distribution.  On the four hand-checked cases this puts the two sub-group leads at the 79th and
    # 91st percentile and the two independent PIs at the 40th and 56th, hence the 0.80 cut.  Four cases only.
    okp = u.partner_share.notna()
    big = u.loc[okp, "country"].value_counts()
    big = set(big[big >= 40].index)
    u["partner_ref"] = np.where(u.country.isin(big), u.country, "small-country pool")
    u["partner_pct"] = u[okp].groupby("partner_ref").partner_share.rank(pct=True)
    u["flag_subgroup"] = (u.partner_pct >= SUBGROUP_PCT) & (hg >= SUBGROUP_H_GAP)   # likely a sub-group in a senior's lab
    u["subgroup_watch"] = (u.partner_pct >= SUBGROUP_PCT) & hg.between(SUBGROUP_WATCH_GAP, SUBGROUP_H_GAP - 1)
    u["co_led"] = (u.partner_share >= 0.5) & (hg < SUBGROUP_WATCH_GAP) & (u.partner_h >= 0.7 * u.h_index)   # multi-PI unit (PLAN 8)
    u = u.merge(cache("p2d_inst.jsonl", ["n_citing_i", "own_n", "top1_other_n", "top1_other_inst"]), on="key", how="left")
    u["colleague_cite"] = (u.own_n - u.self_n.fillna(0)).clip(lower=0) / u.n_citing_i.where(u.n_citing_i > 0)
    u["inst_works"] = u.inst_id.map(inst_works)
    oki = u.colleague_cite.notna() & (u.n_citing_i >= 50) & u.inst_works.notna()
    u["inst_bin"] = np.nan
    u.loc[oki, "inst_bin"] = pd.qcut(np.log(u.loc[oki, "inst_works"]), 10, labels=False, duplicates="drop")
    u["colleague_pct"] = u[oki].groupby("inst_bin").colleague_cite.rank(pct=True)
    u["flag_inst_cite"] = oki & (u.colleague_pct >= 0.95) & (u.colleague_cite >= COLLEAGUE_FLOOR)
    u["inst_cite_watch"] = oki & ~u.flag_inst_cite & (u.colleague_pct >= 0.90) & (u.colleague_cite >= 0.8 * COLLEAGUE_FLOOR)
    # institution-wide pattern: most measured PIs at one institution sit high within their size bin. A watch only,
    # because a size bin cannot say what share of citations from one institution to one of its own PIs is normal.
    # The first guess, that the institutions it picks out are single-field clusters, does not survive checking: the 15
    # measured PIs at the top-ranked such institution span nine subfields, while subfield medians of colleague share
    # run only 1.2-2.3% against their 5-10%.  The proper test is a null model of expected citations given institution
    # size and field, as in CIDRE (Kojaku, Livan and Masuda, Sci. Rep. 2021, doi:10.1038/s41598-021-93572-3); p2d now
    # stores the full citing-institution counts and p2e_cidre.py fits it.
    g = u[oki].groupby("inst_id").agg(n=("colleague_pct", "size"), med=("colleague_pct", "median"), share=("colleague_cite", "median"))
    bad = g[(g.n >= 3) & (g.med >= 0.80) & (g.share >= COLLEAGUE_FLOOR)].index
    u["inst_level_watch"] = u.inst_id.isin(bad)
    # the CIDRE null-model version of the same question (p2e_cidre.py). Reported but deliberately NOT in the screen
    # yet: its strengths are estimated over this pool only, so the next run should look at what it flags, and at
    # whether it agrees with flag_inst_cite, before it is allowed to exclude anyone.
    u = u.merge(cache("p2e_cidre.jsonl", ["own_n_net", "expected", "ratio", "p", "flag_cidre"]), on="key", how="left")
    u["flag_cidre"] = u.flag_cidre.fillna(False).astype(bool)
    # --- preliminary screen: strong fundamentals first, then rank by gap; flagged records drop out.
    #     No reputation floor: the bottom 20% of institutions includes IISER Mohali, Kolkata, Bhopal and Tirupati
    #     (small institutions score low on a size-driven reputation), and it would not have caught Saveetha (41st pct).
    for c in ["FS_prelim", "PS_prelim", "gap_prelim"]:
        u[c + "_pct"] = u.groupby("stage")[c].rank(pct=True)
    base = ((u.status == "PI") & (u.FS_prelim_pct >= 0.75) & u.cite_conc.notna() & ~u.flag_cite_ring
            & ~u.flag_hyperprolific & ~u.flag_salami & ~u.flag_merged
            & ~u.flag_subgroup.fillna(False).astype(bool) & ~u.flag_inst_cite.fillna(False).astype(bool)
            & ~(u.n_retracted_ca >= 2))
    u["screen_ok"] = base & (u.evidence == "measured")
    u["screen_early"] = base & (u.evidence == "thin")
    u["checks_done"] = u.n_retracted.notna() & u.n_ca.notna() & u.n_citing_i.notna() & (~u.moved_21_25 | u.ca_here_21_25.notna())
    u.to_parquet(INTERIM / "pi_scores_prelim.parquet", index=False)
    scr = u[u.screen_ok].sort_values("gap_prelim", ascending=False)
    lines = [f"people scored: {len(u)}", f"stage: {u.stage.value_counts().to_dict()}",
             f"institution reputation source: {u.inst_rep_src.value_counts().to_dict()}",
             f"flags: hyperprolific {int(u.flag_hyperprolific.sum())}, salami {int(u.flag_salami.sum())}, "
             f"merged record {int(u.flag_merged.sum())} (excluded), long career {int(u.long_span_watch.sum())} (watch), "
             f"first year unusable {int(u.year_unreliable.sum())}",
             f"corr(Q, PS) {u.Q.corr(u.PS_prelim):.2f}; corr(T, PS) {u['T'].corr(u.PS_prelim):.2f}; corr(Q, T) {u.Q.corr(u['T']):.2f}",
             f"citation guard: measured {int(u.cite_conc.notna().sum())}, ring flag {int(u.flag_cite_ring.sum())}, watch {int(u.cite_watch.sum())}; "
             f"concentration quartiles {u.cite_conc.quantile([.25, .5, .75, .9]).round(3).tolist()}",
             f"attribution: {u[u.status == 'PI'].attribution.value_counts().to_dict()}",
             f"evidence (PIs): {u[u.status == 'PI'].evidence.value_counts().to_dict()}",
             f"p2d: retraction as corresponding author {int(u.flag_retraction.sum())} (2+: {int((u.n_retracted_ca >= 2).sum())}); "
             f"sub-group {int(u.flag_subgroup.fillna(False).sum())}, watch {int(u.subgroup_watch.fillna(False).sum())} / co-led {int(u.co_led.fillna(False).sum())} of {int(u.n_ca.notna().sum())} checked; "
             f"same-institution flag {int(u.flag_inst_cite.sum())}, watch {int(u.inst_cite_watch.sum())} of {int(oki.sum())} measured; "
             f"institution-level watch {len(bad)} institutions ({int(u.inst_level_watch.sum())} people); "
             f"CIDRE null model: {int(u.flag_cidre.sum())} flagged of {int(u.ratio.notna().sum())} tested, "
             f"agreeing with the size-bin flag on {int((u.flag_cidre & u.flag_inst_cite).sum())}",
             f"prolific watch (40-72 papers in a year) {int(u.prolific_watch.sum())}",
             f"screen passes: {len(scr)} measured ({int(scr.head(300).checks_done.sum())} of the top 300 fully checked), "
             f"{int(u.screen_early.sum())} on the early-signal list; top 300 countries {scr.head(300).country.value_counts().head(12).to_dict()}"]
    (RESULTS / "p2_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
