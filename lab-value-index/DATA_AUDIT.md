# Data audit: where the Lab Value Index data can mislead (19-23 Nov 2026)

This audit checks the index's data against the data-acquisition guide (`lab_value_index_data_acquisition.md`, 19 Nov).
Each finding gives the evidence from our own data, what changed, and what is still open. All numbers are counts or
shares; no names. Code: `src/p2_scores.py`, `src/p2d_integrity.py`, `src/p7b_outcome_summary.py`.

## Summary

| # | Weakness | How big | Status |
|---|---|---|---|
| 1 | Labs with very few papers topped the shortlist | 93 of the top 300 had < 10 lab papers in 2021–25 | Fixed: evidence tiers |
| 2 | The proposed reputation floor would have cut good labs and missed the real problem | It would remove IISER Mohali, Kolkata, Bhopal and Tirupati; Saveetha sits at the 41st percentile | Dropped |
| 3 | Institution-wide citation schemes passed the citation guard | Saveetha PIs at gap percentiles 0.96 and 1.00 | Fixed: same-institution check, complete at 8,809 measured PIs |
| 4 | Output from a previous lab credited to the new one | 15% of the pool moved in 2021–25; 22% of the top 300 | Fixed where recounted |
| 5 | "PIs" who lead a sub-group inside a senior PI's lab | 141 of the top 2,000 checked (7.1%) | Flagged, now corrected for national authorship convention |
| 6 | Retracted papers ignored | 392 pool PIs have a retraction as corresponding author; 71 have two or more | Flagged |
| 7 | Corresponding-author metadata grows over time and varies by country | 67% of in-scope articles in 2012, 84% in 2022 | Documented |
| 8 | Alumni outcomes: survivorship, degree mix and source bias | Ranking by found-only mean vs lower bound: Spearman 0.45 | Fixed in the summary table |
| 9 | Anonymous alumni rows can still identify people | 88% are unique on (PI, role, destination) | Rule added |
| 10 | Backtest leakage and a survivor-only universe | Not yet measured | Open: design rule for P6 |
| 11 | Sub-group check was really measuring a Chinese authorship convention | 83% of Chinese PIs co-sign with a second corresponding author, against 27% in the US | Fixed: percentile within convention |
| 12 | Institution-level citation signal cannot separate a big institution from a scheme | Its 10 institutions are not single-field clusters, as first assumed | Watch only; CIDRE null model written, awaiting data |
| 13 | Affiliation history, used to detect PIs who moved, is itself error-prone | Published institution-level affiliation accuracy for OpenAlex is about 0.62-0.75 | Documented as an error bound |
| 14 | The quality pillar rests entirely on one indicator that is known to be classification-sensitive | Switching field classification can move a top-10% share by over 5 points | Test written (`p2f`), runs on the next budget |
| 15 | Mega-journal and special-issue publishing can inflate that indicator | MDPI and Hindawi had the highest measured impact inflation of any publisher in 2022 | Same test; our top 300 is the profile most exposed |
| 16 | OpenAlex's breadth comes with weaker metadata than Scopus or WoS | Documented trade-off; coverage differs by country, language and field | Documented as a limit of the universe |
| 17 | No flag has a measured sensitivity, and the one institution with an external verdict is mostly unmeasured | The check aimed at its reported mechanism has data for 2 of its 15 measured PIs | `p2h` written as a standing control; finishing the same-institution pass is now the priority |
| 18 | Corresponding authorship is a weaker leadership proxy than the index assumes | The corresponding author was the last author in only about a third of Scopus articles in 2020-21 | `p2f` now records the PI's own byline position |
| 19 | A PI whose main journal is effectively theirs can manufacture both pillars | Scanff et al.: median journal PPMP 2.9%, top 5% at 10.6%+, most prolific author on the board in 61% of outliers | `p2g` written: one grouped call per distinct main journal |
| 20 | Part of the score is group size rather than research strength | Cook et al.: group size correlates 0.43 with paper output, far more weakly with citations per year | `p2f` now counts distinct co-authors and authors per paper |
| 21 | The two citation indicators cannot both be ground truth | Community reports of OpenAlex FWCI 3.4 where 1.4 recomputes, and a non-standard percentile formula | Cross-check kept in `p2f`; neither treated as truth |
| 22 | Cloned and withdrawn journal records reach the graph | 300+ cloned journals catalogued by Retraction Watch; 67 hijacked journals entered Scopus since 2013 | `p2f` now counts papers with no venue or a withdrawn placeholder |
| 23 | Two of the six exclusion rules were measuring seniority and a date artefact, not manipulation | `flag_long_span` fired on 8.2% of the labelled study's elite control group and 0% of its 14 named universities | Split into a hard merged-record flag and a watch; separation went from 22% vs 16.5% to 22% vs 10.6% |
| 24 | `first_year` is contaminated by the Unix epoch, and career stage is assigned from it | 168 records start in exactly 1970 where 1969 holds 57 and 1971 holds 73 | 1970 read as missing; 100 PIs restaged out of the senior cohort |
| 25 | The corresponding-author proxy under-identifies women as lab heads | The gap between male and female first authors grows with country-level gender inequality | Documented as a directional bias on who enters the pool; gender not inferred |
| 26 | The universe is built from a topic model of modest accuracy | OpenAlex reports top-1 accuracy 0.53 on average, 0.73 for top-3 | Documented; authors are selected on topic counts over many works, which averages the noise |
| 27 | `is_retracted` flattens several kinds of Crossref update into one boolean | About 2,300 works were marked retracted when they had corrections or expressions of concern | Error direction is false positives, so one retraction stays a watch and only 2+ exclude |
| 28 | A wrong institution corrupts the gap score in the direction that produces a recommendation | Gingras: 82% of Saudi Arabia's highly cited researchers listed its institutions only as a secondary affiliation | The recount widened from movers to the whole screen; complete at 6,229 PIs (row 35) |
| 29 | Counting concurrent affiliations cannot detect that | 92% of the screen has 2+ affiliations in 2021-25 and 53% in 2+ countries; the list is byline-derived | Negative result, recorded so no flag is built on it |
| 30 | The same-institution pass ran last of the five checks | It is the only check p2h can score against the external label | `p2d` reordered to run it first |
| 31 | Our exclusion rate is far below a comparable commercial one | Clarivate excluded 23% of Highly Cited Researcher candidates at its qualitative stage in 2024, against our 8.3% | Documented: the screen is conservative by design, and clears no one |
| 32 | Preprint and published versions are separate works in OpenAlex | One study found duplicates were 14% of its initial work list | Mostly shut by filtering `type:article`; a normalised-DOI collapse is still not done |
| 33 | The CIDRE null model is mis-specified on a topical slice and runs backwards | Flags 59.2% of PIs; 11.9% of the labelled set against 31.0% of its elite control group | Kept out of the screen; `p2e` now warns ahead of its own numbers |
| 34 | Completing the two passes removed 592 PIs the rules always implied | Sub-group flags 141 -> 830, same-institution 90 -> 440 with full data | Screen 5,985 -> 5,393 |
| 35 | The current-lab recount is now complete, not queued | 6,229 PIs recounted; 1,288 scored on current-lab papers only, 2,730 outside the screen still carry previous-lab output | Done; the uncounted carry the label rather than a guess |
| 36 | The labelled-vs-control separation is weaker than partial data suggested | Any excluding flag 22.9% vs 13.1% (was 22.0% vs 10.6%); the screen admits 17.4% vs 38.1% | Restated as measured; the earlier figure was an artefact of which side had data |
| 37 | p2h cannot score eight of the checks, and more calls will not help | Sub-group and same-institution data for 19% of the labelled PIs, CIDRE for 17% | Structural: those institutions' staff are mostly outside our topic pool. Said in p2h's verdict |
| 38 | Group size does not drive the score | Spearman(distinct co-authors, gap) -0.21; with the quality terms 0.07 and 0.09; with paper count 0.71 | Measured and clean; the largest open risk to the construct is closed |
| 39 | 1.9% of the sample are individual researchers, not labs | Corresponding and first author on 70%+ of papers; 20 median co-authors against 72; 16 of the 18 in the top group | Open: the screener should name them rather than call them labs |
| 40 | Journal capture does not occur in this slice | Median journal PPMP 0.008 against the 0.029 Scanff et al. report; the capture flag fires on 0 of 942 PIs | Negative result; the check stays in the chain |
| 41 | Heavy publishing in watch-list venues is rare here and unrelated to quality | 4 of 942 PIs (0.4%) at 30%+; correlation with the share of top-10% papers 0.02 | Negative result; watch kept, no score correction |
| 42 | The trajectory term predicts future quality worse than nothing | Sweeping w(T) at the 2020 formation date is monotone down: IC +0.541 at w=0, +0.487 at w=0.4, +0.224 at w=1 | Weight cut 0.4 -> 0.1 and the pool rescored (section 28) |
| 43 | The index barely beats its own simplest input | Past quality alone IC 0.543 against FS 0.487 and Q 0.541; Q adds +0.056 beyond it | Stated. The index earns its keep on the margin, not the headline |
| 44 | The valuation gap does not predict re-rating | gap_2020 against 2021-25 citation acceleration, rho +0.048, spread +0.071 | Open: the under-valuation thesis is unvalidated until O2 uses real re-rating events |
| 45 | The score predicts small labs much worse than large ones | IC by size quartile 0.306, 0.429, 0.484, 0.618 | Open, and it points the wrong way: the shortlist favours small labs |
| 46 | A proportional-to-size null for own-institution citations is wrong in kind | p2e2, with real 2015-25 institution output: 67.0% flagged, median expectation 0.8, 56.5% under 1 | Abandoned. Own-institution shares are percent-scale; any size null predicts sub-percent |
| 47 | An empirical baseline works where both generative nulls failed | p2e3 flags 4.4%, and runs 2 of 27 labelled against 0 of 46 control (Fisher p 0.13) | Adopted as the replacement; direction right, power almost nil |
| 48 | Detected multi-PI units look better than their peers, but only just | Median member FS percentile 0.929 inside a unit against 0.866 for other p2c-covered PIs | Stated with the right comparison group; against the whole pool it is selection |
| 49 | Adaptability is unrelated to the index's own ranking | Spearman(A, gap percentile) +0.003 on 370 shortlisted labs | Kept as a label, not folded into FS: it measures something else |
| 50 | 41% of shortlisted labs have drift their new topics' citations do not credit | 153 of 370 credited; 37 labelled fad-chasers | Reported per lab in the screener |
| 51 | Public-record fame covers 14% of the shortlist | 44 of 370 with a Wikidata award, 30 with an English Wikipedia article | PS honours term rejected: it would move the gap by a median 0.19 percentile on that coverage |

## Effect on the shortlist

Re-scored with every change and every pass complete (same base rules as before: FS in the top 25% of stage, citation
guard clean):
- **Main screen:** 5,393 PIs (5,985 before the passes completed, 8,781 before the integrity checks), plus 1,868 on
  the early-signal list. 293 of the top 300 have had every check.
- **New top 300:**
  - Median of 19 current-lab papers in 2021-25.
  - 89 are at institutions in the bottom 10% for reputation. Some low reputation is expected, because finding
    under-valued labs is the point.
  - 36 are scored on current-lab papers only, after the recount.
  - 25 carry one retraction (shown, not excluded).
  - 13 are on the sub-group watch and 17 are co-led units.
  - By country: CN 195, IN 13, US 9, EG 6, TR 5, JP 5. The concentration is discussed in section 11.
- **India:** 140 PIs pass, 33 of them at IISc, IITs or IISERs, plus 71 on the early-signal list.

## 1. Paper minimum → evidence tiers

**Problem.** The gap (FS − PS) rewards labs whose quality is high but whose fame is low. With few papers, quality is
mostly luck: two highly cited papers out of seven look exceptional. In the old screen, 93 of the top 300 by gap had
fewer than 10 corresponding-author papers in 2021–25. The median gap fell steadily with output (6–10 papers: 1.04;
over 40: 0.60), mostly because PS (which includes h-index) grows with size.

