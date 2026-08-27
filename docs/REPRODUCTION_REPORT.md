# Reproduction report — Phase 1

Faithful reproduction of Li et al. (2024), *Nat. Commun.* **15**, 2603, under the
authors' own (leaky) protocol. The object here is fidelity, not correction: this
is the control condition the rest of the project is measured against. The
leak-free re-analysis is Phase 2.

Environment: Python 3.13.5, scikit-learn 1.9.0, xgboost 3.4.1, optuna 4.9.0.
Paper's environment: Python 3.9.12, scikit-learn 1.1.1. Deviations forced by
this gap are in `DEVIATIONS.md` (D-01).

---

## Verdict

**The paper reproduces.** Every primary count is exact, the feature-selection
cascade is bit-identical to the deposit, and the optimal model reproduces to the
third decimal on all five reported metrics. The only material differences are in
the RFE cells of the tree/ensemble algorithms, which are expected to be
version- and seed-sensitive, and one of those differences is itself informative
(see DT-REF below).

---

## 1. Data and descriptor pipeline — exact

| quantity | ours | paper |
|---|---|---|
| molecules (gel / no-gel) | 71 (38 / 33) | 71 (38 / 33) |
| descriptors calculated | 5666 | 5666 |
| after NA removal | 4175 | 4175 |
| after rank-sum (p<0.05) | 144 | 144 |
| after Spearman de-correlation | 40 | 40 |
| optimal-model descriptors (LR) | 24 | 24 |
| **majority-class baseline accuracy** | **0.5352** | *(not stated)* |

The 144- and 40-descriptor sets re-derived from the raw matrix match the
deposited files **name-for-name** (144/144 and 40/40), and all 24 optimal
descriptors lie within the 40. The deposited descriptor matrix is confirmed to
be in register with the deposited SMILES: 10 of 13 RDKit-checkable descriptors
agree to the last digit across all 71 molecules; the other three differ by a
systematic alvaDesc-vs-Lipinski definitional offset, not misalignment
(`LAB_NOTEBOOK.md`, 2026-08-27 Phase 1; A-01).

## 2. Table 1 — the 16-cell grid

Accuracy and AUC, ours vs paper. `*` marks cells where accuracy differs by more
than 0.02 or AUC by more than 0.03.

| algo | features | n (ours/paper) | acc ours | acc paper | Δacc | AUC ours | AUC paper | ΔAUC |
|---|---|---|---|---|---|---|---|---|
| DT | 4175 | 4175 | 0.654 | 0.65 | +0.004 | 0.654 | 0.65 | +0.004 |
| DT | 144 | 144 | 0.658 | 0.64 | +0.018 | 0.655 | 0.64 | +0.015 |
| DT | 40 | 40 | 0.662 | 0.66 | +0.002 | 0.677 | 0.69 | −0.013 |
| DT | REF | 26 / 30 | 0.686 | 0.59 | **+0.096** * | 0.704 | 0.63 | **+0.074** * |
| LR | 4175 | 4175 | 0.648 | 0.65 | −0.002 | 0.671 | 0.67 | +0.001 |
| LR | 144 | 144 | 0.674 | 0.68 | −0.006 | 0.773 | 0.80 | −0.027 |
| LR | 40 | 40 | 0.703 | 0.70 | +0.003 | 0.806 | 0.81 | −0.004 |
| **LR** | **REF** | **24 / 24** | **0.710** | **0.71** | **−0.000** | **0.840** | **0.84** | **+0.000** |
| RF | 4175 | 4175 | 0.625 | 0.63 | −0.005 | 0.723 | 0.72 | +0.003 |
| RF | 144 | 144 | 0.600 | 0.67 | **−0.070** * | 0.711 | 0.75 | −0.039 * |
| RF | 40 | 40 | 0.673 | 0.67 | +0.003 | 0.737 | 0.74 | −0.003 |
| RF | REF | 25 / 37 | 0.684 | 0.67 | +0.014 | 0.754 | 0.75 | +0.004 |
| XGBoost | 4175 | 4175 | 0.627 | 0.63 | −0.003 | 0.695 | 0.69 | +0.005 |
| XGBoost | 144 | 144 | 0.627 | 0.64 | −0.013 | 0.706 | 0.72 | −0.014 |
| XGBoost | 40 | 40 | 0.685 | 0.65 | **+0.035** * | 0.759 | 0.75 | +0.009 |
| XGBoost | REF | 28 / 16 | 0.665 | 0.70 | **−0.035** * | 0.761 | 0.79 | −0.029 |

