# University Value Index: pricing research universities like stocks

Built 17 Nov 2026. Updated the same day with the official QS 2025–2027 spreadsheets, the QS subject rankings 2023–2026, and the ETER / EHESO European microdata. Everything here is reproducible from the scripts in `src/` and the files in `data/`.

## 1. Bottom line

- **The index works as a ranking signal, modestly.** Opinions formed with 2019 data only, then checked against 2020→2026: the fair-value gap had a rank correlation of 0.17 with the later change in perception (1,184 universities). The 30 most under-hyped universities in the top 600 went from a median rank of 253 to 220; the 30 most over-hyped went from 438 to 578.
- **Adding QS 2025–2027 moved today's prices, not the test.** The 2019 test only uses QS editions up to 2020, so its results barely changed (tuned model 0.41, untuned gap 0.17). Today's price ranks moved by a median of 32 places in the top 500. Korea University, Hanyang, POSTECH, HKUST, PolyU and Queensland are rated higher by QS now than the older data showed, so they are no longer cheap and dropped off the shortlist.
- **There is now a materials-specific price, and it passed a backtest.** The QS Materials Science ranking agrees only moderately with materials research output measured from papers (rank correlation 0.55 across 431 universities). Universities whose 2018–2021 materials papers were ahead of their 2023 QS Materials rank moved up by 2026: rank correlation 0.22 across 604 universities, and 0.36 among those listed in both years. Formed a year later, it held (0.16 and 0.37).
- **A second database separates real strength from artefacts.** When ShanghaiRanking (built from Web of Science) did not confirm a university's OpenAlex materials strength, the "under-rated" call failed: confirmed calls from 2023 rose by +0.31, unconfirmed ones by +0.02. Withholding credit from unconfirmed universities raised the materials backtest to 0.26 (3 years) and 0.20 (2 years).
- **European funding data adds real information.** Against national peers, European universities that won more EU projects and ERC grants, trained more PhDs per academic and raised more outside money in 2019 were re-rated upward by 2026, beyond what the global model predicted. On countries held out of the fitting, the rank correlation was 0.25, and positive in all 200 random splits.
- **Your draft weights were the weakest version.** The fixed-weight draft index scored 0.09 on the same test. A fair-value regression scored 0.17. A model tuned only on outcomes known by 2019 scored 0.41.
- **The untuned model was biased by region.** It was too optimistic about the USA and too pessimistic about India, the Middle East and China. Tuning halved the average regional error (0.33 → 0.16) but made it worse for the UK, Canada and Australia.
- **What the market re-rates is growth, scale and national R&D investment, not current quality.** Current research quality is already in the price. This is the main correction to the draft, which gave quality 30% and growth 5%.
- **The signal is weak where brands are strongest.** Inside the top 300 the correlation was 0.04–0.07; it was 0.21–0.23 below rank 300. Treat calls on well-known universities as leads to check, not conclusions.
- **Not confirmed on QS.** The value signal predicted changes in the THE-based price but not in QS rank (correlation 0.00 over 3 years, rechecked with the official QS 2025–2027 files). Only the growth pillar predicted both (0.19 against QS).

The shortlist for materials science is in section 8.

## 2. The translation: stock analysis → university analysis

| Stock-market concept | University homologue | How it is measured here |
|---|---|---|
| Share price / market cap | How highly the world rates the university | Market Perception Score: THE overall score, THE teaching and research-environment scores (reputation-survey heavy), QS rank, QS academic and employer reputation |
| Earnings | Research that matters | Number of papers in the world's top 10% most cited (Leiden) |
| Profit margin / ROE | Research quality per paper | Share of papers in the top 10% and top 1%, field-normalised impact (MNCS) |
| Revenue | Research volume | Total papers |
| Earnings growth | Momentum in fundamentals | 3-year growth in papers, in top-10% papers, and in top-10% share |
| Economic moat | Advantages that are hard to copy | Nobel/Fields staff and alumni, highly cited researchers, Nature and Science papers (ARWU) |
| Balance sheet | Resources behind each student | Students per staff, industry income, top papers per student |
| Partnerships / supply chain | Network | International and industry co-authorship share |
| Customer outcomes | Alumni outcomes | CWUR education and employability ranks |
| Macro / sector tailwind | Government attitude | National R&D spend as % of GDP, its 5-year change, GDP growth |
| Fair value (DCF, comparables) | What the market usually pays for those fundamentals | Cross-sectional regression of price on fundamentals, out-of-fold |
| P/E multiple | Price rank ÷ fundamentals-implied rank | `rank_multiple`; above 1 = priced below fundamentals |
| Margin of safety | Valuation gap | Fair value minus price, in z-units (`VG`) |
| Large / mid / small cap | Brand tier | Mega ≤25, Large 26–100, Mid 101–300, Small 301–700, Micro >700 by price rank |
| Blue chip | Top brand, fairly priced | Top 100 and gap within ±0.2 |
| GARP | Growing, decent quality, not overpriced | Growth ≥70th pct, quality ≥50th, gap ≥0 |
| Hidden champion | Quality at a discount | Quality ≥70th pct, gap ≥+0.2, outside the top 25 |
| Value trap | Cheap for a reason | Under-priced but shrinking, low expected re-rating |
| Priced for perfection | Brand far ahead of output | Gap ≤ −0.5 |
| Momentum / reversal | Does a rising rank keep rising? | 3-year change in price |
| Volatility | Rank instability | SD of yearly price changes |
| Trading volume | Public attention | Wikipedia pageviews (partial, experimental) |
| Earnings-quality red flags | Numbers that may flatter | Isolation forest plus rules: output surge with weak quality, dependence on a few star authors, noisy estimate |
| Analyst ratings | The rankers themselves | THE, QS, ARWU, CWUR |
| Backtest, information coefficient | Did past calls come true? | Point-in-time test with a skipped year, walk-forward |
| Dividend yield | Stipend / funding you receive | **Not in the data**; add by hand for your shortlist |
| Liquidity / free float | Seats realistically open to you | International student share; acceptance rates are **not available** as open data |

## 3. Data collected

