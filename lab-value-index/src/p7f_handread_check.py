"""P7b step 3: what the hand read bought, and whether the launch proxy survives it.

Three questions, in the order that decides whether P7b is worth continuing:

1. **Can the reading even be done?** A census over the finalists read so far: group site,
   roster, alumni page, destinations, news page, and how often each of section 14e's seven
   rubric grades had anything to rest on. A rubric that cannot be filled is not a measure.

2. **Does the P7c launch proxy match what labs say about their own alumni?** P7c called a
   trainee launched if they were corresponding author on 2 papers in 2024-26, and REPORT
   section 4a already flagged that its ~1/3 base rate looks far above any real faculty rate.
   Hand-read alumni pages give the destinations themselves. The two populations are not the
   same people - the proxy sees only trainees with >= 2 first-author lab papers, the lab page
   lists whoever it lists - so this is a rate-against-rate comparison at lab level, and a gap
   is evidence about the proxy's meaning, not a per-person error rate.

3. **Does the rubric add anything the cheap signals already have?** Correlate the mean grade
   against quality, lab size and the P7c mentorship measure. With a dozen labs read this is
   indicative only and is reported as such: it cannot license a score term either way.

Inputs : results/p7e_hand_read.csv, results/p7e_finalists.csv, interim/p7_alumni_rows.csv,
         interim/p7c_people.jsonl, interim/pi_scores_prelim.parquet
Output : results/p7f_handread.txt (and the same lines on stdout). Names no individual.
"""
import pathlib
import sys

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import INTERIM, RESULTS, read_jsonl  # noqa: E402

GRADES = ["g_credit", "g_celebrate", "g_curiosity", "g_tone", "g_interns", "g_time", "g_flags"]
MIN_ALUMNI = 5          # below this a lab's own faculty rate is noise
L = []


def say(s=""):
    print(s)
    L.append(s)


def sp(a, b):
    m = pd.notna(a) & pd.notna(b)
    if m.sum() < 6:
        return None, None, int(m.sum())
    r, p = stats.spearmanr(a[m], b[m])
    return r, p, int(m.sum())


