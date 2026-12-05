# SPEC: Reproducing protein aggregation kinetics with the Knowles master-equation model

Status: draft v1
Owner: (you)
Last updated: 2026-09-24

---

## 0. How to use this spec

Same rules as my other specs:

1. The spec is the source of truth. Build stage by stage.
2. Don't start a stage until the one before passes its "Done when" checks.
3. If something doesn't match reality, change the spec and log it in the Changelog.
4. Small stages. Split anything that feels big.

Read Section 9 (writing rules) before writing any README, comments, note or email.

This one is different from my QSAR projects. There's no descriptor model. It's fitting a physical rate law to data, so it's closer to a physical chemistry lab report done on a computer. That's good: it shows a different skill.

---

## 1. What I'm building and why

Tuomas Knowles's group at Cambridge is known for working out how proteins clump into amyloid fibrils (the aggregates behind Alzheimer's and Parkinson's, and also a route to protein-based materials). They built a kinetic model where fibrils form through a few elementary steps:

- primary nucleation (monomers come together to make a new fibril from scratch),
- elongation (monomers add onto fibril ends),
- secondary nucleation (existing fibril surfaces catalyse new fibrils) and/or fragmentation (fibrils break, creating more ends).

They solved this model to get an integrated rate law, a formula for how much fibril mass exists over time. By fitting that formula globally to aggregation curves (usually ThT fluorescence versus time) measured at several starting monomer concentrations, you can tell which mechanism dominates. Their well-known result for Abeta42 is that secondary nucleation dominates once a few fibrils exist.

Goal: implement the integrated rate law myself, fit it to published aggregation curves, and reproduce their mechanistic conclusion for at least one protein, including the half-time scaling exponent. Then use the fitted model to predict curves at a monomer concentration that wasn't in the fit.

Why it's worth doing:
- Laptop only: numpy/scipy and some patience.
- It's mechanics of a self-assembly process, so it fits my self-assembly interest, and it's a different skill from QSAR (physical model fitting).
- Reproducing a group's own flagship analysis is the most convincing email attachment possible.
- The same kinetic ideas show up in peptide gelation, which links back to my hydrogel work.

Honest expectation: fitting these models is ill-conditioned. The data only pins down certain combinations of rate constants, not every constant on its own. Part of doing this properly is showing I understand that. If my fits reproduce the mechanism and the scaling exponent, that's the win.

---

## 2. Scope

In scope:
- Implementing the integrated rate law (primary nucleation + elongation + secondary nucleation, with fragmentation as an alternative).
- Getting published aggregation curves (supporting information data or digitized figures).
- Global fitting across monomer concentrations, comparing competing mechanisms.
- Reproducing the half-time scaling exponent and the mechanism call.
- Predicting curves at a held-out concentration.

Out of scope:
- Wet lab during the project (see Section 12).
- Molecular simulation of the proteins.
- Inventing new kinetic models. I'm reproducing theirs.
- Machine learning. Not needed here.

---

## 3. Success criteria

- [ ] My own implementation of the integrated rate law, tested against a simple limiting case I can check by hand.
- [ ] At least one published dataset (one protein, several monomer concentrations) loaded with provenance recorded.
- [ ] Global fits of at least two competing mechanisms (e.g. secondary nucleation vs fragmentation vs primary-only), compared fairly.
- [ ] The half-time scaling exponent computed from the data and compared to the published value.
- [ ] The mechanism I conclude matches theirs, or I explain clearly why it doesn't.
- [ ] A held-out concentration predicted and compared to the real curve.
- [ ] A cross-check of my fits against their free online fitting tool (AmyloFit) on the same data.
- [ ] A ~2-page note and README in my own voice; one command re-runs it all.

---

## 4. Data specification

### 4.1 Where the data comes from

Key papers (read in this order):
- Knowles et al., "An analytical solution to the kinetics of breakable filament assembly," Science (2009). The original integrated rate law.
- Cohen et al., "Proliferation of amyloid-beta42 aggregates occurs through a secondary nucleation mechanism," PNAS (2013). The Abeta42 analysis I'll reproduce first.
- Meisl et al., "Molecular mechanisms of protein aggregation from global fitting of kinetic models," Nature Protocols (2016). The step-by-step method, including AmyloFit. This is basically my manual.

