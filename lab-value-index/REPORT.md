# Lab Value Index: what was built, what it shows, and what it does not

Final report, 4 December 2026. Phases P1 to P10 of `PLAN.md`. Every number here comes from a file in
`results/` and every one of those regenerates from `src/` with one command.

This report names no individual. The index ranks named researchers on partial evidence, so the ranked
output stays local by the rule in PLAN section 13; what travels is counts, correlations and method.

---

## 1. What it is for

Pick research groups worth approaching for a summer internship, a bachelor's thesis and later a PhD, with a
bias towards groups that are stronger than their institution's reputation suggests, because those are both
easier to reach and more interesting to join. The stock-market framing is deliberate: a lab's *fundamentals*
(what it publishes and how well that work travels) against its *perception* (its citations, its institution's
standing), and a gap between them.

That framing makes a prediction, and section 4 is about whether it came true.

## 2. What exists

| Phase | Status | Output |
|---|---|---|
| P1 Universe | done | 91,158 candidate PIs from the OpenAlex bulk author file, no API calls |
| P2 Bibliometrics | done | Q, T, PS and the gap for 51,473 people with PI status |
| P3 Integrity | done | 12 checks, measured against an external label; `DATA_AUDIT.md` sections 16-31 |
| P4 Adaptability | partial, by choice | 4 of 6 measures, shortlist only; not in the score |
| P5 Perception | built, declined | honours and Wikipedia measured, then rejected on coverage |
| P6 Backtest | done, one formation date | the central result of this report |
| P7 Enrichment | done at scale, declined | mentorship and capacity for 795 labs incl. all 370 shortlisted; neither weighted |
| P7b Due diligence | all 40 read, nothing scored | found 8 phantom finalists and 2 closed doors at the top |
| P7g Eligibility at scale | asked of all 370, 105 readable | both refusals recovered by rule; two thirds of the shortlist has no page a script can reach |
| P8 Multi-PI units | done | 363 institution-local units from shared papers |
| P9 Scores and screener | done | 6,520 screened, 370 shortlisted, local screener page |
| P10 Report | this file | — |

Three phases are deliberately incomplete rather than unfinished. P4 is on the shortlist because it costs five
API calls per PI and changes no ranking. P5 was built in full and then not used, which section 5 explains. P7
was then built at scale and also not used, which section 4a explains, and that is the strongest of the three
cases because P7 held 30 of the internship score's 100 points.

## 3. What the score is

**Q, quality.** The smoothed share of a lab's corresponding-author papers in the top 10% of their field, the
log count of such papers, and the top-1% share, each ranked within career stage. Counts are restricted to
papers carrying the PI's current institution wherever the recount has run, because 15% of the shortlist pool
arrived at their institution in 2021 or later and their earlier work belongs to someone else's lab.

**T, trajectory.** Growth in excellent output, change in share, and citation acceleration. Its weight was cut
from 0.4 to 0.1 on 4 December; section 4 is why.

**PS, perception.** Career citations with the h-index, and the institution's price from the sibling University
Value Index. It never enters the fundamental score.

**The gap.** FS percentile minus PS percentile, within career stage.

Evidence tiers run alongside: a lab is *measured* at 10 or more current-lab corresponding-author papers in
2021-25, *thin* at 6 to 9, and otherwise not scored. Thin and measured labs are never ranked against each
other.

## 4. The validation, which is the part that matters

The backtest has one formation date, 2020, because the data store holds three fixed windows per PI and only
2020 has both a feature history behind it and an outcome window after it. Features are built from 2011-20
exactly as the live scorer builds them; the outcome is the share of top-10% papers over 2021-25. 11,443 PIs
have five or more corresponding-author papers in all three windows.

**The trajectory term was making the index worse.** Sweeping its weight is monotone and leaves nothing to
interpret:

| w(T) | IC against future quality | beyond past quality |
|---|---|---|
| 0.0 | +0.541 | +0.056 |
| 0.1 | +0.537 | +0.030 |
| 0.4 (as shipped until 4 Dec) | +0.487 | **-0.020** |
| 1.0 | +0.224 | -0.038 |

PLAN section 7 pre-commits to dropping anything that lowers out-of-sample accuracy, so the weight was cut to
0.1. Not to zero, because only two of T's three terms could be tested: the citation windows in the store begin
in 2020, so citation acceleration has no earlier value. The remaining 0.1 is a stated judgement about an
untested term.

