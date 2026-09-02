# Defects and discrepancies

Everything logged here was found by reading the paper, its supplementary files,
and the authors' code, and verified against the acquired data. Each entry gives
the evidence and an assessment of whether it changes the science.

Entries are `B-nn` for documentation/code defects, `M-nn` for methodological
issues. Status: **confirmed** = reproduced directly; **open** = suspected, not
yet tested. `C-nn` records defects in **this reproduction's own code** that were
found and fixed — logged here for the same reason as everything else: honesty
about what changed and why.

---

## Methodological issues

### M-01 · Feature selection is performed outside cross-validation — confirmed

`Codes/Step 1. Feature selection.ipynb`, cells 10-14, and
`Codes/Step 2. Model construction.ipynb`, cell 13.

The pipeline runs, in order:

| step | operation | data used |
|---|---|---|
| 1 | rank-sum test, 4175 → 144 | **all 71 molecules, with labels** |
| 2 | `MinMaxScaler().fit(...)` | **all 71 molecules** |
| 3 | Spearman de-correlation, 144 → 40 | **all 71 molecules** |
| 4 | `RFECV(...).fit(X_test_ML, y)`, 40 → 24 | **all 71 molecules, with labels** |
| 5 | `cross_validate(...)` → reported accuracy | the same 71 molecules |

Steps 1 and 4 consult the labels of every molecule, including the ones that will
later serve as held-out test folds in step 5. The reported accuracy is therefore
an optimistically biased estimate of generalisation, not an unbiased one.

Step 4 deserves separate note: `RFECV` does use internal cross-validation to
*choose how many* features to keep, but it is fitted on the full dataset, so the
24 surviving descriptor identities are a function of all 71 labels.

Assessment: **material.** Quantifying the size of this bias is the object of
Phase 2.

### M-02 · The reported metric is the quantity that was maximised — confirmed

`Codes/Step 2. Model construction.ipynb`, cells 5, 21, 26.

Optuna runs 100 trials whose objective is
`cross_val_score(..., scoring="accuracy", cv=Cv_optuna)` where `Cv_optuna` is
`RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=0)`.
The accuracy reported in Table 1 is computed by `cross_validate` under
`Cv_model`, declared as `RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=0)`
— identical splits, identical seed.

So the published 0.71 is the maximum of 100 draws of the statistic it is
reported as. Even with no signal whatever, the maximum of 100 noisy estimates
sits above their common mean.

Assessment: **material**, and compounds M-01.

### M-03 · The 95% confidence interval is computed from correlated folds — confirmed

The abstract reports "71% (95% Confidence Interval, 0.69−0.73)". `Model_results`
in Step 2 computes `std / sqrt(n)` across the 50 fold scores of a 5×10 repeated
CV. Those 50 scores re-use the same 71 molecules ten times over and are strongly
dependent, so their standard error understates sampling uncertainty severely.

A binomial standard error on 71 molecules at p = 0.71 is `sqrt(.71*.29/71)` =
0.054, giving roughly 0.60–0.82 — about five times wider than reported.

Assessment: **material** for how confidently the result can be stated.

### M-04 · No multiple-comparison correction on the univariate filter — confirmed

4175 descriptors were tested at α = 0.05 with no correction. Under the global
null roughly 209 would be expected to pass by chance; 144 were retained. The
filter's yield is consistent with there being no univariate signal at all.

This does not show the model has no skill — a multivariate model can work where
univariate tests fail — but it does mean step 1 of the three-step selection
supplies no evidence that it does.

Assessment: **material** for the paper's claims about which descriptors matter
chemically.

### M-05 · The external validation set was drawn from the distribution's extremes — confirmed

The 24 bench-tested molecules come from the top 10% and bottom 10% of predicted
probability (Supplementary Data 8: ranks 2–680 of 7257, and 6400–7188 of 7257).
These are the easiest molecules to classify. The resulting 83.3% is an upper
bound on prospective accuracy in the deployment regime, not an unbiased estimate.

Assessment: **material but not fatal.** The prospective experiment is still the
paper's strongest evidence and its direction of effect stands. Phase 5 turns
this observation into a measurement rather than a complaint.

### M-06 · Predicted probabilities are compressed into a narrow band — confirmed

Across all 7257 screened molecules (Supplementary Data 7) the predicted
probability of gelation spans 0.236 to 0.683, median 0.516, 1st–99th percentile
0.382–0.618. The "top 10%" cutoff sits at ≈ 0.582 and the "bottom 10%" at ≈ 0.452
— a separation of 0.13 either side of the 0.5 decision threshold.

The model ranks; it does not express confidence. Any claim about an individual
molecule rests on a probability barely distinguishable from a coin flip.

Assessment: **material for Phase 5**, and the strongest single argument that
calibration and applicability-domain analysis are needed.

---

## Documentation and code defects

### B-01 · `l1_ratio` is a no-op in the published optimal model — confirmed

`Codes/Step 2. Model construction.ipynb`, cell 21. The Optuna objective tunes
`l1_ratio` over [0.1, 1.0] on
`LogisticRegression(C=..., max_iter=..., l1_ratio=..., solver='liblinear')`.