Data: check each paper's supporting information for raw kinetic traces. If they're only in figures, digitize with WebPlotDigitizer and flag it.

### 4.2 Honest warnings about this data

- Digitized curves lose detail, especially the early lag phase, which is where primary nucleation lives. Flag digitized data and say how it affects the fit.
- ThT fluorescence is a proxy for fibril mass, not fibril mass. The model assumes it's proportional after normalisation. I state that assumption.
- Replicates vary a lot in these experiments. If replicate curves exist, use them, don't just use the average.
- Normalisation (dividing each curve by its plateau) is a choice that affects the fit. Do it one way, write it down.

### 4.3 Data format

One long-format CSV:

- `dataset_id` (e.g. `Abeta42_Cohen2013`)
- `source`, `source_location`, `read_method` (`SI_data` / `digitized_from_figure`)
- `protein`
- `monomer_conc`, `conc_units`
- `replicate`
- `time`, `time_units`
- `signal` (raw ThT or normalised fibril fraction; say which in `signal_type`)
- `signal_type`
- `conditions` (buffer, temperature, pH, agitation, seeds or not)
- `notes`

Plus `data/sources.md`.

Done when:
- [ ] `data/raw/kinetics.csv` exists with at least one protein at 4+ concentrations.
- [ ] Every row has provenance.

---

## 5. Method / pipeline

### 5.1 Stage 1: understand and implement the model