| Source | What | Coverage | How obtained |
|---|---|---|---|
| CWTS Leiden Ranking Open Edition 2026 | Papers, top-1/10% share, impact, collaboration, by field | 3,049 universities × 16 four-year windows (2006–09 … 2021–24) × 6 fields | Official 678 MB file (CC0), stream-parsed |
| THE World University Rankings | Scores for 5 pillars, student and staff statistics | Editions 2012–2027 | GitHub mirror `c3nk/THE-World-University-Rankings` (MIT) |
| QS World University Rankings | 6 indicator scores incl. reputation surveys; ranks | Indicators 2012–2022 and 2025–2027, ranks to 2027 | GitHub mirrors (`d2ski/uni-ranks`, `KanimozhiVelusamy/QS_University_DataScraping`) to 2024; official QS spreadsheets for 2025–2027 (downloaded by you) |
| QS World University Rankings by Subject 2026 | Rank, reputation, citations and H-index scores in 55 subjects | 1,445 universities matched; 547 in Materials Science | Official QS workbook (downloaded by you) |
| ARWU (Shanghai) | Alumni, Award, HiCi, N&S, PUB, PCP | 2003–2025 | Mirror to 2021; 2022–2025 decoded from the public pages |
| CWUR | World rank, education, employability, faculty, research | 2012–2026 (2021 missing) | Scraped from static pages |
| OpenAlex | Names, aliases, ROR IDs; materials-science output per university | 3,048 institutions | Free API, no key |
| World Bank | R&D % GDP, GDP per head, researchers per million, growth | All countries 2004–2025 | Free API |
| Wikipedia | Monthly pageviews | About 200 universities only | API throttled the collector |
| ShanghaiRanking GRAS | Subject ranks and indicators: Materials Science & Engineering, Nanoscience, Chemical Engineering, Chemistry, Biomedical Engineering | 2017–2026, 300–500 universities per table; 98% matched | Static page data decoded without running it (`src/collect_gras.py`) |
| ETER / EHESO Microdata | Budgets, funding sources, staff, PhD students, EU projects, ERC grants, patents, Erasmus mobility (982 variables) | 2,928 European institutions with a ROR, 2011–2024; 629 match the index | Public JSON API behind eter-project.com/heidb, no login (CC BY 4.0, source: EHESO) |

Names were matched to ROR IDs with exact, alias, fuzzy and manual rules: 90% of THE rows, 90% of QS indicator rows, 68% of QS rank rows (mirror), 86% of official QS 2025–2027 rows, 95% of QS subject rows, 95% of ARWU and 90% of CWUR rows matched. Most unmatched QS rows are small teaching universities that Leiden does not cover. The merged panel has 48,784 university-years. The scored ("listed") universe is every university with both a THE score and Leiden data: 394 in 2011, 1,860 in 2026.

**No look-ahead.** A row for year T holds only what had been published by the end of T: the Leiden window ending T−2, the THE and QS editions labelled T+1 (published during T), ARWU and CWUR for T, and World Bank values dated T−1 or earlier.

## 4. The model

1. **Price.** Each perception input is ranked inside the listed universe and averaged into the Market Perception Score, then put on a normal scale so that differences at the top are not squashed.
2. **Fundamentals.** 25 factors in 8 pillars (quality, scale, growth, talent, resources, network, outcomes, macro), each a percentile within the listed universe.
3. **Fair value.** Price is regressed on the fundamentals (ridge and gradient boosting, averaged, 5-fold out-of-fold). Fundamentals explain 86% of the variance in price in 2026. Two versions: `mkt` uses everything; `stu` drops scale and prize counts, so a small excellent institute is not marked down for being small.
4. **Valuation gap** = fair value − price. Positive means under-hyped.
5. **Tuned expected re-rating (`alpha_3y`).** An ensemble (ridge, elastic net, random forest, gradient boosting) trained on every completed 3-year window, predicting the change in price over the next 3 years.
6. **Rating.** Buy / Accumulate / Hold / Reduce / Avoid from 60% tuned expected re-rating and 40% size-free valuation gap (top 10%, next 20%, middle 40%, next 20%, bottom 10%).

Gradient boosting here is scikit-learn's histogram implementation, the same family as XGBoost, which is not installed.

## 5. The 2019 test

Signals used only data published by end-2019. The outcome is the change in price from 2020 to 2026, measured inside the cohort listed at both dates. One year is skipped between signal and outcome so noise in the 2019 price cannot create a false hit.

| Signal formed in 2019 | Rank correlation with 2020→2026 change | Top-fifth minus bottom-fifth | Adds information beyond "low price" (t) |
|---|---|---|---|
| Your draft index (fixed weights) | 0.09 | 0.11 | 3.8 |
| Fair-value gap (untuned) | 0.17 | 0.21 | 7.4 |
| Low price only (naive contrarian) | 0.05 (not significant) | 0.11 | n/a |
| Tuned model, trained on outcomes known by 2019 | 0.41 | 0.40 | 15.8 |

![Quintile test](results/figures/fig2_backtest_quintiles_2019.png)

**Named calls that came true:** KFUPM (467 → 174 in the THE cohort), KTH (230 → 105), Technical University of Denmark (179 → 109), Tianjin (461 → 197), Dalian University of Technology (629 → 332) were flagged under-hyped. Howard (219 → 824), HSE (280 → 572), Passau (300 → 570), LSE (27 → 47), Mannheim (139 → 222) were flagged over-hyped.

**Named calls that were wrong:** Basel (89 → 110), Geneva (145 → 163), Radboud (132 → 160), Case Western (117 → 148), Brandeis (235 → 467) were flagged under-hyped and slipped. American University in Cairo (830 → 669) and Ca' Foscari (652 → 447) were flagged over-hyped and rose. Full list: `results/calls_2019.csv`.

**Where the predictions were biased.** The untuned model favoured places with high current quality (USA, Western Europe) and under-rated fast-growing systems.

![Regional bias](results/figures/fig5_regional_bias.png)

