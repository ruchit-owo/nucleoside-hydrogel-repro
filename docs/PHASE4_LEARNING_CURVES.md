# Phase 4 — How does performance change with 20, 30, 40, 50 training molecules?

Honest and leaky pipelines evaluated on stratified subsamples of the 71
molecules (25 subsamples per size, `04_learning_curves.py`).

---

## The curves

| n | honest acc | honest AUC | leaky acc | leaky AUC |
|---|---|---|---|---|
| 20 | 0.564 ± 0.060 | 0.635 | 0.664 | 0.927 |
| 30 | 0.591 ± 0.080 | 0.662 | 0.731 | 0.892 |
| 40 | 0.593 ± 0.096 | 0.656 | 0.721 | 0.859 |
| 50 | 0.609 ± 0.057 | 0.702 | 0.714 | 0.858 |
| 60 | 0.632 ± 0.045 | 0.727 | 0.715 | 0.848 |
| 71 | 0.641 ± 0.027 | 0.738 | 0.717 | 0.856 |

## Three findings

**1. The honest curve is still rising at n = 71.** Accuracy climbs 0.564 → 0.641
and AUC 0.635 → 0.738 across the range, with no sign of a plateau. The model is
data-limited: it has not yet extracted all the signal the problem contains, and
more molecules would help. The error bands also tighten as n grows (AUC ±0.08 at
n=20 down to ±0.02 at n=71), so small-n estimates are not only lower but far
noisier.

**2. The leaky curve is flat — leakage hides the data-hunger.** The leaky
pipeline reports ~0.72 accuracy and ~0.85–0.93 AUC at *every* size, essentially
independent of n. At n = 20 it claims **AUC 0.927** while the honest AUC is
0.635. This is the most consequential methodological point in the whole project:
under a leaky evaluation you cannot even *see* that you need more data, because
the leaky score is already "high" at every size. A team using the paper's
protocol would conclude they had enough molecules and stop collecting — exactly
the wrong lesson. The honest curve is the one that tells a lab to keep going.

**3. The two curves fan apart toward small n.** The honest–leaky AUC gap grows
from ~0.12 at n = 71 to ~0.29 at n = 20. Leakage bias is worst precisely where
datasets are smallest — the regime this entire field operates in. A 71-molecule
study is deep in the danger zone.

## How much data would it actually take?

A power-law fit `acc(n) = a − b·n^(−c)` to the honest accuracy curve extrapolates
to roughly **4,000+ molecules for 80% accuracy** and far more for 90%.

**This number must be read as an order of magnitude, not a target.** The fit is
constrained by six points spanning a narrow accuracy range (0.56–0.64), and its
asymptote pins to the upper bound, so the specific figures (≈4,300 for 80%) are
highly uncertain — extrapolating a learning curve two orders of magnitude beyond
the data is unreliable by nature. What is robust is the *direction and scale*:
the curve is still climbing, and closing the gap to a genuinely useful accuracy
would require not a handful more molecules but a large multiple of the current
dataset — hundreds to thousands. For an experimental group this reframes the
problem: the bottleneck is labelled data, not model choice (Phase 3 showed every
representation caps out around 0.77 AUC), and incremental additions of a few
molecules will move the honest number very little.

## What Phase 4 concludes

- Honest performance rises monotonically with n and has not plateaued at 71 —
  the problem is data-limited.
- Leakage produces a flat, high curve that conceals this, which is how a small
  dataset can look "solved"; the divergence is largest at the smallest n.
- Reaching high accuracy would need an order-of-magnitude larger dataset, so the
  highest-value next step for the field is more labelled gelation data, not more
  descriptors or fancier models.

Artefacts: `results/tables/learning_curve.csv`, `learning_curve_agg.csv`,
`results/metrics/phase4_fit.json`, `results/figures/fig_learning_curve.pdf`.