**Change.** Each PI now has an evidence tier, following the guide's rule that a lab with sparse data must not look
equivalent to a measured one (section 7):
- **measured**: at least 10 corresponding-author articles at the current lab in 2021–25. Only these enter the screen.
- **thin**: 6–9. Kept on a separate early-signal list (`screen_early`), labelled insufficient evidence, never ranked
  against measured labs. Young labs are not thrown away, which matters for spotting rising groups.

A hard cut at 10 for every stage was considered. It would remove 46% of screened new-stage PIs, so the separate list
is the better trade.

## 2. Reputation floor: rejected

**Problem it was meant to solve.** 141 of the old top 300 were at institutions in the bottom 10% for reputation.

**Why it was dropped.**
- The reputation measure is driven by size for institutions outside the University Value Index (an h-index mapped to
  the UVI scale). Small, selective institutes score low: IISER Berhampur 0.01, Tirupati 0.05, Mohali 0.11, Thiruvananthapuram 0.15,
  Bhopal 0.17, Kolkata 0.19. A bottom-20% floor would remove them, and they are good places for an Indian BS thesis.
- It would not have caught the case that prompted it: Saveetha University is at the 41st percentile.
- Low perception is what "under-valued" means. Resources and access belong in the role scores (pillar R), not in a filter.

Reputation stays visible as a column. 126 Indian PIs in the screen are at bottom-20% institutions; they stay in.

## 3. Same-institution citation check

**Problem.** The citation guard looks at the five most frequent outside citers. A scheme where many colleagues at one
institution cite each other spreads citations thinly across many authors, so it passes. Two Saveetha PIs passed with
top-5 concentration of 4% and 10%.

**Check.** For the works citing each PI's 100 most-cited 2021–25 papers (the same set as the citation guard), count
the citing works with an author at the PI's institution, minus the PI's own self-citations (colleague share). Big
institutions cite themselves more, so each PI is compared with PIs at institutions of similar size (deciles of
institution output). Flag: top 5% within the size decile and a colleague share of at least 5%. Watch: top 10% and at
least 4%. An institution is flagged when it has at least three measured PIs whose median sits in the top 20% of their decile.

**Result (1,671 PIs, the top of the pool by gap).** The median colleague share is 1.7% and the 95th
percentile is 7%. 90 PIs are flagged (50 in China, 14 in India, 7 in Egypt, 4 in Pakistan) and 77 are on watch. The
Saveetha PI at gap percentile 1.00 has a colleague share of 7.5% (98th percentile of its size decile) and is now
flagged. The other measured Saveetha PI (1.4%) passes, so the check separates PIs rather than condemning an institution.

**A confound found on the way, and a corrected explanation.** The institution-level rule picked out ten
institutions, among them Sichuan University, Harbin Institute of Technology and Shanghai University. The first guess
was that these are single-field clusters, where colleagues cite each other for good reason. **That explanation does not
survive checking.** The 15 measured PIs at the top-ranked such institution span nine different subfields, and the
median colleague share by subfield runs only 1.2% to 2.3% against their 5% to 10%. So it is not one field citing
itself.

What remains is that a size decile cannot say how much self-citation by an institution is normal, because it ignores
field entirely. The proper test is a null model, and the bibliometrics literature has one: CIDRE (Kojaku, Livan and
Masuda, *Sci. Rep.* 2021, doi:10.1038/s41598-021-93572-3), built for journals that exchange citations. It fits a
degree-corrected stochastic block model,

    expected weight from i to j = (out-strength of i) x (in-strength of j) x (block-to-block edges) / (block strengths),

treats the observed count as Poisson around that mean, clips the mean at 1 so single citations cannot look excessive,
and keeps only edges surviving Benjamini-Hochberg at alpha = 0.01. On 48,821 journals it recovered more than half of
the journals that Journal Citation Reports suspended, in the suspension year or earlier. Its authors are explicit that
flagged groups are candidates, not proof.

`src/p2e_cidre.py` adapts it to our bipartite case, citing institution to cited PI, with the PI's OpenAlex subfield as
the block, so the expected count becomes the institution's appetite for citing that field times the PI's share of that
field's citations. Only the own-institution edge is tested, one test per PI, and the institution's appetite is computed
with the PI's own citations removed so nobody inflates their own baseline. It needs no further API calls, but it does
need the full citing-institution vectors, which the check only began storing on 19 November, so it currently covers 0
of the 1,671 measured PIs and runs when the overnight pass has refilled them. Until then the institution-level signal
stays a watch, not an exclusion.

## 4. PIs who moved: output credited to the wrong lab

**Problem (guide 8.1).** Universe counts are career counts. A PI who started a lab in 2022 after a postdoc in a famous
group gets the postdoc papers counted as their lab's 2021–25 output, while PS uses the new, less famous institution,
so the gap is inflated.

**Evidence.** From the affiliation history in the bulk author file: 1,273 of 8,781 pool PIs (14.5%) first appear at
their current institution in 2021 or later after at least two years elsewhere in 2016–22 (29% of new-stage PIs).
They are over-represented at the top: 66 of the top 300 by gap. Their median gap was 1.11 against 0.88 for those who
did not move. In the first test case, only 22 of 44 corresponding-author papers carried the current institution.

**Change.** For moved PIs, one call recounts 2021–25 corresponding-author articles and top-10% articles that carry
the current institution, and quality (Q) uses those counts. Trajectory (T) stays on career counts, because it describes the
person and a part-window count would penalise moving. Each PI has an `attribution` label:
career = current lab, current lab only (moved), or includes previous lab (moved, not recounted). Result: 368 moved PIs near the top were recounted. The median moved PI had 77% of their 2021–25
papers at the current institution, and 178 fell below 10 current-lab papers, leaving the main screen. The remaining 3,650 moved PIs
further down the pool are labelled "includes previous lab" until the recount reaches them.

## 5. Sub-groups inside someone else's lab

**Problem (guide, Phase 1).** Being a corresponding author on six papers does not prove someone runs an independent group. By hand we
found three such cases among the pilot labs (group leaders inside a larger group at SJTU, ETH Zurich and NTU).

**Check.** On the PI's 2021–25 corresponding-author articles: the most frequent other corresponding author, how
many of the PI's papers they co-sign, and that person's h-index. Calibration on hand-checked PIs:

| Hand-checked PI | Known status | Top co-signer's share | Co-signer h-index minus PI's |
|---|---|---|---|
| A (NTU) | independent | 11% | −7 |
| B (Xiamen) | independent | 17% | −8 |
| C (ETH Zurich) | sub-group | 30% | +26 |
| D (NTU) | sub-group | 46% | +48 |

