# SPEC — QSPR model for Taguchi's modified-gelatin tissue adhesives

Status: draft v1
Owner: (you)
Last updated: 2026-09-12

---

## 0. How to use this spec

This is a spec-driven project. The rules:

1. The spec is the source of truth. Build the project stage by stage to match it.
2. Don't start a stage until the previous stage passes its "Done when" checks.
3. If reality doesn't match the spec (a paper doesn't report what I assumed, a method doesn't work), I change the spec and write one line in the Changelog at the bottom saying what changed and why. I don't silently drift.
4. Every stage below is small on purpose. If a stage feels big, split it.

Read Section 9 (writing rules) before I write a single word of README, comments, or the final note. It matters more than it looks.

---

## 1. What I'm building and why

Taguchi's group at NIMS has spent years making tissue adhesives out of Alaska pollock gelatin (ApGltn) with small hydrophobic or reactive groups grafted onto it. Across their recent papers they change one thing at a time — alkyl chain length, whether the alkyl is branched, the structure of a phenolic group, catechol vs boronic acid — and measure how well the adhesive sticks and how biocompatible it is.

That is basically a structure–property table that nobody has turned into a model yet.

Goal: mine those numbers from the papers, describe each grafted group with molecular descriptors (alvaDesc + RDKit) plus the degree of substitution, and fit a model that predicts adhesion strength from structure. If the model reproduces the trends they already reported (longer chain does X, branching does Y), that's the win. Then use it to predict one modifier they haven't tried.

Why it's worth doing:
- It's 100% dry lab. No wet work, runs on a laptop.
- It reuses the alvaDesc / QSAR workflow I already know from the hydrogel project.
- It's a concrete thing to attach to a cold email to Taguchi (and the NIMS Data-driven Polymer Design group). Reproducing someone's own result is the most convincing thing I can send.

Honest expectation: the dataset will be small (tens of points, not thousands) and messy (different papers use different adhesion tests). A careful, honest small model that reproduces the main trends is the target. A model that "fails" but is reported honestly (with an applicability-domain analysis showing why) is still a good result and still worth sending. I've seen this before — in my gelation-transfer work the transfer collapsed to chance and the leverage-based applicability domain was what flagged it. Same mindset here.

---

## 2. Scope

In scope:
- Building one clean dataset from published Taguchi-group papers.
- Descriptors of the grafted modifier + degree of substitution as features.
- Regression models for adhesion strength (primary), and a first look at biocompatibility (secondary).
- Reproducing the reported trends and predicting one untested modifier.

Out of scope (say no to these on purpose):
- Any lab work or new measurements.
- Modeling the gelatin backbone itself, crosslinker chemistry, or full formulation physics. The gelatin is (roughly) constant; I'm modeling the effect of the grafted group.
- Deep learning. The data is too small. Simple, interpretable models only.
- Predicting anything I can't tie back to a number in a paper.

---

## 3. Success criteria (definition of done for the whole project)

The project is done when all of these are true:

- [ ] A dataset CSV exists, every row traceable to a specific paper + table/figure.
- [ ] Descriptors are computed and saved as a raw file (so I don't depend on the alvaDesc trial after it ends).
- [ ] At least one regression model is trained and evaluated with a validation scheme that suits small data (leave-one-out or repeated k-fold), and the numbers are reported honestly.
- [ ] The model reproduces at least one trend the papers state in words (e.g. the alkyl-length ranking), measured with a rank correlation, not just eyeballed.
- [ ] I predict adhesion for one modifier nobody in the papers tested, and I say whether it's inside the model's applicability domain.
- [ ] A short write-up (about 2 pages) and a README, both written in my own voice.
- [ ] The whole thing re-runs from raw data to figures with one command.

---

## 4. Data specification

### 4.1 Where the data comes from

Start from these papers (check each one's main tables and supporting information for the actual numbers). Add more as I find them by following citations.

- Minamisakamoto et al., "Effect of branched structures of alkyl groups on tissue adhesiveness of alkyl group-modified Alaska pollock gelatin-based adhesives," Materials & Design, 2025.
- Miyata et al., "Effects of phenolic hydroxyl group structures of Alaska pollock gelatin-based adhesives on soft tissue adhesion and biocompatibility," Colloids and Surfaces B, 2025.
- Nagasaka et al., "Elevation and adhesion properties of injectable hydrogels based on catechol/boronic acid-modified Alaska pollock gelatin," Colloids and Surfaces B, 2025.
- Ito et al., "Development of a Janus tissue adhesive hemostatic patch based on hydrophobically-modified Alaska pollock gelatin," Biomaterials Advances, 2025.
- Ito et al., "Improved hydration property of tissue adhesive/hemostatic microparticle based on hydrophobically-modified Alaska pollock gelatin," Biomaterials Advances, 2024.
- Yee et al., "Impact of hydrophobic modification on biocompatibility of Alaska pollock gelatin microparticles," Analytical Sciences, 2024.
- Komatsu et al., "Improved Swelling Property of Tissue Adhesive Hydrogels Based on alpha-Cyclodextrin/Decyl Group-Modified Alaska Pollock Gelatin," Macromolecular Bioscience, 2023.

His full publication list is on the NIMS SAMURAI directory — use it to find the rest.

### 4.2 The big honest warning about this data

Different papers measure adhesion different ways (lap shear, burst pressure, peel) on different tissues. Those numbers are NOT directly comparable. If I pool everything into one column and model it, the model will mostly be learning "which test was used," not chemistry.

So: record the test method for every row. Plan to model the largest single-method subset first. Only pool across methods if I also add method as a feature and I'm honest that it's a weaker analysis.

Same caution for biocompatibility (different cell lines and assays).

### 4.3 Dataset schema

One CSV, one row per measured adhesive sample. Columns:

- `entry_id` — my own id, e.g. `A001`
- `source` — short citation key, e.g. `Minamisakamoto2025`
- `source_location` — where in the paper, e.g. `Table 2, row 3` or `Fig 4b`
- `read_method` — `table` or `digitized_from_figure` (be honest which)
- `base_polymer` — usually `ApGltn` (record it even if constant)
- `modifier_name` — plain name, e.g. `decanoyl`, `2-ethylhexanoyl`, `catechol`, `phenylboronic_acid`
- `modifier_smiles` — SMILES of the group that was grafted (or its parent reagent — pick one rule and keep it, see 5.1)
- `modifier_class` — `alkyl_linear` / `alkyl_branched` / `phenolic` / `catechol` / `boronic` / `other`
- `degree_of_substitution` — number the paper reports (mol% of amino groups modified, or similar). Record units.
- `ds_units` — e.g. `mol%`
- `formulation_notes` — crosslinker, concentration, second component (e.g. alpha-CD), anything that varies
- `test_method` — `lap_shear` / `burst_pressure` / `peel` / other
- `substrate` — e.g. `porcine_skin`, `collagen_casing`
- `adhesion_value` — the number
- `adhesion_units` — e.g. `kPa`
- `biocompat_metric` — e.g. `cell_viability_percent` (blank if not reported)
- `biocompat_assay` — e.g. `WST-8, L929` (blank if not reported)
- `biocompat_value` — the number (blank if not reported)
- `notes` — anything weird

Keep a second small file `data/sources.md` listing each `source` key with the full reference.

### 4.4 Expected size and quality

- Realistically 20–60 usable rows. That's small. The whole modeling plan (Section 6) is built around that.
- Missing values are expected, especially biocompatibility. Don't fake them. Leave blank.
- If I read a value off a figure, use WebPlotDigitizer and mark `read_method = digitized_from_figure`. These have more error — note that in the write-up.

Done when:
- [ ] `data/raw/adhesives.csv` exists with the schema above.
- [ ] Every row has a source and source_location.
- [ ] `data/sources.md` lists every reference.
- [ ] I can state how many rows I have per test_method (a quick count).

---

## 5. Method / pipeline

Each stage is a script or notebook that reads a file and writes a file. No stage reaches into another stage's internals.

### 5.1 Stage 1 — represent each modifier as a molecule

- For every unique `modifier_name`, write a SMILES.
- Pick ONE convention and stick to it: either (a) the SMILES of the acyl/alkyl group that ends up on the gelatin, or (b) the SMILES of the parent reagent (acid / anhydride / etc.). Write down which one in the README. Consistency matters more than which choice.
- Sanity-check every SMILES in RDKit (does it parse, does the structure look right). Draw them all to one image and actually look at it.

Done when:
- [ ] `data/processed/modifiers.csv` maps `modifier_name -> modifier_smiles`, all parse in RDKit.
- [ ] I've eyeballed a grid image of all structures and they're correct.

### 5.2 Stage 2 — compute descriptors

- Run alvaDesc on the modifier SMILES to get the full descriptor block. Do this while the trial is active. Export to CSV and commit the raw export so the rest of the project doesn't need alvaDesc.
- Also compute a small set of RDKit descriptors (MW, logP, TPSA, H-bond donors/acceptors, rotatable bonds, aromatic ring count) as a free backup and cross-check.
- Join descriptors onto the dataset by `modifier_name`, and add `degree_of_substitution` as its own feature.

Done when:
- [ ] `data/processed/descriptors_alvadesc.csv` and `descriptors_rdkit.csv` exist and are committed.
- [ ] `data/processed/model_table.csv` = one row per sample with all features + the target.
- [ ] Row counts match the dataset (no rows silently dropped).

### 5.3 Stage 3 — clean features

Small data means I have to be ruthless about the number of features, or the model just memorizes.

- Drop descriptors that are constant or nearly constant.
- Drop descriptors with missing values (or impute simply and note it).
- Drop one of every pair of highly correlated descriptors (e.g. |r| > 0.9).
- Standardize (scale) features for the linear models.
- Target: get down to a small feature set. A rough rule for this size of data: keep features to well under the number of samples. If I have 30 samples, single-digit features, not fifty.

Done when:
- [ ] `data/processed/features_clean.csv` exists.
- [ ] I can say how many features survived and why.

### 5.4 Stage 4 — model

Primary target: `adhesion_value` on the largest single-method subset.

- Start with a dumb baseline: predict the mean. Every real model has to beat this.
- Then: ridge regression (interpretable), and a random forest (captures nonlinearity, gives feature importance). Optionally gradient boosting if time allows.
- Validation: with this little data, use leave-one-out CV or repeated k-fold (e.g. 5-fold repeated 10 times). Report the spread, not one lucky number.
- Do NOT tune hyperparameters on the same split I report. If I tune, use nested CV or a clearly separate step, and say so.
- Set a random seed everywhere.

Done when:
- [ ] A script trains the models and prints RMSE, MAE, R2 (and LOO-Q2) for baseline + each model.
- [ ] Results are saved to `results/metrics.csv`.
- [ ] The model beats the mean baseline (or I state plainly that it doesn't).

### 5.5 Stage 5 — reproduce the trends

This is the actual point of the project, so treat it as a real check, not a footnote.

- For a series where the paper states a trend in words (e.g. alkyl chain length vs adhesion, or branched vs linear), pull that series out.
- Compare the model's predicted ordering to the measured ordering with a rank correlation (Spearman).
- Plot predicted vs measured for that series.
- Use feature importance / ridge coefficients to say which descriptors drive the prediction, and check whether that story matches the chemistry the paper describes (hydrophobicity, H-bonding, aromatic groups, etc.).

Done when:
- [ ] For at least one series, Spearman between predicted and measured ranking is reported.
- [ ] There's a plain-language paragraph: "the paper says X; my model says X / doesn't say X."
- [ ] A figure showing it.

### 5.6 Stage 6 — predict an untested modifier

- Choose a modifier that fits the same family but wasn't in the papers (e.g. an in-between chain length, a different branched isomer, or a catechol analog).
- Compute its descriptors the same way, run the model, report the predicted adhesion.
- Applicability domain: check whether this new molecule is inside the region the model was trained on (leverage / distance to training set). If it's outside, say the prediction is an extrapolation and shouldn't be trusted much. (This is the same leverage-based AD idea I used before.)

Done when:
- [ ] One prediction with a number and an uncertainty statement.
- [ ] An applicability-domain call: inside or outside, with the reason.

### 5.7 Stage 7 — write it up

- README: what this is, how to run it, what's in each folder.
- A ~2-page note (PDF or markdown): the question, the data, what I did, the trend result, the prediction, and the limitations. Honest about small data.
- Both written in my own voice (Section 9).

Done when:
- [ ] README and note exist.
- [ ] A fresh clone + one command reproduces the figures and metrics.

---

## 6. Repo layout

```
taguchi-adhesive-qspr/
  SPEC.md                <- this file
  README.md
  requirements.txt
  run.sh (or Makefile)   <- one command runs the pipeline
  data/
    raw/                 <- adhesives.csv, alvaDesc exports (committed)
    processed/           <- generated tables
    sources.md
  src/
    s1_smiles.py
    s2_descriptors.py
    s3_clean.py
    s4_model.py
    s5_trends.py
    s6_predict.py
  results/
    metrics.csv
    figures/
  notes/
    research_note.md     <- the 2-pager
```

Numbered scripts so the order is obvious. Each reads from `data/` and writes to `data/processed/` or `results/`.

---

## 7. Tools

- Python 3.11, in a fresh virtual environment (venv or conda).
- pandas, numpy, scikit-learn, matplotlib, rdkit.
- alvaDesc (1-month trial) for the main descriptors — plan Stages 1–2 inside that month and commit the exports.
- WebPlotDigitizer for reading numbers off figures.
- Git from day one. Commit after each stage.

`requirements.txt` gets pinned versions so it re-runs later.

---

## 8. Timeline (rough, part-time)

- Week 1: Stages 0–1. Read the papers, build the dataset, write SMILES. (The reading and data entry is the slow, boring, important part. Budget for it.)
- Week 2: Stage 2 (do this while the alvaDesc trial is live) + Stage 3.
- Week 3: Stages 4–5. Modeling and trend check.
- Week 4: Stages 6–7. Prediction and write-up.

If a week slips, it'll be week 1. That's normal. Don't rush the data to hit a date — bad data makes the rest pointless.

---

## 9. Writing rules — read this

Everything a human will read must be written by me, in my own words: the README, the 2-page note, code comments, commit messages, and any email to a professor. Not by an AI, and not copy-pasted from one.

Why: the whole point of this project is to show a real person (Taguchi, or a NIMS host) that I can do the work. AI-polished writing is easy to spot and it makes them trust the science less. My own plain writing, even a bit rough, is more convincing than smooth generic prose.

How to actually do this:
- Read a source, close the tab, then write from memory in my own words. Don't write with the source (or an AI answer) open in front of me to paraphrase.
- Plain and specific beats fancy. Short sentences are fine. "The longer alkyl chains stuck better" is better than a polished abstract-sounding sentence that says less.
- Say what I actually did and what actually happened, including the parts that didn't work.

Things that scream "AI wrote this" — avoid them:
- Words like delve, leverage, robust, comprehensive, seamless, underscore, moreover, furthermore, realm, testament, tapestry, intricate.
- The "it's not just X, it's Y" and "it's important to note that" constructions.
- Every paragraph being three tidy balanced sentences.
- Em dashes everywhere and headers on everything.
- Confident vague filler that doesn't contain a real fact.

Using AI is allowed, but as a tutor, not a ghostwriter:
- Fine: ask it to explain what a descriptor means, help debug an error, or explain a scikit-learn function.
- Not fine: pasting AI-written text into the note, the README, comments, or an email.
- If AI helps me understand something, I retype the explanation in my own words and make sure I actually understand it, because I might have to defend it.
- If I use AI heavily to write code, I still read every line and can explain what it does. If I can't explain it, it doesn't go in.

Quick self-check before I send anything: read it out loud. If it doesn't sound like me talking, rewrite it.

**Shared rules in `WRITING_RULES.md`** (the prose, typesetting and figure rules for anything longer than an
email; companion to `EMAIL_RULES.md` and `SUMMARY_RULES.md`). The five that bind hardest:

- **Evidence outranks fluency.** Never invent a number, a quotation, a date, a citation or an interpretation to
  close a gap. Write `[GAP: what is missing, and what I have to do about it]` and keep writing around it.
- **Certainty lock.** A hedge in the source stays a hedge here: "is consistent with" never becomes
  "demonstrates", "reduced" never becomes "improved". Models inflate certainty 1.5 to 2 times more often than
  they soften it and it compounds on every pass, so every modal word gets re-read against the source after any
  editing.
- **Delete the trailing `-ing` clause.** "..., underscoring the need for...", "..., thereby enabling...". About
  five times the human rate, and the strongest single tell in 2026. State the consequence as its own evidenced
  sentence, or drop it and lose nothing.
- **Every relative number keeps its comparator in the same sentence.** "AUC 0.65 across families against 0.96
  within them", never "a significant drop".
- **Nothing ships unlooked-at.** Vector figure drawn at its exact final width, `pdf.fonttype = 42`, no
  bar-and-SEM on a continuous distribution, no second y-axis, Okabe-Ito plus a second encoding; then render the
  page to PNG and look at it, because text extraction shows none of those faults.

Those five are checked mechanically, not by eye. From the project folder:
`python ../preflight/preflight.py --root . --tex summary/summary.tex` (`preflight/README.md` for the flags, and adjust the `../` to your depth).

---

## 10. Risks and how I'll handle them

- Too little data. Likely. Handle it: keep features tiny, use LOO/repeated CV, report honestly, don't oversell. A small honest result is still fine.
- Mixed test methods. Handle it: record the method, model the biggest single-method subset first (Section 4.2).
- Numbers only in figures. Handle it: digitize carefully, flag those rows, mention the added error.
- Overfitting / a lucky split. Handle it: baseline first, repeated CV, seeds, no tuning on the reported split.
- alvaDesc trial runs out. Handle it: do descriptor computation early and commit the raw exports; RDKit as backup.
- The model just doesn't work. That's an allowed outcome. Report it with the applicability-domain analysis showing why, and it's still a real result.

---

## 11. Stretch goals (only after Section 3 is fully done)

- Model biocompatibility as a second target.
- Try predicting a swelling or degradation property if enough numbers exist.
- Combine across test methods with method as a feature, and compare to the single-method model.
- A tiny "suggest the next modifier to try" ranking over a small candidate list.

---

## Changelog

- 2026-09-12 — v1 draft written.

## Summary (shared rules in `SUMMARY_RULES.md`)

The 2 to 3 page PDF is the second document, never the first. `EMAIL_RULES.md` allows one attachment on a first
email and it is the CV, so the summary is offered in the email, linked from a public repository, or sent when he
replies. Build it from `summary-template/summary.tex`; the worked example is
`summary-template/example-gelation-transfer/`, and `make_summary_figures.py` beside it shows the figure sizing.

Three lines are project-specific and belong here, under this heading, once this spec has results:

- **Which figures,** two or three, drawn at the width they are placed.
- **Which number leads** the finding box, with its baseline and its n.
- **The one paragraph that changes for this reader.** Nothing else in the document changes per recipient.

Section 7 of `SUMMARY_RULES.md` is the one to read before drafting: the structure, the figures and the arithmetic
can be built with help, and the sentences he reads are yours.