The likely mechanism is ordinary regression to the mean. T rewards recent growth, and growth mean-reverts.

**The index barely beats its own simplest input.** Past quality alone scores an IC of **0.543**; Q scores
0.541 and the old FS scored 0.487. What the index adds beyond that single number is **+0.056** in the main
cohort and +0.043 among recently independent PIs. It is positive and it is significant on 11,443 people, but
anyone expecting the construction to earn more than that should see the number.

**The under-valuation thesis is not validated.** The 2020 valuation gap predicts 2021-25 citation acceleration
at **+0.048**, with a top-fifth-to-bottom-fifth spread of +0.071. That is the stock-market test and it did not
pass. It also did not fail honestly: the outcome available here is a citation proxy, not the re-rating events
PLAN names (a first Highly Cited listing, a major grant, an academy election), which need Wikidata and funder
data at a scale this project has not reached. So the correct statement is that the shortlist is **"strong and
reachable"**, not "mispriced by the market".

**A bias that points the wrong way.** Predictive accuracy by lab size runs 0.306, 0.429, 0.484, 0.618 from the
smallest quartile to the largest. The score works least well exactly where the shortlist concentrates, because
the project-first ranking rewards small groups for being reachable. By country it is 0.495 for China and 0.455
for the United States against 0.300 for India and 0.352 for Japan.

**Rescoring moved less than that sweep suggests.** Old and new FS correlate at 0.96, the screen keeps 86.4% of
its members, 291 of the top 370 by gap survive, and the project-first list keeps 24 of its top 40 with its
first entry unchanged. The index was wrong in a way that cost accuracy without rearranging the answer.

## 4a. Mentorship, which was the point of the whole exercise

Mentorship and capacity hold 30 of the internship score's 100 points, and until 5 December they were unmeasured,
which is why every shortlist row carries `score_coverage = 0.57`. They are now measured for 795 labs, including
all 370 shortlisted, from OpenAlex co-authorship alone. Neither entered the score.

**The shortlist could not test itself.** On shortlisted PIs every trainee's first-author window begins in 2021
or later, and 144 of the 370 have no departed trainee at all, because P9 deliberately selected reachable,
early-career people. So a second sample was drawn at random from screened PIs who already had a lab in 2011-15,
where trainees exist who have had time to launch.

**Within a lab, first-author papers predict independence.** Among 2,050 departed trainees whose first-author
window began 2012-16, the share now corresponding on their own work rises from 31.5% at two first-author papers
to 51.3% at five or more. Comparing each trainee only with their own lab-mates — which holds the lab's quality,
field, country and authorship habits fixed — gives +0.174 on 1,594 trainees in 212 labs at p < 0.0001. Years in
the lab explain none of it. This replicates the EMBL cohort finding the measure was chosen for, at 1.45x rather
than their 3.2x.

**Across labs it predicts nothing.** A lab's trainee first-author rate against its own 2012-16 launch rate is
+0.095 (p = 0.126, n = 263), and +0.092 with quality removed. A lab generous with first authorship across the
board does not launch a larger share of its trainees. Both facts are true, and the score is applied to labs.

**Capacity came out significant with the wrong sign.** Lab papers per year predicts the launch rate at +0.181
beyond quality, p = 0.003 — a stronger lab-level signal than quality itself. But capacity exists in the plan to
reward a lab that has time for a student, so a busy lab is supposed to score lower. Entering it with the
intended sign would make the score worse on the only evidence available; entering it positively would pay twice
for productivity, and would lean on a proxy a paper count can buy, since a high-output lab hands more papers to
more people and more papers make a two-paper bar easier to clear.

**So coverage stays at 0.57, not 0.87.** Coverage means how much of the intended score the number rests on, not
how many pillars have a column in a file. Both measures are in the screener with the correlation that
disqualified each one in its tooltip, because a number worth looking at is not the same as a number worth
scoring. What P7 at scale bought is not the missing 30 points but the knowledge that OpenAlex cannot sell them,
which is worth having before anyone reads lab pages for 300 labs by hand.

The measure that bounds all of this is "launched" itself: corresponding author on at least two papers in 2024-26
in the PI's subfields. That is a bibliometric proxy for independence, not a faculty post. Section 4b tests it
against destinations a person read off alumni pages and finds the base rate closer to right than feared, and
the lab-level ranking worse.

## 4b. What a person reading lab pages found, and mostly did not

