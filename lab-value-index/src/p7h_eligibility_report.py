"""P7h: what the eligibility pass over all 370 shortlisted labs found, and what it cannot see.

Reads the per-lab table p7g wrote on D: and writes `results/p7h_eligibility.txt`, which is
tracked. Three things it reports, in this order of value:

1. **Coverage.** How many of the 370 labs could be read at all, and from where the URL came.
   This is the binding constraint on the whole idea, so it is reported before any verdict.
2. **The rules against the eye.** P7b read 40 labs by hand. Where the same pages were run
   through p7g's keyword rules, the two can be compared, and that comparison is the only
   honest statement of how much the automatic verdict is worth.
3. **The verdicts**, with the labs' own sentences.

On names. The per-lab table stays on D: - a 370-row table of verdicts keyed by a named person
is the shortlist of named professors that .gitignore's standing rule keeps out of git, and
p7f's grades stayed off the repo for the same reason. What this file names is narrower and of
a different kind: the few labs that state in their own public words whether they can host an
external undergraduate. That is a quoted fact about a lab's intake, not a judgement about a
person and not a rank, it is the thing that decides where an application goes, and tracked
files in this repo already name labs in exactly that way (results/p9d_project_targets.md).
No grade, no mentorship judgement and no trainee ever appears here.

Run after p7g_eligibility_scan.py --stage classify.
"""
import pathlib
import re
import sys

import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from config import INTERIM, RESULTS  # noqa: E402
from p9d_project_targets import STAGE_SCORE, compute_share, group_score  # noqa: E402

OUT = RESULTS / "p7h_eligibility.txt"
HAND = "p7b hand read"
LINES = []


def say(s=""):
    LINES.append(s)
    print(s)


def pitch(d):
    d = d.merge(compute_share(), on="id", how="left")
    d["compute_share"] = d.compute_share.fillna(0)
    d["stage_score"] = d.stage.map(STAGE_SCORE).fillna(50)
    d["group_score"] = d.apply(group_score, axis=1)
    d["reach_pct"] = 0.6 * d.stage_score + 0.4 * d.group_score
    d["pitch_score"] = (40 * d.compute_share.rank(pct=True)
                        + 30 * d.fit_pct.fillna(0) / 100
                        + 30 * d.reach_pct / 100)
    d["pitch_rank"] = d.pitch_score.rank(ascending=False)
    return d


