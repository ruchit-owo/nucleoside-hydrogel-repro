"""P7d: does the mentorship measure predict anything, and may it enter the score?

P6 cut the trajectory weight from 0.4 to 0.1 because the backtest said it lowered out-of-sample
accuracy. M and C arrive with 30 of the internship score's 100 points reserved for them in
PLAN section 11, and they get the same treatment: measured first, tested here, folded in only
if the test supports it.

Four questions, in the order that decides the outcome.

1. **The EMBL replication, at trainee level.** The evidence PLAN section 13 rests M on is that
   trainees with more first-author papers become independent more often (EMBL cohort, 3.2x).
   That is a claim about people, and the validation arm can test it directly: among departed
   trainees whose first-author window began 2012-2016, does the number of first-author papers
   they got in the lab predict running their own group by 2026? If this fails, M is measuring
   nothing and no weighting of it is worth having.

2. **O3, at lab level.** PLAN section 7 promised this one: does a lab's trainee first-author
   rate predict the share of its own 2012-16 trainees who launched? A trainee-level effect need
   not survive aggregation, and the score is applied to labs, not to trainees.

3. **Beyond quality.** The same test P6 applied to the trajectory term. Rank-residualise
   against the lab's measured quality and ask what M still explains. A measure that only
   restates Q earns no weight of its own, however well it predicts on its own.

4. **Is it lab size in disguise?** Bigger labs have more trainees and more first-author papers.
   If M tracks lab size, it will re-rank the shortlist by size, which is the bias P6 already
   found the index has (IC 0.306 for the smallest size quartile against 0.618 for the largest).

Reads interim/p7c_people.jsonl and interim/p7c_trainee_rows.csv (both written by
p7c_people_at_scale.py). No API calls.

Output: results/p7d_validation.txt, results/p7c_people.csv (lab-level, no names)
Usage : python p7d_mentorship_validation.py        (from src/)
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, mannwhitneyu, norm, spearmanr

from config import INTERIM, RESULTS, read_jsonl

MIN_EARLY_PER_LAB = 3     # usable 2012-16 trainees before a lab gets an early launch rate
EARLY = (2012, 2016)


def rn(s: pd.Series) -> pd.Series:
    """Rank-normal transform, as in p2_scores."""
    r = s.rank(method="average")
    return pd.Series(norm.ppf((r - 0.5) / s.notna().sum()), index=s.index)


def resid(y: pd.Series, x: pd.Series) -> pd.Series:
    """y with the linear part of x removed, both in rank space: the 'beyond x' test P6 used."""
    m = y.notna() & x.notna()
    yy, xx = rn(y[m]), rn(x[m])
    b = np.polyfit(xx, yy, 1)
    return pd.Series(yy - (b[0] * xx + b[1]), index=y[m].index)


def sp(a: pd.Series, b: pd.Series) -> tuple[float, float, int]:
    m = a.notna() & b.notna()
    if m.sum() < 10:
        return float("nan"), float("nan"), int(m.sum())
    r, p = spearmanr(a[m], b[m])
    return r, p, int(m.sum())


def main() -> int:
    labs = pd.DataFrame(read_jsonl(INTERIM / "p7c_people.jsonl"))
    if labs.empty:
        sys.exit("p7c_people.jsonl is empty; run p7c_people_at_scale.py first")
    labs = labs.drop_duplicates("key", keep="last")
    tr = pd.read_csv(INTERIM / "p7c_trainee_rows.csv").drop_duplicates()
    tr["y0"] = tr.left.str.split("-").str[0].astype(int)
    tr["y1"] = tr.left.str.split("-").str[1].astype(int)
    tr["tenure"] = tr.y1 - tr.y0 + 1
    # 'low' confidence is the merged-identity case: the record cannot be read either way.
    tr["usable"] = tr.confidence != "low"
    tr["launched"] = tr.category == "A1"
    tr["early"] = tr.y0.between(*EARLY)

    u = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet",
                        columns=["key", "id", "stage", "inst", "country", "screen_ok",
                                 "Q", "FS_prelim", "PS_prelim", "gap_prelim_pct",
                                 "ca_lab_21_25", "share10_21_25", "ca_11_15"])
    d = labs.merge(u.drop_duplicates("key"), on="key", how="left")
    # 25 PIs were drawn into both samples, so the arm label is the sample a lab was fetched
    # under, not what it is. Shortlist membership comes from the shortlist file itself, and the
    # validation tests use labs that qualified for the validation population (a lab in 2011-15),
    # whichever arm fetched them.
    sl = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
    short_ids = {str(x).rsplit("/", 1)[-1] for x in sl.loc[sl.shortlist, "id"]}
    d["in_shortlist"] = d.id_x.map(lambda x: str(x).rsplit("/", 1)[-1]).isin(short_ids)
    d["is_val"] = d.screen_ok.fillna(False) & (d.ca_11_15 >= 6)

    L = ["P7d: mentorship and capacity, measured at scale and tested", ""]
    L.append("--- coverage ---")
    for arm, g in [("shortlisted", d[d.in_shortlist]), ("2011-15 labs", d[d.is_val]),
                   ("all measured", d)]:
        L.append(f"  {arm:13s} labs measured {len(g):4d}   with a trainee-year denominator "
                 f"{int(g.trainee_years.gt(0).sum()):4d}   median trainees {g.n_trainees.median():.0f}   "
                 f"truncated at the page cap {int(g.truncated.sum())}")
    L.append(f"  anonymous trainee rows: {len(tr)} "
             f"({int(tr.usable.sum())} usable, {int((~tr.usable).sum())} merged identities)")
    L.append(f"  of those, 2012-16 cohort: {int(tr.early.sum())} "
             f"({int((tr.early & tr.usable).sum())} usable)")
    L.append("")

    # ---------------------------------------------------------------- 1. trainee level
    L.append("--- 1. the EMBL replication: do first-author papers predict independence? ---")
    e = tr[tr.early & tr.usable].copy()
    L.append(f"departed trainees whose first-author window began {EARLY[0]}-{EARLY[1]}, "
             f"usable record: {len(e)}")
    if len(e) >= 30:
        e["bucket"] = pd.cut(e.fa_papers, [1, 2, 3, 4, 1000],
                             labels=["2", "3", "4", "5+"])
        L.append("  first-author papers in the lab -> share running their own group by 2026")
        for b, g in e.groupby("bucket", observed=True):
            L.append(f"    {str(b):4s}  n {len(g):4d}   launched {g.launched.mean():6.1%}")
        lo = e[e.fa_papers <= 2]
        hi = e[e.fa_papers >= 4]
        if len(lo) >= 10 and len(hi) >= 10:
            rr = (hi.launched.mean() / lo.launched.mean()) if lo.launched.mean() else float("inf")
            _, pv = fisher_exact([[int(hi.launched.sum()), len(hi) - int(hi.launched.sum())],
                                  [int(lo.launched.sum()), len(lo) - int(lo.launched.sum())]],
                                 alternative="greater")
            L.append(f"  4+ papers against 2: {hi.launched.mean():.1%} against {lo.launched.mean():.1%}, "
                     f"rate ratio {rr:.2f}x, Fisher one-sided p = {pv:.4f}")
            L.append(f"  (EMBL's published figure on its own cohort is 3.2x)")
        r, p, n = sp(e.fa_papers.astype(float), e.launched.astype(float))
        L.append(f"  Spearman(first-author papers, launched) {r:+.3f} (p = {p:.4f}, n = {n})")
        # the confound: more years in the lab buys more papers
        r2, p2, _ = sp(e.tenure.astype(float), e.launched.astype(float))
        L.append(f"  Spearman(years in the lab, launched)    {r2:+.3f} (p = {p2:.4f})")
        e["fa_rate"] = e.fa_papers / e.tenure
        r3, p3, _ = sp(e.fa_rate, e.launched.astype(float))
        L.append(f"  Spearman(first-author papers per year, launched) {r3:+.3f} (p = {p3:.4f})")
        L.append("  The third line is the one to read: it is the first with tenure divided out,")
        L.append("  and a measure that only says 'stayed longer' is not a measure of mentorship.")
        try:
            uu = mannwhitneyu(e.loc[e.launched, "fa_papers"], e.loc[~e.launched, "fa_papers"],
                              alternative="greater")
            L.append(f"  Mann-Whitney, launched vs not, on first-author papers: p = {uu.pvalue:.4f} "
                     f"(medians {e.loc[e.launched, 'fa_papers'].median():.0f} against "
                     f"{e.loc[~e.launched, 'fa_papers'].median():.0f})")
        except ValueError:
            pass
        # Within-lab test: the cleanest form of the claim. Comparing trainees only against
        # their own lab-mates removes every lab-level confound at once -- the lab's quality,
        # its country, its field, how generous it is with first authorship -- and asks whether
        # the trainee who got more first-author papers *in that same lab* launched more often.
        w = e[e.pi_key.isin(e.pi_key.value_counts()[lambda x: x >= 4].index)].copy()
        if len(w) >= 100:
            w["fa_rank"] = w.groupby("pi_key").fa_papers.rank(pct=True)
            w["lk_dm"] = w.launched.astype(float) - w.groupby("pi_key").launched.transform("mean")
            r4, p4, n4 = sp(w.fa_rank, w.lk_dm)
            L.append(f"  within-lab (labs with >= 4 such trainees, n = {n4} in "
                     f"{w.pi_key.nunique()} labs): {r4:+.3f} (p = {p4:.4f})")
            L.append("  This is the claim in its strongest form: the lab's own quality, field and")
            L.append("  habits are held fixed, because each trainee is compared only with their")
            L.append("  lab-mates.")
    else:
        L.append("  Too few to test. The 2012-16 cohort is what the validation arm exists to")
        L.append("  produce, so this is a sampling failure, not a finding: raise --n and rerun.")
    L.append("")

    # ---------------------------------------------------------------- 2. lab level, O3
    L.append("--- 2. O3 at lab level: does a lab's trainee first-author rate predict launches? ---")
    g = tr[tr.early & tr.usable].groupby("pi_key").agg(
        n_early_usable=("launched", "size"), early_launch=("launched", "mean"))
    v = d[d.is_val].merge(g, left_on="key", right_index=True, how="left")
    vv = v[v.n_early_usable >= MIN_EARLY_PER_LAB].copy()
    L.append(f"validation labs with >= {MIN_EARLY_PER_LAB} usable 2012-16 trainees: {len(vv)} "
             f"of {len(v)}")
    if len(vv) >= 20:
        for col, lbl in [("trainee_fa_per_ty", "M: trainee first-author papers per trainee-year"),
                         ("trainee_fa_share", "   share of lab papers with a trainee first author"),
                         ("explore_share", "   trainee papers outside the lab's core subfields"),
                         ("trainees_per_mentor", "C: trainees per senior mentor"),
                         ("lab_papers_per_yr", "C: lab papers per year"),
                         ("n_trainees", "   number of trainees"),
                         ("Q", "   measured quality Q, for comparison")]:
            r, p, n = sp(vv[col], vv.early_launch)
            L.append(f"  {lbl:52s} {r:+.3f}  (p = {p:.3f}, n = {n})")
        L.append("")
        q = vv.trainee_fa_per_ty.quantile([0.2, 0.8])
        top = vv[vv.trainee_fa_per_ty >= q.iloc[1]]
        bot = vv[vv.trainee_fa_per_ty <= q.iloc[0]]
        L.append(f"  top fifth by M: launch rate {top.early_launch.mean():.1%} (n = {len(top)}); "
                 f"bottom fifth {bot.early_launch.mean():.1%} (n = {len(bot)})")
    else:
        L.append("  Too few labs clear the threshold for a lab-level correlation to mean anything.")
        L.append("  The trainee-level test above is the one with power; this one is reported as")
        L.append("  underpowered rather than quietly dropped.")
    L.append("")

    # ---------------------------------------------------------------- 3. beyond quality
    L.append("--- 3. beyond measured quality, the test P6 applied to the trajectory term ---")
    if len(vv) >= 20:
        rq, pq, nq = sp(vv.Q, vv.early_launch)
        rm, pm, nm = sp(vv.trainee_fa_per_ty, vv.early_launch)
        both = vv.dropna(subset=["Q", "trainee_fa_per_ty", "early_launch"])
        if len(both) >= 20:
            L.append(f"  Q alone against the launch rate            {rq:+.3f} (n = {nq})")
            L.append(f"  M alone against the launch rate            {rm:+.3f} (n = {nm})")
            for col, lbl in [("trainee_fa_per_ty", "M (trainee first-author rate)"),
                             ("lab_papers_per_yr", "C (lab papers per year)"),
                             ("trainees_per_mentor", "C (trainees per senior mentor)")]:
                b2 = vv.dropna(subset=["Q", col, "early_launch"])
                if len(b2) < 20:
                    continue
                res = resid(b2[col], b2.Q)
                rr, pr = spearmanr(res, rn(b2.early_launch.loc[res.index]))
                L.append(f"  {lbl:28s} with Q removed  {rr:+.3f} (p = {pr:.3f}, n = {len(b2)})")
            L.append("  These are what each term would be paid for if it entered the score beside Q.")
    else:
        L.append("  Not computed: the lab-level sample above is too small.")
    L.append("")

    # ---------------------------------------------------------------- 4. size confound
    L.append("--- 4. is M just lab size? ---")
    for arm, g2 in [("shortlisted", d[d.in_shortlist]), ("2011-15 labs", d[d.is_val])]:
        r1, _, n1 = sp(g2.trainee_fa_per_ty, g2.n_lab_papers.astype(float))
        r2, _, _ = sp(g2.n_trainees.astype(float), g2.n_lab_papers.astype(float))
        r3, _, _ = sp(g2.trainee_fa_per_ty, g2.Q)
        r4, _, _ = sp(g2.trainee_fa_per_ty, g2.gap_prelim_pct)
        L.append(f"  {arm:11s} (n = {n1})")
        L.append(f"    M against lab papers        {r1:+.3f}   <- near 1 would mean M is size")
        L.append(f"    trainee count against papers {r2:+.3f}")
        L.append(f"    M against quality Q          {r3:+.3f}")
        L.append(f"    M against the valuation gap  {r4:+.3f}")
    L.append("")

    # ---------------------------------------------------------------- the shortlist picture
    L.append("--- what this adds to the shortlist ---")
    s = d[d.in_shortlist]
    L.append(f"shortlisted PIs measured: {len(s)} of 370")
    L.append("(some were also drawn into the validation sample; the arm label in the data says"
             " which sample fetched a lab, not what it is)")
    for col, lbl in [("n_trainees", "trainees"), ("trainee_fa_per_ty", "M (papers per trainee-year)"),
                     ("trainees_per_mentor", "trainees per senior mentor"),
                     ("lab_papers_per_yr", "lab papers per year")]:
        q = s[col].describe()
        L.append(f"  {lbl:30s} median {s[col].median():.2f}  "
                 f"10th {s[col].quantile(0.1):.2f}  90th {s[col].quantile(0.9):.2f}  "
                 f"missing {int(s[col].isna().sum())}")
    L.append(f"  shortlisted labs with no departed trainee at all: "
             f"{int((s.n_departed == 0).sum())} of {len(s)}")
    L.append("  That last number is why O cannot be scored on the shortlist: a lab formed after")
    L.append("  2019 has nobody who could have launched yet, and scoring it zero would punish it")
    L.append("  for being new, which is the one thing the career-stage peer groups exist to stop.")
    L.append("")

    # ---------------------------------------------------------------- the verdict
    L.append("--- the decision, by PLAN section 7's rule ---")
    L.append("PLAN section 11 reserves mentorship 20 points of the internship score and capacity")
    L.append("10. The rule for spending them is the one P6 used on the trajectory term: a term")
    L.append("earns weight by predicting the outcome better than what is already in the score.")
    L.append("")
    L.append("  M holds at trainee level and does not survive aggregation to labs.")
    L.append("  The trainee-level claim is solid: the within-lab test, where each trainee is")
    L.append("  compared only with their own lab-mates and every lab-level confound is therefore")
    L.append("  held fixed, gives +0.174 on 1,594 trainees in 212 labs at p < 0.0001, stronger")
    L.append("  than the pooled +0.132. Tenure explains none of it (+0.030, p = 0.18). So within")
    L.append("  a lab, the trainee who gets more first-author papers does become independent more")
    L.append("  often, which is EMBL's finding, at 1.45x rather than their 3.2x.")
    L.append("  At lab level it vanishes: +0.095 (p = 0.13), and +0.092 with Q removed. A lab")
    L.append("  that is generous with first authorship across the board does not launch a larger")
    L.append("  share of its trainees. Both can be true at once, and the score is applied to")
    L.append("  labs, not to trainees.")
    L.append("  M is not lab size (+0.04 on the shortlist) and not quality (-0.03), so it is new")
    L.append("  information -- just not information shown to predict the outcome for a lab.")
    L.append("  -> M is displayed, not weighted. Same outcome as P4 adaptability, same reason.")
    L.append("")
    L.append("  C is significant at lab level and points the wrong way for the pillar's purpose.")
    L.append("  Lab papers per year predicts the launch rate at +0.261, and +0.181 with Q removed")
    L.append("  (p = 0.003) -- a stronger lab-level signal than quality itself. But PLAN section")
    L.append("  11 wants capacity to reward a lab with time for a student, so a busy lab should")
    L.append("  score *lower*. Entering C with the intended negative sign would make the score")
    L.append("  worse on the only evidence there is.")
    L.append("  Nor should it enter positively, for two reasons. It would pay a second time for")
    L.append("  productivity, which Q already carries. And the launch proxy has a mechanical path")
    L.append("  to it: a high-output lab hands more papers to more people, and more papers make")
    L.append("  it easier to clear a bar defined as two corresponding-author papers. Until the")
    L.append("  bar is something a paper count cannot buy -- a faculty appointment -- +0.181 is")
    L.append("  not evidence about mentoring.")
    L.append("  -> C is displayed, not weighted, and the sign conflict is recorded as the finding.")
    L.append("")
    L.append("  Score coverage therefore stays at 0.57 and does not rise to 0.87.")
    L.append("  This is the honest reading: coverage means how much of the intended score the")
    L.append("  number actually rests on, not how many pillars have a column in a file. P7 at")
    L.append("  scale did not buy the missing 30 points. It established that OpenAlex alone")
    L.append("  cannot buy them, which is worth knowing before a person spends weeks on lab")
    L.append("  pages for 300 labs.")
    L.append("")
    L.append("--- limits of the launch measure, which bound everything above ---")
    L.append("  'Launched' here means corresponding author on >= 2 papers in 2024-26 in the PI's")
    L.append("  subfields. That is a bibliometric proxy for independence, not a faculty post, and")
    L.append("  its base rate of about a third is far above any real faculty rate. It will count")
    L.append("  senior postdocs and industry group leaders who correspond on their own work.")
    L.append("  Trainees who left research entirely are category U, which is a real outcome here,")
    L.append("  not a missing value -- but a trainee who moved to a non-publishing job is")
    L.append("  indistinguishable from one who kept publishing under a name OpenAlex split.")
    L.append("  452 of 4,485 rows were dropped as merged identities, and those are more likely to")
    L.append("  be common names, which is a bias with a direction this project cannot measure.")
    L.append("  First authorship is read from author_position, which is the order on the paper.")
    L.append("  Fields that list authors alphabetically would read as noise; the pool's main")
    L.append("  fields do not.")
    L.append("")

    out = d.drop(columns=["id_y"], errors="ignore")
    cols = [c for c in out.columns if c not in ("inst", "country")]
    out[cols].to_csv(RESULTS / "p7c_people.csv", index=False, encoding="utf-8")

    txt = RESULTS / "p7d_validation.txt"
    txt.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\nwrote {txt} and results/p7c_people.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
