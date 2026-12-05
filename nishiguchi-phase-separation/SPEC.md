# SPEC — Predicting biopolymer phase separation for Nishiguchi's microporous hydrogels

Status: draft v1
Owner: (you)
Last updated: 2026-09-16

---

## 0. How to use this spec

This is a spec-driven project, same as my Taguchi one. Rules:

1. The spec is the source of truth. Build to match it, stage by stage.
2. Don't start a stage until the previous one passes its "Done when" checks.
3. If a paper doesn't report what I assumed, or a method doesn't work, I change the spec and add one line to the Changelog. No silent drift.
4. Stages are small on purpose. If one feels big, split it.

Read Section 9 (writing rules) before I write any README, comments, note, or email.

Heads up: this project has more physics in it than the Taguchi QSPR (solubility parameters, Flory–Huggins). That's the interesting part, but it's also where I can fool myself, so the scope below is deliberately narrow.

---

## 1. What I'm building and why

Nishiguchi's group at NIMS makes injectable hydrogels with microporous / microcapillary structure by letting two water-soluble biopolymers phase-separate before one of them is crosslinked. When two polymers don't like being mixed, they split into two water phases (a "water-in-water" system), and locking that in leaves the pores and channels that cells move into. This is how his microcapillary and microfiber-network gels get their structure (Biomaterials 2024, Biomacromolecules 2024, Adv. Funct. Mater. 2025).

The design question underneath all of it is simple to state: given two biopolymers, will they phase-separate in water or just mix?

Goal: build a model that answers that. Primary approach is physics-based — estimate each polymer's solubility parameters from its structure, turn that into a Flory–Huggins interaction and compare it to the threshold for demixing. Fallback is a plain descriptor classifier (alvaDesc / RDKit on the repeat unit). Validate on well-known aqueous two-phase systems and on Nishiguchi's own pairs, then predict one untested pair.

Why it's worth doing:
- Fully dry lab, laptop only.
- It reuses the alvaDesc / descriptor workflow, but adds real polymer physics, which is a good thing to be able to talk about.
- It reproduces the design logic behind his gels, which is a strong thing to attach to a cold email to him.

Honest expectation: solubility parameters for water-soluble biopolymers are genuinely hard to pin down, and real phase behaviour depends on concentration, molecular weight, temperature, pH and salt, not just one number. So the realistic target is a binary yes/no prediction at recorded conditions, not the full phase diagram. If the physics threshold roughly separates the pairs that demix from the ones that don't, and it lines up with his systems, that's the win. A limited result reported honestly (with an applicability-domain analysis) is still fine — same mindset I had when the transfer model in my gelation project collapsed to chance and the leverage-based domain check was what caught it.

---

## 2. Scope

In scope:
- One dataset of biopolymer pairs labelled phase-separates / mixes, with the conditions written down.
- Solubility parameters per polymer, from group contribution and from literature values.
- A Flory–Huggins + Hansen-distance predictor, plus a descriptor-classifier fallback.
- Validation against known systems + Nishiguchi's, and one prediction of an untested pair.

Out of scope (on purpose):
- Any wet lab.
- Predicting the full phase diagram / binodal curve (stretch only).
- Molecular dynamics (stretch only).
- Deep learning — data is far too small.
- Associative phase separation (complex coacervation of oppositely charged polymers). That's a different mechanism from the segregative "water-in-water" demixing Nishiguchi uses. I either exclude those systems or label them separately, but I do NOT mix them into the main model. (Getting this distinction right is half the point.)

---

## 3. Success criteria (definition of done for the whole project)

Done when all true:

- [ ] A dataset CSV of polymer pairs exists, every row traceable to a source, with conditions recorded.
- [ ] Solubility parameters are computed/collected per polymer and saved.
- [ ] The physics predictor runs: it computes an interaction (chi or Hansen distance) per pair and predicts demix / mix against a stated threshold.
- [ ] A fallback classifier is trained and evaluated with small-data-appropriate validation (leave-one-out or repeated k-fold).
- [ ] The model correctly predicts that well-known aqueous two-phase systems (e.g. PEG/dextran) demix, and that Nishiguchi's chosen pairs demix.
- [ ] One untested pair is predicted, with an applicability-domain call (inside/outside training range).
- [ ] A ~2-page note and a README, both written in my own voice.
- [ ] The whole thing re-runs from raw data with one command.