**Caveats on the test**
- The signal is weak in the top 300 (0.04 in the top 100, 0.07 for ranks 101–300) and strong below (0.23 and 0.21).
- THE's score is 30% citations, and my fundamentals are bibliometric, so part of the prediction is "citations measured by Leiden today show up in THE later". Against QS rank the value signal showed nothing; only the growth pillar held (0.19).
- The Leiden data is today's database looking backwards, so coverage of older years is slightly better than what was visible in 2019.
- Social-science and humanities schools (LSE, Humboldt, Mannheim, Sciences Po) look over-hyped partly because bibliometrics under-count their output.

## 6. Tuning: what the data says the weights should be

![Three ways to weight](results/figures/fig4_pillar_weights.png)

| Pillar | Draft weight | PCA: share of independent information | Learned: predicts next 3-year re-rating? |
|---|---|---|---|
| Quality | 30% | 21% | Negative (t = −2.4): already priced in |
| Scale | 0% | 10% | Yes (t = +5.3), same sign in all 11 years |
| Growth | 5% | 19% | Yes (t = +4.4), same sign in all 11 years |
| Talent | 15% | 12% | No (t = +0.1) |
| Resources | 15% | 14% | Weak (t = +1.2) |
| Network | 10% | 8% | No (t = −0.3) |
| Outcomes | 10% | 4% | Negative (t = −3.6) |
| Macro | 5% | 12% | Yes (t = +4.9), same sign in all 11 years |

Also learned: a high starting price predicts a fall (t = −2.6), and a rank that rose over the last 3 years tends to give some back (t = −3.3). There is no price momentum.

**Walk-forward check.** Each formation year 2016–2022 was predicted by a model trained only on windows already completed. Mean rank correlation: tuned 0.21, fair-value gap 0.13, draft 0.05, low price 0.04. The tuned model beat the untuned gap in 6 of 7 years. 2019 is only the headline example; every year from 2016 to 2022 is a test. Skill grows with the training history: 0.02 in 2016 (trained on 367 cases), 0.28–0.33 from 2019 on. The most recent test, formed in 2022 and scored on 2023→2026, gives the tuned model 0.28 against 0.07 for the untuned gap, so tuning matters more now than it did in 2019. The live ratings use a model trained on every completed window (2012–2022).

![Walk-forward](results/figures/fig3_walk_forward_ic.png)

**Two different questions.** "Which universities will be re-rated upward?" is answered by growth, scale and macro. "Which universities give the best research training per unit of hype today?" is answered by quality relative to price. The first is tested above. The second is a preference, and section 8 states its weights openly.

## 7. Structure of the data

- **PCA.** The 25 factors hold about 7 independent dimensions (7 components reach 80% of variance). The first (38%) is a general size-and-quality factor; the second (17%) is pure growth; the third (8%) contrasts international collaboration with rising national R&D; the fourth (6%) is national economic growth.
- **Clusters (k-means, k = 4).** Blue chips (426): top price, top quality, low growth. Growing mid-market (382): high quality and high growth, price at the 63rd percentile. Lower-priced mid-market (479). Emerging growth (573): fast-growing, quality still building.
- **Anomalies.** The isolation forest flags 3% of profiles as unlike the rest; rule flags mark 172 universities with an output surge and below-median quality, 24 that lean on a few highly cited authors, and 11 with a noisy quality estimate. Flags are in the scorecard; check them before trusting a score.
- **Time series.** Output growth persists strongly (rank correlation +0.57 between consecutive 3-year changes). Quality improvement persists moderately (+0.19). Price changes have no memory (+0.02). A pooled forecast of top-10% share three years ahead (current level × 0.88 plus 0.21 × recent trend) beats "no change" by 9% in squared error on 2023→2026.

## 8. The 2026 market map and the materials-science screen

![Price vs fair value](results/figures/fig1_price_vs_fair_value.png)

| Tier | Undervalued | Slightly undervalued | Fairly valued | Slightly overvalued | Overvalued |
|---|---|---|---|---|---|
| Mega-cap (≤25) | 1 | 2 | 15 | 7 | 0 |
| Large-cap (26–100) | 2 | 6 | 38 | 24 | 5 |
| Mid-cap (101–300) | 10 | 32 | 112 | 39 | 7 |
| Small-cap (301–700) | 3 | 58 | 226 | 74 | 39 |
| Micro-cap (>700) | 148 | 282 | 420 | 178 | 134 |

Big brands are mostly priced fairly; mispricing is concentrated in the lower tiers. With QS 2025–2027 in the price, more large brands lean slightly overvalued (24 of 75 large-caps, up from 15).

### Materials science has its own price now

The QS 2026 Materials Science ranking is the sector price. Materials fundamentals come from OpenAlex: 60% the number of materials papers in the world top 10% (2021–2024), 40% their share. Both are put on a normal scale within the 592 universities that have 300+ materials papers and appear in at least one QS subject table. The materials gap is fundamentals minus price, the same construction as the overall valuation gap.

- **Agreement is moderate.** The rank correlation between QS Materials rank and the paper-based fundamentals is 0.55 across the 431 listed universities. QS weights the subject score 40% academic reputation, 10% employer reputation, 20% citations per paper, 20% H-index and 10% international research network, so a strong lab with little name recognition shows up as cheap.
- **59 universities with top-300 materials fundamentals are not in the QS Materials list at all.** Most are Chinese, plus several Iranian medical universities whose "materials" papers are mainly biomaterials and nanomedicine.
- **Missing is not unlisted.** KAIST and Drexel are absent from every QS subject table in the 2026 file (Drexel is present in 2023–2025), so their materials price is treated as unknown rather than as last place.
- **A second opinion from another database: ShanghaiRanking.** ShanghaiRanking's Global Ranking of Academic Subjects (GRAS) ranks 500 universities a year in Materials Science & Engineering, 2017–2026, from Web of Science alone: top-journal papers, Q1 papers, field-normalised citation impact, international collaboration, highly cited researchers and journal editors. It agrees with the OpenAlex fundamentals at 0.72. Used *instead of* OpenAlex it predicted QS re-rating worse (0.13 vs 0.22 for 2023), and averaging the two did not help (0.21). It is far more useful as a **confirmation check**, below.
- **Earnings-quality guard: confirmed by Web of Science.** If OpenAlex ranks a university's materials research more than 30 percentile points above ShanghaiRanking does, the university gets no materials under-hype credit (73 universities today). For each test year this uses the ShanghaiRanking edition published the autumn before the QS edition, so there is no look-ahead. Among the top-fifth "under-rated" calls of 2023, the 78 confirmed by Web of Science gained +0.31 by 2026; the 43 not confirmed gained +0.02 (p = 0.0007). For 2024 it was +0.15 against −0.02 (p = 0.01). The result is the same for thresholds from 15 to 50 points. This replaced an earlier guard that withheld credit from fast-growing universities (output growing more than 12% a year). That guard lowered the backtest result (0.22 → 0.21), because fast growers confirmed by Web of Science really were re-rated upward. Fast growth is still shown as a red flag, but it no longer changes the score.
- **Backtested on QS 2023–2026.** Each test uses only what was known when the QS edition came out: the QS Materials rank of that edition, materials papers from a 4-year window ending two years earlier (2018–2021 for the 2023 edition), and the ShanghaiRanking edition published the autumn before. The outcome is the change in QS Materials standing by 2026.

