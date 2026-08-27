# Deviations from the published method

Places where this project deliberately does something different from Li et al.
(2024). Deviations forced on us by the environment are separated from those made
on purpose, because they carry different weight in the manuscript.

A deviation is only legitimate if it is declared, justified, and — where it
could change a reproduced number — measured. Phase 1 is required to be faithful:
no deviation in the "deliberate" section applies to it.

---

## Forced by the environment

### D-01 · scikit-learn 1.9.0 instead of 1.1.1

The paper's stack (Python 3.9.12, scikit-learn 1.1.1) will not install on the
Python 3.13 environment available here. Differences that touch this analysis:

| area | 1.1.1 | 1.9.0 | effect here |
|---|---|---|---|
| `LogisticRegression(penalty=...)` | normal parameter | deprecated in 1.8, removed in 1.10; `l1_ratio` is the replacement | must construct LR differently; see B-01 — `l1_ratio` was inert in the original, so the fitted model is unchanged |
| `RFECV.min_features_to_select` | counts from 1 | unchanged | none |
| `RFECV.cv_results_` | `grid_scores_` | renamed | cosmetic |
| `ranksums` (scipy) | stable | stable | none |

**Mitigation:** Phase 1 reports every metric that fails to reproduce within
rounding, and version sensitivity is ruled out before any other explanation is
offered. If a metric proves version-sensitive, a Python 3.9 environment will be
built to settle it.

### D-02 · alvaDesc descriptors are read from the deposit, not recomputed

See `ASSUMPTIONS.md` A-01. Not a methodological choice — a licensing constraint.
Revisit if the licence application succeeds.

---

## Deliberate

None of these apply to Phase 1.

### D-03 · Feature selection moves inside the cross-validation loop (Phase 2+)

The central deviation. Rank-sum filtering, scaling, de-correlation, RFE and
hyperparameter search are all refitted within each training fold, so no test
fold's labels influence the features or the model.

**Why:** the published protocol produces an optimistically biased estimate
(`BUGS.md` M-01). Both protocols are run, and the difference between them is
reported as a result rather than silently corrected.

### D-04 · Hyperparameter search is separated from performance reporting (Phase 2+)

Nested cross-validation: hyperparameters chosen in an inner loop, performance
measured in an outer loop that never saw them.

**Why:** `BUGS.md` M-02 — the published number is the maximum of 100 draws of
the statistic it is reported as.

### D-05 · Uncertainty is quantified by bootstrap and binomial intervals (Phase 2+)

Rather than the standard error across correlated repeated-CV folds.

**Why:** `BUGS.md` M-03.

### D-06 · Multiple-comparison control on the univariate filter (Phase 3)

Benjamini–Hochberg FDR reported alongside the uncorrected filter, and a filter-
free arm included in the comparison.

**Why:** `BUGS.md` M-04. Reported as a comparison, not a replacement — the
uncorrected filter is what the paper did and stays in the Phase 1 arm.

### D-07 · Additional molecular representations (Phase 3)

RDKit 2D, Mordred, and several fingerprint families alongside alvaDesc.

**Why:** answers a question the paper did not ask, and yields a representation
usable without a commercial licence — which Phase 6 needs to screen molecules
outside the authors' 7257.

### D-08 · Calibration, conformal prediction and applicability domain (Phase 5)

Wholly new; the paper has no uncertainty quantification.

**Why:** the compressed probability band (`BUGS.md` M-06) means individual
predictions carry far less information than a 0.71 accuracy figure suggests. The
governing question is whether uncertainty estimates would have flagged the four
molecules where the model disagreed with experiment.

### D-09 · Prospective accuracy reported conditional on selection arm (Phase 5)

The paper's 20/24 is reported as a single figure. We additionally report it
separately for the top-10% and bottom-10% arms, and note that neither is an
unbiased estimate of accuracy on an unselected molecule.

**Why:** `BUGS.md` M-05.