- Read Meisl 2016 closely. Write my own one-page summary (by hand, in my words) of what each rate constant means and what the integrated rate law says.
- Implement the integrated rate law for the "primary + secondary nucleation" case as a Python function: input time, initial monomer concentration and rate constants, output fibril mass fraction.
- Also implement the "primary nucleation only" and "fragmentation" versions.
- Test: check limiting cases. E.g. with secondary nucleation switched off, the early-time behaviour should reduce to the primary-only form; at long times the fibril fraction should go to 1. Write these as actual tests (pytest).
- Cross-check by also solving the underlying moment equations numerically (scipy's ODE solver) and confirming the formula matches the numerical solution.

Done when:
- [ ] `src/model.py` with the three mechanisms.
- [ ] Tests pass for the limiting cases.
- [ ] Analytical formula matches the numerical ODE solution to a stated tolerance.

### 5.2 Stage 2: load and normalise the data

- Load the curves, normalise each to fibril fraction (0 to 1) using one written-down rule.
- Plot all curves by concentration and just look at them. Do the higher concentrations aggregate faster? Do they look sigmoidal?

Done when:
- [ ] `data/processed/kinetics_norm.csv` exists.
- [ ] One overview figure of the raw normalised curves.

### 5.3 Stage 3: half-time scaling (model-free first look)

- For each curve, find the half-time (time to reach 50% aggregation).
- Plot log(half-time) against log(monomer concentration). The slope is the scaling exponent gamma.
- Compare to the published value. Their papers explain what different gamma values suggest about mechanism.

This is quick, model-free and very convincing on its own. Do it before any fitting.

Done when:
- [ ] Gamma with an uncertainty, compared to the published number.
- [ ] The log-log figure.

### 5.4 Stage 4: global fits

- Fit each mechanism globally: one shared set of rate constants across all concentrations at once, not a separate fit per curve.
- Fit the combinations that the data can actually determine (their papers explain which: things like the product of the primary nucleation and elongation constants). Don't pretend to extract every single constant.
- Use a sensible optimiser (scipy least squares), try several starting points, keep the best, and report the residuals.
- Compare mechanisms fairly: sum of squared residuals plus visual fit quality, and note how many free parameters each has (more parameters always fit a bit better).

Done when:
- [ ] Fitted parameters for each mechanism with some uncertainty estimate.
- [ ] A figure per mechanism: data points and fitted curves, all concentrations.
- [ ] A plain paragraph saying which mechanism fits and why I believe it.

### 5.5 Stage 5: reproduce and cross-check

- Compare my mechanism call and fitted combinations to the paper's.
- Run the same data through AmyloFit and compare to my fits. If they disagree, find out why before moving on.

Done when:
- [ ] A small table: my values vs paper vs AmyloFit.
- [ ] Any disagreement explained.

### 5.6 Stage 6: predict a held-out concentration

- Refit leaving out one concentration.
- Predict the whole curve at that concentration and overlay it on the real data.
- Also predict at a concentration outside the measured range, and say that this is extrapolation and why it's riskier.

Done when:
- [ ] Held-out prediction figure with the real curve overlaid.
- [ ] One sentence on how good it is (e.g. error in predicted half-time).

### 5.7 Stage 7: write it up

- README and a ~2-page note: the model in plain words, the data, gamma, the global fits, the mechanism call, the AmyloFit comparison, the held-out test, and limitations.
- My own voice (Section 9).

---

## 6. Repo layout

```
knowles-aggregation-kinetics/
  SPEC.md
  README.md
  requirements.txt
  run.sh
  data/
    raw/            <- kinetics.csv
    processed/
    sources.md
  src/
    model.py
    s2_normalise.py
    s3_halftimes.py
    s4_fit.py
    s5_compare.py
    s6_predict.py
  tests/
    test_model.py
  results/
    fits.csv
    figures/
  notes/
    model_summary.md    <- my own handwritten-style summary from Stage 1
    research_note.md
```

## 7. Tools

- Python 3.11, fresh virtual environment.
- numpy, scipy (optimize, integrate), pandas, matplotlib, pytest.
- AmyloFit (their free web tool) for the cross-check.
- WebPlotDigitizer if data is only in figures.
- Git, commit per stage, pinned versions.

No alvaDesc in this one. Good, because the trial month can go to the other projects.

## 8. Timeline (rough, part-time)

- Week 1: read the three papers properly, write the model summary, implement and test the model. Don't rush this. Understanding the model is the project.
- Week 2: data + half-time scaling.
- Week 3: global fits and mechanism comparison.
- Week 4: AmyloFit cross-check, held-out prediction, write-up.

---

## 9. Writing rules (read this)

Everything a human reads is written by me in my own words: README, the note, the model summary, code comments, commit messages, emails. Not by an AI, not pasted from one.

Why: I'm trying to show Knowles's group that I understand their model. If my explanation reads like AI, they'll assume I don't. My own plain explanation, even if a bit clumsy, shows understanding.

How:
- Read, close the paper, write from memory. For this project especially: if I can't explain secondary nucleation to a friend without notes, I don't understand it yet.
- Plain and specific. "The half-time drops by about 3x when I double the concentration" is better than a vague sentence about mechanisms.
- Say what I did and what happened, including failed fits.

Avoid AI tells:
- Words like delve, leverage, robust, comprehensive, seamless, underscore, moreover, furthermore, realm, testament, tapestry, intricate.
- "It's not just X, it's Y" and "it's important to note that."
- Three tidy balanced sentences per paragraph.
- Dashes everywhere, headers on everything.
- Confident filler with no fact.

AI as a tutor, not a ghostwriter:
- Fine: asking it to explain a derivation step, or to help debug a fit that won't converge.
- Not fine: pasting its text into the note, README, comments or email.
- If AI helps me understand the maths, I rewrite it myself and make sure I could derive or defend it.
- If AI helps with code, I read and can explain every line, or it doesn't go in.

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

- The maths is hard at first. Spend week 1 on understanding, lean on Meisl 2016, test against the numerical ODE solution.
- Fits don't converge or give nonsense. Multiple starting points, fit identifiable combinations only, check units.
- Digitized data loses the lag phase. Prefer SI data, flag digitized data, say how it affects the primary nucleation estimate.
- Overfitting with extra mechanisms. Count parameters, compare fairly.
- My result disagrees with the paper. Allowed, as long as I track down why (data difference, normalisation, my bug).

## 11. Stretch goals

- Repeat for a second protein or a peptide system, ideally one relevant to materials or gelation.
- Fit data with added inhibitor and say which step it blocks (their papers do this).
- Link to my hydrogel work: try the same kinetic analysis on published peptide gelation kinetics.

---

## 12. The wet half (for the pitch, not for this project)

The natural on-site extension is measuring kinetics myself: ThT aggregation assays in a plate reader at several monomer concentrations, then fitting my own data with my own code. Knowles's lab also does a lot of microfluidics, which would be new to me and worth learning. In the email I should say honestly what lab techniques I've actually done in coursework, and that I'd like to learn their experimental side. No claims I can't back up.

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