| Signal formed with | Horizon | Universities | Materials gap vs later re-rating | With Web of Science guard | Beyond low starting rank (t, guarded) | Listed both years: rank change |
|---|---|---|---|---|---|---|
| QS 2023 + papers 2018–21 | 3 years | 604 | 0.22 | **0.26** | 7.9 | 0.36 (384 universities) |
| QS 2024 + papers 2019–22 | 2 years | 621 | 0.16 | **0.20** | 6.8 | 0.37 (386) |
| QS 2025 + papers 2020–23 | 1 year | 642 | 0.23 | 0.19 | 2.3 | 0.04 (451) |

One year is too short: over one year, rank changes are mostly noise and partial reversal. Counting top-10% papers predicted the whole-universe re-rating slightly better than their share did, while the share did better among listed universities. The 60/40 mix sits between the two, so it was left as is rather than tuned to this sample. The materials gap now weighs 12% in the student score, and overall under-hype, which does not predict QS moves, drops to 8%.

Calls from 2023 that came true: UNIST (not listed → 110th) and Deakin (not listed → 129th) entered the QS Materials list, and South China University of Technology rose from the 151–200 band to 141st. Calls the other way: Lomonosov Moscow State fell from the ~125 band to the ~225 band, Bauman and MEPhI slid a band, Politecnico di Milano went from 34th to 48th, and Swansea from 95th to 145th. Calls that missed: Institute of Science Tokyo was flagged over-rated and rose from 46th to 28th, and many Chinese universities flagged under-rated in 2023 are still not listed. Full list: `results/materials_calls_2023.csv`.

**Other rankers checked.** US News publishes a materials science ranking of 1,000 universities, 25% of it based on reputation surveys. Its data service blocks automated access, and I did not try to get around that, so it is not included; you can look up individual shortlisted universities on its site by hand. THE has no materials table, only broad Engineering and Physical Sciences, and THE is already in the overall price. NTU (Taiwan), CWUR and Nature Index also rank universities from paper counts, but that is the same kind of evidence ShanghaiRanking already provides.

Furthest ahead of their QS Materials rank, among universities confirmed by Web of Science (top-10% share ≥ 12%):

| University | Country | QS Materials rank | Materials fundamentals rank | ShanghaiRanking Materials rank | Materials papers 2021-24 | In world top 10% | Overall price rank |
|---|---|---|---|---|---|---|---|
| Qingdao University | China | ~475 (band) | 7 | ~125 (band) | 2,173 | 29% | 1015 |
| Fuzhou University | China | not listed | 59 | ~125 (band) | 1,966 | 21% | 956 |
| Jiangnan University | China | not listed | 73 | ~125 (band) | 2,394 | 18% | 709 |
| Zhengzhou University | China | ~375 (band) | 11 | 29 | 4,278 | 24% | 695 |
| Hainan University | China | not listed | 88 | ~175 (band) | 971 | 21% | 1077 |
| Jiangsu University | China | ~475 (band) | 29 | ~175 (band) | 2,463 | 23% | 824 |
| Southern Medical University | China | not listed | 105 | ~175 (band) | 574 | 24% | 234 |
| Ocean University of China | China | not listed | 113 | ~250 (band) | 787 | 21% | 668 |
| University of Chicago | United States | not listed | 120 | ~125 (band) | 1,895 | 16% | 18 |
| East China Normal University | China | not listed | 126 | ~250 (band) | 1,034 | 19% | 305 |

QS publishes bands below the top 150; "~175 (band)" is the midpoint of 151–200. The University of Chicago is the one Western name: QS does not rank it in materials, yet both OpenAlex (120th) and Web of Science (101–150 band) put its materials research in the world's top 150. Chicago has no conventional materials department; its materials work is likely spread across the Pritzker School of Molecular Engineering, chemistry and physics, and possibly Argonne National Laboratory, which the university operates. That may be why QS does not list it. Check the papers before treating it as a materials destination.

### The materials-science screen

**Rules.** Outside the 30 biggest brands; fundamentals rank better than price rank on the size-free model; at least 300 materials-science papers in 2021–2024 (so there are several groups to choose from); at least 12% of them in the world top 10% (world average is 10%). 193 universities pass. They are ordered by a Student Value Score whose weights are a stated preference, not fitted: materials top-10% share 30%, overall under-hype 8%, materials under-hype 12% (raised after it passed the backtest), materials depth 15%, biomaterials-and-polymers top-10% share 10%, tuned expected re-rating 10%, research intensity 10%, international student share 5%. Change them in `student_value()` in `src/analytics.py`.

"Price rank" is where the world rates the university. "Fundamentals rank" is where its research fundamentals say it should be. Ten per region are shown; the full list is `results/screen_materials_underhyped.csv`.

![Materials quality vs hype](results/figures/fig6_materials_quality_vs_hype.png)

**Continental Europe**

