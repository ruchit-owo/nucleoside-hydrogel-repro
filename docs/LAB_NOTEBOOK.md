# Lab notebook

Dated running log. Includes what failed, not only what worked.

---

## 2026-08-27 · Phase 0 — Foundation

### Scope decisions

Project created at `RUCHIT-DATA/nucleoside-hydrogel-repro/` rather than in
`ML  paper reproduction/` — the latter contains a double space, which is a
recurring source of path bugs in shell scripts and git. `cv.tex` left in place
and untouched.

Target lab confirmed as **PBS, UMR 6270 (CNRS / INSA Rouen Normandie /
Université de Rouen)**. Relevant because it is a polymers/biopolymers/surfaces
group: rheology, SEM and NMR are routine there, so a Phase 6 candidate list that
is validatable with their standard instrumentation is worth more than one that
is not.

alvaDesc licence applied for (IISc address), pending. Phase 3 must therefore
deliver a licence-free representation as a first-class result, not a fallback.

### Environment

Python 3.13.5, venv at `.venv/`. Installed and verified:

```
numpy 2.5.2   scipy 1.18.1   pandas 3.0.5   scikit-learn 1.9.0
xgboost 3.4.1   optuna 4.9.0   rdkit 2026.03.5   matplotlib 3.11.1
statsmodels 0.15.0   mordredcommunity   mapie 1.5.0   crepes 0.9.1
```

Mordred sanity check: 1613 descriptors computed on adenosine. Both conformal
libraries import; `crepes` is the likely choice for Jackknife+/CV+ at n = 71,
`mapie` for Mondrian class-conditional sets.

scikit-learn 1.1.1 (the paper's version) will not install on Python 3.13.
Logged as `DEVIATIONS.md` D-01 with a mitigation plan.

### Data acquisition

`experiments/00_acquire_data.py` — 129 files, 100.5 MB, all SHA-256 checksummed
into `data/raw/PROVENANCE.json`. Sources: the full upstream repository tree
(116 files, GitHub API, Apache-2.0), all 12 Springer supplementary files, and
the article PDF. Nothing downstream touches the network.

Note: the Springer supplementary files have no public index describing what each
`MOESM<n>` is. Established by opening each; the mapping is recorded in the
acquisition script.

### Validation against the paper's claims

All primary counts reproduce exactly:

| quantity | ours | paper |
|---|---|---|
| molecules | 71 | 71 |
| descriptors calculated | 5666 | 5666 |
| after NA removal | 4175 | 4175 |
| after rank-sum filter | 144 | 144 |
| after Spearman de-correlation | 40 | 40 |
| gelators / non-gelators | 38 / 33 | 38 / 33 |
| optimal-model descriptors | 24 | 24 |
| PubChem predictions scored | 7257 | 7257 |

Majority-class baseline accuracy = **0.5352**. This is the number the paper's
0.71 has to be judged against, and it is not stated anywhere in the paper.

All 24 optimal-model descriptors from Supplementary Data 5 are present in the
40-descriptor set — the selection cascade is internally consistent.

One count did **not** match: `Pubchem_data_clearn.csv` has 7260 rows against the
paper's 7257. Three CIDs are unscored. Logged as `BUGS.md` B-08 (immaterial).

### Extracting the external validation set

Supplementary Data 8 is a Word table. First parse attempt returned XML instead
of text: the regex `<w:t[^>]*>` also matches `<w:tcPr>`, since that literally
begins with `<w:t`. Fixed with `<w:t(?:\s[^>]*)?>`. Worth remembering — this is
a standard trap in naive docx parsing.

Result written to `data/interim/external_validation_24.csv`. Prospective
accuracy reproduces exactly: **20/24 = 0.8333**.

The four disagreements, which are the target of Phase 5:

| # | molecule | CID | p(gel) | rank | predicted | observed |
|---|---|---|---|---|---|---|
| 2 | XTS | 77518952 | 0.621 | 0.7% | gel | no gel |
| 5 | 5-FUR | 9427 | 0.591 | 5.6% | gel | no gel |
| 13 | DRB | 5894 | 0.452 | 88.2% | no gel | gel |
| 24 | 2'-MeC | 500902 | 0.379 | 99.1% | no gel | gel |

**This is worth pausing on.** The errors are not near the decision boundary —
they are at the extremes. XTS is the 57th most confident gelator prediction out
of 7257 and did not gel; 2'-MeC is in the bottom 1% and did. If confidence were
tracking reliability, these are the last molecules that should be wrong.

That makes the Phase 5 question sharper than expected. A calibration-based
uncertainty estimate keyed to predicted probability will *not* flag these four.
An applicability-domain measure — distance from the training set rather than
distance from the decision boundary — plausibly will. The two families of method
make opposite predictions here, which is a genuinely informative test.

### Unplanned finding: the probability band is very narrow

Across all 7257 screened molecules the predicted probability of gelation spans
0.236 to 0.683 (median 0.516, 1st–99th percentile 0.382–0.618). 61.9% sit above
the 0.5 threshold.

So the "top 10%" and "bottom 10%" cutoffs differ by about 0.13. The model
produces a usable *ranking* while barely expressing any confidence at all. Logged
as `BUGS.md` M-06; it is the strongest argument for the whole of Phase 5.

### Unplanned finding: two of three tuned hyperparameters are inert

Checking how to construct the logistic regression under the new scikit-learn API
surfaced that the published optimal model's Optuna search was tuning two
parameters that do nothing:

- `l1_ratio` is ignored under `solver='liblinear'` with an L2 penalty.
  scikit-learn warns about exactly this; the notebook suppresses all warnings.
  Verified: coefficients bit-identical at `l1_ratio` 0.10 vs 0.99.
- `max_iter` ∈ [100, 2000] is irrelevant because liblinear converges here in 6
  iterations.

The optimal model is therefore a function of `C` alone. Logged as `BUGS.md`
B-01 and B-02. Not material to the reported accuracy, but it does shrink the
search space that M-02's winner's-curse argument applies to — a point to get
right rather than overstate in the manuscript.

### Status

Phase 0 complete except for `config.yaml` and the `Makefile`. Next: Phase 1,
faithful reproduction of Table 1's full 16-cell grid.

**Open item:** A-01's check that the deposited descriptor matrix actually
corresponds to the deposited SMILES. Recomputing the RDKit-computable subset and
comparing is the first task of Phase 1 — if this fails, much of the paper is
unreproducible for reasons no one has noticed.
