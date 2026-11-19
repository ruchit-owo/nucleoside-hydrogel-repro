# Data audit: where the Lab Value Index data can mislead (19 Nov 2026)

This audit checks the index's data against the data-acquisition guide (`lab_value_index_data_acquisition.md`, 19 Nov).
Each finding gives the evidence from our own data, what changed, and what is still open. All numbers are counts or
shares; no names. Code: `src/p2_scores.py`, `src/p2d_integrity.py`, `src/p7b_outcome_summary.py`.

## Summary

| # | Weakness | How big | Status |
|---|---|---|---|
| 1 | Labs with very few papers topped the shortlist | 93 of the top 300 had < 10 lab papers in 2021–25 | Fixed: evidence tiers |
| 2 | The proposed reputation floor would have cut good labs and missed the real problem | It would remove IISER Mohali, Kolkata, Bhopal and Tirupati; Saveetha sits at the 41st percentile | Dropped |
| 3 | Institution-wide citation schemes passed the citation guard | Saveetha PIs at gap percentiles 0.96 and 1.00 | Fixed: same-institution check (1,671 of 8,781 pool PIs so far, top first) |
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

## Effect on the shortlist

Re-scored with every change (same base rules as before: FS in the top 25% of stage, citation guard clean):
- **Main screen:** 5,940 PIs (8,781 before), plus 2,469 on the early-signal list. 299 of the new top 300 have had every check.
- **Old top 300:** about 130 drop out: 99 have too few current-lab papers, the rest are sub-groups, same-institution outliers or PIs with two or more retractions.
- **New top 300:**
  - Median of 19 current-lab papers.
  - 83 are at institutions in the bottom 10% for reputation (141 before). Some low reputation is expected, because finding under-valued labs is the point.
  - 32 are scored on current-lab papers only.
  - 26 carry one retraction (shown, not excluded).
  - 22 are on the sub-group watch and 20 are co-led units.
- **India:** 145 PIs pass, 34 of them at IISc, IITs or IISERs, plus 75 on the early-signal list.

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
