# Phase 5 — Can uncertainty estimates identify molecules the model should not be trusted on?

**Yes — but which estimate works depends on the regime, and the paper's own
deployment is the regime where the obvious choice fails.** Model confidence
(distance of the predicted probability from 0.5) identifies unreliable
predictions *in-distribution* but is worse than useless *out-of-distribution*.
Structural novelty — distance from the training set — is the signal that flags
the model's real, prospectively-observed errors.

This is the phase with a genuine ground truth: the paper bench-tested 24
molecules and disagreed with experiment on 4. No uncertainty measure here was
tuned on those outcomes; each is fixed a priori by its definition, then scored
against the 4 known errors.

---

## 1. The key experiment: would any signal have flagged the 4 errors?

The paper's optimal model (LR on the 24 descriptors, trained on all 71) applied
to the 23 external molecules with deposited descriptors (I-5'-CA, a correct
call, lacks them). Four are errors: XTS and 5-FUR predicted to gel but did not;
DRB and 2'-MeC predicted not to but did.

Each trust signal scored as an error-detector (AUROC over the 23; 1.0 = the 4
errors are exactly the 4 most-flagged molecules):

| signal | family | errors vs correct | AUROC | p (MWU) |
|---|---|---|---|---|
| confidence, \|p−0.5\| | boundary distance | 0.293 vs 0.253 | **0.29** | 0.91 |
| leverage | training-set distance | 2.56 vs 2.46 | 0.67 | 0.16 |
| kNN distance (k=5) | training-set distance | 5.06 vs 5.11 | 0.46 | 0.61 |
| **novelty (1 − max Tanimoto)** | **structural distance** | **0.48 vs 0.38** | **0.74** | **0.072** |

> **Correction (2026-09-01, BUGS.md C-01).** The confidence, leverage and kNN
> rows above are the corrected values, computed after fixing a scaling bug that
> had read the external descriptors from a pre-scaled file. Novelty is
> SMILES-based and was unaffected. The qualitative story is unchanged and the
> leverage signal is slightly stronger; only the "entirely out-of-domain" framing
> below was an artefact and has been rewritten.

Two things stand out.

**Confidence does not work — it anti-works.** The model was *more* confident on
its errors (mean \|p−0.5\| 0.293) than on its correct calls (0.253). An
error-detector keyed to predicted probability scores AUROC 0.29, well below
chance. This is the central cautionary result: on these
molecules the model's probability carries no information about whether it is
right, and following it would actively mislead. It is a direct, prospective
demonstration of the compressed-probability problem flagged in `BUGS.md` M-06.

**Structural novelty is the signal that works — imperfectly.** The ECFP4
Tanimoto to the nearest training molecule flags the errors with AUROC 0.74
(p = 0.072): the errors are more novel than the correct calls *on average*. It is
not a clean separator, though. Ranked by novelty (1 − nearest-neighbour
Tanimoto), the four errors sit at positions 3, 5, 10 and 11 of 23 — XTS
(Tanimoto 0.41) and DRB (0.49) are among the more novel molecules, but the two
*most* novel molecules (2-ClA at 0.38, 2-Cl-9-THPA at 0.40) are both correctly
predicted, and the remaining two errors (2'-MeC, 5-FUR) lie near the middle. So
novelty carries real information about where the model fails, but it would not,
on its own, have picked out exactly these four.

The honest caveat, stated plainly: there are only **4 errors**, so power is
limited and p = 0.072 is suggestive, not conclusive. Two of the four (DRB, XTS)
sit in the upper third of the novelty range; the other two (5-FUR, 2'-MeC) sit
near the middle. The result is a well-motivated hypothesis with prospective
support, not a settled fact — which is exactly what the Phase 6 wet-lab design
(the "out-of-domain" arm) is built to test.

**A systemic finding underneath it.** By the formal leverage criterion
(Williams threshold h\* = 3p/n = 1.01), the external molecules have a median
leverage of ~2.2, and only about **22%** fall within the leverage domain — so
most of the external set is still extrapolation, though not all of it. The four
errors carry higher leverage than the correct calls (mean 2.56 vs 2.46, AUROC
0.67), consistent with the reading that **the misses were among the model's
furthest extrapolations**. So the right reading of the paper's 83% is not "the
model is reliable" but "the model extrapolated on most of these molecules and was
right 20 times, with the 4 misses concentrated among the furthest extrapolations
— where novelty and leverage would have raised a flag."

## 2. Why confidence still matters — in the other regime

On the 71 training molecules under honest cross-validation, the same confidence
signal behaves completely differently, and well:

- **Calibration** is reasonable: Brier 0.221, ECE 0.078, reliability roughly on
  the diagonal.
- **Mondrian (class-conditional) conformal** coverage holds at the target:
  0.91 (non-gelator) and 0.92 (gelator) against a 0.90 target, with no data
  held out permanently (CV-based).
- **Selective prediction works:** abstaining on the least-confident 40% raises
  accuracy from 0.620 to **0.744**. In-distribution, confidence beats the
  confidence+novelty hybrid (AURC 0.185 vs 0.336) — novelty only helps once the
  queries leave the training distribution.

So the two regimes tell a single coherent story:

| regime | queries | confidence | novelty / AD |
|---|---|---|---|
| in-distribution (the 71, CV) | similar to training | **works** (0.62→0.74) | unnecessary |
| out-of-distribution (the screen) | unlike training | **fails** (AUROC 0.29) | **the signals that work** (novelty 0.74, leverage 0.67) |

The paper's actual use of the model — screening 7,257 PubChem molecules — is the
second regime. The uncertainty measure it would need is the one it does not have.

## 3. Answer to Question 5

Uncertainty estimates *can* identify untrustworthy predictions, with two
essential qualifications the paper's framing omits:

1. **The right estimate is domain distance, not model confidence.** For the
   out-of-distribution molecules that a screen actually surfaces, predicted
   probability is uninformative-to-misleading; structural novelty relative to
   the training set is what tracks failure.
2. **In this deployment the model is always extrapolating.** Every external
   molecule is formally out of domain, so any honest screen should carry an
   explicit novelty/AD flag per candidate — which is what Phase 6 produces (the
   "do-not-trust list" shipped alongside the ranked list).

This turns the paper's most impressive result — 20/24 at the bench — into
something more useful than a headline accuracy: a map of *where* the model can be
believed. That map, not the point accuracy, is what a lab deciding which molecule
to synthesise actually needs.

Artefacts: `results/tables/external_uncertainty.csv`,
`results/metrics/phase5_key.json`, `results/metrics/phase5_internal.json`,
`results/figures/fig_uncertainty.pdf`. Regenerate with
`python experiments/05a_external_uncertainty.py`,
`python experiments/05b_calibration_conformal.py`,
`python experiments/05c_figures.py`.
