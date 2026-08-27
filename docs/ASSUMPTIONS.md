# Assumptions

Judgement calls made where the paper, the supplement or the upstream code left
something underspecified. Each entry states the ambiguity, the choice made, and
how sensitive the result is to that choice.

Anything here that turns out to matter gets a sensitivity check and a mention in
the manuscript.

---

## A-01 · The deposited descriptor matrix is taken as authoritative

alvaDesc 2.0.12 is commercial and not yet available to this project, so the
descriptor values in `X_original_data.csv` are used as given rather than
recomputed from SMILES.

**Risk:** if the deposited matrix does not correspond to the deposited SMILES,
everything downstream inherits that error and we cannot detect it. Partially
checkable: RDKit-computable descriptors that alvaDesc also reports (molecular
weight, atom counts, ring counts) can be recomputed from the SMILES and
compared. **Planned check in Phase 1.**

**Status:** to be revisited if the alvaDesc licence is granted.

## A-02 · Class encoding

`Gelator` → 1 (positive class), `Nongelator` → 0, following `Step 1` cell 4.
Precision, recall and F1 in the paper are therefore gelator-class metrics, which
is consistent with the reported recall of 0.95.

**Risk:** low. Verified against the reported metric values in Phase 1.

## A-03 · Rank-sum test variant

The paper says "rank-sum test"; the code uses
`scipy.stats.ranksums(NG, G, alternative='two-sided')` — the Wilcoxon rank-sum
test without continuity correction and without tie correction. `mannwhitneyu`
would apply both and give different p-values for descriptors with many ties, of
which there are a great number here (fragment counts, most of them zero).

**Choice:** use `ranksums` exactly as the authors did for the Phase 1 faithful
reproduction. For the Phase 2 honest pipeline, `mannwhitneyu` with tie
correction is the defensible choice; both are run and compared.

**Risk:** moderate for the identity of the 144 descriptors, low for accuracy.

## A-04 · Which member of a correlated descriptor pair is dropped

`trimm_correlated` masks the lower triangle of the Spearman correlation matrix
and keeps columns having no above-threshold correlation with any *earlier*
column. The survivor is therefore decided by **column order**, which is itself
the p-value ordering from the rank-sum step.

This is a real dependency: a different but equally valid ordering yields a
different 40-descriptor set.

**Choice:** reproduce the authors' ordering exactly in Phase 1; treat the
ordering as a hyperparameter and measure its effect in Phase 3's stability
analysis.

**Risk:** moderate, and interesting — it feeds directly into the question of how
arbitrary the selected descriptors are.

## A-05 · Scaler placement

`MinMaxScaler` is fitted between the rank-sum and Spearman steps, on all 71
molecules. Min-max scaling is monotone per feature, so it does not change
Spearman correlations and cannot change the 144 → 40 result. It does affect the
fitted logistic-regression coefficients and hence the RFE ranking.

**Choice:** Phase 1 reproduces the placement as-is. Phase 2 moves the scaler
inside the CV loop, where it belongs.

**Risk:** low in isolation; it is the smallest of the three leaks in M-01, and
the ablation ladder will price it.

## A-06 · Seeds

The upstream code fixes `random_state` at 0 for the Optuna CV, 1 for the RFECV
CV, and 1 for the estimators. These are reused verbatim in Phase 1.

For Phase 2 onward, results are reported over many seeds rather than one, since
a single seed on n = 71 is not a stable estimate. Seed policy is recorded in
`config.yaml`.

## A-07 · scikit-learn version

The paper used scikit-learn 1.1.1 with Python 3.9.12. Neither installs on the
Python 3.13 environment available here. This project uses scikit-learn 1.9.0.

Known behavioural differences that touch this analysis are tracked in
`DEVIATIONS.md` (D-01). The most important is that `penalty` is deprecated in
favour of `l1_ratio` in 1.8+, which changes how the logistic regression must be
constructed — though as recorded in `BUGS.md` B-01, `l1_ratio` had no effect in
the original anyway.

**Risk:** low but not zero. Phase 1 reports any metric that fails to reproduce
within rounding and investigates version sensitivity before attributing a
difference to anything else.

## A-08 · The four errors in the external set are treated as ground truth

Supplementary Data 8's `Test Result` column is taken at face value: XTS and
5-FUR did not gel; DRB and 2'-MeC did. The tube-inversion test is itself a
judgement call at the margin, and "did not gel under the conditions tried" is
not the same as "cannot gel".

**Consequence for Phase 5:** conclusions are phrased as "would the uncertainty
machinery have flagged the molecules where the model disagreed with the reported
experiment", not "…where the model was wrong about chemistry".

## A-09 · Three unscored PubChem CIDs are excluded

Per `BUGS.md` B-08, three CIDs in the cleaned PubChem file were never scored.
They are excluded so that our screening set matches the paper's 7257 exactly.
They are re-included in Phase 6's own screen, where we control the pipeline.

**Risk:** negligible (0.04% of the set).

## A-10 · RFE fixed to 24 features in the honest pipeline

The honest/ablation pipeline (`nhgpm.honest`) selects a fixed 24 features by
plain `RFE`, rather than re-running `RFECV` to choose the count per fold as the
paper does. Rationale: the leak ladder is meant to isolate the effect of
choosing feature *identities* on full vs fold data. Letting the count also vary
per fold would add a second, noisier source of variation and blur the increment
attributable to the identity leak. 24 is the paper's own optimal count.

**Risk:** low. A sensitivity check varying the fixed count (16/24/30) belongs in
Phase 3; the ladder increments are computed within one machinery so the count
choice cancels in the rung-to-rung differences.

## A-11 · Learning curves use a fixed C, no inner tuning

The Phase 4 learning curves evaluate both the honest and leaky pipelines with a
fixed `C = 0.03` (the paper's fitted value) rather than tuning C per subsample.
Rationale: the curves must be comparable across sizes and between the two
pipelines, and the object of interest is the *honest-vs-leaky divergence as n
shrinks*, not the last decimal of tuned accuracy. Tuning at very small n (20)
would also be unstable and add noise that obscures the comparison.

**Risk:** low. Fixed C slightly understates absolute performance at every size
equally, so the *shape* of the curve and the honest/leaky gap — the actual
deliverables — are unaffected.