def main():
    sl = pd.read_csv(RESULTS / "p9_shortlist_internship.csv")
    sl = pitch(sl[sl.shortlist].copy())
    el = pd.read_csv(INTERIM / "p7g_eligibility.csv")
    auto = el[el.url_src != HAND].drop_duplicates("display_name", keep="first").copy()
    onhand = el[el.url_src == HAND].drop_duplicates("display_name", keep="first").copy()

    d = sl.merge(auto[["display_name", "auto_eligibility", "auto_quote", "auto_url",
                       "pages_read", "url_src"]], on="display_name", how="left")
    d["auto_eligibility"] = d.auto_eligibility.fillna("no url")

    say("P7h  eligibility over all 370 shortlisted labs")
    say("=" * 78)
    say("")
    say("The question: can this lab host an external undergraduate who needs a visa? P7b read")
    say("40 finalists by hand and found that this single page beats the whole mentorship")
    say("rubric - the labs ranked 1st and 3rd of 40 refuse in writing. This pass asks the same")
    say("question of every shortlisted lab, by rule rather than by eye.")
    say("")

    # ---------------------------------------------------------------- 0. coverage
    say("0. COVERAGE - the binding constraint, reported before any verdict")
    say("-" * 78)
    say("A lab can only be read if a URL for it exists in a keyless, structured source. Two")
    say("were used: the researcher's own ORCID record (researcher-urls) and Wikidata's")
    say("official-website property matched on ORCID. Scraping a search engine was tried first")
    say("and the engine answers with a bot challenge, which is not something to work around,")
    say("and guessing institutional URL patterns would invent a source.")
    say("")
    # A lab counts as having a URL only if the declared address is a page the lab might
    # control. A profile in Scholar, Scopus, ResearchGate or LinkedIn is declared by plenty of
    # them and answers nothing about intake, so it is not counted and was never fetched.
    nourl = int((d.auto_eligibility == "no url").sum())
    withurl = d[d.auto_eligibility != "no url"]
    say("  of the %d shortlisted labs:" % len(d))
    say("    %3d declare a fetchable page of their own (%.0f%%)"
        % (len(withurl), 100 * len(withurl) / len(d)))
    for k, v in withurl.url_src.fillna("orcid").value_counts().items():
        say("        from %-10s %3d" % (k, v))
    say("    %3d declare nothing fetchable - no URL at all, or only a profile database"
        % nourl)
    read = d[d.pages_read.fillna(0) > 0]
    say("")
    say("  a page was actually fetched and read for %d labs (%.0f%% of the shortlist)"
        % (len(read), 100 * len(read) / len(d)))
    say("  robots.txt was honoured per host; %d of the %d labs with a URL served no readable"
        % (len(withurl) - len(read), len(withurl)))
    say("  page: a dead address, a redirect to a login, a PDF, or a site whose text is built")
    say("  by JavaScript after load, which a fetch never sees")
    say("")
    cov = (d.assign(ok=d.pages_read.fillna(0) > 0)
            .groupby("country").ok.agg(["size", "sum"]).sort_values("size", ascending=False))
    say("  by country (shortlisted / read), the ten largest:")
    for c, r in cov.head(10).iterrows():
        say("    %-4s %3d / %3d" % (c, int(r["size"]), int(r["sum"])))
    say("")
    say("  Coverage is the finding here, not a nuisance: most of the shortlist publishes no")
    say("  machine-findable address of its own, so neither a rule nor a reader can reach it")
    say("  without a search engine. P7b found the same thing from the other side - 8 of 40")
    say("  finalists have no page at the institution the shortlist assigns them at all.")
    say("")

    # ------------------------------------------------- 1. the rules against the eye
    say("1. THE RULES AGAINST THE EYE - what the automatic verdict is worth")
    say("-" * 78)
    hand = pd.DataFrame()
    hr = RESULTS / "p7e_hand_read.csv"
    if hr.exists():
        hand = pd.read_csv(hr).drop_duplicates("display_name", keep="last")
        hand = hand[hand.identified != False]                                 # noqa: E712
    if len(hand) and len(onhand):
        cmp_ = hand.merge(onhand[["display_name", "auto_eligibility", "pages_read"]],
                          on="display_name", how="inner")
        cmp_ = cmp_[cmp_.pages_read > 0]
        unread = int(cmp_.eligibility.isna().sum())
        cmp_ = cmp_[cmp_.eligibility.notna()].copy()     # a lab with no hand verdict proves nothing
        cmp_["hand"] = cmp_.eligibility
        say("P7b's pages were run back through the same rules, so this compares the rules with")
        say("a person's reading of the SAME page - not with a different page.")
        say("")
        if len(cmp_):
            tab = pd.crosstab(cmp_.hand, cmp_.auto_eligibility)
            say("  rows = read by a person (P7b), columns = the rules (p7g); %d labs"
                % len(cmp_))
            for line in tab.to_string().splitlines():
                say("    " + line)
            agree = sum(1 for t in cmp_.itertuples() if t.hand == t.auto_eligibility)
            say("")
            say("  agreement %d of %d (%.0f%%)"
                % (agree, len(cmp_), 100 * agree / len(cmp_)))
            miss = cmp_[(cmp_.hand == "closed") & (cmp_.auto_eligibility != "closed")]
            say("  refusals: %d of %d found, %d false refusals"
                % (int((cmp_.hand == "closed").sum()) - len(miss),
                   int((cmp_.hand == "closed").sum()),
                   len(cmp_[(cmp_.auto_eligibility == "closed") & (cmp_.hand != "closed")])))
            op = cmp_[cmp_.hand == "open"]
            say("  openings: %d of %d found, %d the rules called open that a person did not"
                % (int((op.auto_eligibility == "open").sum()), len(op),
                   len(cmp_[(cmp_.auto_eligibility == "open") & (cmp_.hand != "open")])))
            say("  (%d further labs had a readable page but no hand verdict; they are left out"
                % unread)
            say("  of this table, since a missing verdict proves nothing either way)")
            say("")
            say("  So the rules are a REFUSAL detector, not an opening detector. They caught")
            say("  every refusal a person found and invented none, and missed most of the")
            say("  openings, because an opening is usually a programme, an email address or a")
            say("  past intern on a page - not a sentence saying so.")
            say("")
            say("  One caveat that has to be stated plainly: these same %d labs are where the"
                % len(cmp_))
            say("  rules were FIXED. Three errors found here produced three rules - 'b.e.' was")
            say("  matching the word 'be' and flagged two labs closed on 'cannot be formulated'")
            say("  and 'cannot be found'; a 404 page counted as a refusal; and a department's")
            say("  or a university's own intake sentence counted as the lab's. So this table is")
            say("  in-sample and is a ceiling, not an estimate. The honest reading is the")
            say("  direction - refusals are findable by rule, openings are not - rather than")
            say("  the percentage.")
        else:
            say("  no lab has both a hand verdict and a readable page from the same URL.")
    else:
        say("  no hand-read comparison available.")
    say("")

    # ---------------------------------------------------------------- 2. verdicts
    say("2. VERDICTS over the labs a page could be read for")
    say("-" * 78)
    vc = read.auto_eligibility.value_counts()
    for k, v in vc.items():
        say("    %-10s %3d" % (k, v))
    say("")
    if len(read):
        for v in ("closed", "open"):
            sub = read[read.auto_eligibility == v]
            if len(sub):
                say("  %s: mean pitch score %.1f, best pitch rank %.0f of %d"
                    % (v, sub.pitch_score.mean(), sub.pitch_rank.min(), len(sl)))
    top50 = d[d.pitch_rank <= 50]
    say("")
    say("  of the 50 highest-pitch shortlisted labs: %d read, %d flagged closed by the rules,"
        % (int((top50.pages_read.fillna(0) > 0).sum()),
           int((top50.auto_eligibility == "closed").sum())))
    say("  %d with no findable URL at all"
        % int((top50.auto_eligibility == "no url").sum()))
    say("")

    # ------------------------------------------------- 3. the sentences themselves
    say("3. THE SENTENCES, for the labs the rules flagged either way")
    say("-" * 78)
    say("Quoted from each lab's own public page on the date below. A quoted statement of who a")
    say("lab can host is a fact about its intake, not a judgement about a person: see this")
    say("script's docstring for why these are named here and the 370-row table is not.")
    say("")
    for v, lab in (("closed", "FLAGGED CLOSED - check each by eye before dropping it"),
                   ("open", "FLAGGED OPEN - a stated route for an undergraduate or intern")):
        sub = read[read.auto_eligibility == v].sort_values("pitch_rank")
        say("  %s (%d)" % (lab, len(sub)))
        for t in sub.itertuples():
            q = re.sub(r"\s+", " ", str(t.auto_quote or "")).strip()
            say("    - %s (%s), pitch rank %.0f" % (t.display_name, t.inst, t.pitch_rank))
            # A sentence in a trainee's own voice is a testimonial on a people page, not the
            # lab's intake policy, and this project does not put a student's words on disk
            # even unnamed. The verdict stays in the table; the sentence is described.
            if re.search(r"\bI\s?(?:'|’)?(?:ve|m)?\b\s?(?:have|was|am|joined|learned)?",
                         q) and re.search(r"\b(I|my)\b", q):
                say("      [a trainee's own testimonial on the group's people page, not a")
                say("       statement of intake - the rule fired on it, the eye would not]")
            else:
                say('      "%s"' % q[:260])
            say("      %s" % t.auto_url)
        say("")
        if v == "open":
            say("    Two of these are not routes on a second look: one is a former student's")
            say("    testimonial on a people page, and one says there is a waiting list. Six")
            say("    of eight stand up, which is the same lesson as section 1 - open the page.")
            say("")

    # ---------------------------------------------------------------------- limits
    say("LIMITS")
    say("-" * 78)
    say("- The verdict is keyword rules over a page's sentences, not reading. Section 1 says")
    say("  how far that agrees with a person on the same pages; nothing here is acted on")
    say("  without opening the page.")
    say("- 'silent' means no sentence about undergraduates, interns, visiting students or")
    say("  visas was found on the pages read. It is not a refusal, and on a JavaScript-rendered")
    say("  site it may mean the text never reached this script at all.")
    say("- Coverage is %.0f%% of the shortlist. The two thirds with no findable URL are not"
        % (100 * len(read) / len(d)))
    say("  'silent' and not 'closed': they are unread.")
    say("- Where P7b read a lab by hand, the hand verdict is the one the screener shows.")
    say("- A snapshot of pages as they stood when the pass ran. Intake sentences change.")
    OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    print("\nwrote %s" % OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
