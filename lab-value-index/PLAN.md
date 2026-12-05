# Lab Value Index: analysis plan

Status (4 Dec 2026): **P1-P3, P6, P8, P9 and P10 complete; P4 and P5 complete as decisions rather than scores; P7 a pilot.** `REPORT.md` is the final write-up and is the thing to read first. The headline of this round is the backtest: the trajectory term lowered out-of-sample accuracy at every weight, so it was cut from 0.4 to 0.1 and the pool rescored (section 21); the index adds +0.056 beyond past quality alone, and the valuation gap does not predict re-rating (+0.048), so the shortlist is 'strong and reachable', not 'mispriced'. CIDRE took three attempts and ended on an empirical baseline (section 22). 85 of the 370 shortlisted entries turned out not to be labs and are now named as such. P4 and P5 were built, measured and kept out of the score on the evidence (section 23). P7 at scale ran on 5 Dec (section 24): mentorship and capacity are now measured for all 370 shortlisted labs and both were declined as score terms, so coverage stays 0.57. P7b ran on 5 Dec (section 25): all 40 finalists hand-read; the rubric separates nobody, 8 finalists cannot be matched to a person at their institution, and the two highest-pitch labs are closed to this applicant in writing. P7g ran the same day (section 26): the eligibility question was asked of all 370, and only 105 labs publish a page a script can reach - the rules recover both hand-found refusals and almost no openings. Remaining: a second backtest formation date, real re-rating events for O2, duplicate-DOI collapse. The earlier status line for 23 Nov follows.

Status (23 Nov 2026): P1 done (91,158 candidates after the v2 nanomedicine topics); P2 scoring done, citation guard recalibrated, P2d integrity checks complete over the whole pool (sections 16-27, `DATA_AUDIT.md`); P7 people-signal pilot on 35 target labs. Section 15 (career tracks) added 19 Nov. Round 5 of the audit (21 Nov) finished every OpenAlex pass: the current-lab recount over the whole screen (6,229 PIs), same-institution and co-corresponding over the whole pool, then `p2f`, `p2g` and `p2h`. Measured screen 5,393. Group size does not drive the score (Spearman -0.21 against the gap), journal capture does not occur in this slice, and the labelled-vs-control separation settled at 22.9% against 13.1% once both sides had data (sections 25-27, `DATA_AUDIT.md`). P9 then ran early, ahead of P4-P6, because summer-2027 internship programmes close in December-February: `src/p9_shortlist.py` gives 370 reachable, topic-matched candidates across two evidence tiers at 57% score coverage (section 17); P9b then settled access (section 18): only 25 of the 370 have a live programme route, every India-specific bilateral route for summer 2027 has closed, and the earliest live deadline is ETH on 16 December 2026. P9d then re-ranked the shortlist for project-first outreach (section 19), which is the chosen approach: a small working project sent to the lab rather than an email. P9e builds the screener page itself (section 20): web/pi_screener.html, 7,261 labs, local only. Builds on the University Value Index (`../university-value-index/`) and on the draft report `deep-research-report(1).md` (the "LFAI" draft).

## 0. What this index is for

Find research groups that are strong now or rising, and under-recognised relative to that strength. Then pick the right one for each of three goals, which can be different labs:

1. A summer research internship (6–12 weeks).
2. A BS thesis (about a year).
3. A master's (1–2 years). PhD is scored too, as a reference.

The goal is a PI who will give you real time, working on something on the rise, in a lab that lets people try new things.

The two outputs are kept separate on purpose:
- **Valuation:** Fundamentals (FS) against Perception (PS), giving under-valued, fairly valued or over-valued. This mirrors the University Value Index.
- **Choice score per role:** FS pillars re-weighted for each goal, plus topic fit to you and whether the lab can actually take you.

## 1. Verdict on the draft report

The draft gets the architecture right: fundamentals against perception, field normalisation, fractional credit, keeping university prestige out of fundamentals, confidence grades and anti-gaming. Its main gaps:

1. **There is no test of whether the weights mean anything.** It proposes weights from judgment and a 30-lab pilot "checked against expert opinion". That would only confirm what we already believe. The University Value Index taught us the opposite lesson: growth and scale predicted re-rating, current quality was already priced in, and one hand-built guard made accuracy worse. This plan adds a point-in-time backtest (section 7) and learns the fundamentals weights from it.
2. **About a third of its indicators can't be collected for thousands of labs from open data.** Examples: instrument booking logs, lab floor space, grant success rate, overhead ratio, time to degree, student satisfaction surveys, teaching load, CPU-hours, and funding ROI per dollar. ROI is especially weak because grant amounts aren't comparable across countries and aren't public for China, Singapore or India. These are dropped or replaced with measurable proxies (section 3).
3. **Mentorship is the pillar you care about most, and the draft has no measurable indicator for it.** There is one: what happens to a lab's trainees. Do they get first-author papers? Do they go on to run their own groups? This can be measured from co-authorship histories and the Academic Family Tree.
4. **Awards are treated as fundamentals.** Lifetime honours are fame, so they go in Perception. Early-career competitive grants (ERC Starting, NSF CAREER and similar) are peer-reviewed bets on the future, so they go in Trajectory.
5. **"Hot topics" are scored by buzzword (AI, mRNA).** That rewards hype. It is replaced by a lab-specific early-mover measure: did the lab enter a topic before the topic took off, and do its papers there hold up?
6. **It has no adaptability pillar, no time-per-student measure, no test of fit to you, and no access check.** The access check asks whether the lab can take an outside undergraduate and what funding route exists. All four are added.
7. **Funding efficiency and research quality double-count citations.** Each indicator is assigned to exactly one pillar.
8. **Some claims need hedging.** The citations ÷ h² "self-citation" test is a weak signal and is used only as a flag. "Retraction Watch is not open" is out of date: Crossref has distributed the Retraction Watch database openly since 2023, and OpenAlex marks retracted works.

Kept from the draft:
- Fractional authorship.
- Percentile scoring within a peer group.
- Shrinkage for small and new labs.
- Confidence grades.
- The layered PI / lab / department / university structure, with university reputation counted only in Perception.
- A narrative profile alongside every score.

## 2. What is scored

| Entity | Definition | How it is detected |
|---|---|---|
| **PI-led group** (main unit) | An independent PI plus their trainees | OpenAlex author with at least 6 last-author or corresponding-author articles in 2021–2025 at the same institution. Split OpenAlex records are merged through ORCID. |
| **Multi-PI unit** | A joint lab, centre, cluster or institute where several PIs from different fields publish and train together | Two routes: a curated list (section 8), and detection from data, i.e. groups of PIs at one institution who share papers and trainees across at least two fields |

**Universe:**
- **Institutions: worldwide, with India included (updated 18 Nov).** Moving the data to D: lets us read OpenAlex's bulk author file (51 GB), so the universe no longer needs to be cut to a target list of universities. Every academic or research-institute author whose work is in the topics below is a candidate, wherever they are. That matters for the goal: under-valued labs are more often at less famous places. Company labs are excluded.
- **India:** IISc, the IITs, IISERs, NCBS/inStem, JNCASR, TIFR, CSIR labs (NCL, CCMB and others) and Indian universities all enter the same way. Indian-specific sources are listed in section 10. The University Value Index has no price for the IITs (they boycott THE), so their institution perception uses NIRF and QS ranks instead.
- **Topics:** a core list and an extended list of OpenAlex topics, kept in `src/topics.py`.
  - **Core:** hydrogels; bone and general tissue engineering; 3D bioprinting; electrospun biomedical fibres; silk biomaterials; supramolecular and block-copolymer self-assembly; self-healing polymers; soft robotics; elasticity and material modelling; cell mechanics; lipid membranes; colloid interactions; adhesion and tissue adhesives; machine learning in materials; material dynamics.
  - **Extended:** drug-delivery nanoparticles, polymer synthesis, photopolymerisation, soft sensors and actuators, micro-robots, protein structure and dynamics, colloids and emulsions, rheology, microfluidics, liquid crystals, DNA chemistry, force microscopy, stem-cell materials and conducting polymers.
  - **Who counts as a candidate:** at least 8 core-topic works, or at least 3 core plus 15 core-or-extended works. They must also be active (6 or more works in 2022–2025) and established (first affiliation in 2019 or earlier, 25 or more works).
- **Expected size:** about 30,000–60,000 candidate authors. These narrow to PIs using corresponding-author counts from the API (about 1,000 batched calls), then likely 8,000–15,000 PIs.

**Peer groups for percentiles:** field (OpenAlex subfield) × career stage, where career stage is years since independence: 0–5, 6–12, 13–20, over 20. A new PI is compared only with new PIs, and a gel lab only with gel labs.

## 3. Fundamentals (FS): pillars and measures

The FS feeds the valuation, so it contains no fame. Two coverage levels apply:
- **All PIs:** measures computable from OpenAlex for everyone.
- **Shortlist:** measures collected by hand-assisted extraction for the top ~300.