A 50% rule caught neither known case. The flag is now a share of at least 30% with a co-signer at least 20 h-index points
higher, which drops the PI from the screen. A watch band (10–19 points higher) keeps them in. "Co-led" (similar
seniority, at least 50%) marks multi-PI units for PLAN section 8. Four labelled cases is a thin calibration. A
last-author check (is the senior person last author on the PI's papers?) would sharpen it at no extra call cost the
next time the paper lists are fetched.

**The convention problem, and the fix.** The first run flagged 249 of the 2,000 checked (12.5%), but the rate was
15.4% for Chinese PIs against 1.8% for US ones. That gap is not dependence, it is authorship convention. Hu, Cai and
Tian (*Scientometrics* 2025, doi:10.1007/s11192-025-05462-4) studied 1.75 million papers and found multiple
corresponding authorship unusually common in China, well above global levels, mostly within a single institution, and
driven by how researchers are evaluated; they also find that productive authors sit in the last position and
increasingly hold corresponding authorship as a marker of seniority. Our own pool shows the same thing: the median
share of a PI's papers carrying a second corresponding author is **83% in China, 69% in South Korea, 42% in Iran, 30%
in India and 27% in the United States**.

So each PI is now compared with PIs under the same convention: the percentile of partner share within their own
country where it has at least 40 measured PIs, and within a pooled small-country distribution otherwise. The flag is
the top 20% for that convention plus a senior partner (h-index at least 20 higher). On the four hand-checked cases
this puts the two sub-group leads at the 79th and 91st percentile of the small-country pool and the two independent
PIs at the 40th and 56th, which is what sets the cut at 0.80.

**Result after the correction.** 141 flagged (7.1%), 72 on watch, 140 co-led. Flag rates by country are now 9.1% (US),
7.3% (China), 5.9% (India), 4.0% (Iran) and 2.6% (South Korea), so the measure no longer tracks the convention. By
career stage the rate is 15.3% for new PIs and 3.6% for established ones, which is the pattern to expect: a new PI is
more likely to still be publishing with a former advisor. That is a real signal about independence, not a bias, and it
is a flag for review rather than a judgement. Without the partner's institution we still cannot separate a sub-group
inside one lab from continued reliance on a mentor elsewhere; both mean less independence than the paper count
suggests.

## 6. Retractions

OpenAlex `is_retracted` for every pool PI (89 calls): 1,303 of 8,781 have a retracted paper as any author, 392 (4.5%) as
corresponding author, 71 with two or more, 26 with three or more. By country, a corresponding-author retraction is
most common for Iran (15%), India (7%) and China (5%), against 2% for Germany and the US. Retracted papers peak in
publication year 2022 (the 2023 mass retractions of special-issue papers).

Rule: one corresponding-author retraction is shown as a flag for review. A retraction is not a finding of misconduct and can
be an honest correction. Two or more drop the PI from the screen. The reason for each retraction (Retraction Watch
via Crossref) should be read by hand for any finalist.

## 7. Corresponding-author metadata coverage

Every PI count rests on OpenAlex knowing who the corresponding author is. Random samples of 200 in-scope articles:

| Year | 2012 | 2015 | 2018 | 2020 | 2022 | 2024 |
|---|---|---|---|---|---|---|
| Articles with corresponding-author metadata | 67% | 68% | 73% | 80% | 84% | 82% |

- The big publishers (Elsevier, ACS, RSC, Wiley, Springer) are 90–100% covered in every year. The gap is in articles
  with no publisher record (repositories, small journals), which have about 30% coverage and are a shrinking share.
  Labs that publish in small or national journals are undercounted.
- By country, for articles with a known affiliation: China 90% (2017) → 94% (2023); Germany 88 → 90%; India 84 → 86%;
  US 80 → 88%; Iran 76 → 88%; Egypt 84 → 90%.
- Effects. (a) Growth (T) is inflated where coverage rose: Iran by about 0.09 on the log growth scale relative to the
  average, the US by about 0.04, India deflated by about 0.04. Small against the spread of growth, and each figure has a
  sampling error of about ±3 points, so no correction is applied. (b) Career stage uses older corresponding-author counts,
  so missing old metadata puts some long-running PIs in an earlier stage: 1,400 PIs in the new or early stage have a
  first paper before 2006 and an h-index of at least 35. None is in the top 300. Their high h-index raises their PS
  too, so the gap is not distorted.

**How much to trust the affiliation history itself.** The moved-PI check in section 4 rests on OpenAlex's
affiliation years. An independent evaluation of career transitions puts author-weighted affiliation accuracy at about
0.62 for OpenAlex at the institution level against about 0.70 for Scopus (and 0.75 against 0.86 at country level), and
treats implausible career timelines as a symptom of name disambiguation errors. OpenAlex reports its own
corresponding-author precision at 0.92 after an algorithm overhaul, and its affiliation parser at about 0.93 precision
on the AffilGood benchmark, but those are self-reported. Taken together: expect of order one in three of the "moved in
2021-25" labels to be wrong at the institution level, which is why the recount changes the score rather than the label
driving an exclusion, and why 99% of our pool having an ORCID matters.

## 8. Alumni outcomes

From the 1,482 anonymous rows (62 PIs with rows):
- **Survivorship (guide 8.4).** The lab score averaged only the alumni whose destination was found. Ranking labs by
  that average against a lower bound (unfound = 0 points) gives Spearman 0.45, so the order mostly reflects how many
  people are missing. 14 labs have under half their alumni placed.
- **Degree level.** Undergraduates and interns average 3.0 points and are unfound 72% of the time; postdocs 3.9 and 19%.
  A lab that lists its undergraduates looked worse than one listing only PhDs.
- **Source.** Placed alumni found by the OpenAlex trainee method are 95% academic, because it only sees people who keep
  publishing. Lab pages give 59% academic and LinkedIn 31%. A lab's academia/industry split partly reflects which
  source was used: 27 of 62 labs' placed alumni come mostly from OpenAlex.

**Change.** `p7b_outcome_summary.py` writes `p7_lab_outcomes.csv`: one row per PI and degree tier with listed, found,
coverage, found-only mean, lower and upper bounds, academia share, source mix, and a plain-language note (18 labs "ok";
the rest "use the bounds", "mostly OpenAlex: academia share overstated", "mostly LinkedIn" or "small cohort"). The
Academia/Industry/Balanced track scores (PLAN 15) must use this table, compare like degree levels only, and treat
OpenAlex-only labs' academia share as an upper bound.

## 9. Re-identification risk in the anonymous rows

88% of placed alumni rows are unique on (PI, role, destination), and 94% once the leaving year is added. Anyone who
knows the lab could identify most rows. That is acceptable only because the rows stay on the D: drive, outside the
repository, for private use. Rule (guide section 9): any view that leaves this machine shows category counts for a lab;
destination organisations only for cohorts of at least 5, never with years or position titles.

## 10. The backtest (P6): a concrete design, because the current data cannot support one

This was the vaguest open item, so the literature round was used to make it specific. Three problems, each with a fix.

**Problem 1: the universe only contains survivors.** Membership requires at least 6 corresponding-author papers in
2021-25. A backtest from a 2015 cut-off would therefore include only labs still active in 2021-25, so labs that
collapsed are missing and the index's apparent skill is inflated. **Fix:** rebuild the universe from each cut-off's own
data, keeping every lab that met the rule *then*, and let it fail afterwards.

**Problem 2: the future leaks in through citations.** Top-10% flags are computed from citations counted to 2026. At a
2015 cut-off they must come from citations counted to 2015 only, which OpenAlex supports through `counts_by_year`.
Institution reputation, merged author identities and affiliation histories are all 2026 snapshots with no past
equivalent, so where none exists the variable is dropped at that cut-off rather than back-filled. The standard in this
literature is to use only information available at publication time, and a known failure mode is using a citation
count or impact factor "at the time of data download" as a predictor.

**Problem 3: what counts as success, and how long to wait.** Two findings shape this.
- *Define success strictly.* Prediction of future performance gets markedly better when the target is a strict band
  such as the top 10%, rather than a continuous score. So the backtest target is binary: did the lab enter the top 10%
  of its stage-and-field peer group over the following five years?
- *Do not use early citations as the outcome.* Predicting long-term citations from short-term counts performs poorly,
  in one study worse than just using the short-term count as the estimate. Citation windows differ by field and the
  observation date alone can reorder institutional rankings. So the outcome window is at least five years after the
  cut-off, and the outcome is built from top-10% paper counts rather than raw citations.

**And a fourth point, about what the backtest is for.** Correlation between past and future is not the thing that
matters for this project. The index is used to make one decision at a time: write to this lab or not. The literature
on using early-career metrics in decisions makes the same argument, that one needs the costs and benefits of errors in
a specific decision, not only the strength of an association. So P6 reports a decision-analytic view as well as
information coefficients: at the shortlist size actually used, how many of the labs picked turn out well, and how many
good labs are missed. A false positive costs an email and a disappointing summer; a false negative costs an
opportunity. Those are not symmetric, and the report should say so.

**What is already honest about the design.** Quality (Q) uses shares of top-10% papers, which are rate-like rather
than cumulative, and trajectory (T) is built from changes between windows. One framework paper argues directly that
cumulative indicators are poor for practically relevant prediction and that time-series measures do better. The one
cumulative measure in the index, the h-index, sits in perception (PS) and never in the fundamentals, which the
mentorship evidence in section 11 independently supports.

## 11. What the literature already settles, and what it does not

Checked on 19 November against the bibliometrics literature, to avoid inventing thresholds we could borrow.

**Thresholds we can cite rather than guess.**
- *Hyperprolific authors.* Our cut of more than 72 papers in a calendar year is Ioannidis, Klavans and Boyack's
  definition (*Nature* 2018, doi:10.1038/d41586-018-06185-8; formalised with Baas in *PLoS Biol.* 2019), about one
  paper every five days. They are careful that it is not evidence of wrongdoing and that it is routine in large physics
  collaborations, which matches our treatment of it as a flag. Recent work also uses a stricter 40 a year, now added as
  a watch (2,131 PIs) rather than an exclusion. In a survey of such authors, 19 of 27 respondents conceded they had not
  met at least one authorship criterion more than a quarter of the time.
- *Self-citation.* A 2025 study across fields reports an average self-citation share of 13.1% with significant
  variation by field and country, which supports comparing each PI with a peer group rather than to a fixed cut, as our
  within-decile guard does. A 2025 preprint on self-citation-adjusted indices makes the same point: field-normalised
  citation metrics typically do not address self-citation bias at all.
- *Citation cartels.* CIDRE, described in section 3, is the method to copy, and the field has no ground-truth dataset,
  so every published method validates against sanctions lists and still calls its output candidates.

**What the literature says about mentorship, which is the pillar we cannot measure at scale.**
- *First-author output is the validated signal.* In an EMBL postdoc cohort (Lu et al., *eLife* 2023), a postdoc with
  one first-author publication was 3.2 times more likely to be found in a PI position than one with none. Models
  predicting who becomes a PI, built on more than 25,000 scientists, rank first-author publication counts among the
  strongest predictors, while middle-author publications carry much less. This supports the plan's pillar M measure
  (trainee first-author papers per trainee-year) over anything based on the PI's own output.
- *The PI's fame does not predict trainee outcomes.* In an institutional postdoctoral training study, the strongest
  predictor of a trainee later holding their own grant was the trainee winning an individual fellowship, while the
  mentor's funding, publication rate and h-index had **no significant effect**. That is a direct argument for keeping
  perception (PS) out of the fundamentals score, which the plan already does, and against the intuition that a famous
  lab mentors better. Worth adding to the outcome measure: whether alumni won fellowships of their own.
- *No validated composite exists.* The one high-profile attempt to measure informal mentorship quality from
  co-authorship networks (*Nat. Commun.* 2020) has been retracted. A survey of graduate and postdoctoral researchers
  concludes that the quality and frequency of mentorship in individual labs remains difficult to quantify. The gm-index
  exists but is proposed on computer-science data and is not validated for our fields. **Conclusion: the plan is right
  that supervision quality needs direct evidence from students, and no bibliometric proxy should be dressed up as a
  measurement of it.**

**Authorship convention, which we were getting wrong.** See section 5. The relevant literature is Hu, Cai and Tian
(*Scientometrics* 2025) on multiple corresponding authorship in China, plus cross-country work showing that China,
Taiwan and Indonesia place corresponding authors last or in the middle far more often than the first-author convention
common in the US. Sources disagree about India, so we rely on our own measured rate (30%) rather than a published
cluster.

## 12. Is the quality pillar measuring quality, the field classification, or the choice of venue?

Quality (Q) is 50% share of top-10% papers, 30% their log count and 20% the share of top-1% papers, all from one
OpenAlex field: `citation_normalized_percentile`. That is the single biggest dependency in the index, and it has not
been tested. Two published problems make testing it necessary rather than cautious.

**The indicator is classification-sensitive.** The share-of-top-10% measure is more sensitive to the choice of field
classification than mean-normalised scores are, and switching classification can move a group's value by more than
five percentage points; field normalisation is also least accurate at low aggregation levels, which is exactly where a
single lab sits. Ties at the threshold mean no implementation can cut at exactly 10%, so different sources disagree.
One review notes the indicator ignores career length and so disadvantages younger researchers, which we handle by
ranking within career stage.

**Venue can inflate it.** Hanson et al. (*Quant. Sci. Stud.* 2024, doi:10.1162/qss_a_00327) measured "impact
inflation" by publisher and found MDPI and Hindawi significantly above all others in 2022, attributing MDPI's mainly
to within-journal self-citation that spiked across nearly all its journals, with most of its output appearing in
special issues (reported between 65% and about 90% of articles). Independent commentary describes paper mills moving
into special issues at indexed journals. Our top 300 by gap is dominated by mid-tier institutions in China and South
Asia, which is the profile most exposed to this, so the question is not rhetorical.

**The test (`src/p2f_quality_robustness.py`, one call per PI).** For the top 400 of the screen by gap and 400 controls
drawn from the middle of the screen, it fetches every 2021-25 corresponding-author article with its FWCI, its
top-10% flag and its publisher, and reports:
1. *Pipeline cross-check.* Recomputed top-10% counts against the counts the index already uses. A mismatch would
   matter more than either question above. On the first PI tested the counts agreed exactly: 44 papers, 25 top-10%.
2. *Indicator robustness.* Spearman correlation between the share of top-10% papers and the share with FWCI at or
   above 2, and the overlap of the top quartile under each. If the two disagree, Q is a statement about OpenAlex's
   field classification as much as about the lab.
3. *Venue.* Each PI's share of papers in MDPI, Hindawi and Frontiers, compared between the top group and the controls,
   and the correlation of that share with the top-10% share and with median FWCI. If the top group publishes far more
   in those venues, part of the valuation gap is venue choice.

It runs on the next daily budget, after the integrity checks, from `run_p2d_until_done.py`.

## 13. What the universe itself misses

OpenAlex is the backbone, so its coverage decides who can be scored at all. The 2024-25 comparisons with Scopus and
Web of Science agree on the shape of the trade-off: OpenAlex is broader and far more linguistically balanced, but its
metadata is less reliable, and the breadth that brings in more preprints and data journals costs accuracy in document
type and language. Coverage is uneven in ways that matter for a search that deliberately includes Indian labs: Africa
is proportionally about as under-represented in OpenAlex as in Scopus, and some emerging countries are proportionally
*less* represented in OpenAlex than in Web of Science or Scopus, even though regional coverage is generally better.

Practical consequences, none fixable from here:
- A lab publishing mainly in national or non-English venues is under-counted, and our corresponding-author coverage
  audit (section 7) found the same gap concentrated in articles with no publisher record.
- The index should be read as a ranking of labs visible in OpenAlex's English-language core, not of all labs.
- Any country comparison in the output carries this bias, so country breakdowns are reported as descriptions of our
  sample, never as statements about national research systems.

## 14. The flags have no measured sensitivity, and the one case with a verdict is mostly unmeasured

Every check in P2 was built from a published method and tuned on our own distributions. None had been tested against a
case where someone else has already reached a conclusion, so "141 PIs flagged" was a number without units.

There is one usable label. In 2023 Science and Retraction Watch reported that Saveetha Institute of Medical and
Technical Sciences inflated its citation score through extreme self-citation, with undergraduate papers central to the
scheme; the institute disputed the finding, while Elsevier and Clarivate said they were examining its citation
patterns. Retraction Watch returned to it in February 2025, and a January 2025 Quantitative Science Studies study
named it among institutions with questionable authorship practices. The pool holds 30 of its PIs, 24 of them scored as
PI and 15 with measured evidence.

What the checks say, from `src/p2h_positive_control.py`:

| | Saveetha, measured PIs | rest of the pool | data available for |
|---|---|---|---|
| any hard flag | 20% | 10.1% | varies by check |
| `prolific_watch` (40+ papers in a year) | 26.7% | 7.7% | 100% |
| `flag_cite_ring` | 6.7%, 1 of the 5 with data | 3.5% | 33% |
| `flag_inst_cite` | 6.7%, 1 of the 2 with data | 0.4% | 13% |
| passes the measured screen | 3 of 15, 20% | 29% | - |

Three things follow, and only the first is reassuring.

**The author-level citation guard structurally cannot see this scheme.** Saveetha's PIs sit *below* the pool median on
both of its inputs: self-citation 2.4% against 3.2%, citing-author concentration 5.7% against 9.8%. That is consistent
with the reported mechanism, which is faculty cited by their own students' separate papers. That is an
institution-level pattern, so the author-level guard is the wrong instrument and its silence here is not a failure.

**The right instrument has almost no data.** `flag_inst_cite` ran for 2 of the 15 and fired on 1 of those 2. Pool-wide
it has data for 1,581 of 20,455 measured PIs, under 8%. The CIDRE null model, aimed at the same question, has none at
all yet. So the positive control cannot be scored, and a 0% rate on a check with 13% coverage is missing data, not a
clean bill of health. This reorders the remaining work: the same-institution pass is no longer one check among five,
it is the only one with any external ground truth, so it finishes first.

**What is keeping them out is mostly not the integrity flags.** Of the 15 measured, 3 are flagged; the rest fail the
fundamental-strength floor that the screen applies before any flag is consulted. The screen works here, but it works
through the strength requirement, not through fraud detection.

For specificity the same flags were run over institutions with no such public finding: IISc passes 2 of 42 measured
PIs (5%), IIT Bombay 2 of 18 (11%), ETH Zurich 7 of 25 (28%), Zhejiang University 149 of 284 (52%). `flag_cite_ring`
fires on 8% at ETH Zurich against 6.7% at the labelled institution, so that flag is not separating them either. One
labelled institution is a sample of one; this is a floor on what the checks can be said to do, not a validation.

## 15. Corresponding authorship is a weaker leadership proxy than the index assumes

The index treats a corresponding-author paper as a paper the PI led. The literature is less comfortable with that.
Mattsson and colleagues surveyed group leaders across seven fields and eleven locations and found that leaders listed
first usually do correspond, while for leaders listed last the share who correspond varies considerably by field and
by country (Scientometrics 2013, doi:10.1007/s11192-013-1083-8). Across Scopus, the corresponding author was the last
author in only about a third of 2020-21 articles, and the convention has moved: the share of papers where the
corresponding author is also the first author has fallen from 88% to 46% while last-author correspondence has
quadrupled. A supervisor may sign last while a student corresponds, which puts trainees into a pool of PIs.

The country-stratified sub-group check (section 5) already handles one half of this, the multiple-corresponding-author
convention. The other half is position, which costs nothing to measure: `p2f` now reads `authorships` from works it
was already paging through and records where the PI sits in their own byline. The report groups PIs who are
corresponding *and* first author on 70% or more of their papers and compares their top-10% share and co-author count
against the rest, because that profile is an individual researcher or a self-submitting postdoc rather than a group
head. This is a diagnostic, not a flag: being an individual researcher is not misconduct, it is a different thing from
what the index claims to rank.

## 16. Journal capture: the PI side of a measure that exists at journal level

Scanff, Naudet and colleagues measured the Percentage of Papers by the Most Prolific author for 5,468 biomedical
journals over 2015-2019 (PLOS Biology 2021, doi:10.1371/journal.pbio.3001133). The median was 2.9% and the top 5% of
journals reached 10.6% or more. In their outlier sample the most prolific author sat on the editorial board in 61% of
the journals that published board lists, a quarter of them as editor-in-chief, and papers by prolific authors appeared
markedly faster.

The index is exposed from the other side. A PI publishing most of their work in a journal they effectively control
accumulates top-10% papers inside a citation pool they help set, and both pillars then measure position rather than
research. Neither the size-decile check nor CIDRE can see it: both look at citing institutions.

`src/p2g_venue_capture.py` asks one question of each sampled PI's most-used journal, in one grouped call: how many
articles did it publish in 2021-25, and how many did its most prolific author write. `p2f` already counted the PI's
own corresponding-author papers there. Two choices make it conservative. Our PI's share counts only corresponding
authorship while the journal's PPMP counts any position, so a PI's share is understated against the threshold it is
compared with; and the window is 2021-25 rather than five settled years. Journals under 100 articles in the window are
reported separately rather than flagged, which answers the main criticism of the original measure, that small journals
reach a high PPMP easily. The flag needs all three of: the PI holding 10.6% or more of a journal, that journal having
100 or more articles, and that journal carrying 20% or more of the PI's own output. Smoke test on Biomacromolecules:
2,569 articles in the window, most prolific author 14, PPMP 0.54%, comfortably under Scanff's median.

No author outside our own pool is recorded; another journal's top author appears only as a count.

## 17. How much of the score is group size?

Cook, Grange and Eyre-Walker measured about 400 UK biology PIs and found group size correlated 0.43 with five-year
paper output but much more weakly with citations per year and with journal impact factor, with diminishing returns per
member (PeerJ 2015, doi:10.7717/peerj.989). Whether those diminishing returns are a real diseconomy of scale or just
the PI's outsized contribution is unsettled; the preprint and the published version of that same paper disagree on it.

This matters because Q is 30% log count of top-10% papers, which is size-sensitive, and T is career counts. The other
70% of Q is share-based and so roughly size-neutral, which is the right default on this evidence: size tracks volume
much more than it tracks impact. `p2f` now counts distinct co-authors over 2021-25 and authors per paper as a crude
size proxy, and reports the Spearman of co-author count against the valuation gap, the top-10% share, median FWCI and
paper count.

Written before the data arrives: co-author count will correlate strongly with paper count, weakly with the top-10%
share, and weakly with the gap. If instead it correlates with the gap as strongly as it does with paper count, then a
large part of the ranking is lab size and the 30% count term has to come down.

## 18. Two measurement limits that bound every number above

**Neither citation indicator is ground truth.** An OpenAlex community thread reports being unable to reconstruct FWCI,
with one work at 3.4 where 1.4 recomputes, two works with one citation each landing at different percentiles, and a
percentile formula that appears to be (rank - 1) / (max_rank + 1) rather than rank / N. OpenAlex's own documentation
explains that its broader corpus lowers expected citations and so raises FWCI relative to commercial tools, and a user
reports a steady ratio of about 1.5-1.7 against SciVal. Thelwall and Jiang found OpenAlex citation counts better than
Scopus's and the database suitable for most fields, while also finding that the major citation-based indicators behave
counterintuitively against expert quality judgements (JASIST 2025, arXiv:2502.18427). The honest position is that
`p2f`'s cross-check of the top-10% share against FWCI tests agreement between two imperfect instruments; it cannot
tell us which is right, only whether the ranking survives the choice.

**Cloned and withdrawn journal records are in the graph.** Retraction Watch catalogues over 300 cloned journals, 67
hijacked journals entered Scopus since 2013 with 33 of those indexing unauthorised content, and OpenAlex community
reports describe a "Deleted Journal" placeholder absorbing works from withdrawn sources and one article appearing
under three DOIs. `p2f` now counts, per PI, papers with no venue record at all and papers sitting on that placeholder,
so contamination shows up as a number instead of an assumption.

**Prediction of individual careers is weaker than any of this.** Penner, Petersen, Pan and Fortunato showed that
h-index forecasting models get their apparent accuracy from pooling career ages, and are generally poor for
early-career scientists, with cumulative measures inflating R-squared; they recommend rank-based evaluation instead
(arXiv:1304.0627, Sci. Rep. 2013). That lands directly on section 10: the backtest must be scored by rank measures,
Spearman and precision at k, never R-squared, and must not pool career stages. It is also a reason to keep the index
as a screening tool over labs rather than a forecast about people.

**And the premise needs restating.** The gap score contrasts measured output with institutional standing, which
assumes standing is partly unearned. The causal evidence for prestige inflating *citations* is mixed: experiments show
that citation counts shift how favourably a paper is perceived, journal-ranking designs find a causal effect of
ranking on citations, but institution-level findings are contested and shrink once quality and topic appropriateness
are controlled. The prestige effect that *is* well measured is in hiring: Clauset, Arbesman and Larremore found
faculty hiring networks with Gini coefficients of 0.62-0.76 for faculty production, far above the 0.45 of US income,
with doctoral prestige predicting placement better than US News rankings (Sci. Adv. 2015); Wapman and colleagues
extended this to all US PhD-granting universities (Nature 2022). So the gap should be described as output above what
an institution's standing would predict, which is what it measures, and not as a claim that citations at elite places
are inflated.

## 19. The flags against fourteen labelled institutions, and two flags that were measuring the wrong thing

Section 14 could only use one institution. Meho and Akl supply fourteen. Using SciVal, Scopus and Web of Science over
2019-2023 they looked for universities whose article output grew by more than 100% against a global average of 20%,
and among those, the ones whose first-authorship rate also fell by more than 15 percentage points. Fourteen met both
conditions; across them, authors publishing 40 or more articles a year rose from 23 in 2019 to 177 in 2023. They
name four universities as their own control group, read the first-authorship collapse as a possible sign of
questionable authorship and affiliation practices, and frame the work as a starting point for discussion rather than
a verdict ("Using bibliometrics to detect questionable authorship and affiliation practices and their impact on
global research metrics: A case study of 14 universities", *Quantitative Science Studies* 2025,
doi:10.1162/qss_a_00339; Retraction Watch covered it on 10 January 2025 and reports that none of the fourteen
responded to a request for comment).

This is an institution-level label from an outside study, used to calibrate our checks. It is not a finding about any
individual at any of those institutions, and `src/p2h_positive_control.py` says so in its output header. Our pool
holds only the PIs these institutions have in our topics: 109 with measured evidence across 13 of the 14, against 85
across all 4 of the control group. Small sets, and not a sample of the institutions as a whole.

| check | labelled, 109 PIs | control, 85 PIs | rest of pool | coverage, labelled / control |
|---|---|---|---|---|
| `flag_salami` | 8.3% | 1.2% | 1.6% | 100% / 100% |
| `flag_hyperprolific` | 9.2% | 4.7% | 2.3% | 100% / 100% |
| `prolific_watch` (40+ in a year) | 20.2% | 11.8% | 7.6% | 100% / 100% |
| `flag_cite_ring` | 6.4% | 2.4% | 3.5% | 28% / 49% |
| `flag_retraction` | 2.8% | 1.2% | 1.7% | 18% / 39% |
| **any flag the screen excludes on** | **22.0%** | **10.6%** | 8.3% | - |
| **passes the screen** | **17.4%** | **41.2%** | 29.1% | - |

The checks do discriminate, by a factor of two to seven depending on the check, and the screen as a whole separates
the two sets better than any single flag: it admits 17.4% of the labelled set against 41.2% of the control group.
`prolific_watch` is the closest thing to a direct comparison, since it fires above the same 40-papers-a-year
threshold Meho and Akl use, and it moves in the same direction as their finding. `flag_cite_ring` looks weaker than
it is: it has data for 28% of the labelled set against 49% of the control, which pushes its measured rate down on
the side where it should be higher.

Two flags, though, were pointed the wrong way, and the control group is what exposed them.

**A long career is not a merged record.** `flag_long_span` fired when a PI's first paper was more than 50 years old,
on the reasoning that no single career is that long and the record must be two people merged. It fired on **8.2% of
the elite control group and 0% of the fourteen labelled universities** - the exact opposite of what an integrity flag
should do, because what it was selecting was seniority. Among our 682 long-span PIs, those with a first paper from
1950 onwards have a median of 10 to 15 corresponding-author papers in 2021-25, which is a working lab, while those
from before 1940 have first years of 1862, 1900 and 1931, which no living active career produces. So the flag now
splits: a span over 75 years is `flag_merged` and still excluded, 79 people; the rest become `long_span_watch`, which
stays in the screen. The effect on the flags' discrimination is direct, since this flag was diluting it: any
excluding flag went from 22.0% labelled against 16.5% control, to **22.0% against 10.6%**.

**And `first_year` is contaminated by the Unix epoch.** Pulling the long careers up to look at them showed something
underneath: 168 records have a first year of exactly 1970, where 1969 holds 57 and 1971 holds 73. Roughly 100 of
them are works with no date that defaulted to 1970-01-01, and the "long careers" the flag surfaced included records
whose other evidence puts the career decades later. This mattered twice over, because career stage is assigned from
this year and the valuation gap is ranked *within* stage: a bogus 1970 put people into the senior cohort and near the
top of the gap ranking. 1970 is now read as missing, stage falls back to the observed corresponding-author counts
that the other branches already use, and 100 PIs moved from senior to established.

Effect of both changes on the shortlist: the measured screen went from 5,940 to 5,985, and the top 300 by gap kept
298 of 300 places, the two that left being a record whose 1970 first year had put it in the wrong cohort and one
displaced behind it. The lesson is not that the screen moved - it barely did - but that two of its six exclusion
rules were measuring seniority and a date default, and only an external label made that visible.

What is still not measurable: eight of the checks have data for under 80% of the labelled PIs, `flag_inst_cite` for
3% and CIDRE for none, so the two aimed at institution-level citation still cannot be scored against the label. The
sets are 109 and 85 people. And an institution-level label is a statement about an institution's aggregate
publication record, not about the people in our pool who work there.

## 20. Three more limits now documented rather than assumed

**The universe rests on a topic model with modest accuracy.** The candidate pool was built by selecting OpenAlex
topics, and OpenAlex's own reported performance for that classifier is a top-1 accuracy of 0.53 on average and 0.73
for the top three, rising to about 0.72 for top-1 when a work has complete metadata. Independent reviews describe
numerous issues with the concept and topic assignments, and at least one study dropped OpenAlex disciplinary
classifications after manual labelling showed widespread misclassification. Two things limit the damage here: we
select *authors* by their topic counts over many works rather than classifying single papers, which averages the
noise; and the P1 pool was deliberately built wide, then narrowed by corresponding-author output. But it does mean
the universe has both leakage and gaps, and `p2e`'s CIDRE blocks, which are OpenAlex subfields, inherit the same
noise.

**Corresponding authorship under-identifies women as lab heads.** Section 15 treated the corresponding-author proxy
as noisy. It is also biased. In ecology and evolution, female first authors are consistently less likely to serve as
corresponding author than male first authors, and - the part that matters for us - that gap *grows with the degree of
gender inequality in the author's home country* (Fox, Ritchey and Paine 2018; Fox et al. 2016; a single-journal study
found female first authors six times less likely to be named corresponding author). Cardiology shows the same
direction. Since the index identifies a PI through corresponding authorship, it will under-count women as PIs, and
the size of that under-count varies by country in a way that interacts with every country-stratified correction in
this audit. We do not measure it: inferring gender from names is unreliable and is personal data we have no reason to
hold. It is recorded here as a known directional bias on *who enters the pool*, which no score correction fixes.