P7b is the other route to the internship pillar's missing points: a person reading what labs write about their
own people. The cut is 40 finalists - shortlisted, with an access route open to this applicant, every lab with
a live programme route plus the highest-pitch direct-contact labs - and 14 have been read, all on the
programme-route side.

**Most of the time there is nothing to read.** Six of the 14 have a roster anywhere. Three list alumni. **Two
write down where an alumnus went.** Two have nothing at all: one lab's site has expired, one group exists only
in web-archive snapshots, one finalist has no page at the university at all. Of section 14e's seven rubric
grades, the two the index most wanted - does the PI credit their trainees, does the PI celebrate them - had
evidence for **3 labs of 14**, the lowest two of the seven. The median lab could be graded three ways out of
seven.

**The rubric separates nobody.** Across the five labs read at least four ways, the mean grade spans 2.00 to
2.50, inside one reader's margin. Against quality, lab papers, P7c mentorship and trainee count it is flat
(all |r| < 0.12, n <= 11). The only thing close to a signal is mean grade against the pitch score at -0.457
(p = 0.16): if that survives a larger read it says the labs this index ranks highest are not the ones a reader
grades highest, which would be worth knowing. On 11 labs it is not yet anything.

**Where a lab does keep pages, it shows what no bibliometric source can.** One lab publishes a named
*undergraduate interns* section with 12 former interns - the internship pillar's own signal, invisible to
OpenAlex because an intern never becomes a corresponding author - and an awards page with nine items in 2026
congratulating named students. Another keeps 21 congratulation items across 2019-26 and 26 mentions of a named
trainee's first-author paper. A third lists 28 alumni with destinations. One lab's site shows 20 current
members where P7c records zero trainees, because the lab is too young for a two-paper bar to see anyone. These
are in the screener as read columns, not as score terms.

**And the reading bought one thing nothing else could: a check on "launched".** A third P7c arm measured the
proxy on exactly the labs with at least five destinations read off a page, which made a 9-lab comparison
possible. Pooled: 217 hand-read destinations, 19.8% of them faculty or group leader; 113 proxy departures,
22.1% launched. The proxy's level is **1.1x** the real faculty rate, so the fear above - that a third was far
too high - was wrong in direction. What the proxy shows no sign of is ordering labs the way their own alumni
pages order them: the two rates agree at **-0.193, p = 0.62 on 9 labs**. That is the ranking a lab-level
outcome term would have needed. Nine labs can only rule out a strong relation, not establish a weak one.

**Then the other 26 were read, and two findings arrived that the rubric never asked about.**

**Eight of the 40 finalists cannot be matched to a person at the institution the shortlist assigns them.** No
faculty profile, no staff directory entry, no group page, after two searches each - spread across Hong Kong,
Singapore, India, Australia and Korea, and one of them ranking 4th of 40 on pitch score. In two cases the near
misses suggest a name assembled the wrong way round. Section 5 reports that 85 of the 370 shortlisted entries
are not labs; this says a further slice may not be findable people. Nothing bibliometric could have shown it,
because OpenAlex is where the names came from. Every P7b number is therefore computed over the 32 identified,
and the screener says "name not found at this institution" on the other eight rather than leaving them blank.

**The page that decides an application is the "Join us" page, and two labs say no in writing - at pitch ranks
1 and 3 of 40.** One cannot sponsor visas for visiting students or interns and takes external students from
the EU/EEA only; the other "cannot host undergraduate students from other universities at the moment". Across
the 32: 9 labs state an undergraduate or visiting route, 2 refuse in a quotable sentence, 16 name only PhD and
postdoc routes (which is not a refusal), 5 publish nothing readable. Mean pitch score is 90.0 for the two
closed labs against 78.0 for the nine open ones. This index spent eleven phases ranking labs on quality,
trajectory, fit and reachability and put two ineligible ones at the top; one page each was enough to find that
out. Eligibility is now a field in the reading schema and the leading P7b column in the screener, with the
lab's own sentence beside it.

**And the most useful single item in the project came out of the same reading.** One finalist, whom the
shortlist still places at EPFL, in fact moved to Jena in June 2023 - so his institution, access route and
address in the shortlist are three years stale - and runs a standing mentoring programme open to "students at
any stage - high school, bachelor's, or master's level - from anywhere in the world", explicitly prioritising
students from regions with limited access to scientific resources. One email, no visa, no funding, no
application season. A second finalist states that the way in for a B.Tech project student is to present a
paper from the group, which is exactly what this project built for that group on 4 December. No score in this
index could surface either.