| Pillar | Measures | Coverage | Source |
|---|---|---|---|
| **Q. Research quality** | Fractional count of the lab's papers in the world's top 10% of their field and year; median field-weighted citation impact (FWCI) per paper, not the mean, so one hit paper can't carry a lab; share of citations that Semantic Scholar marks as "influential" | All | OpenAlex `fwci` and `citation_normalized_percentile`; Semantic Scholar |
| **T. Trajectory** | Growth in fractional top-10% papers (last 3 years against the 3 before); citation acceleration; recent competitive grants (ERC, NSF CAREER, JSPS, NRF, SNSF and similar); **early-mover score**, i.e. topics the lab entered 1–3 years before their global take-off | All, with grants added for the shortlist | OpenAlex works and topic growth; funder fields on works; grant databases |
| **M. Mentorship** | **Trainee launch rate**: share of the lab's early-career co-authors who later publish as last author elsewhere. Trainee first-author share: how often trainees, not the PI, are first author. First-author papers per trainee-year. Trainee retention to graduation. **Time to degree**: start to defence where thesis records have both dates; elsewhere, the span from a trainee's first to last paper in the lab. **Thesis impact**: number and field-weighted impact (FWCI) of first-author papers from each trainee's time in the lab. **Master's output**: how often master's students end up on a paper. (Where alumni go is now its own pillar, O, below.) | All (from co-authorship); thesis dates where national repositories have them | OpenAlex (includes some dissertations); Academic Family Tree; theses.fr API (France, start and defence dates); EThOS (UK, restored July 2026); DART-Europe, OATD/NDLTD, Germany's national library, Shodhganga (India); university repositories; lab alumni pages; ORCID |
| **O. Outcomes: where trainees go** (added 19 Nov) | One row per former member: academia (faculty, postdoc or staff, further study) or industry (R&D, founder, other), each **weighted by how good the destination is** (section 15a). Split into an academic outcome score and an industry outcome score, so the three career tracks can weight them differently (section 15c) | All for publishing alumni (OpenAlex later affiliations, company-affiliated papers, patents); lab pages, ORCID and LinkedIn headlines for the shortlist | Sections 14b and 15 |
| **C. Capacity: time for you** | Trainees per senior mentor (PI plus postdocs and staff scientists); PI admin and editorial roles; PI output far above field norms (a hyper-prolific PI can't be supervising everything); number of separate collaboration clusters the PI spreads across | Estimated for all; lab page roster and roles for the shortlist | OpenAlex; lab pages; Wikidata; university leadership pages |
| **A. Adaptability and openness** | See section 5. A one-sided bonus | All (not scored for PIs independent under 5 years) | OpenAlex topics and abstracts |
| **R. Resources** | Number and diversity of funders acknowledged on papers; competitive grants held; breadth of techniques, mined from abstracts (rheometry, SAXS, cryo-EM, AFM, MD, DFT, ML and others); co-authorship with large facilities (synchrotrons, neutron sources) | All, with grant amounts for the shortlist where public | OpenAlex funder fields and abstracts; CORDIS/ERC, UKRI, NIH, NSF, SNSF, Australian Research Council, NSERC, Japan's KAKEN grant database |
| **N. Network** | Quality of collaborators (their FS), international and industry co-authorship, membership of multi-PI units | All | OpenAlex co-author graph |
| **X. Translation** | Patents held, and patent families with the PI as inventor. **Patent citations to the lab's papers**: industry using the science, which is harder to game than patent counts. Startups founded by the PI, and **startups founded by alumni**: did the lab help students commercialise? Licences; clinical trials and medical devices that came out of the lab's biomaterials work | All for patent citations; the rest for the shortlist | Reliance on Science (patent-to-paper citations up to 2022, built on OpenAlex, Zenodo, non-commercial licence); Lens.org (free scholarly API token); PatentsView (USPTO, free key); EPO OPS (free registration); Google Patents public data; UK Companies House API (company officers); SEC EDGAR (US filings); OpenCorporates; university spin-off lists; Wikidata "founded by"; ClinicalTrials.gov API; openFDA device databases |
| **S. Stability** | **Retirement horizon**: years left before the usual retirement age in that country, estimated from career age, since real ages are rarely public. A PI moving or about to move. Member turnover and lab size over time, from archived lab pages. Funding cliff: main grants ending with no new ones | All for career age; the shortlist for the rest | OpenAlex; Wayback Machine CDX API (yearly snapshots of lab people pages, counted only); grant databases |
| **I. Integrity** | Penalty multiplier, section 4 | All | OpenAlex, Crossref, Semantic Scholar |

**Dropped from the draft:** facility utilisation logs, lab space, grant success rate, overhead ratio, time to degree, satisfaction surveys, teaching load, CPU-hours, funding ROI per dollar, conference acceptance rates (not relevant for materials) and hype-topic bonuses.

**How the FS weights are set:** the backtest learns them (section 7), starting from equal weights. They are reported three ways, as in the University Value Index: equal, judgment and learned.

## 4. Anti-gaming: your scenarios and how each is caught

| Way to game | Detector | Treatment |
|---|---|---|
| Tons of low-quality papers | Median FWCI and top-10% share, not counts. "Salami index": output per year far above the field-and-stage median, combined with a low median FWCI. Hyper-prolific flag at over 72 papers in a year (Ioannidis's definition) | Volume earns nothing by itself; the salami index lowers Q |
| Supervising lots of students | Trainees per senior mentor; first-author papers per trainee; trainee launch rate | Many trainees with few first-author papers or launches lowers M and C |
| Being last author on everything | Last-author share against corresponding-author share. **Honorary-authorship rate**: last-author papers where no co-author is from the PI's own group or institution. Fractional credit on large-team papers (over 20 authors) | Extreme values are flagged; credit is shared |
| Self-citation and citation rings | Author and group self-citation rate; **citation concentration**, i.e. how much of the lab's citations come from a few citing authors or institutions; Semantic Scholar's influential citations compared with total citations | Top percentiles flagged; citations from concentrated sources are discounted |
| Weak venues and paper mills | Share of output in journals delisted by Web of Science or put on hold; Problematic Paper Screener checks for the shortlist (its site, no bulk download); sudden output surges | Flag plus manual review |
| Retractions | OpenAlex `is_retracted`; Crossref's open Retraction Watch data | One retraction is noted; a pattern lowers I |
| Directorships and other big titles | Roles from lab pages, Wikidata and leadership lists | Handled in C, with a role-specific sign (section 6) |
| Big consortium papers | Fractional credit; papers with over 50 authors excluded from Q | — |
| A sudden jump after promotion | Output per year before and after the role change | Flag |

Every flag is a statistical signal, not an accusation. All flags are shown with their numbers, and flagged shortlist labs get a manual look.

## 5. Adaptability: your intuition, made measurable and fair

Measures:
1. **Topic drift with quality:** how far the lab's topic mix moved between 2016–20 and 2021–25, credited only if its papers in the new topics are cited at least as well as its core work.
2. **Early-mover score:** whether the lab entered rising topics before they rose.
3. **Machine-learning and AI uptake:** the share of lab papers using ML over time, and how far behind or ahead of its field it adopted ML. An "against AI" stance can't be read from papers, so that part stays qualitative for the shortlist.
4. **Room for students to explore:** how varied the topics of trainee-first-author papers are, and how many of them fall outside the lab's core topics.
5. **Cross-field collaboration:** new collaborators from other fields each year.
6. **PI background pivot:** the distance between the topics of the PI's own PhD and postdoc papers and the lab's topics today, plus the degree field from ORCID or the lab page. This is the only evidence available for **new PIs**, so it substitutes for measures 1–5 for them.

Fairness rules:
- Adaptability is a **bonus only**. A deep specialist with high quality and little drift scores neutral, not negative.
- High drift with low quality in the new topics counts as **fad-chasing**: no bonus, plus a style label.
- PIs independent for under 5 years are judged on measure 6 only, and their score is shrunk toward their cohort average.

Style labels, like the University Value Index styles:
- **Explorer**
- **Deep specialist**
- **Rising** (new and steep)
- **Fad-chaser**
- **Fading** (declining output or members leaving)
- **Overextended** (high output, low time per trainee)

## 6. Role-specific choice scores

Each role score is a stated-preference weighting of the FS pillars, plus fit to you (topic similarity to your work on hydrogels, biomaterials, computation and ML) and letter value. It is not learned. Pillars are percentiles from 0 to 100.

| Pillar | Internship | BS thesis | Master's | PhD (reference) |
|---|---|---|---|---|
| Q Research quality | 20 | 20 | 15 | 15 |
| T Trajectory | 15 | 15 | 15 | 15 |
| M Mentorship (incl. time to degree, thesis impact) | 10 | 15 | 20 | 20 |
| C Capacity / time | 10 | 15 | 15 | 10 |
| A Adaptability | 10 | 10 | 10 | 5 |
| R Resources | 5 | 5 | 5 | 5 |
| X Translation | 0 | 0 | 5 | 10 |
| S Stability (retirement horizon, moves, turnover) | 5 | 5 | 5 | 15 |
| Letter value / network (PS-linked) | 15 | 10 | 5 | 0 |
| Fit to you | 10 | 5 | 5 | 5 |
| **O Outcomes** (added 19 Nov; split by career track, section 15c) | 5 | 10 | 20 | 25 |

With O added, the other rows are scaled down in proportion so each column still sums to 100. Section 15c also adds an industry block whose weight depends on the track you pick.

**Translation (your point):** I agree with the direction, with one change of mechanism.
- **Internship:** a startup isn't bad in itself. The cost is a PI who runs a company and has little time. So translation counts as zero here, and an active founder or executive role counts against Capacity (C) instead.
- **Master's and PhD:** positive. It gives industry contacts and applied projects.
- **The risk** is that students' results get held back for patents, or students end up working for the startup. That gets a flag, not a bonus.
- **Career track (replaces the earlier on/off switch, 19 Nov):** you haven't decided between research and industry, so every lab gets an Academia, an Industry and a Balanced score for each role. See section 15.

**Age:** used only as the retirement horizon in Stability (S).
- It matters most for a PhD: a PI retiring mid-degree is a real risk.
- It matters a little for a master's, and not at all for an internship.
- Being young or old doesn't otherwise make a better mentor, and new PIs are already handled by their career-stage peer group.

**Directorship and admin roles:**
- **Internship:** no penalty. A busy, well-connected PI is fine for 8 weeks if a postdoc supervises you day to day, and a letter from them carries weight.
- **BS thesis:** small penalty. A year-long project needs regular PI contact, and its letter is the one your applications depend on.
- **Master's:** larger penalty.
- **PhD:** largest penalty.

This agrees with your ordering. One refinement: what matters is who will supervise you day to day, not the PI's title. So a director with three postdocs per student is penalised less than a director with none.

**Access:** a separate yes/no plus notes, not part of the score. Can the lab take an outside undergraduate, by which programme, and with what funding? This reuses `target_uni_labs_interns.md` and the earlier evidence files.

## 7. Validation: the backtest the draft lacks

**Formation dates 2006–2018, every two years (walk-forward):** at each date, features are computed only from works published by then, with the career stage and institution of that time. Older formation dates give longer outcome windows: by 2025 we can see where a 2006 lab's trainees ended up. Careers are traced back as far as OpenAlex goes, to the PI's own PhD papers whatever the decade. Affiliation data before about 2000 is thinner, so early careers get a lower confidence grade.

| Outcome (2019–2025) | What it tests |
|---|---|
| O1: fractional top-10% papers and median FWCI in 2021–2024 | Does FS predict future quality beyond past citations and beyond fame (PS)? |
| O2: **re-rating events**: a first Highly Cited Researcher listing, an ERC or similar major grant, election to an academy or a major award, a move to a better-priced university, a jump in citation rank | Does a high FS against a low PS (under-valued) predict recognition later? This is the stock-market test |
| O3: trainee launches by 2025, for trainees active in 2012–2016 | Do the mentorship measures predict real trainee careers? |
| O4: retractions or expressions of concern after 2018 | Do the integrity flags predict later problems? |
| O5 (added 19 Nov): **industry outcomes** by 2025 for trainees active in 2012–2016: later papers with a company affiliation, or later patents with a company assignee, weighted by employer tier (section 15a) | Do the lab's industry variables (section 15b) predict where its trainees land in industry? |

Method:
- Measured with rank correlations (IC), top-fifth against bottom-fifth spreads, and t-statistics beyond PS.
- Walk-forward over formation years 2014, 2016 and 2018.
- Bias checks by country, field, career stage, institution tier and lab size.
- Weights learned by ridge regression on O1 and O2, with gradient boosting as a check.
- Any guard that lowers out-of-sample accuracy is dropped, as the growth guard was in the University Value Index.

## 8. Multi-PI collaborative units

- **Curated starting list** (to be extended):
  - **German Clusters of Excellence:** livMatS Freiburg (living, adaptive materials, a close fit), 3D Matter Made to Order (Karlsruhe/Heidelberg), Physics of Life (Dresden).
  - **Dresden:** MPI-CBG with its Center for Systems Biology.
  - **Large institutes:** Wyss Institute, Crick, EMBL, Janelia, Arc Institute, CZ Biohub, ISTA, OIST (no departments).
  - **Netherlands:** AMOLF, ICMS Eindhoven, BaSyC.
  - **Asia and Middle East:** NUS Mechanobiology Institute, KAUST research centres, Westlake, RIKEN centres.
  - **India:** NCBS–inStem joint labs, IISc's interdisciplinary centres.
  - **Your example, Serendipity Lab:** couldn't identify it (decision 3).
- **Detection from data:** a network of PIs within each institution, linked by shared papers and shared trainees. Groups spanning at least two fields with dense joint output count as units.
- **How units are scored:**
  - Median and top-quartile member FS.
  - Interdisciplinarity: the variety of member fields, weighted by how different they are (Rao–Stirling diversity).
  - Share of output that is joint.
  - Unit trajectory.
  - Access programmes.
- Units are ranked alongside single labs, in their own table.

## 9. Perception (PS)

PS combines:
- the PI's career citations and h-index (cumulative fame);
- the institution's price from the University Value Index;
- lifetime honours (Wikidata, academy lists, Highly Cited Researchers status);
- Wikipedia presence and page views;
- senior editorial roles.

PS is used only for the valuation gap and for letter value. It never enters the FS.

## 10. Data sources

| Source | Gives | Access | Notes |
|---|---|---|---|
| OpenAlex | Works, authors, affiliations by year, topics, FWCI, percentiles, references, funders, abstracts, `is_retracted` | Free API; keyless budget is small (it ran out today) | Main source. Rough need: ~13,000 calls. About two weeks keyless, or about a day with your own free key (decision 1) |
| OpenAlex bulk files (public S3, free, outside the API budget) | The author file: 101 million records with yearly output and citations, h-index, topics, affiliation history and ORCID | Downloaded to `D:/lab-value-index-data` (51 GB) | Builds the candidate list with no API calls. The paper file is 744 GB, too large, so paper-level data still comes from the API |
| Semantic Scholar | Influential citations; checks author disambiguation | Free API; key on request | Integrity cross-check |
| ORCID | Education and employment history, PI background | Free public API | Not every PI keeps it updated |
| Academic Family Tree (Zenodo export, Nov 2025) | Mentor–trainee links; NSF/NIH grant links | Free download, about 1.7 GB, CC BY 4.0 | Ground truth for the mentorship measures; best for the US and biosciences |
| Crossref + Retraction Watch | Retractions, corrections | Free | — |
| Problematic Paper Screener | Tortured phrases, generated papers | Website only, no bulk download | Shortlist only |
| Wikidata | Awards (P166), positions held (P39), education | Free SPARQL | Patchy for young PIs |
| Clarivate Highly Cited Researchers lists | Recognition events | Public yearly lists | O2 outcome |
| CORDIS / ERC, UKRI Gateway to Research, NIH RePORTER, NSF Awards, SNSF P3, Australian Research Council portal, NSERC, Japan's KAKEN | Grants by PI | Free APIs or downloads | No open data for China, Singapore, Korea or India: use funders acknowledged on papers instead |
| DFG GEPRIS | German grants | Website, no API | Shortlist only, at a polite rate |
| Lab and department pages | Roster size, roles, intern evidence, instruments | Web | Shortlist only; counts only, no student names |
| UK equipment.data, EU MERIL, institutional core-facility pages | Instruments and infrastructure | Web | Shortlist only |
| University Value Index outputs | University price, materials gap | Local | Reused |
| Earlier evidence files (`strong_labs_sweep.md`, `labs_hosting_interns_evidence.md`, `target_uni_labs_interns.md`) | Pool of 2,750 authors, intern evidence, routes | Local | Reused |
| Theses: theses.fr API, EThOS, DART-Europe, OATD/NDLTD, Germany's national library, Shodhganga, university repositories | Time to degree, thesis output | Free | theses.fr gives start and defence dates; most others only the defence year |
| Patents and startups: Reliance on Science, Lens, PatentsView, EPO OPS, Google Patents public data, Companies House, SEC EDGAR, OpenCorporates, ClinicalTrials.gov, openFDA | Translation (X) | Free (some need a free key or registration) | Matching company officers to a PI needs a check by hand |
| Wayback Machine CDX API | Archived yearly snapshots of lab people and news pages | Free | Gives lab size, turnover and how long members stay. Only counts are stored |
| News: university newsrooms, EurekAlert press releases, GDELT (free news database), Media Cloud (free account), The Conversation author pages | Interviews, press coverage, controversies | Free | Shortlist |
| PI's own public writing and talks: lab blog, op-eds, Substack, talk pages and video descriptions, podcasts with published transcripts | Interests, attitude to new methods, how they credit students | Free | Shortlist; read, not scraped at scale |
| Bluesky public API, Mastodon | PI's public posts | Free, open API | Shortlist PIs only |
| LinkedIn (you're signed in) | PIs' public comments and posts (encouragement counter); alumni's current position only (outcome category), read from search-result headlines | Read-only, at the pace a person browses | Shortlisted labs. Alumni rows are stored without names (section 14c). The monthly search cap was reached on 19 Nov; search still returns top matches under the banner |
| Industry tiers and startups (added 19 Nov) | Employer R&D intensity and scale; startup funding and survival | EU Industrial R&D Investment Scoreboard (top 2,500 corporate R&D spenders, free from the EU JRC); Forbes Global 2000 and Fortune Global 500 lists; OpenAlex companies (works count and FWCI as a research-intensity proxy); Swiss Zefix, UK Companies House and US SEC Form D filings; university spin-off lists; public unicorn lists | Used for the destination-quality multiplier (section 15a) and lab industry variables (15b) |
| GitHub API, Zenodo | Lab software and data: open-science signal; tools you could contribute to | Free | — |
| RateMyProfessors | Undergraduate teaching ratings | Manual lookup only (its terms forbid scraping) | Mostly US and Canadian universities; rates lecturing, not research supervision. Low weight, shortlist only |
| India-specific | NIRF ranks (institution perception); IISc's thesis repository (supervisor and dates), Shodhganga and IIT repositories (time to degree); Indian funders acknowledged on papers in OpenAlex (ANRF/SERB, DST, DBT, CSIR, ICMR, DRDO, BRNS); early-career awards: Shanti Swarup Bhatnagar / Vigyan Yuva prize, Swarnajayanti, Ramanujan and INSPIRE Faculty fellowships, DBT/Wellcome India Alliance fellows, INSA young scientist medals, Infosys Prize | Free (public lists and repositories) | Indian grant amounts have no central database, so funding uses the funders acknowledged on papers. The integrity checks matter here: some Indian private universities showed citation-count inflation in the University Value Index |
| **Not used** | Google Scholar (no API, scraping blocked), Scopus/WoS/Dimensions/Crunchbase Pro (paid), PubPeer bulk (no open API), Reddit (blocked for my tools), Glassdoor, anonymous Chinese advisor-review sites (unverifiable) | — | — |

## 11. Phases

| Phase | Output | Check before moving on |
|---|---|---|
| P0 Decisions and keys | Answers to section 12 | — |
| P1 Universe | `pi_universe.csv`: PI, institution, field, career stage, merged IDs | 30 PIs you already know (Mao, Linghu, Kamperman, Walther, Sammalkorpi and others) are present and correctly attributed |
| P2 Bibliometrics | Works per PI; Q, T and trainee detection | Trainee counts against 20 lab rosters |
| P3 Integrity | Flags with their numbers | Look at the top-flagged cases by hand |
| P4 Adaptability and topic momentum | A, early-mover score, style labels | Spot-check that known pivots show up as drift |
| P5 Perception | PS | — |
| P6 Backtest | IC tables, learned weights, bias checks | Results reported whichever way they come out |
| P7 Shortlist enrichment (~300) | Roster size, roles, background, grants, instruments, intern evidence; **encouragement counter (14a)**; **alumni outcomes (14b, 15a): one anonymous row per former member** plus lab-level aggregates; industry variables (15b) | Coverage and confidence per lab; no names or profile links on disk |
| P7b Due diligence (~30–50 finalists) | One profile per PI: news, interviews, own writing, LinkedIn and Bluesky activity, alumni destinations in aggregate, startups and patents, rubric grades (section 14) | Each grade cites the posts or articles it rests on |
| P8 Multi-PI units | Units table | — |
| P9 Scores and screener (internship cut run early, 23 Nov) | Valuation, role scores, styles; a sortable page like the university screener, with a **career-track switch** (Academia / Industry / Balanced), an academia-vs-industry quadrant chart, and a **PI profile panel listing every former member's destination** (section 15e) | Stays local; not published |
| P10 Report | `REPORT.md` with a limits section | — |

Code reuse: the OpenAlex batch client, rank-normal scoring and backtest harness from `university-value-index/src/`.

## 12. Decisions needed before P1

1. **OpenAlex budget.** Either you create your own free OpenAlex API key (openalex.org, your own account; I never create accounts for you) and set the `OPENALEX_API_KEY` environment variable, or I collect keyless at about 1,000 calls a day over about two weeks.
2. ~~BS thesis at home?~~ **Decided 18 Nov:** Indian labs are included.
3. **Serendipity Lab:** send a link or the institution. I found only a single-PI neurosurgery lab in Florida with that name.
4. **Field scope:** are the topics in section 2 right? Add mechanics of soft solids? Drop condensates?
5. ~~Leaning academia or industry?~~ **Decided 19 Nov:** undecided, so every lab gets three scores (Academia, Industry, Balanced) and you choose in the screener. See section 15.
6. **LinkedIn private mode:** before the due-diligence reading, turn on Settings → Visibility → Profile viewing options → Private mode. Otherwise every PI I look at sees your name in "who viewed your profile", including PIs you plan to email later. It's your account setting, so I won't change it.

## 13. Limits and ethics

- Bibliometrics favour labs that publish in English and in indexed venues. Mentorship measures are proxies.
- Culture can't be seen in data. Talk to current students before committing.
- Integrity flags are not findings of misconduct.
- Scores are for your private decisions. Don't publish a ranking of named people.
- Students are never named. Former members are stored as anonymous rows (degree, years, destination, category), so a PI's track record can be seen without keeping files on named people.

## 14. People signals: how PIs treat students, and where alumni went (revised 18 Nov)

### 14a. Encouragement counter (all ~300 shortlisted PIs, not only the finalists)

The question: does the PI publicly congratulate or encourage their own students and alumni? Examples are thesis defences, awards, talks, papers, new jobs, and reposts with a personal note.

- **Where it is read:** the PI's public comments and posts on LinkedIn (the comments tab and the posts tab), Bluesky and the lab's news page. The window is the last 3 years.
- **What is counted:** the number of encouraging acts aimed at their own trainees, and the number of distinct trainees mentioned. A plain "like" doesn't count. A comment, a repost with text, or a news post does.
- **How it is used:** **positive only.**
  - Each PI gets a bonus of 0 to +5 points on the role scores. It is not part of the fundamentals score, because there is no history before LinkedIn to backtest it on.
  - PIs with no account, or who never post, get **0, which is neutral**. A quiet or introverted PI is never pushed below a lab with equal fundamentals, and the bonus is capped so it can't outweigh real differences in mentorship data.
  - The bonus is weighted a little more for the BS thesis and master's, where the PI's personal backing matters most.
- **Stored:** per PI, only the count, the number of distinct trainees, and 2–3 example links as evidence. No student names.

### 14b. Alumni outcomes (all ~300 shortlisted labs)

For each former lab member, two things are needed:
1. **When they left the lab:** the last year they appear on the lab's papers, its archived people pages, or their thesis record.
2. **Where they work now:** the current position shown on their public profile. Nothing else from the profile is read: no posts, comments, reactions or connections.

**Sources, in this order:**
1. The lab's own alumni page ("where are they now").
2. ORCID employment records.
3. Later affiliations in OpenAlex.
4. The current-position line on a public LinkedIn profile, used only when the first three are silent.

**Category and score for each alumnus:**

| Category | Examples | Points |
|---|---|---|
| Academia: independent | Faculty, group leader, PI | 5, plus up to 2 if the institution is highly priced in the University Value Index |
| Academia: postdoc or research staff | Postdoc, research scientist at a university or institute | 3, plus up to 1 for institution price |
| Academia: further study | PhD student, after a master's or BS thesis | 3, plus up to 1 for institution price |
| Industry: R&D | Scientist, R&D engineer, technical role that uses the training | 4 |
| Industry: founder | Founded or co-founded a company | 4 |
| Industry: other | Non-technical, or unrelated to the training | 2 |
| Unknown | Nothing public | Not counted, which lowers the confidence grade only |

**Updated 19 Nov:** the institution-price bonuses above are replaced by a general **destination-quality multiplier** (0.6–1.4) for every category, academic and industry, so alumni in objectively better places bring the lab more credit. See section 15a.

- **Fairness to recent leavers:** points are compared with what is normal for the time since leaving. Someone who left 2 years ago is expected to be a postdoc or in industry R&D, not yet faculty. Each alumnus is therefore scored against others with the same time since leaving and the same degree level.
- **Lab-level outputs:**
  - mean outcome score;
  - share in academia, industry R&D and startups;
  - median time to first position after leaving.
- **Role use:**
  - **PhD:** alumni outcomes weigh most.
  - **Master's and BS thesis:** the outcomes of former master's and BS students weigh most, i.e. did they get into good PhD programmes or jobs.
  - **Internship:** a small weight.
  - The career track (Academia, Industry or Balanced, section 15c) sets how academic and industry outcomes are weighted.

### 14c. Data handling (your rule: save nothing about individuals)

- **Updated 19 Nov (your request: click a PI and see where their students went).** Each former member is saved as **one anonymous row**:
  - degree level and role in the lab, years in the lab, year left;
  - destination organisation, position level, category (A1–A3, I1–I3);
  - destination-quality multiplier, source (lab page, ORCID, OpenAlex, LinkedIn headline) and match confidence.
- **Never saved:** names, profile links, photos, or anything else from a profile. Nothing about individuals goes into my notes.
- Lab-level aggregates are computed from these rows: counts per category, quality-weighted outcome scores (academic and industry), coverage. One example: "Lab X: 14 alumni found, 8 academia (3 faculty), 5 industry R&D, 1 founder; coverage 70%".
- Stored only on D: and shown only in your local screener. Not published.
- PI-level evidence links (14a) point to PIs' own public posts. PIs are public professionals, and the evidence lets you check any score.

### 14d. Pace and account safety

- LinkedIn is read at the pace a person browses (a few dozen profiles a session, spread over days), not in bulk. Anything faster risks LinkedIn restricting your account, and its terms forbid automated access.
- LinkedIn is the last source in 14b. Lab pages, ORCID and OpenAlex usually answer first, so it is mostly needed for alumni who went into industry and stopped publishing.
- Turn on LinkedIn private mode first (section 12, decision 6).

### 14e. Due diligence for the 30–50 finalists (unchanged)

The finalists additionally get:
- news, interviews and talks;
- the PI's own writing;
- startup and patent records;
- archived lab pages;
- the full rubric: credit-giving, celebrating trainees, curiosity including AI, supportive tone, openness to interns, time signals, and red flags from published reports. Each grade cites its evidence.

RateMyProfessors gets a manual look only (its terms forbid scraping, and it rates lecturing, not supervision).

## 15. Career tracks: academia, industry and balanced (added 19 Nov)

You haven't decided between research and industry, so every lab gets three scores for each role instead of one, and the screener lets you switch between them. Where alumni go matters most for a PhD or master's application and least for a BS thesis (section 15c).

### 15a. Where trainees go, weighted by how good the destination is

Each former member is one anonymous row (section 14c). Better destinations earn the lab more credit: **row score = base points × destination-quality multiplier (0.6–1.4)**.

| Category | Base | The quality multiplier comes from |
|---|---|---|
| A1 Faculty or independent group leader | 5 | Price of the institution in the University Value Index (or OpenAlex institution h-index mapped onto it, as in PS), and how strong the department is in the subfield |
| A2 Postdoc or research staff | 3 | The host institution's price; the host lab's own FS where the host PI is in our universe; +0.2 for a competitive fellowship (Marie Curie, EMBO, HFSP, SNSF, JSPS and similar) |
| A3 Further study (a PhD after a master's or BS) | 3 | Price and subfield strength of the programme's institution (University Value Index materials gap) |
| I1 Industry R&D or technical role | 4 | Employer tier (below) and role level |
| I2 Founder | 4 | Stage and traction: a funding round announced, a university spin-off label, still operating after 3 years |
| I3 Industry, non-technical or unrelated | 2 | Employer tier only |

**Employer tier, from open data only:**
- **R&D intensity:** the company's research output in OpenAlex (it lists companies as institutions, with works count and paper FWCI), and membership of the EU Industrial R&D Investment Scoreboard (top 2,500 corporate R&D spenders).
- **Scale:** Forbes Global 2000 and Fortune Global 500 lists.
- **Startups:** funding rounds from public announcements and registries (Swiss Zefix, UK Companies House, US SEC Form D), university spin-off lists, public unicorn lists.
- **Role level from the title:** scientist or engineer < senior < principal or staff < lead, manager or R&D director.

**Fairness:** rows are compared within the same degree level and time since leaving (section 14b), so a postdoc 2 years out isn't measured against a professor 10 years out.

### 15b. Industry variables for the lab itself

| Variable | Measure | Source |
|---|---|---|
| Industry co-authorship | Share of the lab's papers with a company co-author; number of distinct companies; their tier | OpenAlex (institution type = company) |
| Industry funding | Company funders acknowledged on papers; industrial sponsor consortia listed on the lab page | OpenAlex funders; lab pages |
| Patents and uptake | PI and trainee inventorships; patent families; patent citations to the lab's papers | Reliance on Science, PatentsView, Lens, EPO OPS |
| Startups | PI-founded and alumni-founded companies, their stage and survival | Registries, spin-off lists, news |
| Industry placement | Share of alumni in I1 or I2, and their quality-weighted score | Section 15a rows |
| Industrial training routes | Industrial PhDs and co-supervision (CIFRE in France, Industrial PhD in Denmark, EngD in the UK, company-sponsored students in Japan); company internships during the degree | Thesis records; lab pages |
| PI industry experience | Past company jobs, advisory roles | ORCID, lab pages, LinkedIn headline |
| Transferable skills | Techniques and software the lab trains people in (from abstracts); public code | OpenAlex abstracts; GitHub |

**Detecting industry placement at scale without LinkedIn:** a trainee's later papers with a company affiliation (OpenAlex), or later patents assigned to a company (PatentsView, Lens). LinkedIn only fills gaps on the shortlist, mostly people in non-publishing industry jobs.

### 15c. Three scores per role, and their weights

- **Academia score (AS):** academic outcomes (A1–A3 with quality), trainee launch rate, Q, T, network with strong labs, letter value.
- **Industry score (IS):** industry outcomes (I1–I2 with quality), the industry variables (15b), translation (X), transferable skills, and Q at a lower weight.
- **Balanced score (BalS):** labs good at both.
  - It is the **lower of the AS and IS percentiles**, so a lab must be good at both to rank high.
  - Plus a "two-way door" bonus: alumni who moved between sectors; a PI or co-supervisors with industry experience; industry co-authorship on high-quality papers.
  - The harmonic mean of AS and IS is shown as a check.

| Weight in the role score | Internship | BS thesis | Master's | PhD |
|---|---|---|---|---|
| O Outcomes (share of the role score) | 5 | 10 | 20 | 25 |
| Within O, academic : industry outcomes, **Academia** track | 80 : 20 | 70 : 30 | 80 : 20 | 85 : 15 |
| Within O, **Industry** track | 20 : 80 | 30 : 70 | 20 : 80 | 15 : 85 |
| Within O, **Balanced** track | 50 : 50 | 50 : 50 | 50 : 50 | 50 : 50 |
| Industry block (15b), Academia / Industry / Balanced | 0 / 5 / 3 | 0 / 5 / 3 | 0 / 15 / 8 | 0 / 20 / 10 |
| Translation X, Academia / Industry / Balanced | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 10 / 5 | 0 / 10 / 5 |

The other pillars are scaled down in proportion so each column sums to 100.

**Which alumni count for which role:**
- **PhD:** PhD alumni outcomes.
- **Master's:** master's alumni outcomes first, PhD alumni second.
- **BS thesis:** what happened to the lab's undergraduate and BS-thesis students, mostly the quality of the grad programmes they got into. Low weight overall.
- **Internship:** interns' later admissions, where known. Barely weighted.

### 15d. How the industry side is checked

- **Backtest outcome O5 (section 7):** for trainees active in 2012–2016, industry outcome by 2025 = later company-affiliated papers or company-assigned patents, weighted by employer tier. Test whether the lab's 2014 and 2016 industry variables predict it (rank correlation, top against bottom fifth), the same way as academic outcomes.
- **Calibration against hand-checked labs:** the ~35 labs already checked by hand (lab pages, ORCID, LinkedIn) show how much industry placement the scalable sources miss. Correct the scalable measure by the measured recall per field and country.
- **Robustness:**
  - Rankings are shown under all three tracks.
  - A lab whose rank changes a lot between tracks is labelled academic specialist or industry specialist.
  - A lab with a stable rank is labelled balanced.
- **Bias checks:** the usual ones (country, field, career stage, lab size).
  - LinkedIn under-covers China and Japan, so industry outcomes there rest on patents and company-affiliated papers.
  - Coverage is shown per lab.

### 15e. In the screener

- **Track switch:** Academia / Industry / Balanced, combined with the role selector (internship, BS thesis, master's, PhD).
- **Quadrant chart:** academia percentile against industry percentile. The top-right corner holds the balanced labs.
- **PI profile panel:**
  - The alumni table: one anonymous row per former member (degree, years, destination, category, quality, source, confidence).
  - Outcome bars by cohort.
  - Industry variables.
  - Encouragement evidence links and current lab size by role.

## 16. Data audit and integrity checks (added 19 Nov)

The full audit against the data-acquisition guide is in `DATA_AUDIT.md`. What it changed in the plan:

- **Screen rules.** No reputation floor (it would cut IISERs and missed Saveetha). Evidence tiers instead: *measured* (≥ 10 lab papers in 2021–25) enters the screen; *thin* (6–9) goes to a separate early-signal list. New exclusions: same-institution citation outlier, institution-level citation pattern, sub-group inside a senior PI's lab, two or more retractions as corresponding author.
- **Attribution.** PIs who moved in 2021–25 are scored on papers carrying their current institution (`p2d_integrity.py` recount); trajectory stays on career counts.
- **Alumni.** Track scores (section 15) use `p7_lab_outcomes.csv`: per degree tier, with lower and upper bounds for unfound alumni and the source mix. OpenAlex-only academia shares are upper bounds.
- **Privacy.** Anyone who knows the lab could identify most anonymous rows (88% unique on PI, role and destination). Anything leaving this machine shows category counts; destination organisations only for cohorts of at least 5, never with years or titles.
- **P6 backtest.** Rebuild the universe and top-10% flags from data available before each cut-off; the current universe holds only labs that survived to 2021–25.
- **Authorship convention (added 19 Nov, round 2).** The sub-group check is a percentile within the PI's own corresponding-authorship convention, not a flat cut: multiple corresponding authorship is a Chinese evaluation-driven norm (83% of Chinese PIs in our pool against 27% of US ones; Hu, Cai and Tian, *Scientometrics* 2025), and a flat cut penalised it as if it were dependence.
- **Institution-level citations.** Watch only, pending `src/p2e_cidre.py`, a CIDRE-style Poisson null model (Kojaku, Livan and Masuda, *Sci. Rep.* 2021) of expected citations from an institution to its own PI given institution appetite and the PI's subfield. Needs the citing-institution vectors that P2d began storing on 19 Nov; no extra API calls.
- **Mentorship (pillar M) is now evidence-led.** Trainee first-author output is the validated predictor of later independence (EMBL cohort: 3.2x; PI-prediction models rank first-author counts top, middle-author counts low), while a mentor's funding, publication rate and h-index showed no significant effect on trainee outcomes. So M stays on trainee first-author papers per trainee-year, PS stays out of FS, and alumni winning their own fellowships should be added to the outcome measure. No validated bibliometric composite for supervision quality exists; the one prominent attempt was retracted. Section 14 stands.
- **Quality-pillar robustness (added 19 Nov, round 2).** `src/p2f_quality_robustness.py` tests the indicator Q rests on: recomputed top-10% counts against the pipeline's own, the share of top-10% papers against an FWCI-based alternative (the top-10% share is known to be more classification-sensitive than mean-normalised scores), and each PI's share of MDPI, Hindawi and Frontiers papers against matched controls (those publishers had the highest measured impact inflation in 2022). Top 400 of the screen plus 400 controls, one call per PI.

- **Journal capture (added 20 Nov, round 3).** `src/p2g_venue_capture.py` applies Scanff et al.'s nepotistic-journal
  measure (PLOS Biology 2021) from the author's side: one grouped call per distinct main journal gives its 2021-25
  article count and its most prolific author's share, against which each PI's own share of that journal is read.
  Flagged only when the journal is large enough to judge and carries a fifth of the PI's output. Report only for now.
- **The flags' own sensitivity (added 20 Nov, round 3).** `src/p2h_positive_control.py` runs every flag over an
  institution with a published external finding about its citation practice, plus institutions without one, and
  reports each check's coverage beside its rate. First result: the check aimed at the reported mechanism has data for
  2 of that institution's 15 measured PIs, so the control is not yet scoreable. Extended the same day to the 14
  universities named by Meho and Akl (QSS 2025) plus that study's own 4-university control group: 109 measured PIs
  against 85. The checks do discriminate (any excluding flag 22.0% against 10.6%; the screen admits 17.4% against
  41.2%), and the control group exposed two rules pointed the wrong way, now fixed - see sections 19-20 of the audit.
- **Two exclusion rules corrected (20 Nov).** `flag_long_span` (career over 50 years, meant to catch merged records)
  fired on 8.2% of the elite control group and 0% of the labelled set: it was selecting seniority. Only a span over
  75 years now excludes (`flag_merged`, 79 people); the rest stay in the screen as `long_span_watch`. Underneath it,
  `first_year` turned out to be contaminated by the Unix epoch - 168 records start in exactly 1970 - which also
  mis-assigned career stage, inside which the valuation gap is ranked. 1970 is now read as missing. Measured screen
  5,940 -> 5,985; the top 300 kept 298 places.
- **Institution assignment (20 Nov, round 4).** The gap score is output minus institutional standing, so a wrong
  institution corrupts it in the direction that produces a recommendation. Counting concurrent affiliations cannot
  detect that (92% of the screen has 2+, 53% across 2+ countries: the list is byline-derived), but P2d's
  current-lab recount can, and it was only being run for PIs who looked like they had moved. It now runs for the
  whole screen, movers first then by gap, about 5,600 calls. P2d's check order also changed: the same-institution
  pass runs first, being the only check p2h can score against the external label.
- **Two diagnostics folded into `p2f` at no extra API cost (20 Nov).** Where the PI sits in their own byline, since
  corresponding authorship is a weak leadership proxy; and distinct co-authors per PI as a group-size proxy, since
  group size tracks paper volume far more than impact (Cook et al., PeerJ 2015). Both report only.
- **Round 5 (21 Nov): the passes completed, and what that changed.** The recount ran to 6,229 PIs, leaving 1,288
  scored on current-lab papers only and 2,730 outside the screen still carrying previous-lab output, labelled as
  such. Measured screen 5,985 -> 5,393. Three results came out of the diagnostics. Group size does not drive the
  score: distinct co-authors correlate 0.71 with paper count but -0.21 with the valuation gap and 0.07-0.09 with the
  quality terms, which closes the largest open risk to the construct. Journal capture is absent here: median journal
  PPMP 0.008 against Scanff et al.'s 0.029, and the capture flag fires on none of 942 PIs. And 18 PIs (1.9%) are
  corresponding *and* first author on 70%+ of papers with 20 median co-authors against 72 - individual researchers
  the index is currently ranking as labs, which the screener must label rather than the scorer exclude. The
  labelled-vs-control separation fell from 22.0% vs 10.6% to 22.9% vs 13.1% once both sides had data; the earlier
  figure was an artefact of processing order.
- **Still open after round 5.** CIDRE needs per-institution subfield baselines to be usable (one query per
  institution-subfield pair) and stays out of the screen until then; duplicate DOIs are not collapsed; and p2h
  cannot score eight of the checks because the labelled institutions' staff are mostly outside our topic pool, which
  no further calls will change.
- **Universe limit.** OpenAlex is broader and more linguistically balanced than Scopus and WoS but has weaker metadata, and some emerging countries are proportionally less represented in it. Country breakdowns in the output describe our sample, not national research systems.
- **P2d budget.** About 1 call per PI for the same-institution check and the recount; the rest of the pool continues after each daily reset (`python src/p2d_integrity.py`, resumable), then rerun `p2_scores.py`.

## 17. The internship shortlist: P9, run early (added 23 Nov 2026)

`src/p9_shortlist.py`. Summer-2027 programmes close between December and February, so the index has to produce an
applicable list now rather than after P4 and P6. It writes `results/p9_shortlist_internship.csv` (the whole measured
screen, ranked) and `results/p9_shortlist_summary.txt`. No API calls.

**Reachability is a column, not a filter applied to the ranking,** and it has four values: `program country` (a
well-established funded route, 20 countries), `second tier` (routes exist but are fewer or university-run, so each
needs checking per lab: HK, TW, NZ, IE, PT, CZ, PL, GR, TR), `india domestic` (not abroad, so not the stated goal,
but the fallback) and `other`. Every PI stays in the CSV; `shortlist` marks the ones taken. The 3,796 Chinese labs
are outside the reachable groups because of that constraint, not because of their scores. Edit the country lists,
not the score.

**Two tiers, because the early-signal list is where a new PI is.** Tier A is the measured screen, 10 or more
corresponding-author papers, 5,393 PIs. Tier B is the early-signal list, 6-9 papers, 1,868 PIs of whom 707 are new
and 490 early-career. Tier B was excluded from the first version, which was wrong for this role: a new PI has both
the time and the reason to take an undergraduate, and the least evidence to judge them on. That trade is now
explicit rather than hidden behind an evidence threshold. Percentiles are ranked within stage **and** tier, so a
tier-B score is never compared with a tier-A one.

**The shortlist is top-N per (tier, reachability) group,** set in `N_PER_GROUP`, so no group is crowded out by
another: 150 + 40 + 30 for tier A across program, second-tier and domestic, and 100 + 25 + 25 for tier B. 370 PIs
in total out of a 7,261 pool.

**The score is partial and says so.** Of the 105 raw weight points in the internship column of section 6, 60 are
measured: Q (20), T (15), letter value (15, PS as the proxy) and fit (10). Mentorship, capacity, adaptability,
resources, stability and outcomes need P4 and P7, so every row carries `score_coverage = 0.57`. This is a candidate
list for enrichment, not a ranking to apply from.

**Letter value and the valuation gap pull in opposite directions,** and both are reported rather than collapsed. The
gap rewards low institutional standing, which is the point of the index; an internship letter is worth more from a
recognised institution. The shortlist's median gap percentile is 69, not 99, and Spearman between the internship
score and the gap is about -0.06, so the two views are close to independent. Use the gap to find undervalued labs
and the internship score to decide what eight weeks there would be worth.

**Fit is the repository's own topics.** `FIT_TOPICS` lists the OpenAlex topics of the work already done here -
nucleoside hydrogels, coacervate and adhesive QSPR, the LCST model, aggregation kinetics, ML in materials - so fit
means overlap with what can already be written about in an application. The first version used the universe's own
core/extended split, which saturated at 100 for half the pool and therefore contributed nothing; the topic-overlap
version gives a shortlist median of 31% against 0% across the screen, and it changed the top of the list.

**What it produced.** 370 PIs: US 120, IN 55, HK 31, KR 19, DE 17, SG 14, GB 13, TW 13, CH 11, NL 10, AU 9, CA 8.
117 early, 98 established, 91 new, 64 senior; median 14 current-lab papers. 108 carry at least one watch, shown and
not excluded, and none is one of the 18 individual researchers p2f identified. 19 are already covered by the P7
pilot, so 351 have no people-signal evidence.

Tier B earns its place on inspection: its top is dominated by new PIs doing machine learning for materials and
chemistry and computational mechanics, which is the closest match in the whole pool to the work already in this
repository, and every one of them was absent from the first version.

One caveat on tier B that the stage column resolves: thin evidence means few corresponding-author papers **in our
topics**, not a small lab, so 671 of its 1,868 are established or senior PIs whose main work lies outside the
universe. The highest-fit PI on the whole shortlist is one of them, an established adhesion chemist with 0.84 of
their topic counts in the repository's own topics. Read the stage column, not the tier, to tell a new PI from an
established one with a side interest.

**Next, and it is the deciding step: Access.** Section 6 keeps access out of the score deliberately - it is a yes/no
plus notes. Whether a lab can take an outside undergraduate, through which programme, and with what funding is what
actually determines where to apply, and none of it is in OpenAlex. That means P7b-style enrichment on a narrower cut
than 150, probably the top 40-50, reusing the pilot's `intake_evidence` field.

## 18. Access: the deciding filter (added 23 Nov 2026)

`src/p9b_access.py` plus the hand-researched table `data/access_programmes.csv` (18 programmes, each with a source
URL and the date it was checked). Section 6 keeps access out of the role score on purpose, as a yes/no plus notes.
Output: `results/p9b_access.csv` and `results/p9b_access_summary.txt`.

**Only 25 of the 370 shortlisted labs have a live programme route, 7%.** By route: CUHK SURP 10, NTU Global Connect
6, KAIST KAI-X 5, Amgen Scholars Asia at NUS 3, ETH SSRF 1. By country: HK 10, SG 9, KR 5, CH 1.

**Every India-specific bilateral programme for summer 2027 has already closed.** Mitacs Globalink closed 16 September
2026 (confirmed on the Mitacs page, no late submissions, and the India route now runs through AICTE and may be
restricted to B.Tech and B.E. degrees); Khorana around 7 October; DAAD WISE around 1-10 November; S.N. Bose in the
autumn, and it needs an IISc nomination earlier still. The next cycle for all of them is summer 2028, which is the
one to plan for properly rather than scramble at.

**Two routes are structurally shut, not late.** DAAD RISE Germany is only for undergraduates at North American,
British and Irish universities, which removes the main funded route into all 17 German labs. Amgen Scholars US and
NSF REU both require US citizenship or permanent residency. That last one matters most: the 120 US labs are the
largest block on the shortlist and have the weakest access, with Caltech SURF the exception that takes international
students on campus.

**Still live, soonest first.** ETH SSRF on **16 December 2026** (CHF 4,000 plus travel, all nationalities, but run by
the Computer Science department, so a computational project qualifies and wet-lab work does not); Caltech SURF around
22 February 2027 (open since 1 November, international students eligible on campus, visiting students need a GPA of
2.5/4.0, which 8.4/10 clears); Amgen Scholars Asia at Kyoto and NUS, whose Asia track accepts enrolment at any Asian
university; KAIST KAI-X, expected to open in January 2027, whose 2026 rule of 3rd and 4th-year overseas undergraduates
in the natural sciences fits exactly; CUHK SURP and NTU Global Connect, both around mid-February on aggregator
estimates. NTU Global Connect states graduation in 2026 or 2027, so a 2028 graduation probably falls outside it: one
email settles that before any effort goes in.

**Verified, 23 Nov: one of the two live leads evaporated and the other changed shape**
(`results/p9c_action_eth_caltech.md`). ETH SSRF is confirmed open to 16 December 2026 at 13:00 CET, CHF 4,000 plus
travel and visa, and a spring-2028 graduation qualifies - but it places fellows in a **Department of Computer
Science** group, and none of the nine ETH labs in our pool is one, because the pool is built from topics D-INFK does
not publish in. The first `p9b` run counted it as a route for the one shortlisted ETH lab; that was wrong, and the
programme table now has a `dept_required` column so an institution-wide name cannot stand in for a department-wide
reality. Live routes fell from 25 to 24. Caltech SURF is confirmed real: 22 February 2027, awards 1 April, 10 weeks
in person, visiting students need GPA 2.5/4.0, international students eligible on campus with the visa handled after
the award. Its binding constraint is not the date but the mentor, who must agree in advance **and contribute
financially to the award**, so the operative deadline is mid-January. Caltech's generative-AI policy applies to the
proposal and this project is covered by it.

**The route-first view is the part worth keeping.** `route_first()` inverts the search: for each live programme it
lists everyone in the pool at that institution, shortlisted or not. That found what the lab-first shortlist missed -
Caltech has four pool PIs and none reached the shortlist, including a mechanics and metamaterials lab and an
autonomous materials-discovery lab, while the one open US route is at Caltech. ETH has nine, one shortlisted,
including a lab already in the P7 pilot at fit 0.53.

**So the honest conclusion.** For most of this shortlist there is no form to fill in, and the route is a personal
email to the PI asking whether they have grant money for a visiting undergraduate and can support a visa. That is
how a lot of these internships actually happen, and it is where the index earns its keep: not by finding a
programme, but by deciding whom to write to. The next step is a per-lab intake check on a narrow set - does the group
page mention interns, visiting or project students - reusing the pilot's `intake_evidence` field, and only for the
labs where the email is actually going to be sent.

## 19. Project-first targets (added 23 Nov 2026)

`src/p9d_project_targets.py`, output `results/p9d_project_targets.csv` and the written-up
`results/p9d_project_targets.md`. The brief changed: the approach is a small working project sent to a lab, not a
cold email, so the selection question changed with it. Not "what is this lab worth" (P9) and not "is there a
programme" (P9b), but **can something be built that this lab will recognise, before having access to anything of
theirs**. That is a measurable property of the lab: 40% share of output in computational topics (keyword match on
topic names), 30% topic overlap with this repository, 30% reachability from career stage and group size, since new
PIs in small groups read their own mail.

**38 of the top 40 are new or early-career, and only 2 of the 40 have a live programme route.** Both facts support
the mode: project-first outreach does not need a programme, and it is aimed at the people most likely to answer.
Median computational share is 0.46 on the targets against 0.00 across the shortlist.

Recent titles for the top 30 were pulled from OpenAlex (about 30 calls) so each target shows what there is to build
against, with author counts, because a three-author paper means the PI is still at the bench. Four were picked to
act on: Tu C. Le at RMIT, whose own 2026 paper is machine learning for adhesion assessment and is therefore the
adhesive QSPR project in a lab; Siddhant Kumar at Delft, learning constitutive behaviour with input-convex networks;
Francesca Grisoni at Eindhoven, whose two-author 2025 paper on evaluation choices distorting outcomes is the subject
of the leakage audit; and N. M. Anoop Krishnan at IIT Delhi, who needs no visa.

**The list also caught one of our own failures, which is the useful part.** The 26th-ranked target's 2025-26 output
is a 25-author battery review, a consensus-algorithm paper and a bibliometric study of public-administration
journals. That is not a research line, it is what a merged OpenAlex author record looks like, and it is exactly the
failure mode section 24 of the audit documents. A high score is a pointer to check, never a verdict, and the write-up
says so by name.

## 20. The PI screener page (added 23 Nov 2026)

`src/p9e_screener.py` fills `web/pi_screener_template.html` and writes `web/pi_screener.html`: 7,261 labs, 2.3 MB,
one compact record each. Built the same way as the university screener and sharing its design tokens, so the two read
as a family.

**What is on it.** A sortable, filterable table of the whole pool with the shortlist on by default: pitch score,
internship score, valuation gap, topic fit, computational share, quality and letter-value percentiles, lab papers,
access verdict and watches. Quick views for the shortlist, the project-first targets, labs with a live route, closest
to our own topics, India, and no watches. Click a name for the full record, including the P7 people signals where
they exist - intake evidence, alumni coverage and destination shares, the encouragement rate - and an explicit "not
in the pilot, so the score is partial" note where they do not, which is 7,223 of the 7,261.

**The chart is the tension, not a decoration.** Valuation gap across, internship score up, coloured by access route.
It shows what section 17 argued in prose: the two views are nearly independent (Spearman about -0.06), so a lab in
the top right is rare. Three colours, all from the sibling page's existing palette rather than a new one, because the
dataviz skill's validator was not available on this machine to check a new set; nothing is identified by colour
alone, since the same facts are columns in the table.

**Two rules the page enforces rather than states.** Alumni appear only as shares and counts - no name, link or
OpenAlex id for any former member, in the page or in the data behind it. And the page stays local: it ranks named
researchers on 57% of the intended evidence, so the footer says in plain words that it is a reading list for one
student's own decisions and not something to publish or share. The coverage caveat sits above the table, not in a
footnote.

**Checked, and what was not.** The template's own JavaScript was exercised in the browser with real records pushed
into it: sorting, every filter and preset, the profile dialog, the CSV copy and the scatter all behave, with no
console errors, in light and dark. The 2.3 MB build itself could not be opened in the pane, which cannot load
`file://`, so it was verified structurally instead - one script block, no `</script>` or line-separator characters in
the data, every placeholder replaced, and the data line parses as JSON. The generator now escapes those sequences so
that stays true as the data changes.

## 21. P6, the backtest, and the weight it changed (added 4 December 2026)

`src/p6_backtest.py` and `src/p6b_reweight.py`. One formation date, 2020, because the store holds three fixed
windows per PI; features from 2011-20, outcome 2021-25, 11,443 PIs in the main cohort.

The result is in `results/p6_backtest.txt` and section 28 of `DATA_AUDIT.md`. In short: the trajectory term
lowers out-of-sample accuracy at every weight, so under this plan's own rule it had to go. `p2_scores.W_T` is
now 0.1 instead of 0.4, the pool is rescored, and P9, P9b, P9d and P9e were rebuilt on the new scores. The
screen keeps 86% of its members and 291 of the top 370 by gap survive; the project-first list keeps 24 of its
top 40 and its first entry.

Two findings that no weight fixes, both of which belong in the report rather than in the code. Past quality
alone predicts future quality slightly better than the whole index does, so the index earns its keep on the
margin (+0.056 beyond that single number), not on its headline correlation. And the valuation gap predicts
later citation acceleration at +0.048, which means the under-valuation thesis is not yet validated; O2 needs
real re-rating events, which needs Wikidata and funder data this phase did not have.

The backtest also leaves a bias worth stating in the report: the score is least predictive for small labs
(IC 0.306 in the smallest quartile against 0.618 in the largest), and the shortlist deliberately favours small
labs, so the two work against each other.

## 22. P2e2, P2e3 and P8 (added 4 December 2026)

`src/p2e2_cidre_baseline.py` is kept although it failed, because it is the measurement that rules out a whole
family of repairs: own-institution citing shares are percent-scale and any proportional-to-size null predicts
sub-percent. `src/p2e3_cidre_empirical.py` replaces it, comparing each PI with the other tested PIs at their
own institution. 4.4% flagged, and the labelled-set direction is right for the first time. Sections 29 of
`DATA_AUDIT.md` has the numbers.

`src/p8_units.py` does the detection half of P8 from shared best-cited papers: 363 institution-local units of
3 to 25 members. The curated half of section 8 is reported as pool coverage, which is the only honest thing to
do with it, since half the named institutes have one or two PIs in this topic pool or none at all.

P8's output is deliberately not ranked beside single labs. The graph is a floor, so an absent unit is absent
evidence, and one table holding both would read as a finding about who collaborates.

## 23. P4 and P5 (added 4 December 2026)

`src/p4_adaptability.py`, on the shortlist, builds measures 1, 3 and 6 of section 5 and says why 2, 4 and 5
are absent. Styles are assigned for 203 of 370; Fading and Overextended need roster evidence P7 has not
collected and stay unassigned. A is a bonus in [0, 1] and is **not** in FS: it correlates +0.003 with the gap,
so it measures something else and is shown as a label in the screener instead.

`src/p5_perception.py` adds the honours and Wikipedia terms section 9 asks for, from Wikidata and the Wikimedia
pageviews API, both outside the OpenAlex budget. The result is a decision not to use them: 14.1% coverage
would move gap percentiles by a median 0.19. `PS_prelim` stays. The editorial-roles term has no open source and
is not approximated.

Both are documented in sections 31 of `DATA_AUDIT.md`, including the `first_year` bug that silently disabled
the shrinkage rule for recently independent PIs.

## 24. P7 at scale (added 5 December 2026)

`src/p7c_people_at_scale.py` measures mentorship (M), capacity (C) and trainee outcomes (O) from OpenAlex
co-authorship for 795 labs, including all 370 shortlisted, at about 3 calls per PI. `src/p7d_mentorship_validation.py`
tests them. Section 32 of `DATA_AUDIT.md` has the numbers; the decisions are:

- **M is displayed, not weighted.** Trainee first-author papers predict a trainee becoming independent, and the
  within-lab test is the strong form of that claim: +0.174 on 1,594 trainees in 212 labs, every lab-level
  confound held fixed. At lab level the same measure gives +0.095 (p = 0.13) and +0.092 beyond Q. The score is
  applied to labs, so the 20 points section 11 reserves for M stay unspent.
- **C is declined in both directions.** Lab papers per year predicts the launch rate at +0.181 beyond Q
  (p = 0.003), which is the opposite of the sign section 11 intends, since capacity is meant to reward a lab
  with time for a student. Entering it positively would pay twice for productivity and would lean on a launch
  proxy a paper count can buy.
- **O is not scored at all.** 144 of the 370 shortlisted have no departed trainee, because the shortlist is
  deliberately early-career. Scoring those zero would punish a lab for being new, which is what the
  career-stage peer groups exist to prevent.
- **Score coverage stays 0.57**, not 0.87. The pillars are measured; they are not in the score, and coverage
  reports the latter.

Section 7's two arms are now settled differently than planned: the walk-forward formation dates stay unbuilt,
but O3 has run once, on a sample that could carry it. The methods section 14 lists that need a person reading
lab pages — encouragement counts, roster roles, alumni pages, intake evidence — remain P7b work on a narrow cut,
and the P7c result is the argument for keeping that cut narrow.

## 25. P7b, the hand read (added 5 December 2026)

Section 11 gave P7b "30–50 finalists" without saying which. It now has a definition in code, so the cut can be
redone after any rescore: shortlisted in P9; the access route open to this applicant (not "ineligible for the
programme", not "2027 round closed"); then every lab with a live programme route — they carry deadlines, so a
wrong call there costs an application slot — plus the highest-pitch direct-contact labs up to 40. That is 40
finalists, 24 on a route, in 11 countries. 14 are read.

Three scripts, in the order they run:

- `p7e_finalists.py` picks the cut and lays out the sheet. No API calls.
- `p7e_apply_reading.py` folds `interim/p7e_reading.json`, the reader's notes, into the sheet, the anonymous
  alumni rows and a lab-level aggregate. It is the only thing that writes the derived files, so a re-read is
  reproducible, and it is idempotent.
- `p7f_handread_check.py` asks whether the reading can be done, whether the P7c launch proxy survives the
  destinations a person read, and whether the rubric adds anything the cheap signals have.

`p7c_people_at_scale.py` gained a third arm, `--arm handread`: the labs with at least 5 page-read destinations,
so the proxy can be measured on exactly the labs where ground truth exists. 21 labs, about 40 calls.

**The result, in short.** The rubric separates nobody at this n and is not in any score. Two of 14 finalists
publish alumni destinations; 3 of 14 publish anything that counts as crediting or celebrating a trainee. Where
a lab does keep pages, the hand read sees what no bibliometric source can — one lab names 12 former
undergraduate interns, which is the internship pillar's own signal. And the reading paid for itself once: the
P7c launch proxy's *level* turns out to be close to the real faculty rate (22.1% against 19.8% on 9 labs),
correcting REPORT section 4a's worry, while showing no sign of ranking labs the way their own alumni pages do.

**Data handling, unchanged from 14c.** Graded judgements about named people stay on D: and in the local
screener: `interim/p7e_profiles.csv` and `interim/p7e_reading.json`, never the repo. `results/p7e_finalists.csv`
and `results/p7e_hand_read.csv` are gitignored too, because both start with `display_name` and the standing
rule is that such a file is a published ranking of named people. The only tracked P7b output is
`results/p7f_handread.txt`, which labels the graded labs A–E. Alumni are one anonymous row each.

**Decision 6 is still open and now blocks something.** Without confirmed LinkedIn private mode, reading a PI's
profile would show the user's name to people they plan to email, so 14a's encouragement counter was taken from
labs' own news and awards pages instead. That is why celebration evidence exists for 3 labs and not 10.

**Finished the same day: all 40 read, and section 14e turns out to be the wrong instrument.** The rubric
separates nobody (every correlation against the cheap signals |r| < 0.21 at n = 30, and the 14-lab near-signal
of -0.457 against pitch score became +0.077). What the reading does settle is two things the rubric never asked
about, both recorded in DATA_AUDIT section 34:

1. **8 of the 40 finalists cannot be matched to a person at the institution the shortlist assigns them** - no
   profile, no directory entry, no group page. One ranks 4th of 40. All P7b statistics are computed over the 32
   identified, and the screener says so on the other eight rows.
2. **The "Join us" page decides the application, and two labs say no in writing - at pitch ranks 1 and 3.** One
   cannot sponsor visas for visiting students; the other "cannot host undergraduate students from other
   universities". So the schema gained an `eligibility` field (open / closed / silent, with the lab's own
   sentence) and the screener leads with it. 9 open, 2 closed, 16 silent, 5 unreadable.

The same reading found the most useful single item in the project: a finalist the shortlist still places at
EPFL, who moved to Jena in 2023, runs a standing mentoring programme open to bachelor's students anywhere in
the world, applied for by one email.

**What section 14 should say, on this evidence.** 14a's encouragement counter and 14e's seven grades are not
measures: at best 9 of 32 labs publish anything about crediting a trainee and 5 about celebrating one. The
reading that pays is eligibility and identity, which are facts, cost one page per lab, and change which
applications get written. If P7b is ever rerun, read the Join us page first and the rubric last.

Remaining after this: a retry on iterm.cuhk.edu.hk, the LinkedIn pass if private mode is turned on, a second
backtest formation date, real re-rating events for O2, and duplicate-DOI collapse.

## 26. P7g, eligibility over the whole shortlist (added 5 December 2026)

P7b's verdict on its own rubric was that the decisive page is "Join us". That question is a fact rather than a
judgement, so it scales where the rubric does not, and this section asks it of all 370 shortlisted labs instead
of 40. Two scripts: `p7g_eligibility_scan.py` (stages `orcid`, `wikidata`, `handread`, `fetch`, `classify`, each
cached on D: so a rerun resumes) and `p7h_eligibility_report.py`, which writes the tracked
`results/p7h_eligibility.txt`.

**Where a lab's URL comes from, and why it is not a search engine.** A keyless search endpoint answers a script
with a bot challenge. This project does not work around bot detection, and guessing institutional URL patterns
would invent a source instead of finding one. So the URL comes from what the researcher asserted themselves:
ORCID `researcher-urls` for 117 labs, Wikidata's official-website property for 12 more, nothing fetchable for
the remaining 241. robots.txt per host, 1.5 s between requests, the project's generic User-Agent, and profile
databases (Scholar, Scopus, ResearchGate, LinkedIn) recorded but never fetched.

**The result.** 105 labs served a readable page, 28% of the shortlist. Of those, 2 refuse an external
undergraduate in writing - the same two P7b found by hand, rediscovered word for word, at pitch ranks 1 and 3 of
370 - 8 state a route, and 95 say nothing on the subject. Feeding P7b's own pages back through the same rules
gives the only honest measure of what the rules are worth: on 22 labs with both a hand verdict and a readable
page, refusals 2 of 2 with no false refusals, openings 2 of 9. **A refusal is a sentence; an opening is a
programme, an address or a list of past interns.** So the pass is kept as a refusal filter and an index of
pages to open, and the eye decides. Three rule defects and one tooling defect found along the way are in
DATA_AUDIT section 35, including a shell heredoc that corrupted regex word boundaries and silently suppressed
every open verdict.

**What section 11 should say, on this evidence.** Due diligence has two halves that behave completely
differently. The half that asks what a lab will take on is cheap, scalable, and changes which applications get
written; the half that grades how a PI treats students is expensive, unreadable for most labs, and separates
nobody. A future round runs the eligibility half over the whole shortlist first and reads by hand only the labs
that survive it.

**Data handling.** `interim/p7g_eligibility.csv` is keyed by `display_name` and stays on D: under the standing
rule. The tracked report names labs only where they state their own intake in public words, with the sentence
and the URL - a fact about a lab, not a judgement about a person - and describes rather than quotes the one
sentence that turned out to be a trainee's testimonial.
