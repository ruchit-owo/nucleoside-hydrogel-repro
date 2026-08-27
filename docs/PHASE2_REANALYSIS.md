# Phase 2 — Does the result survive nested cross-validation?

**Short answer: partly.** The published 71% accuracy does *not* survive — it
falls to **0.645** once feature selection is moved inside cross-validation. But
the model is not empty: a permutation test shows it beats chance (accuracy
p = 0.014, AUC p = 0.002). The honest picture is a model with real but modest
skill and much wider uncertainty than the paper reports.

This is the control-vs-treatment comparison the whole project is built on, and
because Phase 1 reproduced the paper's own protocol to three decimals, the drop
below is attributable to removing the leak, not to a reproduction artefact.

---

## 1. The leak-ablation ladder

Each rung adds one of the paper's leaks back to a fully honest pipeline, in the
order the pipeline applies them. All rungs share one machinery, so the
rung-to-rung increment is a clean estimate of each leak's contribution.

| rung | accuracy | increment | AUC | what leaks |
|---|---|---|---|---|
| 0 · honest (nested CV) | **0.645** | — | 0.744 | nothing |
| 1 · + univariate filter | 0.714 | **+0.069** | 0.829 | rank-sum on all labels |
| 2 · + scaler | 0.720 | +0.005 | 0.828 | MinMax on all data |
| 3 · + de-correlation | 0.707 | −0.013 | 0.826 | Spearman on all data |
| 4 · + RFE identities | 0.723 | +0.016 | 0.852 | RFE on all labels (= paper) |
| 5 · + winner's curse | 0.735 | +0.013 | — | tuned == reported CV (M-02) |

*The ladder uses one simplified, uniform machinery across all rungs — fixed
RFE-to-24, a small C grid, plain `StratifiedKFold` — so that the rungs are
directly comparable and the increment at each step is attributable to the one
leak it adds. Its fully-leaked endpoint (rung 4, 0.723) is therefore close to but
not identical to the paper's exact protocol, which Phase 1 reproduced at 0.710
using RFECV, Optuna and repeated stratified CV. The ladder's value is the
increments, which are robust to these implementation choices; the absolute
endpoint agreeing with Phase 1 to ~0.01 is a consistency check, not a second
reproduction.*

**The leakage has a single dominant source.** Choosing which of the 4175
descriptors to keep, using the labels of the molecules that will later be tested,
is worth +0.069 accuracy on its own — essentially the whole 0.645 → 0.71 gap.
The scaler, de-correlation and RFE-identity leaks are individually ≤ 0.016, and
de-correlation is even slightly anti-leaky. The winner's curse (reporting the
same repeated-CV accuracy that Optuna maximised over 100 trials) adds a further
+0.013.

Why the filter dominates is intuitive: with 4175 candidate descriptors and only
71 molecules, a univariate test on the full labels can always find ~144
descriptors that happen to separate *these* molecules, and part of that
separation is noise that a held-out fold — drawn from the same 71 — then
benefits from. Every later step operates on already-good features and so adds
little.

*(`results/tables/leak_ladder.csv`, `results/figures/fig_leak_ladder.pdf`)*

## 2. Honest confidence intervals

The paper reports 71% with a 95% CI of 0.69–0.73. That interval is the standard
error across the 50 folds of a 5×10 repeated CV — folds that re-use the same 71
molecules ten times and are therefore strongly correlated (`BUGS.md` M-03).

Estimated honestly on the 71 molecules (majority vote across repeats, bootstrap
resampling the molecules, not the correlated folds):

| interval | 95% CI | width |
|---|---|---|
| paper (SEM over 50 folds) | 0.69 – 0.73 | 0.04 |
| **Wilson (n = 71)** | **0.518 – 0.736** | 0.22 |
| **bootstrap over molecules** | **0.521 – 0.746** | 0.22 |

