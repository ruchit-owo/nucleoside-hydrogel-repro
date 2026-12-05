# SPEC: Predicting peptide coacervation and coacervate properties from sequence (Miserez lab)

Status: draft v1
Owner: (you)
Last updated: 2026-09-24

---

## 0. How to use this spec

Same rules as my other specs:

1. The spec is the source of truth. Build stage by stage to match it.
2. Don't start a stage until the one before passes its "Done when" checks.
3. If the papers don't report what I assumed, I change the spec and add a line to the Changelog. No silent drift.
4. Stages are small on purpose. If one feels big, split it.

Read Section 9 (writing rules) before I write any README, comments, note or email.

---

## 1. What I'm building and why

Ali Miserez's lab at NTU (Biological and Biomimetic Materials Lab) makes short peptides that phase-separate in water into liquid droplets called coacervates. Many of these come from histidine-rich proteins in the squid beak (the "HBpep" family). The lab changes the sequence a little at a time, sometimes by a single amino acid, and measures what happens: whether the peptide coacervates at all, under which pH and salt, and how the droplets behave mechanically (viscoelasticity). They use these droplets to carry proteins and mRNA into cells.

Their papers keep coming back to one idea: small sequence changes control the material properties. That's a structure-property relationship, and it's exactly the kind of thing I can model.

Goal: build a dataset of peptide sequences (mostly their HBpep variants, plus public LLPS data to fill it out), describe each peptide with sequence descriptors, and fit models that predict (a) whether a peptide coacervates and (b) where possible, a property like the critical pH/salt or a viscoelastic number. Then check the model reproduces the trends the lab reported for their mutants, and predict one mutant they haven't made.

Why it's worth doing:
- Dry lab, laptop only.
- It's my gelation-QSAR workflow, pointed at peptides instead of nucleosides.
- It's the same liquid-liquid phase separation physics as my Nishiguchi spec, so the two projects support each other.
- It's a real thing to attach to an email to Miserez, and a natural lead-in to doing the wet half in his lab (Section 12).

Honest expectation: the lab's own mutant series will probably be small (tens of sequences). Public LLPS databases are bigger but messier and mostly about proteins, not short peptides. A careful small model that reproduces the lab's mutation trends is the goal. If it doesn't work, reporting that honestly (with an applicability-domain check) is still a real result. I've been there with my gelation-transfer benchmark.

---

## 2. Scope

In scope:
- One dataset of peptide sequences labelled coacervates / doesn't, with conditions recorded.
- Sequence descriptors (composition, charge, hydrophobicity, aromatic content, patterning) plus alvaDesc/RDKit descriptors where they make sense.
- A classifier for "coacervates or not" and, if there's enough data, a regression for one property.
- Reproducing the reported mutation trends and predicting one untested mutant.

Out of scope:
- Wet lab (during this project; see Section 12 for the on-site pitch).
- Full phase diagrams.
- Molecular dynamics (stretch only).
- Deep learning or protein language models. Too little data, and I want to understand every feature.

---

## 3. Success criteria (done for the whole project)

- [ ] A dataset CSV where every row traces back to a paper, table/figure, or database entry.
- [ ] Descriptors computed and saved as raw files.
- [ ] A classifier evaluated with small-data validation (leave-one-out or repeated k-fold), beating a majority-class baseline, or me saying plainly that it doesn't.
- [ ] For at least one mutation series the lab published, the model's predicted ordering matches the measured ordering, checked with Spearman rank correlation.
- [ ] One untested mutant predicted, with an applicability-domain call.
- [ ] A ~2-page note and a README in my own voice.
- [ ] One command re-runs everything from raw data.

---

## 4. Data specification

### 4.1 Where the data comes from

