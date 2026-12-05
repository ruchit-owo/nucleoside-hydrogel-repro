"""P7b step 1: pick the finalists and lay out the due-diligence sheet to fill by hand.

PLAN section 11 gives P7b a cut of 30-50 finalists and section 14e the rubric. This script
does the selecting, which is the part that must be reproducible, and leaves the reading to a
person. It makes no API calls.

The cut (section 14e says "finalists", so this is the operational definition):

1. shortlisted in P9, and
2. the access route is open to this applicant - so neither "ineligible for the programme" nor
   "2027 round closed", and
3. every lab with a live programme route (they have deadlines, so a wrong call there costs an
   application slot), plus the highest-pitch direct-contact labs up to `N_FINAL`.

Two output files, and the split between them is deliberate:

- `results/p7e_finalists.csv` - the cut and the numbers already measured for it. Derived
  entirely from files that are already in the repo, so it adds no new claim about anyone.
- `interim/p7e_profiles.csv` (D:, never committed) - the sheet the hand read fills in. It holds
  graded judgements about how named people treat their students, on partial public evidence.
  Those belong on the local disk and in the local screener, not in git and not published. Same
  rule the pilot followed: `p7_people_signals_pilot.csv` has always lived on D: only.

Alumni found during the hand read are appended to `interim/p7_alumni_rows.csv` in that file's
existing schema - one anonymous row each, no name, link or id - and summarised by
`p7b_outcome_summary.py`.

Run after p9_shortlist, p9b_access, p9d_project_targets and p7c_people_at_scale.
"""
import pathlib
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import INTERIM, RESULTS, read_jsonl  # noqa: E402
from p9d_project_targets import STAGE_SCORE, compute_share, group_score  # noqa: E402

N_FINAL = 40
INELIGIBLE = ("ineligible", "round closed")

# Section 14e's rubric, one column per grade. Each is filled with 0-3 or left blank for
# "nothing found", which is not the same as a zero and must not be read as one.
GRADES = {
    "g_credit": "credit-giving: first authorship, named contributions, trainees on talks",
    "g_celebrate": "celebrating trainees: defences, awards, papers, new jobs",
    "g_curiosity": "curiosity, including whether the lab engages with AI/ML methods",
    "g_tone": "supportive tone in the PI's own writing about students",
    "g_interns": "openness to interns: a stated route, past interns, project lists",
    "g_time": "time signals: group size per senior mentor, PI's admin load",
    "g_flags": "red flags from published reports (3 = none found)",
}
# Added after the first 18 labs were read, because this turned out to be the thing the hand
# read is actually good for. Section 14e's rubric grades mentorship; a lab's own "Join us"
# page often settles whether this applicant is eligible at all, in one sentence, and two of
# the three highest-pitch finalists turned out to be closed to a visa-needing external
# undergraduate. "closed" is a quoted statement, not an inference; "silent" means the page
# names only PhD and postdoc routes, which is not a no.
ELIGIBILITY = ("open", "closed", "silent", "")

EVIDENCE = {
    "eligibility": "open / closed / silent for an external undergraduate needing a visa",
    "elig_quote": "the lab's own words that settle it",
    "src_pages": "lab, people, alumni and news page URLs read",
    "src_news": "news, interviews, talks, own writing read",
    "src_other": "startups, patents, archived pages, programme pages",
    "note": "what the grades rest on, in a sentence or two",
    "read_on": "date read",
    "reader": "who read it",
}


