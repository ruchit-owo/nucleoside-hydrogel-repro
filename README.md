# Nucleoside hydrogel prediction — reproduction and re-analysis

A reproduction of:

> Li, W., Wen, Y., Wang, K., Ding, Z., Wang, L., Chen, Q., Xie, L., Xu, H. &
> Zhao, H. *Developing a machine learning model for accurate nucleoside
> hydrogels prediction based on descriptors.* **Nature Communications** 15, 2603
> (2024). [doi:10.1038/s41467-024-46866-9](https://doi.org/10.1038/s41467-024-46866-9)

— followed by a re-analysis under leakage-free evaluation, a comparison of
molecular representations, an uncertainty-quantification layer the original does
not have, and a fresh ranked list of candidate gelators.

The original authors deposited their code, data and fitted models at
[github.com/leescu/NHGPM](https://github.com/leescu/NHGPM) (Apache-2.0),
including the descriptor matrices computed with the commercial alvaDesc
software. That deposit is what makes this project possible, and it is more than
most papers in this area provide.

## The questions

1. Does the reported 71% accuracy survive nested cross-validation?
2. How sensitive is performance to descriptor selection?
3. Do molecular fingerprints outperform the original descriptors?
4. How does performance change with 20, 30, 40, 50 training molecules?
5. **Can uncertainty estimates identify molecules where the model should not be
   trusted?**

Question 5 is the one with a real answer available: the paper bench-tested 24
molecules and disagreed with experiment on four of them, so any proposed
uncertainty measure can be scored against a genuine prospective outcome.

## Status

| phase | | |
|---|---|---|
| 00 | Foundation | **complete** |
| 01 | Faithful reproduction | **complete** — optimal model reproduced to 3 decimals; see `docs/REPRODUCTION_REPORT.md` |
| 02 | Nested cross-validation | **complete** — honest acc 0.645 (paper 0.71); model still beats chance p=0.014; see `docs/PHASE2_REANALYSIS.md` |
| 03 | Descriptors and fingerprints | **complete** — 24 descriptors ~arbitrary (Jaccard 0.20); rdkit2d/LR (0.767) beats alvaDesc (0.713); see `docs/PHASE3_DESCRIPTORS.md` |
| 04 | Learning curves | **complete** — honest curve still rising at n=71; leakage hides data-hunger; see `docs/PHASE4_LEARNING_CURVES.md` |
| 05 | Uncertainty quantification | **complete** — confidence fails on errors (AUROC 0.29), novelty (0.74) and leverage (0.67) work; see `docs/PHASE5_UNCERTAINTY.md` |
| 06 | New predictions | **complete** — most of the screen is extrapolation (~9% in-domain); ranked shortlist + do-not-trust list; see `docs/PHASE6_SCREEN.md` |
| 06b | alvaDesc like-for-like arm | **complete** — alvaDesc 3.0.16 descriptors computed for 6,453 fresh PubChem molecules; scored (7.2% in-domain); harness reproduces 06 to 0.0e0; see `docs/PHASE6B_ALVADESC_ARM.md` |
| 07 | Manuscript and release | **draft complete** — `manuscript/manuscript.tex` (reproduction → re-analysis → comparison → predictions) |

## Layout

```
data/raw/          upstream files, read-only, SHA-256 in PROVENANCE.json
data/interim/      derived intermediates
data/processed/    model-ready matrices
src/nhgpm/         importable package
experiments/       numbered, individually runnable stages
results/           tables/ figures/ metrics/
docs/              ASSUMPTIONS · DEVIATIONS · BUGS · LAB_NOTEBOOK
manuscript/        sources, figures, bibliography
tests/             pipeline invariants
```

Read `docs/` first. `BUGS.md` in particular carries the substance of the
re-analysis: ten documentation and code defects, and six methodological issues,
each with the evidence that establishes it.

## Reproducing

```bash
python -m venv .venv && ./.venv/Scripts/python -m pip install -r requirements.txt
./.venv/Scripts/python experiments/00_acquire_data.py
```

`00_acquire_data.py` is the only stage that touches the network. Everything
after it reads from `data/raw/` and is deterministic given `config.yaml`.

## Key numbers established so far

- 71 molecules, 38 gelators / 33 non-gelators
- **Majority-class baseline accuracy 0.5352** — the figure the paper's 0.71
  should be read against, and one the paper does not state
- Descriptor cascade 5666 → 4175 → 144 → 40 → 24 reproduces exactly
- Prospective experimental accuracy 20/24 = 0.8333 reproduces exactly
- The paper's own published probabilities across the 7257-molecule screen
  (Supplementary Data 7) span only 0.236–0.683 (median 0.516) — the compression
  that motivates the uncertainty analysis (BUGS.md M-06)

## Licence and attribution

Analysis code here: MIT. Upstream code and data in `data/raw/upstream_repo/`
remain under Apache-2.0 and belong to Li et al.; the article is CC BY 4.0. This
is an independent reproduction and is not endorsed by or affiliated with the
original authors.