Miserez lab papers (start here, then follow citations and the lab's publication page):
- "Tuning the viscoelastic properties of peptide coacervates by single amino acid mutations and salt kosmotropicity" (2024).
- "Phase-Separating Peptide Coacervates with Programmable Material Properties for Universal Intracellular Delivery of Macromolecules" (bioRxiv 2024).
- "Cellular Uptake of Phase-Separating Peptide Coacervates," Advanced Science (2024).
- "Hierarchical structural organization in bioinspired peptide coacervate microdroplets" (bioRxiv 2024).
- Earlier HBpep papers on the original squid-beak-derived coacervating peptides.

Check each paper's main text and supporting information for the sequences and the measured values. Lab publication list: personal.ntu.edu.sg/ali.miserez

Public data to fill out the dataset (secondary, handle with care):
- LLPS databases such as LLPSDB, which list sequences with the conditions under which they did or didn't phase-separate.
- Only take entries that are short peptides or small designed sequences, with conditions recorded. Big proteins are a different problem.

### 4.2 Honest warnings about this data

- Coacervation depends on pH, salt, peptide concentration and temperature, not just sequence. A peptide can be soluble at pH 5 and coacervate at pH 7. So every row is a peptide at conditions. Where possible I model within comparable conditions.
- "Doesn't coacervate" is underreported. Papers mostly show what worked. Watch the class balance.
- Database entries and the lab's own data come from different setups. I'll train on the lab's data first, and treat database data as a separate, weaker addition.
- Simple coacervation (one peptide) and complex coacervation (peptide plus an oppositely charged partner) are different setups. Label which one each row is. Main model = the lab's setup.

### 4.3 Dataset schema

One CSV, one row per peptide at conditions:

- `entry_id`, e.g. `C001`
- `source`, `source_location`, `read_method` (`table` / `digitized_from_figure` / `database`)
- `peptide_name` (e.g. the lab's variant name)
- `sequence` (one-letter code)
- `parent_sequence` (the peptide it was mutated from, blank if none)
- `mutation` (e.g. `Y5W`, blank if none)
- `modifications` (N/C-terminal caps, non-natural residues, anything not captured by the sequence string)
- `coacervation_type` (`simple` / `complex`)
- `partner` (for complex coacervation, what the partner was)
- `peptide_conc`, `conc_units`, `pH`, `salt` (type + concentration), `temperature_C`
- `coacervates` (`yes` / `no`) = main label
- `critical_value` and `critical_value_type` (e.g. the pH or salt at which it starts to coacervate, if reported)
- `viscoelastic_metric` and `viscoelastic_value` (whatever they report, with units)
- `notes`

Plus `data/sources.md` with full references.

### 4.4 Expected size

- Lab data: maybe 20-50 sequence/condition rows.
- Database data: possibly more, but filtered hard.
- Blank means not reported. Never fill in guesses.

Done when:
- [ ] `data/raw/peptides.csv` exists with the schema.
- [ ] Every row has a source.
- [ ] I can state counts: yes vs no, simple vs complex, lab vs database.

---

## 5. Method / pipeline

### 5.1 Stage 1: clean up the sequences

- Check every sequence contains only valid residue letters.
- Write down how I handle anything non-standard (caps, modified residues). Either drop those rows or represent them consistently. Pick one and write it in the README.
- For each mutant, confirm the mutation string matches the difference between `sequence` and `parent_sequence` (a small script can check this automatically).

Done when:
- [ ] `data/processed/peptides_clean.csv` exists, all sequences valid, all mutation strings verified.

### 5.2 Stage 2: descriptors

Two kinds, computed separately so I can compare:

Sequence descriptors (simple, interpretable, I can write these myself):
- Length, amino acid composition (fraction of each residue or residue class).
- Net charge at the recorded pH (use standard pKa values and say which set), fraction of charged residues.
- Mean hydrophobicity (Kyte-Doolittle or similar, say which scale).
- Aromatic fraction (Y, W, F), histidine fraction (matters a lot for HBpep, since His charge switches with pH).
- A simple charge-patterning measure (how the charges are spread along the chain), if I can implement it and explain it.

Molecular descriptors:
- Build the peptide as a molecule in RDKit (it can do this from a sequence) and run alvaDesc on it during the trial month. Commit the raw export.
- Short peptides are small enough that this is reasonable. Note in the write-up that these descriptors were designed for small molecules, so they may add little over the sequence ones. That's an actual question the project can answer.

Done when:
- [ ] `descriptors_sequence.csv` and `descriptors_alvadesc.csv` exist and are committed.
- [ ] `model_table.csv` joins them to the labels with no rows lost.

### 5.3 Stage 3: clean features

- Drop constant and near-constant features, handle missing values, drop one of each highly correlated pair (|r| > 0.9).
- Keep the feature count well below the number of rows.

Done when:
- [ ] `features_clean.csv` exists and I can say how many features survived and why.

### 5.4 Stage 4: models

- Baseline: majority class.
- Logistic regression (interpretable) and random forest.
- Validation: leave-one-out or repeated stratified k-fold. Report the spread.
- Metrics that survive class imbalance: balanced accuracy and ROC-AUC, not just accuracy.
- Seeds set. No tuning on the reported split.
- Compare three feature sets: sequence only, alvaDesc only, both. This is a clean mini-experiment in itself.
- If there are enough rows with a critical pH/salt or a viscoelastic value, try a small regression (ridge) on that as a second target.

Done when:
- [ ] `results/metrics.csv` has baseline + models x feature sets.
- [ ] Plain sentence on whether sequence descriptors or alvaDesc descriptors did better.

### 5.5 Stage 5: reproduce the mutation trends

- Take a mutation series from the lab's papers where they describe a trend in words (e.g. a single-residue swap that stiffens or softens the coacervate, or changes the pH where it forms).
- Compare the model's predicted ordering to the measured one (Spearman).
- Look at which features the model leans on and check it matches the lab's explanation (e.g. aromatic residues, His content, charge).

Done when:
- [ ] Spearman reported for at least one series.
- [ ] A paragraph: "the lab says X; my model says X / doesn't."
- [ ] A figure.

### 5.6 Stage 6: predict an untested mutant

- Pick a sensible single mutation the lab hasn't reported (e.g. swapping a residue to one they used elsewhere in the series).
- Predict whether it coacervates and, if the regression works, the property value.
- Applicability domain: is this sequence inside the range the model saw? Leverage or distance to training set, same idea as my earlier work. If outside, call it an extrapolation.

Done when:
- [ ] One prediction with an uncertainty statement and an inside/outside-domain call.

### 5.7 Stage 7: write it up

- README (what it is, how to run it, folder guide).
- ~2-page note: question, data and its limits, what worked, the trend check, the prediction, limitations.
- My own voice (Section 9).

Done when:
- [ ] README and note exist; fresh clone + one command reproduces everything.

---

## 6. Repo layout

```
miserez-coacervate-qspr/
  SPEC.md
  README.md
  requirements.txt
  run.sh
  data/
    raw/            <- peptides.csv, alvaDesc export
    processed/
    sources.md
  src/
    s1_sequences.py
    s2_descriptors.py
    s3_clean.py
    s4_model.py
    s5_trends.py
    s6_predict.py
  results/
    metrics.csv
    figures/
  notes/
    research_note.md
```

## 7. Tools

- Python 3.11, fresh virtual environment.
- pandas, numpy, scikit-learn, matplotlib, rdkit.
- alvaDesc (trial month) for the molecular descriptors; commit the raw export.
- WebPlotDigitizer for values in figures.
- Git from day one, commit per stage, pinned versions.

## 8. Timeline (rough, part-time)

- Week 1: read the papers, build the dataset. Slowest part.
- Week 2: descriptors (alvaDesc during the trial) and cleaning.
- Week 3: models and the trend check.
- Week 4: prediction and write-up.

---

## 9. Writing rules (read this)

Everything a human reads is written by me in my own words: README, the note, code comments, commit messages, and emails to professors. Not by an AI, not pasted from one.

Why: the point is to show Miserez (a real person) that I can do the work. AI-polished writing is easy to spot and it makes people trust the science less. My plain writing, a bit rough, is more convincing.

How:
- Read a source, close it, write from memory. Don't paraphrase with the source or an AI answer open.
- Plain and specific beats fancy. "Swapping the tyrosine for tryptophan made the droplets stiffer" beats a polished sentence that says less.
- Say what I did and what happened, including what didn't work.

Avoid the obvious AI tells:
- Words like delve, leverage, robust, comprehensive, seamless, underscore, moreover, furthermore, realm, testament, tapestry, intricate.
- "It's not just X, it's Y" and "it's important to note that."
- Every paragraph being three tidy balanced sentences.
- Dashes everywhere, headers on everything.
- Confident filler with no fact in it.

AI as a tutor, not a ghostwriter:
- Fine: asking it to explain charge patterning, or pKa, or to help debug.
- Not fine: pasting its text into anything I hand in or send.
- If AI helped me understand something, I retype it in my own words and make sure I could defend it.
- If AI helped with code, I read every line and can explain it, or it doesn't go in.

Before sending anything, read it out loud. If it doesn't sound like me, rewrite it.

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

## 10. Risks

- Too few lab sequences. Keep features tiny, use LOO, add database data as a separate weaker set, report honestly.
- Conditions matter as much as sequence. Record them, model comparable conditions, keep the main target binary.
- Few negatives. Balanced accuracy + ROC-AUC, report class balance.
- Non-standard residues/caps. One consistent rule, written down.
- alvaDesc descriptors don't help for peptides. That's a finding, not a failure. Report it.
- Model doesn't work. Allowed. Report with the domain analysis.

## 11. Stretch goals

- Regression on critical pH or salt across the whole set.
- A tiny "rank these 20 candidate mutants" list for the lab.
- Short coarse-grained simulation of one peptide to sanity-check an aromatic-residue trend.

---

## 12. The wet half (for the pitch, not for this project)

If Miserez takes me on, the on-site work would naturally be the experimental check of my own prediction: making or ordering the predicted mutant (peptides are often bought from a synthesis company), testing whether and when it coacervates (turbidity versus pH/salt, droplets under a microscope), and, if there's time, a basic rheology measurement. In the email I should offer this honestly: I've done the computational part, I've done [the specific lab techniques I've actually done in coursework], and I'd like to learn the coacervate work in his group. No claims I can't back up.

---

## Changelog

- 2026-09-24: v1 draft written.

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