**`is_retracted` is one boolean standing in for several things.** OpenAlex flattens Crossref's update metadata into a
single `is_retracted` field, which misclassifies papers; OpenAlex's own notice says about 2,300 works were marked
retracted between December 2023 and March 2024 when what they had received were corrections or expressions of
concern, and Crossref now owns the Retraction Watch database that feeds the field. The error direction is false
positives, so our 394 corresponding-author retractions are an upper bound. That is the right direction for a flag
that excludes people, and it is why a single retraction stays a watch while only two or more exclude. Checking a
sample against Crossref's update-nature data would cost one call per work and is worth doing for finalists only.

## 21. Which institution is this lab actually in?

The gap score is measured output minus institutional standing, so it is only as good as the institution we assign. A
PI credited to the wrong one gets the wrong gap, and the error runs in the direction that produces a recommendation:
a strong researcher credited to a low-reputation institution looks like exactly the find the index exists to make.

There is a documented practice that produces precisely that error. Gingras's analysis of highly cited researchers
found Saudi Arabia to be the country with by far the highest proportion, 82%, of such researchers listing its
institutions *only* as a secondary overseas affiliation; a 2014 note counted 11 researchers with King Abdulaziz
University as a primary affiliation against 133 naming it as secondary. The arrangement traces to adjunct posts
offered in exchange for a minimal commitment, reported by *Science* in 2011. It has been receding: by one analysis
Saudi-primary highly cited researchers went from 27 in 2014 to 109 in 2022 and then down to 76, with King Saud
University's share holding a second foreign affiliation falling from 87% to 68%, after Clarivate stopped treating an
affiliation as primary unless the researcher resides and works there permanently.

