# Lab Value Index: analysis plan

Status (19 Nov 2026): P1 done (91,158 candidates after the v2 nanomedicine topics); P2 scoring done, citation guard recalibrated, P2d integrity checks running (section 16, `DATA_AUDIT.md`); P7 people-signal pilot on 35 target labs. Section 15 (career tracks) added 19 Nov. Builds on the University Value Index (`../university-value-index/`) and on the draft report `deep-research-report(1).md` (the "LFAI" draft).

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
| P9 Scores and screener | Valuation, role scores, styles; a sortable page like the university screener, with a **career-track switch** (Academia / Industry / Balanced), an academia-vs-industry quadrant chart, and a **PI profile panel listing every former member's destination** (section 15e) | Stays local; not published |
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
- **Universe limit.** OpenAlex is broader and more linguistically balanced than Scopus and WoS but has weaker metadata, and some emerging countries are proportionally less represented in it. Country breakdowns in the output describe our sample, not national research systems.
- **P2d budget.** About 1 call per PI for the same-institution check and the recount; the rest of the pool continues after each daily reset (`python src/p2d_integrity.py`, resumable), then rerun `p2_scores.py`.