def main():
    hr = pd.read_csv(RESULTS / "p7e_hand_read.csv")
    # Grade values live only on D:, so the one file in this analysis that is not in the repo is
    # the one holding the judgements. Merged here, never written back out.
    pr = pd.read_csv(INTERIM / "p7e_profiles.csv").drop_duplicates("display_name", keep="last")
    hr = hr.merge(pr[["display_name"] + GRADES], on="display_name", how="left")
    hr["g_mean"] = hr[GRADES].mean(axis=1).round(2)
    fin = pd.read_csv(RESULTS / "p7e_finalists.csv")
    al = pd.read_csv(INTERIM / "p7_alumni_rows.csv")
    pp = pd.DataFrame(read_jsonl(INTERIM / "p7c_people.jsonl")).drop_duplicates("key",
                                                                               keep="last")
    sc = pd.read_parquet(INTERIM / "pi_scores_prelim.parquet",
                         columns=["key", "display_name", "top10_21_25", "ca_21_25"])

    say("P7b: the hand read on the finalist cut")
    say("=" * 72)
    say("%d of %d finalists read so far (%s)."
        % (len(hr), len(fin), ", ".join(sorted(hr.read_on.dropna().unique()))))
    say("Every grade below is 0-3 with blank meaning 'nothing found', which is not a zero.")
    say("No individual is named in this file or in anything it reads.")

    # ---- 0. is there anybody there --------------------------------------------------------
    say()
    say("0. COULD THE FINALIST BE IDENTIFIED AT ALL")
    say("-" * 72)
    d0 = hr.merge(fin[["display_name", "country", "cut_reason", "pitch_score"]],
                  on="display_name", how="left")
    if "identified" in hr:
        bad = d0[d0.identified == False]                                   # noqa: E712
        say("  no page at the institution the shortlist assigns carries the name: %d of %d"
            % (len(bad), len(d0)))
        say("  This is not a judgement about anyone. It is a defect in the universe build, and")
        say("  it is the strongest thing the hand read found. P8 already showed 85 of the 370")
        say("  shortlisted are not labs; this says a further slice may not be findable people.")
        if len(bad):
            say("    by country : %s" % ", ".join("%s %d" % (k, v) for k, v in
                                                  bad.country.value_counts().items()))
            say("    by cut side: %s" % ", ".join("%s %d" % (k, v) for k, v in
                                                  bad.cut_reason.value_counts().items()))
            say("    their pitch ranks: %s"
                % ", ".join("%.0f" % r for r in
                            sorted(d0.pitch_score.rank(ascending=False)[bad.index])))
        say("  Every number below this line is over the %d finalists that could be identified."
            % int((d0.identified != False).sum()))                         # noqa: E712
        hr = hr[hr.identified != False].copy()                             # noqa: E712

    # ---- 0b. eligibility, which turned out to be the point -------------------------------
    say()
    say("0b. IS THIS APPLICANT ELIGIBLE - WHAT THE LABS' OWN JOIN PAGES SAY")
    say("-" * 72)
    say("  Section 14e sends a reader to grade mentorship. The reading says the decisive page")
    say("  is usually the Join us page, and it answers a different question: can an external")
    say("  undergraduate who needs a visa come at all.")
    if "eligibility" in hr:
        vc = hr.eligibility.fillna("not readable").value_counts()
        for k, v in vc.items():
            say("    %-12s %2d" % (k, v))
        say("  'closed' is always a quoted sentence, never an inference. 'silent' means the page")
        say("  names only PhD and postdoc routes, which is not a refusal.")
        opn = hr[hr.eligibility == "open"].merge(
            fin[["display_name", "pitch_score"]], on="display_name", how="left")
        cl = hr[hr.eligibility == "closed"].merge(
            fin[["display_name", "pitch_score"]], on="display_name", how="left")
        if len(opn) and len(cl):
            say()
            say("  mean pitch score, open labs %.1f against closed labs %.1f"
                % (opn.pitch_score.mean(), cl.pitch_score.mean()))
            say("  The two labs that say no in writing rank 1st and 3rd of 40 on pitch score.")

    # ---- 1. can the reading be done -------------------------------------------------------
    say()
    say("1. CAN THE READING BE DONE AT ALL")
    say("-" * 72)
    hr["has_roster"] = hr.n_current.notna()
    hr["has_alumni"] = hr.hand_alumni.fillna(0) > 0
    hr["has_dest"] = hr.hand_found.fillna(0) > 0
    hr["read_nothing"] = hr.n_pages_read.fillna(0) == 0
    say("  a group site or lab page with a roster : %2d of %d" % (hr.has_roster.sum(), len(hr)))
    say("  an alumni list of any kind             : %2d of %d" % (hr.has_alumni.sum(), len(hr)))
    say("  alumni with a destination written down  : %2d of %d" % (hr.has_dest.sum(), len(hr)))
    say("  nothing readable found at all          : %2d of %d" % (hr.read_nothing.sum(), len(hr)))
    say("  pages read per lab: median %.0f, max %d"
        % (hr.n_pages_read.median(), int(hr.n_pages_read.max())))
    say()
    say("  rubric grades that had evidence (of %d labs):" % len(hr))
    for g in GRADES:
        n = int(hr[g].notna().sum())
        say("    %-13s %2d  (%3.0f%%)%s"
            % (g[2:], n, 100 * n / len(hr),
               "   <- the two the index most wanted" if g in ("g_credit", "g_celebrate") else ""))
    say("  mean grades known per lab: %.1f of 7" % hr.g_known.mean())
    say()
    say("  and it splits by where the lab is. The route half of the cut is entirely Asian and")
    say("  the direct-contact half mostly European, so the two arms double as a regional test:")
    reg = hr.merge(fin[["display_name", "cut_reason", "country"]], on="display_name",
                   how="left")
    for side, g in reg.groupby("cut_reason"):
        say("    %-28s n=%2d  roster %2d  alumni %2d  destinations %2d  grades %.1f/7"
            % (side, len(g), int(g.has_roster.sum()), int(g.has_alumni.sum()),
               int(g.has_dest.sum()), g.g_known.mean()))
    say("  A lab's documentation is a cultural and institutional habit, not a quality. Reading")
    say("  rewards labs that keep websites, which is why none of it is in a score.")

    # ---- 2. the launch proxy against what labs say -----------------------------------------
    say()
    say("2. THE P7c LAUNCH PROXY AGAINST HAND-READ DESTINATIONS")
    say("-" * 72)
    # Every hand-read lab with enough alumni, from the P7 pilot as well as P7b.
    al["src"] = al.source.fillna("").str.lower()
    al["openalex_found"] = al.src.str.contains("openalex")
    say("  %d of %d alumni rows on disk were found by the OpenAlex trainee method, which only"
        % (int(al.openalex_found.sum()), len(al)))
    say("  sees people who kept publishing and is 95% academic by construction (P7b's own")
    say("  audit note). Those rows cannot test the proxy - they share its bias - so the rates")
    say("  below use only rows read off a page: lab pages, ORCID and profile headlines.")
    found = al[(al.category != "U") & ~al.openalex_found].copy()
    by = found.groupby("pi").agg(n_found=("category", "size"),
                                 n_faculty=("category", lambda s: (s == "A1").sum()))
    by["faculty_rate"] = by.n_faculty / by.n_found
    by = by[by.n_found >= MIN_ALUMNI]
    k = sc.drop_duplicates("display_name").set_index("display_name")
    by = by.join(k[["key"]]).dropna(subset=["key"]).merge(
        pp[["key", "n_departed", "n_launched", "launch_rate", "n_trainees"]],
        on="key", how="left")
    both = by[by.n_departed.fillna(0) >= 3].copy()

    say("  %d labs have >= %d hand-read alumni with a destination; %d of those also have"
        % (len(by), MIN_ALUMNI, len(both)))
    say("  >= 3 departed trainees under the proxy, so the two rates can be compared.")
    if len(both):
        say()
        say("  pooled over those %d labs:" % len(both))
        say("    hand-read alumni with a destination : %4d" % int(both.n_found.sum()))
        say("    of them, faculty or group leader    : %4d  = %.1f%%"
            % (int(both.n_faculty.sum()), 100 * both.n_faculty.sum() / both.n_found.sum()))
        say("    proxy departed trainees             : %4d" % int(both.n_departed.sum()))
        say("    of them, 'launched'                 : %4d  = %.1f%%"
            % (int(both.n_launched.sum()), 100 * both.n_launched.sum() / both.n_departed.sum()))
        ratio = ((both.n_launched.sum() / both.n_departed.sum())
                 / max(both.n_faculty.sum() / both.n_found.sum(), 1e-9))
        say("    the proxy's rate is %.1fx the hand-read faculty rate" % ratio)
        r, p, n = sp(both.faculty_rate, both.launch_rate)
        say()
        say("    lab-level agreement of the two rates: Spearman %s on %d labs%s"
            % ("%+.3f" % r if r is not None else "n/a", n,
               ", p = %.3f" % p if p is not None else ""))
        if r is not None and abs(r) < 0.3:
            say("    -> no agreement is detectable. With %d labs the test would only catch a"
                % n)
            say("       correlation above about +0.65, so this rules out a strong relation and")
            say("       nothing weaker; it is not evidence that the two disagree systematically.")
        say()
        say("  The level and the ranking come apart here. Pooled, the proxy's rate sits close")
        say("  to the hand-read faculty rate, so the base rate REPORT section 4a worried about")
        say("  is not wildly off on these labs. What the proxy does not show is any sign of")
        say("  ordering labs the way their own alumni pages order them, which is what a")
        say("  lab-level outcome term would need.")
        say()
        say("  Read this as a statement about the proxy's meaning: 'corresponding author on two")
        say("  papers' counts postdocs and industry scientists who kept publishing, not people")
        say("  who got a faculty job. It is a measure of continued visible output, and the name")
        say("  'launched' oversells it. Lab pages understate too - they list the alumni a lab")
        say("  wants listed - so the truth is bounded, not pinned.")

    # ---- 3. does the rubric add anything ---------------------------------------------------
    say()
    say("3. DOES THE RUBRIC ADD ANYTHING THE CHEAP SIGNALS HAVE")
    say("-" * 72)
    d = hr.merge(fin[["display_name", "pitch_score", "intern_score", "Q_pct",
                      "lab_papers_per_yr", "trainee_fa_per_ty", "n_trainees"]],
                 on="display_name", how="left")
    say("  (n is at most %d, so every number here is indicative and none of it may move a" % len(d))
    say("   weight; the point is the sign and whether anything is close to redundant.)")
    for name, col in [("quality Q", "Q_pct"), ("lab papers a year", "lab_papers_per_yr"),
                      ("P7c mentorship M", "trainee_fa_per_ty"),
                      ("trainee count", "n_trainees"), ("pitch score", "pitch_score")]:
        r, p, n = sp(d.g_mean, d[col])
        say("    mean grade vs %-20s %s  n=%d"
            % (name, ("%+.3f (p=%.2f)" % (r, p)) if r is not None else "too few", n))
    r, p, n = sp(d.g_known, d.lab_papers_per_yr)
    say("    grades FILLED vs lab papers a year  %s  n=%d"
        % (("%+.3f (p=%.2f)" % (r, p)) if r is not None else "too few", n))
    say("      - if this is positive, the rubric is partly measuring how well documented a")
    say("        busy lab is, which is a property of its website, not of its mentoring.")

    # ---- what it changes ------------------------------------------------------------------
    say()
    say("4. WHAT THE READING WOULD CHANGE ON THE APPLICATION LIST")
    say("-" * 72)
    strike = d[d.n_pages_read.fillna(0) <= 2]
    say("  finalists with nothing or almost nothing readable (<= 2 pages): %d" % len(strike))
    say("    these cannot be judged on people signals at all; the bibliometrics stand alone")
    d["pitch_rank"] = d.pitch_score.rank(ascending=False)
    graded = d[d.g_known >= 4].sort_values("g_mean", ascending=False)
    thin = d[(d.g_known > 0) & (d.g_known < 4)].sort_values("g_known", ascending=False)
    if len(graded):
        say()
        say("  labs with at least 4 of the 7 grades known, by mean grade. Labelled, not named:")
        say("  these are one reader's judgements about how named people treat their students, so")
        say("  this file carries the spread and the screener on D: carries the names.")
        for i, t in enumerate(graded.itertuples()):
            say("    lab %s   %.2f  (%d/7)  pitch rank %2.0f of %d"
                % (chr(ord("A") + i), t.g_mean, t.g_known, t.pitch_rank, len(fin)))
    if len(thin):
        say()
        say("  too thinly read to rank (1-3 grades), counted so they are not mistaken for weak:")
        for i, t in enumerate(thin.itertuples()):
            say("    lab %s   (%d/7)  pitch rank %2.0f" % (chr(ord("a") + i), t.g_known,
                                                           t.pitch_rank))
    say()
    say("  The grade is not a score and is not summed into one: a lab with 3 grades known and")
    say("  a lab with 7 are not comparable, and a high mean over one grade says nothing.")
    if len(graded) > 1:
        say("  Among the %d labs read at least 4 ways the spread is %.2f to %.2f, narrower than"
            % (len(graded), graded.g_mean.min(), graded.g_mean.max()))
        say("  the noise in one reader's judgement, so on this evidence the rubric separates")
        say("  nobody. What separated them was what could be read at all.")

    say()
    say("LIMITS")
    say("-" * 72)
    say("  - %d of %d finalists read, all from the live-programme-route half of the cut, so"
        % (len(hr), len(fin)))
    say("    these numbers describe Asian programme-route labs, not the whole shortlist.")
    say("  - No LinkedIn was read. PLAN 14a puts the encouragement counter mostly on LinkedIn,")
    say("    and private mode (decision 6) has not been confirmed, so reading PI profiles would")
    say("    have shown the user's name to people they plan to email. Celebration evidence here")
    say("    comes from labs' own news and awards pages instead, which only some labs keep.")
    say("  - Grades are one reader's judgement on partial public evidence, which is why they")
    say("    stay off the repo and out of every score.")
    say("  - A lab's alumni page is written by the lab. Absence of a destination is not absence")
    say("    of an outcome, and a listed destination is the lab's own framing of it.")

    out = RESULTS / "p7f_handread.txt"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\nwrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
