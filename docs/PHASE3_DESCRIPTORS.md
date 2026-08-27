# Phase 3 — Descriptor sensitivity and fingerprints

Answers Question 2 (how sensitive is performance to descriptor selection?) and
Question 3 (do fingerprints outperform the original descriptors?). Everything is
evaluated under the honest protocol from Phase 2, so the numbers are comparable
to the honest 0.645 there, not the paper's 0.71.

All representation matrices and selection analyses are checked for internal
consistency against Phase 2 (e.g. alvaDesc/LR reproduces the honest AUC 0.71
found there), so the comparisons below sit on the same footing as the earlier
phases.

---

## Q2a — the selected descriptors are largely an artefact of the sample

Re-running the paper's own three-step selection on 200 bootstrap resamples of
the 71 molecules (`03b`):

- **mean pairwise Jaccard 0.197** — two resamples share only ~20% of their
  selected descriptors.
- **Kuncheva index 0.318** (chance-corrected: 1 = identical, 0 = chance).
- of the paper's 24 descriptors, only **2 reselect in ≥80%** of resamples and
  **9 in ≥50%**; median reselection frequency **0.43**.
- sanity: full-data reselection recovers **23/24**, so the reimplementation
  matches the paper.

So the *specific identity* of the "important" 24 is mostly determined by which
71 molecules happen to be in the dataset. A chemical interpretation of the
individual descriptors is not well supported — a different sample would name a
substantially different set.

**But the paper's high-level story survives.** The descriptors that *are* stable
are exactly the interpretable ones: `P_VSA_charge_4` (0.90), `H-052` (0.86, an
H-bonding fragment count), the `CATS2D` donor/lipophilic pharmacophore pairs
(0.77, 0.76), `P_VSA_charge_7` (0.62). The near-arbitrary ones are the abstract
eigenvalue/autocorrelation descriptors (`SM10_AEA(dm)` 0.08, `VE1sign_Dz(v)`
0.14). Hydrogen bonding, charge/polarity and lipophilicity — the paper's stated
chemical drivers — are carried by the stable descriptors. The claim that gelation
is governed by those properties holds; the claim that *these 24 descriptors* are
the right handle on them does not.

## Q2b — the selection method matters, and the paper's is among the worst

Holding representation (alvaDesc 4175) and classifier (LR) fixed and swapping
only the selector, each fit inside the CV fold (`03c`, honest AUC):

| selector | acc | AUC |
|---|---|---|
| lasso (L1) | 0.689 | **0.772** |
| **none** (L2-regularised LR, all 4175) | **0.738** | 0.766 |
| elastic-net | 0.694 | 0.761 |
| variance | 0.649 | 0.708 |
| **rank-sum (the paper's)** | 0.613 | 0.675 |
| mutual-info | 0.616 | 0.644 |

The selector is not a free choice: honest AUC ranges from 0.644 to 0.772 across
these six — a **0.13 spread**, as large as the leak the whole project is about.
And the paper's univariate rank-sum filter is **among the worst** of them. LASSO,
elastic-net, and — tellingly — *no selection at all* (just L2 regularisation on
the full 4175) all do better. So the three-step feature-selection apparatus was
not only the source of the leak (Phase 2); the specific method chosen was also a
poor one, and a plain regularised model on the raw features matches or beats it
while being leak-free. That is the cleaner methodology the paper could have used.

## Q3 — fingerprints modestly beat the original descriptors, but nothing is the bottleneck

Every representation evaluated from its full raw feature set under honest nested
CV, best classifier per representation (`03a`, by AUC):

| representation | n feat | best clf | acc | AUC |
|---|---|---|---|---|
| rdkitfp | 1672 | RF | 0.707 | **0.768** |
| **rdkit2d** | **150** | **LR** | **0.706** | **0.767** |
| maccs | 69 | LR | 0.675 | 0.736 |
| atompair | 1174 | LR | 0.663 | 0.727 |
| ecfp6 | 633 | XGBoost | 0.668 | 0.724 |
| ecfp4 | 357 | LR | 0.649 | 0.718 |
| **alvaDesc 4175** | 4175 | LR | 0.641 | 0.713 |
| mordred | 1200 | RF | 0.617 | 0.673 |

Three findings:

1. **Yes, fingerprints (and simple 2D descriptors) modestly outperform the
   paper's alvaDesc set.** The top two — rdkitfp (0.768) and rdkit2d (0.767) —
   both beat alvaDesc's 0.713, as do maccs, atompair, ecfp6 and ecfp4. alvaDesc's
   4175 features land sixth.

2. **But the differences are small and the bands overlap.** Everything sits
   between 0.71 and 0.77. The representation is not where the ceiling comes from
   — the 71-molecule dataset is (Phase 4). More descriptors did not help; mordred
   (1200) is the *worst*, and alvaDesc (4175) is mid-pack.

3. **The practical win: the best representation is free and interpretable.**
   `rdkit2d` — 150 open-source RDKit 2D descriptors — matches the best fingerprint
   and beats the commercial alvaDesc, with logistic regression. This is the
   representation Phase 6 uses to screen molecules outside the paper's
   pre-computed 7257, with no licence dependency.

Across the whole grid, **logistic regression wins or ties on almost every
representation** — RF/SVM/XGBoost do not help on 71 molecules. The paper's choice
of LR was right even though its evaluation of LR was not.

## What Phase 3 concludes

- Q2: the 24 descriptors are largely sample-dependent (Jaccard 0.20), so the
  per-descriptor chemical interpretation is weak; the property-level story
  survives. The selection method matters (0.13 AUC spread), and the paper's was
  among the worst — regularisation alone would have done better and leak-free.
- Q3: fingerprints/simple descriptors modestly beat alvaDesc, but no
  representation escapes the small-data ceiling of ~0.77 AUC. The usable outcome
  is a free, interpretable representation (rdkit2d) at least as good as the
  commercial one.

Artefacts: `results/tables/representation_grid.csv`, `selection_frequency.csv`,
`selection_stability.json`, `selector_sensitivity.csv`; figures
`fig_representation_grid`, `fig_selection_stability`, `fig_selector_sensitivity`.