The honest interval is ~5× wider and its lower bound sits *below* the 0.535
majority-class baseline. On accuracy alone, at 95% confidence, we cannot rule out
that the model is no better than always predicting "gelator". That sounds
damning — but accuracy at a 0.5 threshold throws away the ranking information the
model does carry, which the permutation test recovers.

## 3. The permutation null (1000 shuffles)

Labels were shuffled 1000 times and both pipelines re-run end to end. Two things
come out of it.

**(a) The honest model beats chance.**

| statistic | observed | null mean | null 95th pct | p |
|---|---|---|---|---|
| honest accuracy | 0.649 | 0.519 | 0.607 | **0.014** |
| honest AUC | 0.750 | **0.500** | 0.658 | **0.002** |

*The honest accuracy appears here as 0.649, versus 0.645 in §1 and 0.641 in the
Phase 4 learning curve at n = 71. These are the same quantity under three CV
protocols of differing cost: §1 is the full 5×10 repeated nested CV with inner
tuning (the headline estimate); the permutation observed value uses the lean
single-repeat, fixed-C protocol shared with the 1000 shuffles so the observed
statistic and the null are directly comparable; Phase 4 averages 25 stratified
subsamples at each size. All three agree to within 0.008, which is itself a
useful check that the honest estimate is protocol-stable at ≈ 0.64.*

The honest AUC null centres on 0.500 to four decimals — exactly as it must when
there is no leak and no signal — and the observed 0.750 sits far in its tail.
So the model has **genuine, statistically significant skill**; the wide accuracy
CI in §2 reflects the coarseness of thresholded accuracy on 71 molecules, not an
absence of signal. The fair statement is: *real but modest* — an honest AUC of
0.75 and accuracy ~0.65, well short of the headline 0.71/0.84.

**(b) The leak is confirmed a second, independent way — under pure noise.**

| statistic | leaky null mean | honest null mean | displacement |
|---|---|---|---|
| accuracy | 0.581 | 0.519 | **+0.061** |
| AUC | **0.693** | 0.500 | **+0.193** |

With labels shuffled there is by construction *no signal at all*, yet the leaky
pipeline scores 0.581 accuracy and **AUC 0.693** on pure noise. That AUC of 0.69
is the number the paper's leaky AUC of 0.84 should be read against — the noise
floor of the leaky protocol is 0.69, not 0.50. The displacement between the two
nulls (+0.061 accuracy, +0.193 AUC) is the leakage bias measured without any
appeal to the real labels, and it agrees with the ladder's +0.069.

*(`results/metrics/phase2_permutation.json`, `results/figures/fig_permutation_null.pdf`)*

## 4. What Phase 2 concludes

1. **The 71% does not survive honest evaluation** — it is 0.645 (95% CI
   0.52–0.74), and the ~7–9 point gap is almost entirely one leak: univariate
   filtering on the full labels.
2. **The model is not spurious.** It beats chance with p = 0.014 (accuracy) and
   p = 0.002 (AUC). Honest AUC ≈ 0.75. There is a real structure–gelation signal;
   it is just weaker and far less certain than reported.
3. **Two independent methods agree** on the size of the leak (~0.06–0.07
   accuracy): the ablation ladder and the permutation-null displacement.
4. The paper's reported AUC of 0.84 sits only modestly above the leaky protocol's
   0.69 noise floor — a caution the honest AUC of 0.75 (against a 0.50 floor)
   does not need.

This reframes rather than refutes the paper. The claim "a model can predict
nucleoside gelation better than chance from descriptors" stands. The specific
numbers — 71%, 0.84, the tight CI — do not, and the reasons are measurable and
named. The strongest evidence in the paper remains its prospective bench test,
which no amount of CV leakage touches; Phase 5 examines that on its own terms.

Regenerate: `python experiments/02a_ladder_and_ci.py` (≈1 min),
`python experiments/02b_permutation_null.py` (≈28 min),
`python experiments/02c_figures.py` (seconds).