---

## 4. Data specification

### 4.1 Where the data comes from

Two buckets.

His systems (the ones I most want to reproduce):
- Nishiguchi et al., "Injectable microcapillary network hydrogels engineered by liquid–liquid phase separation for stem cell transplantation," Biomaterials, 2024.
- Nishiguchi et al., "Development of Phase-Separating Microfiber Network Hydrogels to Promote In Vitro Vascularization," Biomacromolecules, 2024.
- Nishiguchi et al., "Cell-Delivering Injectable Hydrogels with Tunable Microporous Structures Improve Therapeutic Efficacy for Volumetric Muscle Loss," Advanced Functional Materials, 2025.
- Nishiguchi et al., "Engineering thixotropic supramolecular gelatin-based hydrogel as an injectable scaffold for cell transplantation," Biomedical Materials, 2023.

Find the rest on the NIMS SAMURAI directory.

Known aqueous two-phase systems (to get enough labelled data and a validation set):
- The classic aqueous two-phase system (ATPS) literature — Albertsson's book and later reviews compile many phase diagrams: PEG/dextran, gelatin/dextran, methylcellulose systems, PEG/gelatin, etc.
- Any review with tables of "these two polymers form an ATPS at these concentrations." Those give clean positive labels.
- Negative labels (pairs that stay mixed) are harder to find explicitly — collect what's reported, and note that negatives are scarcer. This imbalance matters and goes in the write-up.

### 4.2 The honest warnings about this data

- Phase separation is not a fixed property of a pair. It depends on concentration, molecular weight, temperature, pH and salt. A pair can mix at low concentration and demix at high. So every row is a pair at conditions, and I record the conditions. Where possible I model at comparable conditions rather than pooling everything.
- Segregative vs associative (Section 2). Keep them apart.
- Solubility parameters for hydrophilic biopolymers carry real uncertainty. I treat the physics prediction as approximate and say so.
- Negatives are underreported. Watch for the model just predicting "everything demixes."

### 4.3 Dataset schema

One CSV, one row per pair-at-conditions:

- `pair_id` — e.g. `P001`
- `source`, `source_location`, `read_method` (`table` / `digitized_from_figure`)
- `polymer_A_name`, `polymer_A_smiles_repeat` (repeat-unit SMILES), `polymer_A_Mw`, `polymer_A_conc`, `polymer_A_conc_units`
- `polymer_B_name`, `polymer_B_smiles_repeat`, `polymer_B_Mw`, `polymer_B_conc`, `polymer_B_conc_units`
- `solvent` (usually water), `temperature_C`, `pH`, `salt` (type + conc, or none)
- `mechanism` — `segregative` / `associative` / `unknown`
- `phase_separates` — `yes` / `no`  (the label; segregative only for the main model)
- `notes`

Second file `data/sources.md` with the full references keyed by `source`.

### 4.4 Expected size and quality

- Probably 30–80 rows once ATPS literature is included. Still small.
- Missing conditions are common in older papers. Record what's there, leave the rest blank, don't invent.
- Digitized-from-figure rows carry more error — flag them.

Done when:
- [ ] `data/raw/pairs.csv` exists with the schema.
- [ ] Every row has a source and a mechanism label.
- [ ] `data/sources.md` lists every reference.
- [ ] I can state counts: how many segregative yes vs no, how many associative (excluded).

---

## 5. Method / pipeline

Each stage is a script reading a file and writing a file.

### 5.1 Stage 1 — represent each polymer

- For every unique polymer, write the repeat-unit SMILES and record Mw (and compute degree of polymerization DP = Mw / repeat-unit MW).
- Check every SMILES parses in RDKit and draw them all to one image; look at it.

Done when:
- [ ] `data/processed/polymers.csv` maps polymer -> repeat SMILES, MW, DP; all parse.
- [ ] I've eyeballed the structure grid.

### 5.2 Stage 2 — solubility parameters per polymer

Two independent estimates so I can cross-check:

- Group contribution: compute Hansen parameters (dispersion delta_D, polar delta_P, hydrogen-bonding delta_H) from the repeat unit using a standard method (Van Krevelen / Hoftyzer). This can be coded from the group tables, or use an existing implementation — either way, write down the method and its source.
- Literature: for common polymers (PEG, dextran, gelatin, etc.) look up published solubility-parameter values and record them.
- Compare the two. If they disagree a lot for a polymer I know, that's a flag to note, not to hide.

Done when:
- [ ] `data/processed/solubility_params.csv` has delta_D, delta_P, delta_H (and total delta) per polymer, from both methods where possible.
- [ ] A short note on how group-contribution and literature values compared.

### 5.3 Stage 3 — pair features

For each pair, compute:
- Hansen distance: `Ra^2 = 4*(dD_A - dD_B)^2 + (dP_A - dP_B)^2 + (dH_A - dH_B)^2`.
- Hildebrand difference: `(delta_A - delta_B)^2`.
- An estimated interaction parameter: `chi ~= Vref * (delta_A - delta_B)^2 / (R*T)` (state Vref, e.g. a reference molar volume; note this ignores specific interactions and is a first approximation). Optionally the Hansen-based version using Ra.
- The Flory–Huggins critical value for a polymer blend, `chi_c = 0.5 * (DP_A^-0.5 + DP_B^-0.5)^2`, as the demixing threshold intuition. (Flag clearly: this is the binary-blend criterion; the real system is ternary with water, so treat chi_c as a guide, not gospel.)
- Carry concentrations, MW/DP, temperature as extra features.

Done when:
- [ ] `data/processed/pair_features.csv` exists with Ra, delta-diff, chi, chi_c, and conditions per pair.

### 5.4 Stage 4 — the physics predictor

- Rule: predict `phase_separates = yes` when `chi > chi_c` (or when Ra exceeds a chosen threshold). No fitting yet — just apply the physics and see how well it sorts the data.
- Report a confusion matrix and accuracy against the labels.
- Plot the pairs in (Ra or chi) vs (chi_c or DP) space, coloured by true label, and draw the threshold. This one plot is the heart of the project.

Done when:
- [ ] The physics rule is applied to every pair and scored.
- [ ] The threshold plot exists in `results/figures/`.

### 5.5 Stage 5 — the fallback classifier

Because the pure physics may be noisy, also fit a simple learned model:
- Features: Hansen distance, the delta components' differences, concentrations, DPs, and (optionally) alvaDesc/RDKit descriptors of the two repeat units.
- Models: logistic regression (interpretable) and random forest. Baseline first: predict the majority class.
- Validation: leave-one-out or repeated k-fold (small data). Report the spread. Set seeds. Don't tune on the reported split.
- Keep the feature count small relative to the number of rows.

Done when:
- [ ] `results/metrics.csv` has baseline + models with proper CV.
- [ ] The learned model beats the majority-class baseline, or I say plainly that it doesn't.
- [ ] I can name the 2–3 features that matter most and check they make physical sense.

### 5.6 Stage 6 — reproduce his systems + predict a new pair

- Check the model predicts demixing for known ATPS (PEG/dextran) and for Nishiguchi's specific pairs. Write the plain sentence: "known systems X, Y, Z are predicted to phase-separate: yes/no."
- Pick one pair nobody tested (a sensible biopolymer combination), predict demix/mix, and do the applicability-domain check: is this pair inside the range of delta, DP and concentration the model saw? If not, call it an extrapolation and say don't trust it much. (Leverage / distance-to-training, same AD idea as before.)

Done when:
- [ ] A short table of known systems with predicted vs known outcome.
- [ ] One new-pair prediction with an inside/outside-domain call.

### 5.7 Stage 7 — write it up

- README: what this is, how to run it, folder guide.
- ~2-page note: the question, the data (and its limits), the physics model, the threshold plot, the reproduce-his-systems check, the new prediction, and honest limitations.
- Both in my own voice (Section 9).

Done when:
- [ ] README and note exist.
- [ ] Fresh clone + one command reproduces figures and metrics.

---

## 6. Repo layout