`l1_ratio` applies only when `penalty='elasticnet'`, which only the `saga`
solver supports. With `liblinear` and the default `l2` penalty it is ignored.
scikit-learn emits exactly this warning —

> `l1_ratio parameter is only used when penalty is 'elasticnet'. Got (penalty=l2)`

— but cell 3 of Step 1 sets `warnings.filterwarnings('ignore')`, so it was never
seen. Verified directly: coefficients are bit-identical for `l1_ratio` 0.10 and
0.99.

Assessment: **not material to the result**, but it means the hyperparameter
search was smaller than described.

### B-02 · `max_iter` is also a no-op here — confirmed

The same objective tunes `max_iter` over [100, 2000]. liblinear converges on
this problem in 6 iterations (`n_iter_ = [6]`), so every value in the range gives
identical coefficients.

Combined with B-01, the published optimal model is determined by `C` alone; two
of its three searched dimensions are inert.

### B-03 · Table 1 and Table 2 give contradictory RFE feature counts — confirmed

Table 1 footnote: LR 24, XGBoost 16, DT 30, RF 37.
Table 2 footnote: LR 34, XGBoost 33, DT 23, RF 26.
Both are labelled as the optimal descriptor counts after RFE. Table 1's values
agree with Supplementary Data 5 (24 descriptors for LR) and with the main text.

### B-04 · Supplementary Data 4 heads its LR column `LR (n=16)` — confirmed

The paper, the main text and Supplementary Data 5 all give 24 for LR. The column
in Supplementary Data 4 contains 24 non-empty entries; only the header is wrong.
It appears to be copied from the adjacent XGBoost column, which is genuinely 16.

### B-05 · Test-set size given as both 14 and 15 — confirmed

Table 2's caption reads "test set of 14 nucleoside derivatives". The Results
text and the Methods "Sensitivity analysis" section both say 15 (56 train / 15
test, an 80/20 split of 71). 15 is consistent with the split described.

### B-06 · Descriptor count given as both 5666 and 5566 — confirmed

Methods: "A total of 5666 molecular descriptors were calculated".
Supplementary Data 3 title: "The details of 5566 molecular descriptors".
`X_original_data.csv` has **5666** columns, so the Methods figure is correct.

### B-07 · Dead code in the feature-selection notebook — confirmed

`Step 1`, cell 8 computes `Thresh = int(0.00001 * len(X_original_data))`, which
evaluates to 0 for n = 71, and calls `dropna(thresh=0, axis=1)`. Cell 9 then
recomputes with `thresh` commented out, i.e. `dropna(axis=1)` — drop any column
with any NA — and that is the result carried forward. Cell 8 has no effect.

The 4175 figure in the paper corresponds to cell 9's behaviour, so the published
number is right; the notebook is just misleading to read.

### B-08 · The cleaned PubChem file has 7260 rows, not 7257 — confirmed

`data/Original data/Pubchem_data_clearn.csv` contains 7260 unique CIDs.
Supplementary Data 7 scores 7257. Three CIDs are present in the cleaned file but
never scored: **73353418, 131858473, 137195841**. No step in the notebooks
accounts for their removal; the likely cause is descriptor-calculation failure.

Assessment: **immaterial** (0.04% of the screening set) but it means "7257" is
not reproducible from the deposited files without this note.

### B-09 · Supplementary Data 8's `PMID` column contains PubChem CIDs — confirmed

The column headed "PMID" holds values such as 9427 (5-fluorouridine) and
135398631 (GMP), which are PubChem compound identifiers, not PubMed IDs.
Verified by joining against `Pubchem_data_clearn.csv`.

### B-10 · The repository README contradicts the paper on molecules tested — confirmed

README: "Three potential gelators were selected based on the optimal model
external application". The paper selects and tests 24 (12 high-probability, 12
low-probability). The README appears to predate the final manuscript.

### B-11 · DT-REF accuracy (0.59) does not reproduce — confirmed

Table 1 reports decision-tree-after-RFE accuracy of 0.59, *below* the same
algorithm's 40-descriptor accuracy of 0.66 — i.e. RFE reportedly harming the
model. Under a faithful re-run (`experiments/01b_reproduce_table1.py`) DT-REF
gives 0.686, slightly *above* DT-40 (0.662), which is the expected direction.

The most likely cause is that the paper's 0.59 reflects one particular RFE/Optuna
seed that selected a poor 30-descriptor subset; RFE is highly unstable on 71
molecules (this is the object of Phase 3). Immaterial to the paper's conclusions
— DT was never the chosen algorithm — but it means one published Table 1 cell is
not reproducible, and it is an early concrete symptom of selection instability.

---

## Corrections to this reproduction

### C-01 · Phases 5 and 6 scored candidates from a pre-scaled matrix — fixed 2026-09-01

**What was wrong.** `experiments/06_screen.py` and
`experiments/05a_external_uncertainty.py` read the deposited PubChem descriptors
from `X_test_data.csv`. That file is a **pre-scaled** matrix. The model in both
scripts is a `StandardScaler` fit on the **raw** training descriptors
(`X_NAomit_data.csv`) followed by logistic regression, so a candidate must be raw
and then standardised by that scaler. Feeding the already-scaled file standardises
it a second time — the candidates arrive in a coordinate system the model never
saw.

