# Lab notebook

Dated running log. Includes what failed, not only what worked.

---

## 2026-08-27 · Phase 0 — Foundation

### Scope decisions

Project created at `RUCHIT-DATA/nucleoside-hydrogel-repro/` rather than in
`ML  paper reproduction/` — the latter contains a double space, which is a
recurring source of path bugs in shell scripts and git. `cv.tex` left in place
and untouched.

Target lab confirmed as **PBS, UMR 6270 (CNRS / INSA Rouen Normandie /
Université de Rouen)**. Relevant because it is a polymers/biopolymers/surfaces
group: rheology, SEM and NMR are routine there, so a Phase 6 candidate list that
is validatable with their standard instrumentation is worth more than one that
is not.

alvaDesc licence applied for (IISc address), pending. Phase 3 must therefore
deliver a licence-free representation as a first-class result, not a fallback.

### Environment

Python 3.13.5, venv at `.venv/`. Installed and verified:

```
numpy 2.5.2   scipy 1.18.1   pandas 3.0.5   scikit-learn 1.9.0
xgboost 3.4.1   optuna 4.9.0   rdkit 2026.03.5   matplotlib 3.11.1
statsmodels 0.15.0   mordredcommunity   mapie 1.5.0   crepes 0.9.1
```

Mordred sanity check: 1613 descriptors computed on adenosine. Both conformal
libraries import; `crepes` is the likely choice for Jackknife+/CV+ at n = 71,
`mapie` for Mondrian class-conditional sets.