**The obvious measurement does not work, and that is worth recording.** OpenAlex stores an affiliation history per
author, so counting institutions with a year in 2021-25 looks like a ready-made check. It is not: **92.3% of the
screen has two or more, and 52.9% has them in two or more countries**; in the top 300 by gap, 87.3% and 46.0%. By
country the share with a second country runs Hong Kong 96%, Singapore 79%, Canada 73%, Saudi Arabia 71%,
Switzerland 70%, United Kingdom 66%, China 52%. Those numbers are not a map of adjunct schemes. That list is built
from paper bylines, which is consistent with the institution-level affiliation accuracy of 0.62-0.75 already recorded
in section 13, so it cannot separate a paid secondary post from a collaboration, a visiting address or a parsing
error. No flag should be built on it.

**The measurement that works is already written, and was pointed at the wrong population.** P2d's recount asks
OpenAlex, in one call per PI, how many of their 2021-25 corresponding-author articles actually carry their assigned
institution in the authorship lineage. Run over the 368 PIs who looked like they had moved, it found a median of 77%
of papers at the current lab and dropped 178 below the ten-paper bar. A standing secondary affiliation never looks
like a move, so those PIs were never asked. The recount now runs for every PI in the screen, movers first and then
in order of valuation gap, which is the quantity a wrong institution corrupts. It finished on 21 November at 6,229
PIs; section 25 has the result.

That pass was also running last of the five checks. Since it is the only one p2h can score against the external
label, and the only instrument suited to the one mechanism with a published finding, p2d now runs it first.

## 22. For scale: what a commercial operation excludes

Our flag rates are easier to judge against someone doing the same job with staff. Clarivate's Highly Cited
Researchers list excluded about 300 candidates, 4.5%, at its qualitative stage in 2021; by 2024 that was about 2,000,
23%, and about 2,400 in 2025. The largest 2025 category was hyperprolific publishing: 432 exclusions over a
five-year window, the majority with a Mainland China affiliation. Mathematics was dropped from the list in 2023 and
2024 and reinstated in 2025, after what Clarivate described as evidence of substantial publication and citation
manipulation overshadowing genuinely influential researchers. Their own caveat is the one this audit should borrow
verbatim: they state they are not asserting that any excluded individual engaged in misconduct or false authorship
claims, only that the publication pattern is atypical and warrants exclusion.

Against that, our excluding flags fire on 8.3% of the pool outside the labelled and control sets, and 22.0% inside
the labelled set. So the screen is markedly *less* aggressive than a commercial operation applying human review to a
far more selective candidate pool. For a tool whose purpose is to decide where to apply, erring that way is right:
the cost of wrongly excluding a good lab is a missed opportunity, while a wrongly admitted one is caught by reading
the papers. But it does mean the screen admits labs it should not, and it is not a clearance of anyone on it.

## 23. Preprints counted twice

OpenAlex keeps a preprint and its version of record as separate works, matched by a fingerprinting algorithm that
users report does not always succeed; one bibliometric study found duplicates made up 14% of its initial work list,
and community threads describe single articles carrying several OpenAlex IDs and DOIs. Every count in this index
filters `type:article`, which excludes OpenAlex's `preprint` type, so the main duplication channel is already shut.
What remains is the same article indexed twice under different DOIs. Published studies handle it by collapsing
records on a normalised DOI first; we do not do that, because our counts come from grouped queries rather than work
lists. It is an open item, and its direction is inflation of paper counts, which flows into the 30% count term in Q
and into the evidence tiers.

## 24. The passes finished, and the CIDRE null model failed

The same-institution and co-corresponding passes are complete: 8,762 and 8,769 rows, the whole pool, with 7,091 PIs
carrying the citing-institution vectors section 3 was waiting on. That makes two things measurable that were not.

**What completing the passes did to the screen.** With full data instead of 9% and 8%, the sub-group check went from
141 flags to 830 and the same-institution check from 90 to 440, and the measured screen fell from 5,985 to **5,393**.
Those 592 exclusions were always implied by the rules; only the data was missing. The institution-level watch now
covers 22 institutions and 908 people.

**CIDRE does not work here, and its own summary now says so.** Run over all 7,091 PIs it flagged **59.2%**. A flag
that fires on three PIs in five is not a flag, and against the labelled set of section 19 it ran backwards: 11.9% of
the fourteen named universities against **31.0%** of that study's elite control group.

The cause is measurable. 56% of PIs get an expected value below 1, so the clip at lambda = 1, which CIDRE uses to
stop weight-1 edges looking excessive, turns the test into "is this PI's real own-institution citation count greater
than 1" - and the median count is 10. But the clip is not the whole story: even where lambda is 1 or more, 68% are
flagged, so the expectations are too low throughout. The reason is the appetite term. It is the institution's
citations into the PI's subfield as measured over *the PIs in our pool*, which for most institutions is a handful of
people, while the PI's own received citations are counted in full. Kojaku, Livan and Masuda fit their model to a
complete journal-to-journal network where out- and in-strengths are real quantities; a thin topical slice cannot
estimate them. The module docstring warned that strengths were pool-estimated, and that caveat turns out to be fatal
rather than approximate.

So `flag_cidre` stays out of the screen, where it has been from the start, and `p2e` now prints a warning ahead of
its own numbers so the file cannot be read as a set of findings. Repairing it means measuring each institution's
true citation output per subfield, one query per (institution, subfield) pair, which is a few thousand calls and is
only worth spending once the recount is done.

**What did work is the aggregate.** Of every institution-level check, the one that separated the labelled set best
was `inst_level_watch`, which flags institutions whose PIs collectively show an unusual same-institution citation
share: **13.8% of the labelled set against 0.0% of the control group**. The per-PI version, `flag_inst_cite`, fires
on 1.8% against 0.0%, but it has data for only 18% of the labelled PIs, because P2d measures the pool and most PIs
at those fourteen institutions fall outside it. That asymmetry is itself a limit on what p2h can ever score: the
labelled institutions are not well represented in the population our checks run over.

The aggregate performing best is consistent with everything else in this audit. Individual-level citation signals
are noisy at these sample sizes, and the pattern the published findings describe is an institutional one. It is also
the signal that must be used most carefully, since it attaches to everyone at an institution regardless of their own
conduct, which is why it stays a watch and never an exclusion.

## 25. Every pass is complete, and the label test got harder

The current-lab recount finished on 21 November, 6,229 PIs against the 368 of the first pass. With the
same-institution pass at 8,866 rows and the co-corresponding pass at 8,872, all five P2d checks now have data for
the whole screen, which has not been true before.

**What the recount settled.** Of the people scored, 29,613 have a career entirely at their current lab, 1,288 are
now scored on current-lab papers only, and 2,730 still carry output from a previous lab because they sit outside the
screen and were never asked. The recount covers the screen and the movers, which is where a wrong institution turns
into a recommendation; the rest keep the honest label rather than a guess. In the top 300, 36 are scored on
current-lab papers only and 293 have had every check.

**The separation against the labelled set is weaker than partial data suggested, and that is the result.** Section
19 reported any excluding flag firing on 22.0% of the fourteen labelled universities against 10.6% of the study's
own elite control group. With every pass finished those rates are **22.9% against 13.1%**, and 10.7% for the rest of
the pool: the direction holds, the factor falls from 2.1 to 1.7. Two things moved it. The control group picked up
two merged-record flags, and the sub-group and same-institution checks now have data on both sides instead of only
on the side that happened to be processed first. The screen as a whole still separates the two sets better than any
single flag, admitting 17.4% of the labelled set against 38.1% of the control. The earlier, better-looking number
was an artefact of which side had been measured, which is the kind of error an ordering decision produces and only a
completed pass exposes.

**The coverage ceiling is structural, not a backlog.** Eight checks still have data for under 80% of the labelled
PIs: sub-group and same-institution for 19%, CIDRE for 17%. No further calls will fix that. P2d measures the pool,
and the pool is corresponding authors in our topics with enough papers to measure, which most staff at those
fourteen institutions are not. So p2h can score the four checks that run on everyone, salami, hyperprolific,
prolific watch and merged record, and little else; its verdict line says so, and the low rates elsewhere should be
read as missing data rather than as clean results.

## 26. Group size, venue, and the researchers who are not labs

Three questions left open by sections 12 and 17 are now measured on 942 PIs, 402 from the top of the gap ranking and
540 from a matched control.

**The score is not a head-count proxy.** Distinct co-authors over 2021-25 is the group-size proxy: median 70, with
7.5 authors per paper. It tracks paper count at Spearman **0.71**, comfortably above the 0.43 Cook, Grange and
Eyre-Walker found between group size and five-year output, and it barely touches the quality terms, 0.07 with the
share of top-10% papers and 0.09 with median FWCI, which is their finding as well. Against the valuation gap it runs
**-0.21**, slightly negative, so the labs this index surfaces are if anything smaller than average. This was the
largest unmeasured risk to the construct itself, since an index that merely found big groups would be worthless for
choosing where to apply, and it is now measured and clean.

