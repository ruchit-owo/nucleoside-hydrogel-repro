# Phase 6 — New predictions: an uncertainty-aware screen

The paper produced one ranking of its 7,257 PubChem candidates: predicted
probability, descending. Phase 6 re-scores the same pool with the honest,
recalibrated model and, crucially, attaches an applicability-domain judgement to
every candidate — so the output states where it should and should not be
believed. (`06_screen.py`, deposited data only; no alvaDesc licence needed.)

---

> **Correction (2026-09-01, BUGS.md C-01).** An earlier version of this phase
> read the candidate descriptors from a pre-scaled deposited file
> (`X_test_data.csv`) and double-scaled them, which inflated leverage and drove a
> stronger "entirely out-of-domain" claim than the data support. The numbers
> below are the corrected values, computed from the raw file
> (`X_test_original_data.csv`), which reproduces the paper's own probabilities at
> r = 0.91 (vs 0.62 for the pre-scaled file).

## The systemic finding: most of the screen is extrapolation

By the Williams leverage criterion (h\* = 3p/n = 1.01 for 24 descriptors, 71
training molecules), **22.1% of the 7,257 candidates fall within the leverage
domain**, but only **8.7% pass both leverage and structural-novelty criteria**;
median leverage is 2.0, median novelty 0.45. So a clear majority of the pool is
being extrapolated, while a real minority sits inside the region the training
data covers.

Phase 5 shows the extrapolation has teeth: the model's four prospective errors
were among its furthest extrapolations (leverage→error AUROC 0.67, novelty 0.74).
The honest consequence is that a ranking by probability alone is not
decision-ready; it must be read together with how far each candidate sits from the
training set — and the ~9% in-domain candidates are exactly where the model's
predictions carry the most weight.

## Re-ranking moves the paper's list substantially

Recalibrating on honest out-of-fold data and re-scoring, our top-10% overlaps the
paper's top-10% by only **30.9%**. Roughly two-thirds of the molecules the paper
would prioritise are displaced once the probability is recalibrated, and only
**11.7% of our top-10% is formally in-domain** — so most of the re-ranked leaders
are still extrapolations, but no longer all of them.

## Two deliverables, not one

**1. Ranked shortlist (`screen_shortlist.csv`, 50 molecules).** Ranked by a
composite of recalibrated probability and *relative* domain proximity (how close
each candidate is to the training set compared with the rest of the pool), among
predicted gelators in the closer half of the pool. The composite weights the two
terms **equally (0.5/0.5)** — a deliberately neutral default, not an optimised
value: there is no ground truth on this pool to tune a weight against, so any
non-equal split would be an unjustified preference for probability over domain
proximity or vice versa. The list should therefore be read as "high on both",
not as a calibrated score; the `screen_full.csv` output carries both raw columns
so a user can re-weight explicitly. The k in the k-NN distance (k=5) and the 90th
percentile novelty cutoff are likewise conventional defaults, stated so they can
be varied. These are the
least-extrapolated confident gelators — the safest bench bets. They are
guanosine, cytidine and thymidine derivatives with low novelty (0.0–0.3) and raw
probability 0.63–0.89. Being close to known gelators is exactly why the model can
be trusted more here — and also why several are near-analogues of molecules
already known to gel, so the novelty payoff is modest.

**2. Do-not-trust list (`screen_do_not_trust.csv`, 50 molecules).** High
predicted probability (0.68–0.93) but the *most* extrapolated (novelty 0.67–0.85).
These are the molecules the model is most confident about and, per Phase 5's
prospective evidence, most likely wrong about. Shipping this list alongside the
shortlist is the point: a screen that names its own blind spots is more useful,
and more credible, than one that does not.

The genuinely interesting candidates for discovery sit between these poles —
plausible probability with *moderate* novelty — and are where the Phase 6 wet-lab
"uncertain middle" and "out-of-domain" arms would be drawn from.

## Limitations

- **Calibration is coarse.** Isotonic regression fit on 71 out-of-fold points
  saturates: 17.5% of candidates receive `p_gel_cal = 1.0`, which reflects
  falling in the top isotonic bin, not literal certainty. The raw probability
  (max 0.963) is more granular; the composite score breaks ties within the
  saturated group by domain proximity, so the ranking remains meaningful, but the
  calibrated probabilities should be read as ordinal, not absolute.
- **This is the paper's descriptor space.** The screen runs in the 24 alvaDesc
  descriptors, so it is limited to the 7,257 molecules with deposited
  descriptors. A larger, fresh PubChem pull scored with the open rdkit2d model
  from Phase 3 (which matches alvaDesc, no licence) is the natural extension and
  is ready to run once the alvaDesc trial is active for a like-for-like arm, or
  immediately on the open representation.
- **No prospective validation yet.** These are predictions. Their value is
  realised only at the bench, which is what the Phase 6 wet-lab design targets.

## What Phase 6 delivers

A ranked candidate list in the shape a lab can act on: per-molecule recalibrated
probability, structural novelty, leverage, a composite score, and an explicit
in-/out-of-domain flag — plus a companion do-not-trust list. The headline for a
collaborator is not any single molecule but the framing: **this model, used to
screen PubChem, is extrapolating on most candidates, so its predictions are
hypotheses ranked by plausibility, and the ones to test first are the ones where
plausibility and domain proximity agree — with the ~9% that are formally
in-domain as the safest bets of all.**

Artefacts: `results/tables/screen_shortlist.csv`, `screen_do_not_trust.csv`,
`screen_full.csv`.