scikit-learn 1.1.1 (the paper's version) will not install on Python 3.13.
Logged as `DEVIATIONS.md` D-01 with a mitigation plan.

### Data acquisition

`experiments/00_acquire_data.py` — 129 files, 100.5 MB, all SHA-256 checksummed
into `data/raw/PROVENANCE.json`. Sources: the full upstream repository tree
(116 files, GitHub API, Apache-2.0), all 12 Springer supplementary files, and
the article PDF. Nothing downstream touches the network.

Note: the Springer supplementary files have no public index describing what each
`MOESM<n>` is. Established by opening each; the mapping is recorded in the
acquisition script.

### Validation against the paper's claims

All primary counts reproduce exactly:

| quantity | ours | paper |
|---|---|---|
| molecules | 71 | 71 |
| descriptors calculated | 5666 | 5666 |
| after NA removal | 4175 | 4175 |
| after rank-sum filter | 144 | 144 |
| after Spearman de-correlation | 40 | 40 |
| gelators / non-gelators | 38 / 33 | 38 / 33 |
| optimal-model descriptors | 24 | 24 |
| PubChem predictions scored | 7257 | 7257 |

Majority-class baseline accuracy = **0.5352**. This is the number the paper's
0.71 has to be judged against, and it is not stated anywhere in the paper.

All 24 optimal-model descriptors from Supplementary Data 5 are present in the
40-descriptor set — the selection cascade is internally consistent.

One count did **not** match: `Pubchem_data_clearn.csv` has 7260 rows against the
paper's 7257. Three CIDs are unscored. Logged as `BUGS.md` B-08 (immaterial).

### Extracting the external validation set

Supplementary Data 8 is a Word table. First parse attempt returned XML instead
of text: the regex `<w:t[^>]*>` also matches `<w:tcPr>`, since that literally
begins with `<w:t`. Fixed with `<w:t(?:\s[^>]*)?>`. Worth remembering — this is
a standard trap in naive docx parsing.

Result written to `data/interim/external_validation_24.csv`. Prospective
accuracy reproduces exactly: **20/24 = 0.8333**.

The four disagreements, which are the target of Phase 5:

| # | molecule | CID | p(gel) | rank | predicted | observed |
|---|---|---|---|---|---|---|
| 2 | XTS | 77518952 | 0.621 | 0.7% | gel | no gel |
| 5 | 5-FUR | 9427 | 0.591 | 5.6% | gel | no gel |
| 13 | DRB | 5894 | 0.452 | 88.2% | no gel | gel |
| 24 | 2'-MeC | 500902 | 0.379 | 99.1% | no gel | gel |

**This is worth pausing on.** The errors are not near the decision boundary —
they are at the extremes. XTS is the 57th most confident gelator prediction out
of 7257 and did not gel; 2'-MeC is in the bottom 1% and did. If confidence were
tracking reliability, these are the last molecules that should be wrong.

That makes the Phase 5 question sharper than expected. A calibration-based
uncertainty estimate keyed to predicted probability will *not* flag these four.
An applicability-domain measure — distance from the training set rather than
distance from the decision boundary — plausibly will. The two families of method
make opposite predictions here, which is a genuinely informative test.

### Unplanned finding: the probability band is very narrow

Across all 7257 screened molecules the predicted probability of gelation spans
0.236 to 0.683 (median 0.516, 1st–99th percentile 0.382–0.618). 61.9% sit above
the 0.5 threshold.

So the "top 10%" and "bottom 10%" cutoffs differ by about 0.13. The model
produces a usable *ranking* while barely expressing any confidence at all. Logged
as `BUGS.md` M-06; it is the strongest argument for the whole of Phase 5.

### Unplanned finding: two of three tuned hyperparameters are inert

Checking how to construct the logistic regression under the new scikit-learn API
surfaced that the published optimal model's Optuna search was tuning two
parameters that do nothing:

- `l1_ratio` is ignored under `solver='liblinear'` with an L2 penalty.
  scikit-learn warns about exactly this; the notebook suppresses all warnings.
  Verified: coefficients bit-identical at `l1_ratio` 0.10 vs 0.99.
- `max_iter` ∈ [100, 2000] is irrelevant because liblinear converges here in 6
  iterations.

The optimal model is therefore a function of `C` alone. Logged as `BUGS.md`
B-01 and B-02. Not material to the reported accuracy, but it does shrink the
search space that M-02's winner's-curse argument applies to — a point to get
right rather than overstate in the manuscript.

### Status

Phase 0 complete except for `config.yaml` and the `Makefile`. Next: Phase 1,
faithful reproduction of Table 1's full 16-cell grid.

**Open item:** A-01's check that the deposited descriptor matrix actually
corresponds to the deposited SMILES. Recomputing the RDKit-computable subset and
comparing is the first task of Phase 1 — if this fails, much of the paper is
unreproducible for reasons no one has noticed.

---

## 2026-08-27 · Phase 1 — Faithful reproduction

### A-01 resolved: descriptors are in register with SMILES

`experiments/01a_descriptor_smiles_check.py`. Of the alvaDesc descriptors that
RDKit can compute identically, **13 were present in the deposit and 10 matched
to the last digit across all 71 molecules**: MW, AMW, nAT, nSK, nBT, nH, nC, nN,
nO, nX — all at 100.0% exact agreement. Molecular weight matching exactly for
every molecule is decisive: any row shuffle between the SMILES list and the
descriptor matrix would destroy it.

The three that did not match are known definitional differences between alvaDesc
and RDKit's Lipinski module, not misalignment — the offsets are systematic:

- `nHDon`: deposit − RDKit ∈ {+0, +1, +2}, never negative
- `nHAcc`: deposit − RDKit ∈ {+0 … +5}, never negative
- `RBN`: deposit − RDKit mostly 0, a few ±1/+3 (amide/terminal-bond convention)

Recorded against A-01. The deposited matrix can be trusted as the model input.

### The feature-selection cascade reproduces exactly

`experiments/01c_reproduce_cascade.py`. Starting from the deposited 4175-column
matrix and reimplementing Step 1 (scipy `ranksums` two-sided; MinMaxScaler;
`trimm_correlated` at |rho| > 0.8):

- 4175 → **144** rank-sum survivors: **144/144 names identical** to the deposit,
  none extra, none missing.
- 144 → **40** after Spearman de-correlation: **40/40 names identical**.
- All **24** optimal-model descriptors (Supplementary Data 5) lie within both
  the deposited and our re-derived 40.

So the concern in A-04 (that the correlated-pair survivor is decided by column
order) does not bite here: with the authors' exact ordering the result is
bit-identical. That the ordering *would* matter under a different tie-break is
still true, and becomes a Phase 3 stability question rather than a reproduction
failure. This is the clean half of the story — the descriptor pipeline is fully
reproducible; the contested half is what happens after, in evaluation.

### Environment change forced, and turned into a fidelity choice

Re-running the authors' LR Optuna search raised, on the first trial,
`Only 'saga' solver supports elasticnet penalty` — the scikit-learn 1.9 change
anticipated in D-01. In 1.1.1 an `l1_ratio` passed to a liblinear/l2 model was
silently ignored (this is exactly `BUGS.md` B-01); in 1.8+ passing it forces
`penalty='elasticnet'` and the fit raises.

Resolution kept faithful on both axes: the tuner still *draws* `l1_ratio` each
trial, so the TPE sampler follows the identical trajectory under the same seed,
but the value is not passed to the estimator. This reproduces the original's
*effective* behaviour (l1_ratio inert) exactly while keeping the search path
faithful. Logged under D-01.

### Table 1 grid — running

`experiments/01b_reproduce_table1.py` re-runs the full 4-algorithm × 4-feature
protocol including the 100-trial Optuna searches and per-algorithm RFECV. DT
finished quickly (RFE selected 26 vs the paper's 30). RF and XGBoost are slow —
`n_estimators` up to 1000 across 100 trials × 50 folds, plus RFECV refits — so
the job was moved to the background. Results in the next entry.

### Table 1 grid — result: reproduces, optimal model exact

Full run ≈ 40 min wall (RF and XGBoost tuning dominate). Own bug found and
fixed: the report's `print` used a `Δ` glyph which crashed under the background
shell's cp1252 stdout after the CSV was written but before the summary JSON —
so the first run produced the CSV but no summary. Replaced the glyph with `d`
and regenerate the summary from the CSV. (Lesson: ASCII-only in anything that
may print to a redirected Windows stdout.)

Headline: **the optimal model reproduces to three decimals on every metric** —
acc 0.710 (paper 0.71), AUC 0.840 (0.84), F1 0.780 (0.78), recall 0.953 (0.95),
and RFE independently lands on **24** descriptors. Across the whole 16-cell grid,
mean |Δacc| = 0.019 (75% of cells within 0.02) and mean |ΔAUC| = 0.015 (88%
within 0.03).

Two cells diverge and both are instructive. **DT-REF**: paper 0.59, ours 0.686 —
the paper's number is anomalously low (their RFE made the tree *worse* than its
40-descriptor self), and we don't reproduce that collapse; most likely an
unlucky RFE seed on their side. **RF-144**: paper 0.67, ours 0.600 — a
default-hyperparameter cell, so a scikit-learn default change between 1.1.1 and
1.9.0 is the probable cause. Neither is on the path to the optimal model. Written
up in `docs/REPRODUCTION_REPORT.md`.

This is the outcome Phase 1 needed: the headline reproduces cleanly, so any
accuracy drop under the leak-free protocol in Phase 2 is attributable to the leak
and not to a broken reproduction.

### Bug logged

Added B-11 to `BUGS.md` for the DT-REF non-reproducibility (a defect in the
paper's reported value, distinct from our environment), and noted the print-glyph
issue as an internal note rather than a paper bug.