**The predatory-venue worry is absent from this slice.** Only **4 of 942 PIs, 0.4%**, publish 30% or more of their
output in MDPI, Hindawi or Frontiers. Their median share of top-10% papers is 0.382 against 0.383 for everyone else,
and the share of output in those publishers correlates with the share of top-10% papers at 0.02 and with median FWCI
at 0.04. The watch stays in the code, because it costs nothing and the slice is one field, but no score correction
is warranted by anything measured here.

**Eighteen of them are not labs at all.** 1.9% of the sample is corresponding author *and* first author on 70% or
more of their papers, with a median of 20 distinct co-authors against 72 for the rest: individual researchers or
self-submitting postdocs rather than group heads. Sixteen of the eighteen are in the top group, so the index does
rank solo authors as though they led labs. Their measured quality is ordinary, 0.364 against 0.385, so this is not
an integrity flag. It is a category error in what the index claims to rank, and the right fix is in the screener,
which should name them as individual researchers rather than silently calling them labs.

**Byline position behaves as the leadership proxy assumes.** On their own corresponding-author papers the median PI
is last author on 58% and middle author on 33%, with a median first-author share of 0.00, resolved on 100% of
papers. That is what a group head's byline looks like in this literature, and it is the first direct evidence for
the proxy that section 15 could only bound from published studies.

**Two smaller results.** The quality indicator is robust to its own definition: Spearman between the share of
top-10% papers and the share of papers at FWCI 2 or above is 0.91, against median FWCI 0.90, and the top quartiles
by the two indicators overlap 80%. And the venue records are clean: no PI has a paper in a withdrawn "Deleted
Journal" placeholder, and 9 have a paper with no venue at all. The cloned-journal risk of row 22 is real in the
literature and does not appear in this sample.

## 27. Journal capture, measured: a real mechanism that is not here

Section 16 described the PI side of PPMP and could not measure it. It is now measured across the 336 distinct main
journals of those 942 PIs.

The journals in this slice are *less* concentrated than the biomedical baseline, not more: median PPMP **0.008**
against the 0.029 Scanff and colleagues report, and a 90th percentile of 0.037 against their 95th percentile of
0.106. Two journals of 336 reach that 95th percentile, and only one of the two has 100 or more articles. The capture
flag, a PI holding 10.6% or more of a journal that carries 20% or more of their own output, fires on **zero** PIs.
The PI's own corresponding-author share of their main journal has a median of 0.0005 and a maximum of 0.157.

One number in that output needs care. **386 of 942 PIs are the single most prolific author of their main journal.**
That reads alarmingly and means almost nothing: the median journal here publishes 3,140 articles over five years, so
being its most prolific author takes a handful of papers, and the median most-prolific share is 0.8%. The quantity
that carries the signal is the share, not the rank, which is why the flag is built on the share.

Concentration also buys nothing measurable. Spearman between a journal's PPMP and the PI's share of top-10% papers
is **-0.01**, and median journal PPMP is 0.005 in both the top and the control group.

This is a negative result on a mechanism with strong published support, and it is a result about this slice rather
than about the mechanism. Scanff and colleagues measured biomedical journals, where editorial self-publishing
concentrates; the materials and chemistry journals our topics sit in are large and diffuse. The check costs about
400 calls a round and stays in the chain, because the finding is that this pool is clean, not that the measurement
was unnecessary.

## Other gaps noted, not yet acted on

- **Split identities**: a PI's papers spread over OpenAlex records without a shared ORCID are undercounted. 99% of the pool has an
  ORCID, which limits it; merged identities are caught by the long-span and hyperprolific flags.
- **Citing-institution risk**: in the Saveetha probe, the next most frequent citing institutions included several
  that also appear in integrity reporting. A measure of how much of a lab's citations come from flagged institutions is a
  possible next check.
- **Reciprocal citation pairs** between two PIs (guide 8.3) are not checked. They are expensive at scale; do them for finalists.
- **Capacity (guide 8.5)**: trainees per active supervisor needs rosters; shortlist only.
- **Semantic Scholar cross-check** of influential citations and author identity: not yet integrated.
- **Evidence grades E0–E4** (guide section 7) should be shown per claim in the screener; alumni rows already carry a
  confidence level that maps onto E1–E3.

---

## 28. The backtest, and what it cost the index (4 December 2026)

P6 ran on one formation date, because the store holds three fixed windows per PI and only 2020 has both a
feature history and an outcome window after it. 11,443 PIs carry five or more corresponding-author papers in
all three windows. Features are built the way `p2_scores` builds them, with 2016-20 standing in for 2021-25,
and the outcome is the smoothed share of top-10% papers over 2021-25.

**The trajectory term earns no weight.** Sweeping it is monotone and leaves nothing to interpret: IC against
future quality is +0.541 at w(T) = 0, +0.487 at the 0.4 `p2_scores` used, and +0.224 at w = 1. Controlling for
past quality, which is the test that matters, what the blend adds goes from +0.056 to -0.038. The likely
mechanism is ordinary regression to the mean, since T rewards recent growth and growth mean-reverts. PLAN
section 7 pre-commits to the response, so the weight is cut. It is cut to 0.1 rather than 0 because only two of
T's three terms were testable: the citation windows in the store begin in 2020, so citation acceleration has no
pre-2020 value. That remaining 0.1 is a judgement about an untested term, not a measured weight.

**Rescoring moved less than the sweep suggests.** Spearman between old and new FS is 0.96 and between old and
new gaps 0.97. The screen keeps 86.4% of its members, and 291 of the top 370 by gap survive. The project-first
list is steadier still: 24 of the new top 40 were already named in the 23 November write-up, and its first
entry is unchanged. So the index was wrong in a way that was costing it accuracy without rearranging the
answer, which is the least dramatic way to be wrong and still worth fixing.

**Two results the reweighting does not touch, and both are worse news.** Past quality on its own scores IC
0.543 against 0.541 for Q and 0.487 for the old FS: the index does not beat the single number it is built from,
and what it adds beyond that number is +0.056. And the valuation gap, the whole stock-market premise, predicts
2021-25 citation acceleration at +0.048 with a top-fifth-to-bottom-fifth spread of +0.071. That is not a
working test of under-valuation. Until O2 is measured on real re-rating events rather than a citation proxy,
the shortlist should be read as "strong and reachable", not as "the market has mispriced these labs".

**A bias that points the wrong way.** The IC by lab-size quartile runs 0.306, 0.429, 0.484, 0.618 from smallest
to largest. The score is least predictive exactly where the shortlist concentrates, because P9d rewards small
groups for being reachable. Country differences run the same direction for the places this project cares about:
China 0.495 and the United States 0.455, against India 0.300 and Japan 0.352.

**What P6 could not test.** One formation date, so nothing here speaks to stability over time. O2 is a citation
proxy rather than the Highly Cited listings, major grants and academy elections PLAN names. O3 (trainee
launches) and O5 (industry outcomes) need the P7 enrichment at scale. O4 (later retractions) would be circular,
since the flags and the retractions come from one snapshot. Institution and country are current rather than
2020, so a PI who moved is scored at the new place. And cohort A is established or senior by construction: the
new and early-career PIs the shortlist is made of appear only in cohort B, which has no trajectory term at all
and where Q adds +0.043 beyond past quality.

---

## 29. The own-institution check, after two failures and a change of method (4 December 2026)

Section 24 left the CIDRE null model failing and named the repair: measure each institution's real citation
output per subfield instead of estimating it inside our own thin topical slice. That repair was built (`p2e2`)
and run on 941 institutions before the daily budget ran out, covering 3,560 PIs. **It was worse than what it
replaced:** 67.0% flagged against 59.3%, median expectation 0.8, and 56.5% still under 1.

The reason is worth recording, because it kills a whole family of fixes. Under any
proportional-to-size null, the expected own-institution share of a PI's citations is roughly that
institution's share of world output in the field, which is well under 1% almost everywhere. The measured
share, over 7,195 PIs, has a median of **1.5%** and a 99th percentile of **18.2%**, produced by collaborators
citing collaborators, colleagues citing colleagues, and the PI's own earlier papers. A null that predicts
sub-percent cannot be calibrated into one that expects percent; it is wrong in kind, and a better size
estimate would not have helped.

So the generative model was dropped for an empirical baseline (`p2e3`). The question becomes whether a PI is
unusual **for their own institution**: the own-institution citing share is compared with the distribution of
that share among the other tested PIs at the same institution, falling back to country-by-subfield and then
subfield when a group has fewer than ten. A flag needs both the 95th percentile and a robust z of 3, so a
tight group cannot flag someone a hair above its median and a wide one cannot hide an outlier.

It flags **4.4%**, against 59.3% and 67.0% for the two nulls, and it is nearly a subset of the old flag: 314
of its 316 were flagged by p2e too, which is what a conservative version of the same idea should look like.
On the labelled set it runs the right way at last, **2 of 27 against 0 of 46**, where p2e ran backwards. With
samples that size the Fisher p is 0.13: the check is no longer refuted by the one external label available,
and that is the whole claim. It is a flag for review, never a finding.

## 30. Multi-PI units: what the data can see (4 December 2026)

`p8_units.py` builds the network PLAN section 8 asks for from the only work-level data in the store, p2c's
per-PI lists of best-cited works. 10,353 PIs carry such a list, two PIs sharing a work ID co-authored it, and
edges are kept only within an institution. 2,623 same-institution edges give **363 units** of 3 to 25 members,
holding 1,677 PIs, median size 4.

Components above 25 members are dropped rather than reported: connected components merge any two groups that
share one person, so at a large institution they grow into a single blob. A real community detection would
split them and this does not attempt one.

The result that needed correcting before it was written down: unit members have a median FS percentile of
**0.929 against 0.866** for other PIs with works lists. Against the whole pool it would read 0.929 against
0.530, which is selection and not a finding, because p2c only ran on PIs in the top quarter of FS and an edge
can only exist between two already-strong people. The country mix, 267 of 363 units in China, follows p2c's
coverage, which followed the gap ranking, and says nothing about where collaborative units are common.

The curated half of PLAN section 8 is reported as coverage rather than scored. Several of the named institutes
barely exist in this topic pool: AMOLF and the Arc Institute have no PIs here at all, the Crick has 2 and
Janelia 1, while ICMS Eindhoven has 48, IISc 66 and 3D Matter Made to Order 46. An institute that is a unit by
construction is only useful to this index if its people are in the pool, and for half this list they are not.

---

## 31. Adaptability and perception, measured and mostly rejected (4 December 2026)

**P4 ran on the 370 shortlisted labs**, four of PLAN section 5's six measures, at about five OpenAlex calls
each. Topic drift between 2016-20 and 2021-25 has a median cosine distance of 0.42, and the median lab now
takes 60% of its output from topics it was not working in before, which is a more mobile population than the
"deep specialist against explorer" framing assumes.

The fairness rule did the work it was written for. Drift counts only where the new topics are cited at least as
well as the old: **153 of 370 qualify, and 37 are fad-chasers**, high drift whose new topics are cited worse.
Those 37 would have scored as adaptable under any measure that did not check.

One implementation error worth recording because it was silent: the rule for recently independent PIs tested
`first_year`, the year of the PI's first paper of any kind. Its median here is 2005, so "independent under five
years" never fired and all 370 were judged on drift, including 93 with no second window worth comparing. The
test is now the stage assignment, which is what this project actually uses to mean independence, and those 93
are judged on the distance from their own early work instead.

**A is not in FS, and the measurement is the reason.** Spearman between the adaptability score and the
valuation gap is **+0.003**, and with the internship score -0.134. It measures something the index does not,
which is an argument for showing it as a label and against blending it into a score that already struggles to
beat past quality.

**P5 was built and then declined.** Wikidata awards and English Wikipedia articles were looked up by ORCID for
all 370: 44 have an award, 30 have an article, and public-record fame of any kind exists for **52, or 14.1%**.
Folding that into PS would move the gap percentile by a median of 0.19 and up to 0.81, which means a term with
14% coverage would be reordering the shortlist. What it would mostly rank is whether a volunteer has written
the person up, and the shortlist is deliberately full of early-career PIs whom Wikidata barely covers. The
columns are kept per lab as evidence; `PS_prelim` stays the operational perception score.