| University | Country | Tier | Price rank | Fundamentals rank | Materials papers 2021-24 | In world top 10% | Biomaterials + polymers in top 10% | QS Materials rank | Materials fundamentals rank | EU funding signal (vs national peers) | Rating | Red flags |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Ecole Polytechnique Fédérale de Lausanne | Switzerland | Large-cap | 35 | 21 | 1071 | 21% | 19% | 13 | 90 | 76 | Accumulate | unusual profile |
| Chalmers University of Technology | Sweden | Mid-cap | 202 | 114 | 1090 | 19% | 17% | 78 | 121 | 88 | Accumulate | none |
| Linköping University | Sweden | Small-cap | 304 | 238 | 947 | 20% | 19% | 84 | 114 | 51 | Hold | none |
| Aarhus University | Denmark | Mid-cap | 113 | 38 | 545 | 15% | 28% | ~275 (band) | 273 | 57 | Accumulate | none |
| Universitat Politècnica de Catalunya, BarcelonaTech | Spain | Small-cap | 455 | 354 | 813 | 17% | 17% | 148 | 201 | 74 | Accumulate | none |
| Norwegian University of Science and Technology | Norway | Mid-cap | 245 | 150 | 834 | 17% | 22% | 86 | 174 | 57 | Accumulate | none |
| University of Groningen | Netherlands | Mid-cap | 124 | 83 | 643 | 17% | 17% | ~175 (band) | 215 | 39 | Hold | none |
| Ghent University | Belgium | Mid-cap | 116 | 78 | 953 | 18% | 21% | 73 | 144 | 59 | Hold | none |
| University of the Basque Country | Spain | Small-cap | 645 | 535 | 1402 | 13% | 17% | ~275 (band) | 211 | 71 | Buy | none |
| Technical University of Denmark | Denmark | Mid-cap | 130 | 59 | 1206 | 15% | 17% | 49 | 181 | 83 | Accumulate | none |

**UK, Ireland, Canada, Australia, New Zealand**

| University | Country | Tier | Price rank | Fundamentals rank | Materials papers 2021-24 | In world top 10% | Biomaterials + polymers in top 10% | QS Materials rank | Materials fundamentals rank | EU funding signal (vs national peers) | Rating | Red flags |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Australian National University | Australia | Large-cap | 57 | 43 | 853 | 24% | 20% | 129 | 69 | n/a | Hold | none |
| Swinburne University of Technology | Australia | Small-cap | 403 | 283 | 425 | 23% | 25% | ~275 (band) | 153 | n/a | Accumulate | none |
| University of Southern Queensland | Australia | Small-cap | 563 | 345 | 348 | 56% | 59% | ~475 (band) | 15 | n/a | Hold | materials output >12%/yr; not confirmed by Web of Science |
| University of New South Wales | Australia | Large-cap | 56 | 29 | 1455 | 22% | 23% | 31 | 62 | n/a | Hold | none |
| University of Wollongong | Australia | Mid-cap | 266 | 207 | 618 | 24% | 11% | 87 | 95 | n/a | Hold | none |
| Queen Mary University of London | United Kingdom | Mid-cap | 137 | 116 | 637 | 20% | 16% | 115 | 156 | 74 | Hold | none |
| Newcastle University | United Kingdom | Mid-cap | 160 | 159 | 397 | 20% | 16% | ~325 (band) | 223 | 79 | Hold | none |
| University of Birmingham | United Kingdom | Large-cap | 87 | 72 | 706 | 18% | 21% | 76 | 177 | 84 | Hold | none |
| University of Galway | Ireland | Small-cap | 307 | 257 | 365 | 18% | 16% | ~475 (band) | 282 | 52 | Hold | none |
| University of Alberta | Canada | Mid-cap | 106 | 47 | 846 | 17% | 14% | 139 | 185 | n/a | Hold | none |

**Japan, Korea, Singapore, Taiwan, Hong Kong**

| University | Country | Tier | Price rank | Fundamentals rank | Materials papers 2021-24 | In world top 10% | Biomaterials + polymers in top 10% | QS Materials rank | Materials fundamentals rank | Rating | Red flags |
|---|---|---|---|---|---|---|---|---|---|---|---|
| City University of Hong Kong | China | Large-cap | 78 | 52 | 2065 | 29% | 33% | 39 | 6 | Accumulate | unusual profile |
| Yeungnam University | South Korea | Micro-cap | 845 | 440 | 1945 | 25% | 23% | ~475 (band) | 30 | Buy | materials output >12%/yr; not confirmed by Web of Science |
| Sejong University | South Korea | Small-cap | 415 | 329 | 813 | 23% | 26% | ~275 (band) | 83 | Hold | materials output >12%/yr |
| Kaohsiung Medical University | Taiwan | Micro-cap | 829 | 500 | 349 | 20% | 12% | not listed | 228 | Accumulate | not confirmed by Web of Science |
| Ulsan National Institute of Science and Technology | South Korea | Mid-cap | 292 | 260 | 928 | 19% | 9% | 110 | 130 | Hold | none |
| Gachon University | South Korea | Small-cap | 608 | 587 | 619 | 17% | 13% | ~475 (band) | 226 | Hold | materials output >12%/yr |
| Chonnam National University | South Korea | Small-cap | 556 | 445 | 668 | 15% | 11% | ~375 (band) | 253 | Accumulate | none |
| Inha University | South Korea | Small-cap | 514 | 459 | 749 | 14% | 16% | ~325 (band) | 252 | Hold | none |
| Konkuk University | South Korea | Small-cap | 540 | 536 | 465 | 15% | 13% | ~475 (band) | 289 | Hold | none |
| Pukyong National University | South Korea | Micro-cap | 942 | 907 | 543 | 12% | 17% | not listed | 343 | Hold | none |

**USA**