```
nishiguchi-phase-separation/
  SPEC.md
  README.md
  requirements.txt
  run.sh (or Makefile)
  data/
    raw/                 <- pairs.csv, any literature exports
    processed/
    sources.md
  src/
    s1_polymers.py
    s2_solubility.py
    s3_pair_features.py
    s4_physics_rule.py
    s5_classifier.py
    s6_reproduce_predict.py
  results/
    metrics.csv
    figures/
  notes/
    research_note.md
```

### 7. Tools

- Python 3.11 in a fresh virtual environment.
- pandas, numpy, scikit-learn, matplotlib, rdkit.
- A solubility-parameter method: group-contribution tables (Van Krevelen, "Properties of Polymers") coded up, or an existing HSP tool. Record whichever I use.
- alvaDesc (trial) for the descriptor fallback — do it inside the trial month and commit the raw export. RDKit as backup.
- WebPlotDigitizer for numbers in figures.
- Git from day one; commit per stage; pin versions in requirements.txt.

---

## 8. Timeline (rough, part-time)

- Week 1: Stages 0–1 and most of the dataset. Reading ATPS literature and his papers is the slow part — budget for it.
- Week 2: Stage 2 (solubility parameters) and Stage 3. Descriptor export during the alvaDesc trial.
- Week 3: Stages 4–5. Physics rule + classifier.
- Week 4: Stages 6–7. Reproduce, predict, write up.

If a week slips it'll be week 1 (data). Don't rush the data.

---

## 9. Writing rules — read this

Everything a human reads must be written by me, in my own words: README, the 2-page note, code comments, commit messages, and any email to a professor. Not by an AI, not pasted from one.

Why: the point of this project is to show a real person (Nishiguchi, or a NIMS host) that I can do the work and understand the physics. AI-polished writing is easy to spot and it makes them trust the science less. My own plain writing, even a bit rough, is more convincing.

How to do it:
- Read a source, close it, write from memory in my own words. Don't paraphrase with the source or an AI answer open in front of me.
- Plain and specific beats fancy. Short sentences are fine. "PEG and dextran split into two water layers" beats an abstract-sounding sentence that says less.
- Say what I actually did and what actually happened, including what didn't work.

Things that scream "AI wrote this" — avoid:
- Words like delve, leverage, robust, comprehensive, seamless, underscore, moreover, furthermore, realm, testament, tapestry, intricate.
- The "it's not just X, it's Y" and "it's important to note that" constructions.
- Every paragraph being three tidy balanced sentences.
- Em dashes everywhere and a header on everything.
- Confident vague filler with no real fact in it.

Using AI is allowed as a tutor, not a ghostwriter:
- Fine: ask it to explain Flory–Huggins, or Hansen parameters, or help debug an error.
- Not fine: pasting AI text into the note, README, comments, or an email.
- If AI helps me understand something, I retype it in my own words and make sure I actually get it, because I might have to defend it (especially the physics).
- If I lean on AI for code, I still read every line and can explain it. If I can't explain it, it doesn't go in.

Before sending anything: read it out loud. If it doesn't sound like me, rewrite it.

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

- Solubility parameters for water-soluble polymers are uncertain. Handle it: use two estimation routes, cross-check, and treat the physics prediction as approximate in the write-up.
- The chi-from-solubility-parameter estimate ignores specific interactions. Handle it: state it as a first approximation; let the fallback classifier pick up what the simple formula misses.
- Phase behaviour depends on conditions, not just the pair. Handle it: record conditions, model comparable conditions where possible, keep the target binary.
- Few negative examples. Handle it: report the class balance, use metrics that survive imbalance (not just accuracy), don't let the model coast by always predicting "demix."
- Mixing up segregative and associative systems. Handle it: label mechanism, keep associative out of the main model.
- Small data / overfitting. Handle it: baseline first, LOO/repeated CV, seeds, small feature set.
- The model just doesn't separate the classes. Allowed outcome. Report it with the AD analysis and the threshold plot showing why.

---

## 11. Stretch goals (only after Section 3 is done)

- Predict where the binodal sits for one well-studied system, not just yes/no.
- Add temperature dependence to chi and see if it predicts a known temperature-driven change.
- A tiny "rank candidate biopolymer partners for gelatin" list for his kind of gel.
- A coarse-grained or lattice simulation of a single pair as a physics sanity check (real stretch).

---

## Changelog

- 2026-09-16 — v1 draft written.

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