Senior editorial roles, PLAN's fifth PS ingredient, has no open machine-readable source: mastheads are
per-publisher HTML. PS has no editorial term and the report should say so rather than implying one.

## 32. P7 at scale: mentorship and capacity measured, and both declined (5 December 2026)

The pilot measured 38 labs by hand. P7c measures 795 from OpenAlex alone, 370 of them the whole internship
shortlist, at 2,389 API calls and no name matching at all, because the shortlist already carries each PI's
OpenAlex id. The ambiguity that cost the pilot several labs cannot arise here.

**The shortlist cannot test itself, and the first trial run is what showed it.** On shortlisted PIs every
trainee's first-author window begins in 2021 or later, so PLAN section 7's outcome O3 — trainees active
2012-16, launched by 2025 — had an empty cohort. That is not a defect in the measurement; it is what the
shortlist is. P9 selected reachable, mostly new and early-career PIs, and a lab formed in 2019 has nobody who
could have launched yet. 144 of the 370 have no departed trainee at all. So a second arm was drawn: 450
screened PIs at random (seed 20261204) with at least 6 corresponding-author papers in 2011-15, which is where
the cohort exists. 521 labs ended up in that population once the two samples were combined.

**The EMBL finding replicates at trainee level, and the within-lab form is the strongest version of it.**
2,050 departed trainees whose first-author window began 2012-16 have a usable record. Launch rate rises with
first-author papers in the lab: 31.5% at two papers, 34.8% at three, 37.7% at four, 51.3% at five or more;
4+ against 2 is 1.45x at Fisher p < 0.0001. Years in the lab explain none of it (+0.030, p = 0.18), and the
rate per year still predicts (+0.093). The cleanest test compares each trainee only with their own lab-mates,
which holds the lab's quality, field, country and authorship habits fixed: **+0.174 on 1,594 trainees in 212
labs, p < 0.0001**, stronger than the pooled +0.132. EMBL's own cohort gave 3.2x where this gives 1.45x.

**It does not survive aggregation to labs, which is the level the score is applied at.** A lab's trainee
first-author rate against its own 2012-16 launch rate is +0.095 (p = 0.126, n = 263 labs with at least three
usable early trainees), and +0.092 with Q's linear part removed. Top fifth by M launches 39.3% against 33.8%
for the bottom fifth. A lab generous with first authorship across the board does not launch a larger share of
its trainees, and both facts can hold at once.

**M is new information, just not validated information.** Against lab papers it is +0.037 on the shortlist and
+0.229 in the validation population, against Q it is -0.033, against the valuation gap +0.106. So it is
neither size nor quality in disguise. Trainee *count*, by contrast, is almost pure size (+0.835 against lab
papers) and must never be a score term.

**Capacity is significant and points the wrong way for the pillar's purpose.** Lab papers per year predicts
the launch rate at +0.261, and **+0.181 with Q removed at p = 0.003** — a stronger lab-level signal than
quality itself. PLAN section 11 wants capacity to reward a lab that has time for a student, so a busy lab
should score lower; entering C with that sign would make the score worse on the only evidence there is.
Entering it positively is also wrong: it pays twice for productivity, and the launch proxy has a mechanical
path to it, because a high-output lab hands more papers to more people and more papers make a two-paper bar
easier to clear. Trainees per senior mentor predicts nothing (-0.031, and -0.062 beyond Q).

**Both are displayed, neither is weighted, and score coverage stays at 0.57.** It does not rise to 0.87.
Coverage means how much of the intended score the number rests on, not how many pillars have a column in a
file. P7 at scale did not buy the missing 30 points; it established that OpenAlex alone cannot buy them, which
is worth knowing before anyone spends weeks reading lab pages for 300 labs. The five columns are in the
screener with the correlation that disqualified each one written into its tooltip.

**What bounds all of the above.** "Launched" means corresponding author on at least 2 papers in 2024-26 in the
PI's subfields: a bibliometric proxy for independence, not a faculty post, and its base rate of about a third
is far above any real faculty rate, so it counts senior postdocs and industry group leaders who correspond on
their own work. 452 of 4,485 trainee rows were dropped as merged identities, and merged records are more likely
to be common names, a bias whose direction this project cannot measure. First authorship is read from
`author_position`, the order on the paper, not a statement about who did the work.

| # | Finding | Evidence | What was done |
|---|---------|----------|---------------|
| 52 | The shortlist cannot test its own mentorship measure | Every shortlisted lab's trainee windows begin 2021+; 144 of 370 have no departed trainee | A second arm of 521 labs that existed in 2011-15 was drawn to carry O3 |
| 53 | Trainee first-author papers predict independence within a lab | +0.174 on 1,594 trainees in 212 labs, p < 0.0001; 1.45x for 4+ papers against 2 | Recorded as a replication of EMBL at about half the published effect |
| 54 | The same measure predicts nothing at lab level | +0.095 (p = 0.13) against the lab launch rate, +0.092 beyond Q, n = 263 | M is displayed in the screener, not weighted |
| 55 | Trainee count is lab size | Spearman +0.835 against lab papers | Never a score term; shown as a count only |
| 56 | Capacity predicts trainee launches with the sign opposite to its purpose | Lab papers per year +0.181 beyond Q at p = 0.003, where the pillar wants busy labs scored lower | C declined in both directions; the conflict is the finding |
| 57 | P7 at scale did not raise score coverage | M and C measured for all 370, neither weighted | Coverage stays 0.57 and REPORT.md says why |

## 33. P7b: the hand read on a narrow cut, and what it costs to get nothing (5 December 2026)

P7c settled that OpenAlex cannot buy the internship pillar's missing 30 points. P7b is the other route: a
person reading lab pages. PLAN section 11 gives it 30–50 finalists and section 14e the rubric. The cut is now
defined in code (`p7e_finalists.py`): shortlisted, the access route open to this applicant — so neither
"ineligible for the programme" nor "2027 round closed" — then every lab with a live programme route, because
those carry deadlines, plus the highest-pitch direct-contact labs up to 40. That gives **40 finalists in 11
countries, 24 of them on a programme route**, of which **14 have now been read**, all from the programme-route
half.

**The reading is the bottleneck, and it fails more often than it works.** Of the first 14 finalists:

| What the reading needed | Found |
|---|---|
| a group site or lab page with a roster | 6 of 14 |
| an alumni list of any kind | 3 of 14 |
| alumni with a destination written down | **2 of 14** |
| nothing readable at all | 2 of 14 |

Grades that had any evidence, out of 14 labs: red flags 11, curiosity 9, time 7, tone 5, openness to interns 4,
**crediting trainees 3, celebrating trainees 3**. The two the index most wanted are the two least often
written down — 3 of 14 — and the mean lab had 3 of 7 grades fillable. Failure modes were specific, not
general: one lab's site had expired at Squarespace; one group's pages exist only as CUHK web-archive snapshots;
one finalist's only roster is the PI's old page from a previous university; one name has no CUHK page at all
(P2i already called that entry a small group, not a lab); and CUHK's iTERM institute site, which carries two
finalists' profiles, is blocked in this browser.

**Where it did work, it saw things no bibliometric source can.** One lab keeps a named *undergraduate interns*
section listing 12 former interns — the internship pillar's own signal, invisible to OpenAlex because an intern
never becomes a corresponding author — and an awards page with nine 2026 items congratulating named students on
papers and fellowships. Another lab's news page carries 21 congratulation items across 2019–26 and 26 separate
mentions of a named trainee's first-author paper. A third publishes 28 alumni with the year they left and where
they went. Against that, one lab's site lists 20 current members where P7c records 0 trainees and 2.2 papers a
year, because the lab is too young for a two-paper bar to see anyone.

**The rubric separates nobody.** Among the 5 labs read at least four ways the mean grade spans 2.00 to 2.50 —
narrower than one reader's judgement is reliable to. Against the cheap signals the mean grade is flat:
quality −0.111, lab papers −0.042, P7c mentorship +0.000, trainee count −0.102, all on n ≤ 11 and all far from
significance. The one near-signal is **mean grade against pitch score, −0.457 (p = 0.16)**, which if it
survives a larger read would say the labs the index ranks highest are not the ones a person grades highest.
What actually separated the 14 labs was whether anything could be read at all, which is a property of a lab's
website.

**The hand read did, however, buy a test the project could not otherwise run.** P7c's launch proxy —
corresponding author on 2+ papers in 2024–26 — was flagged in REPORT section 4a as probably far above any real
faculty rate. The alumni destinations a person read off pages are the ground truth for that. A third P7c arm
(`--arm handread`) measured the proxy on exactly the labs with at least 5 page-read destinations, 21 labs for
about 40 API calls, which turned a 3-lab comparison into 9. OpenAlex-sourced alumni rows are excluded: they
are 95% academic by construction and share the proxy's bias.

- Pooled over those 9 labs: 217 page-read destinations, **43 of them faculty or group leader = 19.8%**; 113
  proxy departed trainees, **25 launched = 22.1%**. The proxy's rate is **1.1×** the hand-read faculty rate.
- Lab-level agreement of the two rates: **Spearman −0.193 on 9 labs, p = 0.62.**

So the worry about the base rate was wrong in direction: pooled, the proxy sits close to the real faculty rate
on these labs. What it shows no sign of is ordering labs the way their own alumni pages order them — and
ordering labs is the only thing a lab-level outcome term would be for. With 9 labs the test would only catch a
correlation above about +0.65, so this rules out a strong relation and nothing weaker; it is not evidence that
the two disagree systematically.

**Nothing from P7b enters any score, and this section's own rule was broken twice before it held.** First
`p7e_hand_read.csv` carried the seven grade values per named PI; it now carries only what was readable — people
the lab lists, undergraduates it names, alumni destinations it publishes, pages read, and a boolean per grade
saying whether any evidence existed. Then both P7b tables were committed at all, when `.gitignore`'s standing
rule is that a file with a `display_name` column is a published ranking of named people: `p7e_finalists.csv`
and `p7e_hand_read.csv` are now ignored and untracked, and the commit after the mistake says so. What stays
tracked is `results/p7f_handread.txt`, which labels the graded labs A–E and names nobody. The grade values
live only in `interim/p7e_profiles.csv` and `interim/p7e_reading.json` on D:, shown in the local screener and
nowhere else — the same rule `p7_people_signals_pilot.csv` has always
followed. Hand-read alumni are appended to `p7_alumni_rows.csv` in its existing anonymous schema with source
`lab page (P7b)`: role, year left, category, destination organisation, confidence. No name, no profile link,
no OpenAlex id. 62 such rows were added; a check for the specific trainee names seen on the pages, and for any
CJK or Hangul characters, finds none in any output.

**No LinkedIn was read.** PLAN 14a puts the encouragement counter mostly on LinkedIn comments and posts, but
decision 6 — turning on private mode — has not been confirmed, and reading a PI's profile without it shows the
user's name to people they plan to email. Celebration evidence here therefore comes from labs' own news and
awards pages, which only some labs keep; that is why the celebrate grade is 3 of 14 rather than higher.

| # | Finding | Evidence | What was done |
|---|---------|----------|---------------|
| 58 | The hand read usually has nothing to read | 6 of 14 finalists have a roster, 2 of 14 publish alumni destinations, 2 of 14 nothing at all | Coverage is reported per lab; a blank grade is never read as a zero |
| 59 | The two signals the index most wanted are the two least often published | Crediting trainees 3 of 14, celebrating trainees 3 of 14 | Neither can become a score term at this coverage |
| 60 | Where a lab does publish, it shows what OpenAlex cannot | 12 named former interns at one lab; 20 current members where P7c sees 0 trainees | Shown in the screener as "On site" and "UGs", not scored |
| 61 | The rubric separates nobody at this n | Mean grade spans 2.00–2.50 over 5 fully read labs; flat against Q, lab papers and M | Grades displayed, never weighted |
| 62 | The launch proxy's level is about right; its lab-level ranking is not | 22.1% proxy vs 19.8% hand-read faculty rate on 9 labs; rates agree at −0.193 (p = 0.62) | REPORT section 4a's base-rate worry corrected; the ranking caveat kept |