At full n the rubric still separates nobody: mean grade against quality -0.159, lab papers -0.208, P7c
mentorship +0.144, trainee count -0.143, pitch score +0.077, every p above 0.26. The near-signal reported
above at -0.457 on 11 labs did not survive the other 21 - it was flagged as not yet anything, and it was not.
Coverage improved less than expected with the European half: a roster for 14 of 32, an alumni list for 7,
**destinations for 4**, crediting a trainee evidenced for 9 labs and celebrating one for 5.

**Nothing here is scored, and no grade value is in this repository.** What is committed is how much each lab
publishes about its own people and whether a grade had any evidence; the grades themselves, and which lab got
which, sit on the local disk and in the local screener only. Alumni are one anonymous row each - role,
year left, category, destination organisation, confidence - with no name, link or id. No LinkedIn was read:
PLAN decision 6, private mode, is unconfirmed, and reading a PI's profile without it would show the user's
name to people they plan to email.

## 4c. The same question asked of all 370, by rule

Section 4b's conclusion was that the page which decides an application is the lab's own "Join us" page, not the
mentorship rubric. That question is a fact, so P7g asks it of every shortlisted lab rather than 40.

**The hard part is finding the lab, not reading it.** A keyless search engine answers a script with a bot
challenge, which this project does not work around, and guessing institutional URL patterns would invent
sources. The only keyless, structured, researcher-asserted addresses are ORCID's `researcher-urls` and
Wikidata's official-website property: together they give a fetchable page for **129 of 370 labs, and 105 served
one** - 28% of the shortlist. The other two thirds are not silent and not closed; they are **unread**, and that
is the same defect section 4b saw from the other side when 8 of 40 hand-read finalists had no page at their
assigned institution at all. Of the 50 highest-pitch shortlisted labs, 16 could be read and 32 have no findable
address.

**The rules are a refusal detector and nothing more.** Over the 105 labs read: 2 refuse in writing, 8 state a
route, 95 say nothing on the subject. The two refusals are the two labs section 4b found by hand, recovered word
for word from their own pages, at pitch ranks 1 and 3 of 370. Feeding P7b's own pages back through the same
rules measures rule against eye on identical evidence - 22 labs, refusals **2 of 2 with no false refusals**,
openings **2 of 9** - and the asymmetry is structural: a refusal is a sentence, while an opening is a
programme, an email address or a list of past interns. Read by eye afterwards, 6 of the 8 flagged openings are
real routes; one is a trainee's testimonial and one is a waiting list. So the output is an index of pages to
open, with each lab's own sentence attached, and nothing in it is acted on unread. Those 22 labs are also where
three rule defects were found and fixed, so that comparison is in-sample and is a ceiling rather than an
estimate; DATA_AUDIT section 35 records them, along with a shell heredoc that corrupted regex word boundaries
into backspace bytes and silently suppressed every open verdict until a page that plainly said yes came back
marked silent.

**What it means for the index.** Nothing is rescored: eligibility is not a quality, and a lab that cannot host
an external undergraduate is not a worse lab. What changes is the order of work. The expensive half of due
diligence - grading how a PI treats students - was unreadable for most labs and separated nobody. The cheap
half - what will this lab take on - is one page, scales to the whole shortlist, and has now twice put a
quotable refusal at the very top of the ranking.

## 5. Integrity, and three things that are not there

Twelve checks run, calibrated against the one external label available: the 14 universities Meho and Akl name
in *Quantitative Science Studies* (2025) for extreme output growth with collapsing first authorship, against
the four they use as a control.

**Any hard flag fires on 22.9% of the labelled set, 13.1% of the control and 10.7% of everyone else, and the
screen admits 17.4% of the labelled set against 38.1% of the control.** An earlier, better-looking separation
(22.0% against 10.6%) was an artefact of which side had data first, and is corrected rather than quoted.

Three checks returned clean negatives, which are results and are kept as such:

- **Group size does not drive the score.** Spearman between distinct co-authors and the gap is **-0.21**, with
  the quality terms 0.07 and 0.09, against 0.71 with paper count. An index that merely found large groups
  would be useless for choosing where to apply; this one does not.
- **Journal capture does not occur in this slice.** Median journal PPMP is 0.008 against the 0.029 Scanff et
  al. report for biomedicine, and the capture flag fires on none of 942 PIs.