def main():
    sl = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
    d = sl[sl.shortlist].copy()

    d = d.merge(compute_share(), on="id", how="left")
    d["compute_share"] = d.compute_share.fillna(0)
    acc = pd.read_csv(RESULTS / "p9b_access.csv")[
        ["display_name", "inst", "access", "live_routes", "next_deadline",
         "routes_needing_dept_check", "blocked_routes"]]
    d = d.merge(acc, on=["display_name", "inst"], how="left")

    # The same pitch score p9d and the screener use, recomputed here so the cut can be redone
    # from the repo alone.
    d["stage_score"] = d.stage.map(STAGE_SCORE).fillna(50)
    d["group_score"] = d.apply(group_score, axis=1)
    d["reach_pct"] = 0.6 * d.stage_score + 0.4 * d.group_score
    d["pitch_score"] = (40 * d.compute_share.rank(pct=True)
                        + 30 * d.fit_pct.fillna(0) / 100
                        + 30 * d.reach_pct / 100)

    acc_l = d.access.fillna("").str.lower()
    d["eligible"] = ~acc_l.str.contains("|".join(INELIGIBLE))
    d["has_route"] = d.live_routes.notna() & d.live_routes.astype(str).str.strip().ne("")

    pool = d[d.eligible].sort_values("pitch_score", ascending=False)
    route = pool[pool.has_route]
    direct = pool[~pool.has_route].head(max(0, N_FINAL - len(route)))
    fin = pd.concat([route, direct]).sort_values("pitch_score", ascending=False)
    fin["cut_reason"] = fin.has_route.map({True: "live programme route",
                                           False: "top direct-contact by pitch"})

    # What is already known about each finalist, so the hand read only looks for what is missing.
    id2key = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet", columns=["id", "key"])
    fin = fin.merge(id2key.drop_duplicates("id"), on="id", how="left")
    pp = pd.DataFrame(read_jsonl(INTERIM / "p7c_people.jsonl"))
    if len(pp):
        pp = pp.drop_duplicates("key", keep="last")
        fin = fin.merge(pp[["key", "n_trainees", "trainee_fa_per_ty", "trainees_per_mentor",
                            "lab_papers_per_yr", "n_departed", "n_launched"]],
                        on="key", how="left")

    pilot = INTERIM / "p7_people_signals_pilot.csv"
    if pilot.exists():
        pl = pd.read_csv(pilot)
        agg = (pl.sort_values("alumni_listed", ascending=False)
                 .drop_duplicates("pi")
                 .rename(columns={"pi": "display_name", "coverage": "pilot_alumni_coverage",
                                  "alumni_found": "pilot_alumni_found",
                                  "encouragement_acts": "pilot_enc_acts"}))
        fin = fin.merge(agg[["display_name", "pilot_alumni_coverage", "pilot_alumni_found",
                             "pilot_enc_acts"]], on="display_name", how="left")

    cols = ["display_name", "inst", "country", "cut_reason", "pitch_score", "intern_score",
            "gap_pct", "Q_pct", "T_pct", "fit_pct", "stage", "tier", "reachability",
            "access", "live_routes", "next_deadline", "routes_needing_dept_check",
            "n_trainees", "trainee_fa_per_ty", "trainees_per_mentor", "lab_papers_per_yr",
            "n_departed", "n_launched", "pilot_alumni_found", "pilot_alumni_coverage",
            "pilot_enc_acts", "orcid", "id", "key"]
    out = fin[[c for c in cols if c in fin.columns]].round(2)
    out.to_csv(RESULTS / "p7e_finalists.csv", index=False)

    # The sheet to fill. An existing sheet is never overwritten: new finalists are appended and
    # grades already entered are kept, so the reading can run over several sessions.
    sheet = INTERIM / "p7e_profiles.csv"
    blank = pd.DataFrame({"display_name": out.display_name, "inst": out.inst,
                          "cut_reason": out.cut_reason, "next_deadline": out.next_deadline})
    for c in list(GRADES) + list(EVIDENCE):
        blank[c] = pd.NA
    if sheet.exists():
        old = pd.read_csv(sheet)
        keep = old[old.display_name.isin(blank.display_name)]
        add = blank[~blank.display_name.isin(old.display_name)]
        sheet_df = pd.concat([keep, add], ignore_index=True)
    else:
        sheet_df = blank
    sheet_df.to_csv(sheet, index=False)

    print("wrote %s" % (RESULTS / "p7e_finalists.csv"))
    print("  %d finalists: %d with a live programme route, %d direct-contact"
          % (len(out), int(fin.has_route.sum()), int((~fin.has_route).sum())))
    print("  eligible pool was %d of %d shortlisted" % (len(pool), len(d)))
    print("  already hand-read in the P7 pilot: %d" % out.pilot_alumni_found.notna().sum()
          if "pilot_alumni_found" in out else "")
    print("  countries: %s" % ", ".join("%s %d" % (k, v)
                                        for k, v in out.country.value_counts().items()))
    print("wrote %s (%d rows, %d already graded)"
          % (sheet, len(sheet_df), int(sheet_df.g_credit.notna().sum())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