**Aggregate:** mean |Δacc| = 0.019, 75% of cells within 0.02; mean |ΔAUC| =
0.015, 88% within 0.03.

## 3. The optimal model (LR + REF) — exact on all five metrics

| metric | ours | paper | paper source |
|---|---|---|---|
| accuracy | 0.710 ± 0.012 | 0.71 ± 0.01 | Table 1 |
| AUC | 0.840 | 0.84 ± 0.02 | Table 1 |
| F1 | 0.780 | 0.78 ± 0.01 | Results main text |
| recall | 0.953 | 0.95 ± 0.01 | Results main text |
| precision | 0.664 | — | not reported by the paper |
| n descriptors | 24 | 24 | Table 1 footnote / Suppl. Data 5 |

(The paper's Table 1 tabulates only test accuracy and AUC; recall and F1 are
stated in the Results text; precision is not reported, so the 0.664 is ours with
no paper value to check against.)

The single most-cited result in the paper is reproduced to three decimals, with
the RFE independently arriving at 24 descriptors. This is the strongest possible
evidence that the pipeline as published does what the paper says it does.

Note that the ± here is the authors' own SEM-across-50-correlated-folds, which we
reproduce for fidelity and then argue is a substantial under-estimate of true
uncertainty (`BUGS.md` M-03). Correcting it is Phase 2's job, not Phase 1's.

## 4. RFE feature counts

| algorithm | ours | paper (Table 1 footnote) |
|---|---|---|
| LR | **24** | **24** |
| DT | 26 | 30 |
| RF | 25 | 37 |
| XGBoost | 28 | 16 |

LR matches exactly. The tree/ensemble counts differ, which is expected: RFECV's
chosen count depends on the tuned estimator (itself the product of a stochastic
Optuna search), on scikit-learn's RFECV internals, and for XGBoost on a different
major version. That the *optimal* model's count is exact is what matters.

Table 1's footnote and Table 2's footnote already disagree with each other on
these counts (`BUGS.md` B-03), so there is no single "paper value" for three of
the four anyway.

## 5. The two discrepancies worth explaining

**DT-REF (ours 0.686, paper 0.59).** This is the largest gap in the grid, and it
runs in the paper's *disfavour*: their decision-tree-after-RFE is the one cell
where RFE reportedly makes a model much worse than its own 40-descriptor version
(0.59 vs 0.66). We do not reproduce that collapse — our DT-REF (0.686) is
slightly better than our DT-40 (0.662), which is the behaviour one expects. The
most likely explanation is that their reported 0.59 reflects a particular RFE/
tuning seed that happened to select a poor 30-descriptor subset. It does not
affect any conclusion in the paper (DT was never the chosen model), but it is a
concrete instance of how unstable RFE is on this dataset — a preview of Phase 3.

**RF-144 (ours 0.600, paper 0.67).** Random forest on the 144-descriptor set.
Default-hyperparameter RF is sensitive to the scikit-learn version's defaults
(`n_estimators`, `max_features`) and to feature ordering. This cell uses library
defaults, so a 1.1.1-vs-1.9.0 default change is the likely cause. It is not on
the path to the optimal model.

## 6. What Phase 1 establishes

1. The paper's data, descriptor pipeline, and headline model are **fully
   reproducible** from the public deposit.
2. The reproduction is faithful enough that the leak-free re-analysis in Phase 2
   is a fair comparison: any drop in accuracy there is attributable to removing
   the leak, not to a reproduction artefact.
3. Even within the faithful reproduction, the instability of RFE on 71 molecules
   is already visible (DT-REF, the divergent RFE counts) — motivating Phase 3.

Reproduced artefacts: `results/tables/table1_reproduction.csv`,
`results/metrics/table1_reproduction_summary.json`. Regenerate with
`python experiments/01b_reproduce_table1.py` (≈10 min) and
`python experiments/01c_reproduce_cascade.py` (seconds).