- **Predatory venues are rare and unrelated to quality here.** 4 of 942 PIs publish 30% or more in watch-list
  publishers; the correlation with the share of top-10% papers is 0.02.

**The own-institution citation check took three attempts.** A CIDRE-style null fitted inside our topic pool
flagged 59.3% and ran backwards against the label. Fitting it properly, with real 2015-25 institution output
per subfield fetched from OpenAlex, was *worse*: 67.0%. The reason rules out the whole family: a
proportional-to-size null expects well under 1% of a PI's citations from their own institution, while the
measured share has a median of 1.5% and a 99th percentile of 18.2%, produced by collaborators, colleagues and
the PI's own earlier work. The replacement asks instead whether a PI is unusual *for their own institution*,
against the other tested PIs there. It flags 4.4%, and on the labelled set runs 2 of 27 against 0 of 46 where
the old one ran backwards. With samples that size, Fisher's p is 0.13: the claim is only that the check is no
longer refuted.

**A category error, now visible rather than fixed.** 85 of the 370 shortlisted entries are not labs: 10
individual researchers and 75 small groups, by first-author share and co-author count on their own
corresponding-author papers. The index had been ranking them at the top, with median gap percentiles of 0.98
and 0.94 against 0.65 for actual labs. Nothing is excluded, because being an individual researcher is not
misconduct; the screener names them, and the 5,318 PIs with no byline data read "not measured" rather than
"lab".

## 6. What the index is actually used for

6,520 labs pass the screen, 370 make the internship shortlist, and **57% of the intended internship weight is
measured**. Mentorship, capacity, adaptability, resources, stability and outcomes are not in it. That makes
the shortlist a candidate list for enrichment, not a ranking to apply from, and it is labelled that way in its
own summary.

The access pass is the more useful half, and its finding is blunt: **24 of the 370 have a live programme route
for summer 2027**, every India-specific bilateral route has closed, and the fellowships that look
institution-wide are often not (one places fellows only in a computer-science department). That is why the
chosen approach is project-first contact rather than programme applications, and why `p9d` re-ranks the
shortlist for whether a mini-project can be built before having access to anything of the lab's.

P8 finds 363 institution-local collaborative units of 3 to 25 members. Their members sit at a median FS
percentile of 0.929 against 0.866 for comparable PIs. Against the whole pool it would read 0.929 against
0.530, which is selection and not a result, since the works lists only exist for the top quarter by FS.

P4 says the shortlist is more mobile than expected: median topic drift of 0.42 between 2016-20 and 2021-25,
and a median 60% of current output in topics the lab was not in before. Of 370, **153 have drift their new
topics' citations credit and 37 are fad-chasers**. Adaptability correlates +0.003 with the valuation gap, so
it measures something the index does not and is shown as a label rather than folded into the score.

P5 was built and declined. Wikidata awards and English Wikipedia articles cover **52 of 370 PIs, 14.1%**, and
adding them to perception would move gap percentiles by a median of 0.19. A term with that coverage would
mostly rank labs by whether a volunteer had written the PI up.

## 7. Limits

**Validation.** One formation date, so nothing here shows stability over time. Of PLAN's five backtest
outcomes, O3 has now run once (section 4a) and industry outcomes remain untested, while testing
whether integrity flags predict later retractions would be circular, since the flags and the retractions come
from one snapshot. Institution and country are current rather than 2020, so a PI who moved is scored at the
new place.

**Coverage.** Corresponding-author metadata covers about 75% of in-scope articles in 2016-20 and 83% in
2021-25, so every growth figure rises a little for reasons that have nothing to do with labs. Byline data
exists for 1,281 PIs of 51,473. Mentorship and capacity now exist for 795 labs, including all 370 shortlisted,
but are not in any score (section 4a); the hand-read people signals exist for 36 labs from the pilot plus 14
finalists read in P7b, and section 4b is the finding that most labs publish nothing to read. Duplicate records
under different DOIs are not collapsed, which inflates paper counts and flows into the 30% count term in Q.

**The leadership proxy.** Corresponding authorship stands in for running a lab. It under-identifies women as
lab heads, and published work shows that gap widening with country-level gender inequality. This is a
directional bias on who enters the pool at all, it is not corrected anywhere in the index, and no gender is
inferred.