| University | Country | Tier | Price rank | Fundamentals rank | Materials papers 2021-24 | In world top 10% | Biomaterials + polymers in top 10% | QS Materials rank | Materials fundamentals rank | Rating | Red flags |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Northwestern University | United States | Large-cap | 37 | 18 | 1324 | 26% | 30% | 15 | 38 | Hold | none |
| Duke University | United States | Large-cap | 44 | 9 | 414 | 22% | 22% | ~175 (band) | 172 | Accumulate | none |
| University of Tennessee, Knoxville | United States | Small-cap | 528 | 323 | 1189 | 20% | 29% | ~175 (band) | 92 | Accumulate | none |
| Tufts University | United States | Mid-cap | 273 | 138 | 379 | 19% | 20% | ~375 (band) | 237 | Hold | none |
| University of California, San Diego | United States | Large-cap | 54 | 36 | 652 | 20% | 18% | 51 | 145 | Hold | unusual profile |
| Rice University | United States | Mid-cap | 118 | 41 | 700 | 20% | 16% | 60 | 154 | Hold | none |
| Drexel University | United States | Small-cap | 549 | 385 | 380 | 31% | 12% | not in 2026 subject file | <NA> | Hold | none |
| University of California, Santa Barbara | United States | Mid-cap | 115 | 65 | 941 | 21% | 20% | 22 | 97 | Hold | none |
| University of Maryland, College Park | United States | Mid-cap | 151 | 137 | 649 | 18% | 18% | ~175 (band) | 194 | Hold | none |
| University of California, Irvine | United States | Mid-cap | 156 | 131 | 503 | 18% | 17% | ~175 (band) | 233 | Hold | none |

**Mainland China**

| University | Country | Tier | Price rank | Fundamentals rank | Materials papers 2021-24 | In world top 10% | Biomaterials + polymers in top 10% | QS Materials rank | Materials fundamentals rank | Rating | Red flags |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Jiangsu University | China | Micro-cap | 824 | 400 | 2463 | 23% | 33% | ~475 (band) | 29 | Buy | none |
| Northwestern Polytechnical University | China | Small-cap | 355 | 172 | 5211 | 25% | 22% | ~175 (band) | 5 | Buy | none |
| Tongji University | China | Mid-cap | 126 | 90 | 2432 | 24% | 25% | 118 | 25 | Accumulate | none |
| South China University of Technology | China | Mid-cap | 297 | 193 | 4782 | 23% | 22% | 141 | 9 | Buy | none |
| Southern University of Science and Technology | China | Mid-cap | 299 | 188 | 2370 | 22% | 27% | ~175 (band) | 42 | Buy | materials output >12%/yr |
| Shenzhen University | China | Small-cap | 457 | 269 | 3535 | 25% | 22% | ~175 (band) | 10 | Buy | materials output >12%/yr |
| Tianjin University | China | Mid-cap | 192 | 112 | 4427 | 21% | 19% | 118 | 24 | Buy | none |
| Hunan University | China | Small-cap | 394 | 168 | 2343 | 22% | 22% | ~375 (band) | 45 | Buy | none |
| Qingdao University | China | Micro-cap | 1015 | 876 | 2173 | 29% | 23% | ~475 (band) | 7 | Buy | materials output >12%/yr |
| Nanjing Forestry University | China | Micro-cap | 793 | 601 | 2179 | 25% | 25% | ~375 (band) | 26 | Buy | materials output >12%/yr |

**Middle East, India and rest of world**

| University | Country | Tier | Price rank | Fundamentals rank | Materials papers 2021-24 | In world top 10% | Biomaterials + polymers in top 10% | QS Materials rank | Materials fundamentals rank | Rating | Red flags |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Khalifa University of Science and Technology | United Arab Emirates | Mid-cap | 261 | 157 | 634 | 28% | 33% | ~175 (band) | 61 | Buy | unusual profile; materials output >12%/yr; not confirmed by Web of Science |
| King Fahd University of Petroleum and Minerals | Saudi Arabia | Mid-cap | 140 | 35 | 1077 | 24% | 11% | 105 | 58 | Buy | not confirmed by Web of Science |
| Jouf University | Saudi Arabia | Micro-cap | 944 | 563 | 962 | 22% | 22% | not listed | 74 | Buy | materials output >12%/yr; not confirmed by Web of Science |
| King Khalid University | Saudi Arabia | Small-cap | 417 | 343 | 3204 | 21% | 19% | not listed | 35 | Buy | materials output >12%/yr; not confirmed by Web of Science |
| King Saud University | Saudi Arabia | Mid-cap | 168 | 151 | 5518 | 20% | 19% | 100 | 17 | Accumulate | materials output >12%/yr; not confirmed by Web of Science |
| Mashhad University of Medical Sciences | Iran | Micro-cap | 835 | 757 | 357 | 27% | 21% | not listed | 110 | Accumulate | not confirmed by Web of Science |
| United Arab Emirates University | United Arab Emirates | Mid-cap | 258 | 220 | 482 | 26% | 20% | not listed | 98 | Accumulate | materials output >12%/yr; not confirmed by Web of Science |
| Taif University | Saudi Arabia | Micro-cap | 1022 | 898 | 1742 | 26% | 28% | not listed | 28 | Accumulate | materials output >12%/yr; not confirmed by Web of Science |
| Tabriz University of Medical Sciences | Iran | Small-cap | 640 | 564 | 749 | 19% | 27% | not listed | 155 | Accumulate | not confirmed by Web of Science |
| Princess Nourah Bint Abdulrahman University | Saudi Arabia | Small-cap | 597 | 526 | 2310 | 21% | 12% | not listed | 54 | Accumulate | materials output >12%/yr; not confirmed by Web of Science |

**How I would read these tables**

