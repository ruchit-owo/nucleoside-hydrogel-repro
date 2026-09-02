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

## What re-ranks the paper's list — the domain layer, not the recalibration

Isotonic recalibration is monotone, so it cannot by itself reorder the candidates:
ranking by recalibrated probability is ranking by the model's raw probability. And
because this project reproduces the paper's model closely (r = 0.91), that ranking
overlaps the paper's top-10% by **75.3%** — recalibration barely moves the list.
(An earlier version of this phase reported 30.9% here; that was an artefact of a
calibration bug that tied ~24% of candidates at `p_gel_cal = 1.0`, since fixed,
see BUGS.md C-02.)

The re-ranking that matters comes from the **applicability-domain layer**. The
composite score, which trades recalibrated probability against relative domain
proximity, overlaps the paper's top-10% by only **38.1%**, and **33% of that
composite top-10% is formally in-domain** (against ~4% of the probability-ranked
top-10%). In other words, folding in "how far is this candidate from the training
set" is what changes the priorities — not the probability recalibration.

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
least-extrapolated confident gelators — the safest bench bets. They span all four
nucleoside types (guanosine, cytidine, adenosine, thymidine) with modest novelty
(0.16–0.39) and raw probability 0.69–0.84. Being relatively close to known
gelators is why the model can be trusted more here — and also why several are
near-analogues of molecules already known to gel, so the novelty payoff is modest.

**2. Do-not-trust list (`screen_do_not_trust.csv`, 50 molecules).** High
predicted probability (0.69–0.90) but the *most* extrapolated (novelty 0.67–0.77).
These are the molecules the model is most confident about and, per Phase 5's
prospective evidence, most likely wrong about. Shipping this list alongside the
shortlist is the point: a screen that names its own blind spots is more useful,
and more credible, than one that does not.

The genuinely interesting candidates for discovery sit between these poles —
plausible probability with *moderate* novelty — and are where the Phase 6 wet-lab
"uncertain middle" and "out-of-domain" arms would be drawn from.

## Limitations

- **Calibration is coarse.** The isotonic map is fit on the 71 leak-free
  out-of-fold probabilities of the *same* fixed-24-descriptor scoring model
  (BUGS.md C-02), so its support (≈0.05–0.89) matches the candidates' raw
  probabilities (≈0.01–0.92). Even so, isotonic on 71 points is a step function:
  8.1% of candidates receive `p_gel_cal = 1.0` and ≈33% receive `0.0`, reflecting
  the top and bottom isotonic bins, not literal certainty. The raw probability
  (max 0.920) is more granular. Because recalibration is monotone it preserves the
  raw-probability ordering exactly; the calibrated values should be read as
  ordinal, not absolute.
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