**Field and geography.** The pool is one topical slice. The flag rates, the unit counts and the country mix
all follow that slice and the order in which passes ran, not the world.

**What a flag is.** Every integrity flag is a pointer to check by hand. None is evidence of misconduct, and
the most-flagged institutions list should be read as "where this slice has dense local citation", not as an
accusation.

**Reaching a lab at all.** 28% of the shortlist served a page a script could read, and that is the ceiling on
every automatic statement about eligibility here. The unread labs are unread: not silent, not closed. Lifting
that number needs a search engine, which refuses scripts, or a person with a browser - about one minute per lab
for 370 labs.

**Ethics.** Alumni appear only as anonymous rows: role, years, destination organisation, category, source,
confidence. No student is ever named. The screener page and the route-first access summary are excluded from
version control because they name individuals, and so are P7b's graded judgements about how named people treat
their students, which stay on the local disk. LinkedIn has not been read at all: the account setting that
would keep the user invisible to PIs they plan to email is theirs to turn on, not mine.

## 8. What would change the conclusions

In order of how much they would move:

1. **A second and third formation date.** Two more windows of counts would turn one measurement into a
   walk-forward and say whether +0.056 is stable or a 2020 accident.
2. **Real re-rating events for O2.** Highly Cited listings, ERC and equivalent grants, academy elections.
   Without them the under-valuation thesis stays an idea with a failed proxy test.
3. **A launch measure a paper count cannot buy.** Section 4a's whole result is bounded by using "corresponding
   author on two papers" as independence. Faculty appointments, from a source such as a national academic
   register, would settle both the mentorship question and the capacity sign conflict, and no amount of
   OpenAlex data substitutes for them.
4. **An eligibility pass over the whole shortlist, not the rubric.** Section 4b's two useful findings - 8 of 40
   finalists unidentifiable, and 2 of the top 3 closed to this applicant in writing - both came from one page
   per lab and neither needed a judgement. Running that pass over all 370 would change which applications get
   written; running the seven-grade rubric over them would not, on the evidence of all 40.
5. **Duplicate-DOI collapse**, which would lower paper counts unevenly and may matter most for exactly the
   high-output profiles the integrity checks look at.

## 9. Reproducing it

```
python src/build_candidates.py        # bulk files, no API
python src/p2a_aggregates.py          # counts per PI
python src/p2_scores.py               # Q, T, PS, gap, screen        (offline)
python src/p2d_integrity.py           # integrity passes             (API, resumable)
python src/p2e3_cidre_empirical.py    # own-institution check        (offline)
python src/p2f_quality_robustness.py --shortlist
python src/p2i_solo.py                # individual researcher labels (offline)
python src/p6_backtest.py             # the validation               (offline)
python src/p9_shortlist.py && python src/p9b_access.py && python src/p9d_project_targets.py
python src/p4_adaptability.py         # shortlist only               (API)
python src/p5_perception.py           # Wikidata, outside the budget
python src/p7c_people_at_scale.py --arm validation   # 2011-15 labs, ~3 calls per PI
python src/p7c_people_at_scale.py --arm shortlist    # the 370
python src/p7d_mentorship_validation.py              # the M and C tests  (offline)
python src/p7e_finalists.py                          # the 40-finalist cut and the sheet  (offline)
python src/p7e_apply_reading.py                      # fold in the reader's notes  (offline)
python src/p7c_people_at_scale.py --arm handread     # the proxy on hand-read labs, ~40 calls
python src/p7f_handread_check.py                     # what the hand read bought  (offline)
python src/p7g_eligibility_scan.py --stage orcid      # researcher-declared URLs, 370 ORCID calls
python src/p7g_eligibility_scan.py --stage wikidata  # one SPARQL query per 80 labs
python src/p7g_eligibility_scan.py --stage handread  # add the pages P7b opened, for the rule test
python src/p7g_eligibility_scan.py --stage fetch     # lab pages, robots-respecting, 1.5 s apart
python src/p7g_eligibility_scan.py --stage classify  # verdict + the sentence it rests on  (offline)
python src/p7h_eligibility_report.py                 # coverage, rules against the eye  (offline)
python src/p9e_screener.py            # the local page
```

The OpenAlex budget is 10,000 calls a day and resets at 00:05 UTC; every API script is resumable and stops at
a 40-call reserve. Bulk data lives on `D:/lab-value-index-data`. `DATA_AUDIT.md` carries the numbered list of
every known defect, including the ones still open.