- **Europe is still the cleanest list.** EPFL, Chalmers, Linköping, NTNU, DTU, Ghent and Groningen have no red flags, steady output and fundamentals ahead of price, and each is listed by QS Materials between 13th and 175th. Linköping (QS Materials 84, price 304) and Chalmers (78, price 202) are the best value in this group. Add the EU funding signal and Chalmers (88) and DTU (83) stand out, because they are cheap and also out-fund their national peers. Linköping (51) and Groningen (39) are cheaper but sit mid-pack or lower on funding. Aarhus has the best biomaterials and polymers record (28% in the top 10%) but sits only in the ~275 band in QS Materials. The University of the Basque Country is priced at 645 with 1,402 materials papers and a funding signal of 71.
- **More UK, Ireland and Canada.** Queen Mary (QS Materials 115), Newcastle, Galway and Alberta joined Birmingham (76) after the QS update re-priced several Australian universities upward. Among the UK names, Birmingham (84) and Newcastle (79) have the stronger funding signals. UNSW and ANU stay; Queensland, Curtin, Deakin and UTS dropped out because QS 2025–2027 already rate them higher. The University of Southern Queensland figure (56%) rests on 348 papers with fast growth, and Web of Science does not confirm it; treat it as an outlier, not a find.
- **Hong Kong and Korea.** CityU (QS Materials 39, materials fundamentals 6th) is the standout. HKUST, PolyU, Korea University, POSTECH and Hanyang left the list: QS now prices them in line with or above their fundamentals. Korean regional universities (Chonnam, Inha, Gachon, Konkuk, Pukyong) replaced them; they are cheaper but smaller. UNIST (QS Materials 110) is the strongest Korean name left. Yeungnam and Kaohsiung Medical are not confirmed by Web of Science, so discount them.
- **USA.** Northwestern, Duke, Rice, UCSD and UCSB remain fairly priced to slightly under-priced. Tennessee (QS Materials ~175 band, materials fundamentals 92nd) is the clearest lower-priced materials name. Drexel has the highest top-10% share in the table (31%) but is missing from the 2026 QS subject file, so it has no materials price. Maryland and Nebraska joined.
- **Mainland China gets most of the "Buy" ratings** because the tuned model rewards growth, scale and rising national R&D, and the materials-specific price agrees: Northwestern Polytechnical (fundamentals 5th), South China University of Technology (9th), Shenzhen (10th) and Tianjin (24th) all sit in the 118–175 QS Materials range or lower. Every Chinese university in this table passes the Web of Science check, so their strength is not an OpenAlex artefact. Qingdao and Nanjing Forestry grow fast but are confirmed. Citation habits still differ by country, so use the list for well-established groups you can verify paper by paper.
- **Middle East: no row passes the Web of Science check.** That includes KFUPM and Khalifa: OpenAlex puts their materials research around 60th in the world, ShanghaiRanking in the 301–500 range. None of them get materials under-hype credit. They still appear because the region has few qualifying universities and they rank high on OpenAlex citation share. Read this table as unconfirmed. Several Saudi universities have drawn public criticism over secondary affiliations of highly cited researchers, so confirm that the people you would work with are actually on campus.

### Your existing targets, as the model sees them

| University | Price rank | Fundamentals rank | Materials papers | In top 10% | Biomaterials + polymers in top 10% | QS Materials rank | Materials fundamentals rank | Valuation |
|---|---|---|---|---|---|---|---|---|
| MIT | 2 | 1 | 1,769 | 28% | 27% | 1 | 16 | Slightly overvalued |
| ETH Zürich | 13 | 14 | 1,418 | 18% | 21% | 10 | 109 | Fairly valued |
| NUS | 14 | 20 | 2,683 | 31% | 28% | 2 | 2 | Fairly valued |
| University of Tokyo | 19 | 26 | 3,082 | 9% | 9% | 20 | 212 | Fairly valued |
| NTU Singapore | 23 | 62 | 2,107 | 26% | 24% | 3 | 20 | Slightly overvalued |
| EPFL | 35 | 21 | 1,071 | 21% | 19% | 13 | 90 | Slightly undervalued |
| Kyoto University | 39 | 28 | 2,312 | 9% | 8% | 61 | 248 | Fairly valued |
| KAIST | 55 | 86 | 1,342 | 16% | 14% | not in the 2026 subject file | n/a | Fairly valued |
| Tohoku University | 73 | 73 | 3,103 | 7% | 8% | 62 | 265 | Fairly valued |
| KTH | 103 | 34 | 1,481 | 13% | 15% | 24 | 196 | Fairly valued |
| Aalto | 148 | 181 | 1,383 | 17% | 13% | 115 | 133 | Fairly valued |
| University College Dublin | 158 | 272 | 328 | 23% | 18% | ~325 (band) | 184 | Fairly valued |
| TU Dresden | 163 | 209 | 1,545 | 14% | 9% | 35 | 170 | Fairly valued |
| IISc (home base) | 166 | 231 | 1,493 | 8% | 10% | 73 | 322 | Slightly overvalued |
| National Tsing Hua | 190 | 281 | 790 | 10% | 6% | 102 | 339 | Slightly overvalued |
| Technion | 283 | 148 | 685 | 13% | 13% | ~225 (band) | 293 | Slightly undervalued |
| Mainz | 390 | 346 | 431 | 8% | 10% | not listed | 494 | Fairly valued |

QS ranks the big brands far higher in materials than their papers alone would: ETH is 10th in QS Materials and 109th on fundamentals, Tokyo 20th and 212th, KTH 24th and 196th, TU Dresden 35th and 170th. In materials terms these are "priced for perfection". NUS, NTU and MIT are the exceptions, where QS and the papers agree. Japanese universities (Tokyo, Kyoto, Tohoku, Osaka, Science Tokyo) sit at 6–9% in the top 10% for materials, below the world average, while still producing 2,000–3,000 papers each. Top-10% share reflects citation habits as well as quality, so this is a reason to judge Japanese labs group by group, not a reason to drop them. The same applies to IISc at 8%.

### European funding overlay (ETER / EHESO)

