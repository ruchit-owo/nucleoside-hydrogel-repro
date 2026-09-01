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

### D-10 · Fresh-pool 3D similarity via PUG-REST, not the interactive PubChem3D cutoffs (Phase 6b)

The paper built its candidate pool with PubChem3D similar-conformer sets
filtered at shape-Tanimoto ≥ 0.80 and color-Tanimoto ≥ 0.50, commercially
available. For the fresh-pull arm (`experiments/06b_fresh_pubchem_pull.py`) that
selection is re-run programmatically through PUG-REST `fastsimilarity_3d`, which
returns the PubChem3D similar-conformer neighbour set but does not expose the ST
and CT thresholds (or the vendor-availability filter) as tunable parameters.

**Why:** the arm's purpose is to score molecules the paper never saw in the
paper's exact descriptor space; an exactly-thresholded pool is not required for
that, and PUG-REST is the only reproducible, scriptable route to a comparable 3D
neighbour set. The pool differs from a hand-built ST/CT-filtered set, so the
fresh arm is reported as an independent extension, not as a bit-for-bit
reproduction of the paper's 7,257. The deposited-pool screen (Phase 6) remains
the like-for-like reproduction; this arm is the out-of-sample generalisation
test. See `docs/PHASE6B_ALVADESC_ARM.md`.

### D-11 · alvaDesc 3.0.16 instead of 2.0.12 (Phase 6b)

The paper computed descriptors with alvaDesc 2.0.12; the academic trial licence
provided 3.0.16, which was used to compute the 24 optimal-model descriptors for
the fresh pool.

**Why:** forced by the licence (only the current version is offered). Mitigated
by verification: the 3.0.16 values for the 24 descriptors on the 71 training
molecules match the deposited 2.0.12 values closely (medians agree to ~1%; e.g.
SM10_AEA(dm) 11.50 vs 11.64), so the definitions are stable across these releases
for the blocks involved. This check is also what exposed BUGS.md C-01. See
`docs/PHASE6B_ALVADESC_ARM.md`.