**How it was found.** The alvaDesc like-for-like arm (Phase 6b) computed the 24
descriptors from scratch (alvaDesc 3.0.16) for 6,453 fresh molecules. Their raw
values matched the raw training descriptors and `X_test_original_data.csv`
closely, but were nowhere near `X_test_data.csv` — whose count descriptors (e.g.
`F07[N-O]`, a non-negative integer) had non-integer medians near 0.17, the
signature of min-max/standardisation. That mismatch is what exposed the bug.

**Evidence it is a bug, not a judgement call.** The correct raw file
(`X_test_original_data.csv`) reproduces the **paper's own** published
probabilities (Supplementary Data 7) at Pearson r = 0.91; the pre-scaled file
gives r = 0.62. Raw is what the paper's numbers were produced from.

**What changed after the fix** (raw file in both scripts):

| quantity | with `X_test_data.csv` (buggy) | with `X_test_original_data.csv` (fixed) |
|---|---|---|
| median leverage, 7,257 pool | 177.5 | 2.0 |
| formally in-domain (leverage ≤ h\*) | 0.0% | 22.1% |
| formally in-domain (both criteria) | 0.0% | 8.7% |
| top-10% overlap with paper | 35.6% | 30.9% |
| external leverage→error AUROC (Phase 5) | 0.65 | 0.67 |
| external molecules formally in leverage domain | 0% | 22% |

**Effect on conclusions.** Phase 6's original headline — *"0.0% in-domain, the
whole screen is extrapolation"* — was substantially an artefact of this bug. The
corrected statement is weaker but still real: **most** of the PubChem screen is
extrapolation, but a minority (~9% by both criteria, ~22% by leverage) sits inside
the training domain. Phase 5's qualitative finding is **unchanged and slightly
strengthened**: confidence fails to flag the four prospective errors (AUROC 0.29)
while novelty (0.74) and now leverage (0.67) succeed. The fresh alvaDesc arm was
correct from the start (it used raw descriptors) and is directly comparable to the
corrected deposited screen.

**Fix.** Both scripts now read `X_test_original_data.csv`, with a comment at each
site. `experiments/06c_score_alvadesc_arm.py` self-validates that its scorer
reproduces the corrected `06_screen.py` on the deposited pool to 0.0e0.

### C-02 · The isotonic recalibration was fit on a different model than it scored — fixed 2026-09-02

**What was wrong.** The Phase 6 screen scores candidates with a fixed-descriptor
model (the paper's 24 descriptors, `StandardScaler`, `LR(C=0.03)`), giving raw
probabilities `p_raw` spanning ≈0.01–0.92. It then recalibrated them with an
isotonic map — but that map was fit on the out-of-fold probabilities of a
*different* model: the honest nested-CV pipeline (rank-sum filter → MinMax →
Spearman → per-fold RFE → LR), whose OOF probabilities span only ≈0.37–0.64.
Fitting a calibrator on one model's scores and applying it to another's, on a
much narrower support, is not valid recalibration: with `out_of_bounds="clip"`,
~24% of candidates were clipped to `p_gel_cal = 1.0` and a large share to `0.0`.

**How it was found.** The audit compared the support of the calibrator's training
inputs (`oof_p`) against the candidate probabilities (`p_raw`) it was applied to
and found them barely overlapping.

**Fix.** A new helper, `honest.fixed_model_oof`, computes leak-free out-of-fold
probabilities of the *same* fixed-descriptor model (scaler + LR refit inside each
of 10×5 stratified folds). The isotonic map is now fit on those. `06_screen.py`
and `06c_score_alvadesc_arm.py` both use it; the self-validation still holds to
0.0e0.

**What changed after the fix.**

| quantity | cross-model calibrator (buggy) | same-model calibrator (fixed) |
|---|---|---|
| calibrator training support | ≈0.37–0.64 | ≈0.05–0.89 (matches `p_raw`) |
| candidates clipped to `p_gel_cal = 1.0` | 24.0% | 8.1% |
| top-10% overlap with paper, by **probability** | 30.9% | 75.3% |
| top-10% overlap with paper, by **composite** | (not separated) | 38.1% |

**Effect on conclusions.** Isotonic recalibration is monotone, so it cannot truly
reorder candidates — ranking by recalibrated probability is ranking by `p_raw`.
Because this project reproduces the paper's model closely (C-01, r=0.91), that
ranking overlaps the paper's top-10% by 75.3%; the earlier 30.9% was an artefact
of ~24% of candidates being tied at `p_gel_cal = 1.0`, which made "top-10%" an
arbitrary slice of the tie. The corrected reading: **recalibration barely moves
the paper's ordering; the applicability-domain layer does.** The composite score
(probability × domain proximity) overlaps the paper's top-10% by only 38.1%, and
that — not the recalibration — is the screen's actual re-ranking. Applicability-
domain results (leverage, novelty, in-domain fractions) are unaffected, since they
do not depend on calibration.