ETER (now part of EHESO, the EU's higher-education observatory) publishes audited figures for about 3,500 European institutions, 2011–2024: budgets, third-party and private funding, staff, PhD students, EU Framework Programme projects, ERC grants, academic patents and Erasmus mobility. All 982 variables were downloaded from its public API; 629 universities in the index match by ROR.

Because it covers Europe only, it is kept out of the global price, fair value and student score, so regions stay comparable. It is tested the same way as everything else: values as known in 2019 (ETER reference year 2017 or earlier) against the 2020→2026 re-rating, after removing what the tuned global model had already predicted.

**Compare with national peers, not across Europe.** Pooled across Europe, most funding measures looked useless or backwards. Foreign staff share had t = −5, for example, because the UK, the most international system, slid as a whole after 2020. Ranked within each country, the picture flips:

| ETER measure (as of 2019) | Within-country correlation with later re-rating, beyond the global model | t |
|---|---|---|
| EU Framework projects per academic | 0.26 | 5.2 |
| Third-party funding share of revenue | 0.27 | 4.5 |
| Private share of third-party funding | 0.27 | 4.3 |
| PhD students per academic | 0.22 | 4.3 |
| ERC grants per 100 academics | 0.21 | 4.2 |
| Academic patents per 100 academics | 0.20 | 3.9 |
| Fewer students per academic | 0.17 | 3.4 |
| Erasmus traineeship intensity | 0.13 | 2.6 (not kept) |
| Budget per academic | 0.12 | 2.0 (not kept) |
| Share of company partners in EU projects | 0.02 | 0.3 (not kept) |

The seven measures with t ≥ 3 are averaged, as within-country percentiles, into an **EU funding signal** (0–100). Its in-sample correlation is 0.33. Because the measures were picked on the same data, the honest figure comes from picking them on a random half of the countries and testing on the other half: **0.25 on average across 200 splits (range 0.18–0.32), positive every time.** In plain terms, a European university that wins more EU grants, trains more PhDs per professor and raises more outside money than its national peers tended to be re-rated upward later, even after the global model had its say.

For an internship applicant this is also a direct read of whether labs have money: EU projects, ERC grants and PhD positions are what pay interns. Among the European universities on the materials screen, the highest EU funding signals are Chalmers (88), Leoben (87), Birmingham (84), Eindhoven (83), DTU (83), Southampton (83), KU Leuven (80), Delft (80) and Newcastle (79). The lowest are Groningen (39), Limerick (38) and Münster (41). Full table: `results/eter_overlay_2026.csv`; test details in `results/eter_backtest.csv` and `results/eter_log.txt`.

Data cautions: Université PSL is recorded in ETER as a thin federation entry (9 EU projects, €26k budget per academic), so ignore its signal. Small national groups (Turkey, Portugal, Austria) give noisier percentiles. Swedish patent counts are low by law, because researchers own their inventions there.

## 9. Limits

- **"Fewer people applying" is not measured.** No open dataset gives master's applicant numbers worldwide. Perception rank stands in for competition.
- **The materials price is one ranker over four editions.** QS Materials Science is the sector price and its gap passed a 2- and 3-year backtest, but that is a short record: two overlapping tests, both ending in 2026. QS also lists only 420–550 universities, so "not listed" lumps together universities QS considered and rejected with ones it never looked at.
- **Bibliometric quality can be inflated.** Top-10% share rewards fields and practices with heavy citation. Check the red flags and read a few recent papers from any lab you shortlist.
- **Unlisted institutions are missing.** Anything without a THE score in 2026 is not scored (for example the Weizmann Institute, Max Planck institutes, NIMS, and other non-university labs).
- **No funding, stipend or visa data.** These decide an internship more than rank does.
- **Short history.** 11 formation years, heavily overlapping. The learned weights describe 2012–2026, a period dominated by the rise of Chinese research.

## 10. Files and how to rerun

| File | Contents |
|---|---|
| `results/university_scorecard_2026.csv` | Every listed university: tier, valuation, style, rating, ranks, pillars, flags, materials overlay |
| `web/screener.html` | The scorecard as a sortable, filterable page (built from `web/screener_template.html` by `src/export_web.py`) |
| `results/screen_materials_underhyped.csv` | The screen in section 8, full list |
| `results/overvalued_top300.csv` | Top-300 brands running ahead of fundamentals |
| `results/calls_2019.csv`, `results/test_2019_predictions_vs_outcomes.csv` | The 2019 test by name |
| `results/backtest_signals.csv`, `walk_forward_ic.csv`, `tuned_model_test.csv` | Test statistics |
| `results/pillar_weights_three_ways.csv`, `tuned_weights_live.csv` | Weights |
| `results/materials_backtest.csv`, `materials_calls_2023.csv`, `materials_backtest_sensitivity.csv`, `materials_backtest_sources.csv`, `materials_wos_confirmation.csv` | Materials-price backtest, OpenAlex vs ShanghaiRanking, Web of Science confirmation |
| `results/eter_overlay_2026.csv`, `eter_backtest.csv`, `eter_composite_test.json` | European funding overlay and its test |
| `results/backtest_log.txt`, `results/analytics_log.txt`, `materials_backtest_log.txt`, `eter_log.txt` | Full console output |

Run order: `parse_leiden.py` → `collect.py cwur|worldbank|openalex|wiki` → `parse_arwu.py` → `collect_gras.py` → `build_panel.py` (reads `qs_manual/`, `subject_manual/` and `gras/` if present) → `model.py` → `backtest.py` → `collect_materials.py` → `materials_backtest.py` → `analytics.py` → `collect_eter.py` → `eter_overlay.py` → `analytics.py` again (picks up the overlay) → `figures.py` → `export_web.py` (rebuilds the interactive screener).

## 11. Data you could add

| Gap | Where to get it | Where to put it |
|---|---|---|
| ~~QS 2025–2027 with indicator scores~~ | Done: `data/raw/qs_manual/qs_2025.xlsx` … `qs_2027.xlsx` | |
| ~~QS subject ranking, Materials Science~~ | Done: `data/raw/subject_manual/qs_subject_2026.xlsx` | |
| ~~Earlier QS subject editions (2023–2025)~~ | Done: `data/raw/subject_manual/qs_subject_2023.xlsx` … `2025.xlsx` | |
| QS subject editions before 2023 | Same QS pages if they still offer them | would add a longer materials backtest |
| Acceptance rates for your shortlist | Programme pages, UCAS/HESA (UK), Common Data Set (US), university annual reports | `data/raw/manual/admissions.csv`: university, programme, applicants, offers, year, source_url |
| ~~Budgets and staff for European universities~~ | Done: ETER / EHESO Microdata, all 982 variables, via `src/collect_eter.py` | `data/raw/eter/` |
| US research spending | NSF HERD survey tables (ncses.nsf.gov) | `data/raw/herd/` |
| Nature Index research share | nature.com/nature-index → annual tables → download | `data/raw/nature_index/` |
| Full Wikipedia attention | Rerun `python src/collect.py wiki` overnight (resumable) | automatic |
| Faster OpenAlex access | Create a free key yourself at openalex.org/settings/api, then set `OPENALEX_API_KEY` | environment variable |