## 34. P7b finished: all 40 finalists read, and the rubric was the wrong instrument (5 December 2026)

Section 33 reported the first 14. The other 26 are now read, and **the headline numbers in section 33 are
superseded by the ones here** — not because they were wrong, but because the first 14 were all
programme-route labs in Asia and the full 40 spans 11 countries. Two findings arrived that the first batch
could not have produced, and both are larger than anything the mentorship rubric measured.

**First: 8 of the 40 finalists cannot be matched to a person at the institution the shortlist assigns them.**
Not "no group page" — no page at all: no faculty profile, no staff directory entry, no group site, after two
searches each. They are spread across HK 2, SG 2, IN 2, AU 1, KR 1, five of them on the programme-route side
and three direct-contact, and one of them ranks 4th of 40 on pitch score. In two cases the near-matches
suggest a name assembled the wrong way round. P8 already established that 85 of the 370 shortlisted entries
are not labs; this says a further slice may not be findable people, and no amount of bibliometric data could
reveal it, because OpenAlex is where the names came from. Every other number in this section is computed over
the 32 that could be identified.

**Second: the decisive page is the "Join us" page, not anything the rubric grades.** Section 14e sends a
reader to grade credit-giving, celebration, tone and curiosity. What the reading actually settles is whether
this applicant — an Indian undergraduate, external to the institution, needing a visa — may come at all:

| What the lab's own join/openings page says | Labs |
|---|---|
| open: an undergraduate or visiting-student route in writing | 9 |
| **closed: a quoted sentence saying no** | **2** |
| silent: only PhD and postdoc routes named, which is not a refusal | 16 |
| not readable | 5 |

The two that say no in writing **rank 1st and 3rd of 40 on pitch score**. One: "we are unable to offer visa
sponsorship for visiting students or interns … external students from the EU/EEA" only. The other: "We cannot
host undergraduate students from other universities at the moment." Mean pitch score is 90.0 for the closed
labs against 78.0 for the open ones. The index spent eleven phases ranking labs by quality, trajectory, fit
and reachability and put two ineligible labs at the top; a reader needed one page each to find that out. An
`eligibility` field and the lab's own sentence are now in the reading schema and in the screener, and the
screener says "name not found at this institution" on the eight unidentified rows rather than leaving them
blank.

**The eligibility reading also found the single most useful item in the project.** One finalist — listed in the
shortlist at EPFL, who in fact left for Jena in June 2023, so the institution, route and address in the
shortlist are all stale — runs a standing mentoring programme open to "students at any stage — high school,
bachelor's, or master's level — from anywhere in the world", explicitly prioritising students "from regions
with limited access to scientific resources", applied for by one email. It needs no visa, no funding and no
application season. Another finalist's "Join us" page states that the entry route for a B.Tech project student
is to present a paper from the group — which is what the COMPLETION_TABLE.md built for that group on 4
December already is. Neither item is derivable from any score in this project.

**What the rubric did at full n: nothing.** Over 32 identified labs the mean grade correlates with quality at
−0.159, lab papers −0.208, P7c mentorship +0.144, trainee count −0.143, pitch score +0.077 — all p > 0.26.
Note in particular that **section 33's one near-signal, mean grade against pitch score at −0.457 on 11 labs,
did not survive**: at n = 30 it is +0.077. Flagged there as "not yet anything", and it stayed that way. The
coverage numbers improved a little with the European half but less than expected: a roster for 14 of 32, an
alumni list for 7, **alumni with a destination for 4**, and crediting or celebrating a trainee evidenced for 9
and 5 labs respectively. By cut side: route labs 7 of 19 with a roster and 3.1 of 7 grades fillable,
direct-contact 7 of 13 and 3.9 of 7. Documentation is an institutional habit, not a quality, and reading
rewards labs that keep websites — which is the reason none of it is in a score.

The launch-proxy comparison is unchanged from section 33 (9 labs, 22.1% proxy against 19.8% hand-read faculty
rate, rates agreeing at −0.193, p = 0.62): the newly read labs added destinations but few of them overlap the
P7c arms.

| # | Finding | Evidence | What was done |
|---|---------|----------|---------------|
| 63 | 8 of 40 finalists cannot be matched to a person at their assigned institution | no faculty profile, staff entry or group page after two searches each; HK 2, SG 2, IN 2, AU 1, KR 1; one ranks 4th of 40 | Flagged per row in the screener; all P7b statistics computed over the 32 identified |
| 64 | The decisive page is "Join us", not the mentorship rubric | 9 open, 2 closed in writing, 16 silent, 5 unreadable | An `eligibility` field and the lab's own quote added to the schema and the screener |
| 65 | The index's two highest-ranked eligible-looking labs are closed to this applicant | quoted refusals at pitch ranks 1 and 3; mean pitch 90.0 closed vs 78.0 open | Recorded; the shortlist is not rescored, because eligibility is not a quality |
| 66 | One finalist's affiliation in the shortlist is three years stale | listed at EPFL; moved to Jena in June 2023, where he runs an open worldwide mentoring programme for bachelor's students | Written into the note and the eligibility quote; a route no score could surface |
| 67 | The rubric separates nobody at full n, and section 33's near-signal vanished | mean grade vs pitch score −0.457 (n=11) became +0.077 (n=30); all other \|r\| < 0.21 | Grades stay displayed and unweighted; no score term |
| 68 | Documentation quality splits by cut side, mildly | route labs 7 of 19 with a roster, 3.1 of 7 grades; direct-contact 7 of 13, 3.9 of 7 | Reported as a reading bias, not a lab property |

## 35. P7g: the one P7b question asked of all 370, and the two thirds it cannot reach (5 December 2026)

Section 34 ended on the finding that the mentorship rubric separates nobody while the lab's own "Join us" page
decides whether an application is worth writing at all. Eligibility is a fact, not a judgement, and costs about
one page per lab, so it was the only part of P7b worth scaling. `src/p7g_eligibility_scan.py` asks it of every
shortlisted lab and `src/p7h_eligibility_report.py` writes `results/p7h_eligibility.txt`.

**Finding a lab's page without a search engine is the whole problem.** A keyless search endpoint was tried
first and answers a script with a bot challenge; working around bot detection is not something this project
does, and guessing institutional URL patterns would invent sources rather than find them. That leaves the
keyless, structured, researcher-asserted sources: each PI's own ORCID record (`researcher-urls`, and all 370
shortlisted labs have an ORCID) and Wikidata's official-website property matched on ORCID. Profiles in Scholar,
Scopus, ResearchGate, LinkedIn and the rest are kept in the record but never fetched, because none of them has
a join page. robots.txt is honoured per host, requests are 1.5 s apart, and the User-Agent is the project's
generic client name.

| Reaching the 370 shortlisted labs | Labs |
|---|---|
| declare a fetchable page of their own in ORCID | 117 |
| declare one in Wikidata and not in ORCID | 12 |
| declare nothing fetchable - no URL, or only a profile database | 241 |
| **a page was actually fetched and read** | **105 (28%)** |

So 24 of the 129 labs with an address served nothing readable: a dead link, a redirect to a login, a PDF, or a
site whose text is assembled by JavaScript after load, which a plain fetch never sees. By country the read
share is US 43 of 117, IN 10 of 55, HK 9 of 30, KR 5 of 18, NL 5 of 10, DE 3 of 18, TW 1 of 14. **Coverage is
the finding, not a nuisance.** Most of this shortlist publishes no machine-findable address of its own, which
is the same defect section 34 found from the other side, where 8 of 40 hand-read finalists had no page at their
assigned institution at all. Of the 50 highest-pitch shortlisted labs, 16 could be read and 32 have no findable
URL.

**What the rules found.** Over the 105 labs read: 95 silent, 8 flagged as stating a route, 2 flagged as
refusing. The two refusals are the same two labs P7b found by hand, rediscovered word for word from their own
pages, at pitch ranks 1 and 3 of 370; mean pitch score is 90.0 for the two closed labs against 60.2 for the
eight open ones, whose best rank is 17. Read by eye afterwards, 6 of the 8 openings are real routes; one is a
former trainee's testimonial on a people page and one says there is a waiting list, so even a flagged opening
is a page to open rather than a verdict.

**The rules measured against a person, on the same pages.** The 40 pages P7b opened by hand were fed back
through the same rules, which compares rule with eye on identical evidence: 22 labs with both a hand verdict and
a readable page, 14 agreeing. Refusals 2 of 2 found with no false refusals; openings 2 of 9 found with 1 the
rules called open that a person did not. **The rules are a refusal detector and not an opening detector**, and
the reason is structural: a refusal is a sentence, while an opening is usually a programme, an email address or
a list of past interns. One caveat has to be stated rather than buried: these same 22 labs are where three rule
defects were found and fixed, so the table is in-sample and is a ceiling, not an estimate. The direction is
what it supports, not the percentage.

**Three rule defects, all found by this comparison.** The degree abbreviation "b.e." matched the ordinary word
"be" and flagged two labs closed on the sentences "cannot be formulated" and "cannot be found"; a 404 page
counted as readable, so "The page you requested cannot be found" read as a refusal on a Stanford funding page
that no longer exists; and a department's or university's own intake sentence counted as the lab's, so "As a
department, we offer paid summer research internships" and the four-word navigation label "Applying for
undergraduate study" both read as the lab being open. Each produced a rule that is named in the script.

**A defect in my own tooling, recorded because it silently changed every number.** Patching the script through
a shell heredoc stripped one level of backslashes, turning the regular-expression word boundary `\b` into a
literal backspace byte. The first-person test could then never match, which suppressed **every** open verdict:
the pass reported 1 opening where there are 8. It was caught only because a sentence that plainly said yes -
"Our group welcomes Visiting Scholars/Exchange Students and highly self-motivated Undergraduate Students ... to
join us" - was being scored silent. The files were scanned for stray control characters afterwards; two
occurrences in one file, none elsewhere. The lesson is the one this audit keeps relearning: a result that looks
tidy is not evidence that the code ran as written.

**Data handling.** The per-lab verdict table is keyed by a named person, so it stays at
`D:/lab-value-index-data/interim/p7g_eligibility.csv` under the standing rule in `.gitignore`.
`results/p7h_eligibility.txt` is tracked and names labs only in one narrow way: the ten that state in their own
public words whether they can host an external undergraduate, with the sentence and the URL. That is a quoted
fact about a lab's intake rather than a judgement about a person or a rank, and tracked files in this repo
already name labs that way in `results/p9d_project_targets.md`. No grade, no mentorship judgement and no
trainee appears in it; the one flagged sentence that turned out to be a trainee's own testimonial is described
rather than quoted, because a student's words do not go on disk here even unnamed. The screener shows the rule
verdict in its own three columns and never overwrites a hand verdict.

| # | Finding | Evidence | What was done |
|---|---------|----------|---------------|
| 69 | Only 129 of 370 shortlisted labs declare a fetchable page of their own, and 105 served one | 117 from ORCID, 12 from Wikidata, 241 nothing; 28% of the shortlist read | Reported as the binding constraint; the unread are labelled unread, never silent or closed |
| 70 | A keyless search engine cannot be used for this, so lab discovery has no scalable route | the endpoint answers a script with a bot challenge | ORCID and Wikidata used instead; no workaround attempted |
| 71 | The rules rediscovered both hand-found refusals verbatim, and invented none | 2 of 2 refusals, 0 false refusals, over 22 labs with a hand verdict | The refusal pass is kept as a filter over the whole shortlist |
| 72 | The rules find openings badly: 2 of 9, and 2 of 8 flagged openings are not routes | a trainee testimonial and a waiting-list sentence among the 8 | Every flagged lab carries its sentence and URL for the eye; nothing is acted on unread |
| 73 | Three rule defects were found by comparing against the hand read, one of which produced false refusals | "b.e." matching "be"; a 404 page read as a refusal; a department's intake read as the lab's | Each fixed with a named rule; the comparison is declared in-sample |
| 74 | A shell heredoc corrupted regex word boundaries into backspace bytes and suppressed every open verdict | 1 opening reported where there are 8; two stray control characters in one file | Repaired, the edited files scanned for control characters, and recorded rather than tidied away |
