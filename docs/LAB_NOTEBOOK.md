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

---

## 2026-08-27 · Phase 1 — Faithful reproduction

### A-01 resolved: descriptors are in register with SMILES

`experiments/01a_descriptor_smiles_check.py`. Of the alvaDesc descriptors that
RDKit can compute identically, **13 were present in the deposit and 10 matched
to the last digit across all 71 molecules**: MW, AMW, nAT, nSK, nBT, nH, nC, nN,
nO, nX — all at 100.0% exact agreement. Molecular weight matching exactly for
every molecule is decisive: any row shuffle between the SMILES list and the
descriptor matrix would destroy it.

The three that did not match are known definitional differences between alvaDesc
and RDKit's Lipinski module, not misalignment — the offsets are systematic:

- `nHDon`: deposit − RDKit ∈ {+0, +1, +2}, never negative
- `nHAcc`: deposit − RDKit ∈ {+0 … +5}, never negative
- `RBN`: deposit − RDKit mostly 0, a few ±1/+3 (amide/terminal-bond convention)

Recorded against A-01. The deposited matrix can be trusted as the model input.

### The feature-selection cascade reproduces exactly

`experiments/01c_reproduce_cascade.py`. Starting from the deposited 4175-column
matrix and reimplementing Step 1 (scipy `ranksums` two-sided; MinMaxScaler;
`trimm_correlated` at |rho| > 0.8):

- 4175 → **144** rank-sum survivors: **144/144 names identical** to the deposit,
  none extra, none missing.
- 144 → **40** after Spearman de-correlation: **40/40 names identical**.
- All **24** optimal-model descriptors (Supplementary Data 5) lie within both
  the deposited and our re-derived 40.

So the concern in A-04 (that the correlated-pair survivor is decided by column
order) does not bite here: with the authors' exact ordering the result is
bit-identical. That the ordering *would* matter under a different tie-break is
still true, and becomes a Phase 3 stability question rather than a reproduction
failure. This is the clean half of the story — the descriptor pipeline is fully
reproducible; the contested half is what happens after, in evaluation.

### Environment change forced, and turned into a fidelity choice

Re-running the authors' LR Optuna search raised, on the first trial,
`Only 'saga' solver supports elasticnet penalty` — the scikit-learn 1.9 change
anticipated in D-01. In 1.1.1 an `l1_ratio` passed to a liblinear/l2 model was
silently ignored (this is exactly `BUGS.md` B-01); in 1.8+ passing it forces
`penalty='elasticnet'` and the fit raises.

Resolution kept faithful on both axes: the tuner still *draws* `l1_ratio` each
trial, so the TPE sampler follows the identical trajectory under the same seed,
but the value is not passed to the estimator. This reproduces the original's
*effective* behaviour (l1_ratio inert) exactly while keeping the search path
faithful. Logged under D-01.

### Table 1 grid — running

`experiments/01b_reproduce_table1.py` re-runs the full 4-algorithm × 4-feature
protocol including the 100-trial Optuna searches and per-algorithm RFECV. DT
finished quickly (RFE selected 26 vs the paper's 30). RF and XGBoost are slow —
`n_estimators` up to 1000 across 100 trials × 50 folds, plus RFECV refits — so
the job was moved to the background. Results in the next entry.

### Table 1 grid — result: reproduces, optimal model exact

Full run ≈ 40 min wall (RF and XGBoost tuning dominate). Own bug found and
fixed: the report's `print` used a `Δ` glyph which crashed under the background
shell's cp1252 stdout after the CSV was written but before the summary JSON —
so the first run produced the CSV but no summary. Replaced the glyph with `d`
and regenerate the summary from the CSV. (Lesson: ASCII-only in anything that
may print to a redirected Windows stdout.)

Headline: **the optimal model reproduces to three decimals on every metric** —
acc 0.710 (paper 0.71), AUC 0.840 (0.84), F1 0.780 (0.78), recall 0.953 (0.95),
and RFE independently lands on **24** descriptors. Across the whole 16-cell grid,
mean |Δacc| = 0.019 (75% of cells within 0.02) and mean |ΔAUC| = 0.015 (88%
within 0.03).

Two cells diverge and both are instructive. **DT-REF**: paper 0.59, ours 0.686 —
the paper's number is anomalously low (their RFE made the tree *worse* than its
40-descriptor self), and we don't reproduce that collapse; most likely an
unlucky RFE seed on their side. **RF-144**: paper 0.67, ours 0.600 — a
default-hyperparameter cell, so a scikit-learn default change between 1.1.1 and
1.9.0 is the probable cause. Neither is on the path to the optimal model. Written
up in `docs/REPRODUCTION_REPORT.md`.

This is the outcome Phase 1 needed: the headline reproduces cleanly, so any
accuracy drop under the leak-free protocol in Phase 2 is attributable to the leak
and not to a broken reproduction.

### Bug logged

Added B-11 to `BUGS.md` for the DT-REF non-reproducibility (a defect in the
paper's reported value, distinct from our environment), and noted the print-glyph
issue as an internal note rather than a paper bug.

---

## 2026-08-27 · Phase 2 — Nested cross-validation

### Design: the leak ladder as a pipeline prefix

The paper's four leaks (rank-sum filter → scaler → Spearman de-correlation →
RFE) are the first four steps of the pipeline, so leaking them is equivalent to
fitting a *prefix* of length k on all 71 molecules and cross-validating the
honest remainder. `leak_k = 0` is fully honest; `leak_k = 4` is the paper's
protocol (minus the winner's curse, added as a separate rung). This makes each
leak's contribution a clean cumulative increment. Implemented in `nhgpm.honest`
with fit/transform steps in `nhgpm.transformers`.

To make the permutation null tractable I vectorised the rank-sum filter
(`ranksum_pvalues`) — it matches `scipy.stats.ranksums` to machine precision
(max |Δp| = 0 over a 40-column sample) and still reproduces the 144 exactly, but
~25× faster.

RFE is fixed to select 24 features (via plain `RFE`, not `RFECV`) so the ladder
isolates the *identity* leak without the extra noise of a per-fold count choice.
Logged as A-10.

### Result: the headline number is 0.645, and the leak is one step

Full ladder (`experiments/02a_ladder_and_ci.py`, ≈1 min):

| rung | acc | increment | leak added |
|---|---|---|---|
| 0 | 0.645 | — | honest, nested CV |
| 1 | 0.714 | **+0.069** | univariate filter |
| 2 | 0.720 | +0.005 | scaler |
| 3 | 0.707 | −0.013 | de-correlation |
| 4 | 0.723 | +0.016 | RFE identities (= paper) |
| 5 | 0.735 | +0.013 | winner's curse (= full paper) |

The paper's 0.71 is **0.645** under honest evaluation. The whole ~8-point gap is
essentially the **univariate filter** (+0.069) — selecting which of 4175
descriptors to keep using the test-fold labels. The scaler, de-correlation and
RFE-identity leaks are individually negligible, and de-correlation is even
slightly *anti*-leaky. This is a sharper result than "there is leakage": the
leakage has a single named source, and it is the very first step.

Why the filter dominates makes sense: with 4175 candidates and n = 71, the
rank-sum test on the full labels can always find ~144 descriptors that separate
*these* 71 molecules, and some of that separation is memorised noise that a
test fold then benefits from. The later steps operate on already-good features,
so they add little.

AUC tells the encouraging half: honest AUC = 0.744, well above 0.5. The model
has genuine ranking ability; what it does not have is the 0.71 *accuracy* or the
tight CI the paper claims.

### Honest confidence intervals

Molecule-level (n = 71, majority vote across the 10 repeats, bootstrap over
molecules rather than over the correlated fold pool):

- Wilson 95% CI: **[0.518, 0.736]**
- bootstrap 95% CI: **[0.521, 0.746]**
- paper's reported CI: [0.69, 0.73]

Ours is ~5× wider and its lower bound sits *below* the 0.535 baseline — so on
accuracy alone we cannot reject "no better than always predicting gelator" at
95%. The permutation null (next entry) gives the proper test, since AUC suggests
there is in fact signal that a pure-accuracy CI misses.

### Permutation null — first attempt crashed, informatively

Under shuffled labels the honest rank-sum filter correctly finds almost nothing
significant, so after de-correlation a fold can be left with a single feature and
`RFE` (which needs ≥2) raised. That the honest pipeline *starves itself of
features under the null* is exactly right behaviour — it is the mechanism by
which an honest pipeline refuses to manufacture accuracy from noise. Guarded
`_rfe_select` to keep whatever survives when there is nothing to rank, and
relaunched 1000 permutations (~28 min).

An 8-permutation smoke test already shows the point: a representative shuffle
gives honest acc 0.563 (≈ baseline) but leaky acc 0.675 — the leak turning noise
into 14 points of apparent accuracy. Full null result in the next entry.

### Permutation null — result: honest model beats chance, leak confirmed twice

1000 permutations, ≈27 min. Two clean conclusions.

**Honest model is real:** honest accuracy 0.649 vs null mean 0.519, p = 0.014;
honest AUC 0.750 vs null mean **0.500** (exactly chance, as it must be),
p = 0.002. So despite the wide accuracy CI that touches baseline, the model has
statistically significant skill — modest (AUC ~0.75) but real. The accuracy CI
is coarse on 71 molecules; AUC is the sharper witness.

**Leak measured a second way:** with labels shuffled (zero signal by
construction) the *leaky* pipeline still scores 0.581 accuracy and AUC **0.693**.
So the leaky protocol's noise floor is AUC 0.69, not 0.50 — the paper's leaky
0.84 should be read against 0.69. Displacement between the leaky and honest nulls
is +0.061 accuracy / +0.193 AUC, independently confirming the ladder's +0.069.

Both methods agree the leak is worth ~0.06–0.07 accuracy. Wrote
`docs/PHASE2_REANALYSIS.md` and figures `fig_leak_ladder`, `fig_permutation_null`.

### Phase 2 verdict

The 71% does not survive (→ 0.645, CI 0.52–0.74) but the model is not spurious.
This is the fair, defensible headline: the paper's *method of evaluation* was
optimistic, its *central claim* (better-than-chance descriptor-based prediction)
holds, and its strongest evidence (the bench test) is untouched and waits for
Phase 5.

---

## 2026-08-28 · Phase 3 — Descriptors and fingerprints

### Setup

Phase 3 adds `src/nhgpm/representations.py` (open-source molecular
representations from the deposited SMILES), `src/nhgpm/evaluate.py` (a generic
honest nested-CV evaluator used across representations and classifiers), and
`experiments/03a/03b/03c`. Before using any of it, the pipeline was checked for
internal consistency: alvaDesc/LR through the generic evaluator gives acc 0.641 /
AUC 0.713, matching the Phase 2 honest estimate, so the multi-representation grid
sits on the same footing as the earlier phases. The representation grid is a long
run and writes incrementally, so it is resumable from its CSV.

### Q2 — the 24 descriptors are largely an artefact of the sample

`experiments/03b_selection_stability.py`, 200 bootstrap reselections through the
paper's own three-step pipeline (rank-sum → scale → Spearman → RFE-to-24).

- Sanity: full-data reselection recovers **23/24** of the paper's descriptors,
  so the reimplementation matches theirs.
- **Mean pairwise Jaccard = 0.197** — two bootstrap resamples share only ~20% of
  their selected descriptors.
- **Kuncheva index = 0.318** (chance-corrected; 1 = identical, 0 = chance).
- Of the paper's 24: only **2 reappear in ≥80%** of resamples, **9 in ≥50%**,
  median frequency **0.43**.

So the *specific identity* of the "important" 24 is mostly a function of which 71
molecules happened to be in the dataset. This directly undercuts a chemical
reading of the individual descriptors — with a different sample you would name a
substantially different 24.

But there is a fair counter-point that helps the paper: the descriptors that
*are* stable are exactly the interpretable ones the paper leaned on — the
P_VSA_charge descriptors (0.90, 0.62), H-052 (0.86, an H-bonding fragment
descriptor), and the CATS2D donor/lipophilic pharmacophore pairs (0.77, 0.76).
The near-arbitrary ones are the abstract eigenvalue/autocorrelation descriptors
(SM10_AEA(dm) 0.08, VE1sign_Dz(v) 0.14). So the paper's *high-level* story —
hydrogen bonding, charge/polarity and lipophilicity govern gelation — survives;
its implicit claim that these particular 24 descriptors are the right ones does
not.

### Q3 — a simpler open-source representation wins (grid in progress)

`experiments/03a_representation_grid.py`, honest nested CV, every representation
entering as its full raw feature set (so alvaDesc gets no selection head-start).
Rows completed so far:

| representation | best clf | acc | AUC |
|---|---|---|---|
| **rdkit2d (150)** | **LR** | **0.706** | **0.767** |
| ecfp4 (357) | LR | 0.649 | 0.718 |
| alvaDesc4175 | LR | 0.641 | 0.713 |
| mordred (1200) | LR/RF | 0.627 | 0.673 |

Two clean findings already: (1) **~150 RDKit 2D descriptors with logistic
regression beat the paper's 4175 alvaDesc descriptors** under identical honest
evaluation — and that representation needs no commercial licence, which matters
for Phase 6. (2) Logistic regression beats RF/SVM/XGBoost on every
representation — the expected small-data result, and a quiet vindication of the
paper's choice of LR even as its evaluation is corrected. Fingerprint rows
(ecfp6, atompair, rdkitfp, maccs) still computing at the time of writing.

Selector sensitivity (03c) running.

---

## 2026-08-28 · Phase 5 — Uncertainty quantification

### The key experiment (05a): what would have flagged the 4 errors?

The paper's optimal model (LR/24 desc, trained on all 71) applied to the 23
external molecules with deposited descriptors. Scored four trust signals as
error-detectors against the 4 known bench errors (XTS, 5-FUR, DRB, 2'-MeC):

- **confidence |p-0.5|: AUROC 0.47** — below chance. The model was slightly MORE
  confident on its errors than its correct calls. Predicted probability carries
  no information about correctness here. Direct prospective confirmation of M-06.
- leverage / kNN distance: AUROC 0.64 (p=0.21) — weak.
- **novelty (1 - max ECFP4 Tanimoto to train): AUROC 0.74, p=0.072** — the best
  flag; errors are more novel than correct calls on average. Imperfect, though:
  by novelty rank the four errors are at positions 3, 5, 10, 11 of 23, and the
  two most novel molecules (2-ClA, 2-Cl-9-THPA) are correct predictions. XTS
  (Tanimoto 0.41) and DRB (0.49) are among the more novel; 2'-MeC and 5-FUR are
  middling. (Earlier draft wrongly called the errors the two most novel — caught
  and corrected while re-deriving for the manuscript.)

Systemic finding: by the Williams leverage threshold (3p/n = 1.01) ALL 23
external molecules have leverage 75-288 — the entire external screen is
extrapolation. 20/24 correct was achieved while formally out of domain
everywhere.

Caveat kept explicit: only 4 errors, so p=0.072 is suggestive not conclusive;
DRB/XTS are cleanly flagged, 5-FUR/2'-MeC are middling. This is the hypothesis
the Phase 6 wet-lab out-of-domain arm is designed to test.

### Internal calibration/conformal (05b): the other regime

On the 71 under honest CV, confidence behaves oppositely and well:
- Brier 0.221, ECE 0.078; reliability roughly on the diagonal.
- Mondrian conformal coverage 0.91/0.92 at target 0.90 (holds).
- Selective prediction: abstain least-confident 40% -> acc 0.620 to 0.744.
  In-distribution, confidence beats confidence+novelty (AURC 0.185 vs 0.336).

### The coherent story

In-distribution (the 71): confidence works, novelty unnecessary.
Out-of-distribution (the screen): confidence fails (0.47), novelty works (0.74).
The paper's deployment (screening PubChem) is the second regime — so the
uncertainty measure it needs is exactly the one it lacks. This is the answer to
Q5 and, per the user, the most valuable part of the project. Wrote
`docs/PHASE5_UNCERTAINTY.md` and `fig_uncertainty`.

### Background jobs (still running)

Grid resume at 30/32 rows; learning curves through n=40 and showing the
predicted divergence beautifully: n=20 honest AUC 0.635 vs leaky AUC 0.927;
n=40 honest 0.656 vs leaky 0.859. Both will be folded into Phase 3/4 reports
when done.

---

## 2026-09-01 · Phase 6b — alvaDesc like-for-like arm, and a scaling bug it exposed

### The arm
Got the alvaDesc academic trial (v3.0.16). Loaded the 6,453 fresh-pull molecules
(`alvadesc_input.smi`), calculated the 24 optimal-model descriptors across 8
blocks ([7] 2D matrix-based, [8] 2D autocorrelations, [10] P_VSA-like, [12] edge
adjacency, [21] functional-group counts, [22] atom-centred fragments, [24]
pharmacophore/CATS2D, [25] 2D atom pairs), declined variable reduction, exported
to `alvadesc_export.csv` (tab-separated, `No.`+`NAME` id columns). Fixed the
loader's delimiter sniff and cid-column pick, dropped 1 molecule with an
incomplete row, scored 6,452: **7.2% in-domain, median leverage 2**.

### The bug it exposed (BUGS.md C-01)
Sanity-checking the fresh 3.0.16 descriptors against the deposit showed they
matched the raw training values and `X_test_original_data.csv`, but *not*
`X_test_data.csv` — whose integer count descriptors had non-integer sub-1 medians.
`X_test_data.csv` is **pre-scaled**. Phases 5 and 6 had been reading it and then
re-standardising with a raw-fit `StandardScaler` → double-scaling.

Decisive check: the raw file reproduces the paper's own Supplementary Data 7
probabilities at r = 0.91; the pre-scaled file at r = 0.62. Fixed both scripts to
read `X_test_original_data.csv`.

**Impact.** Phase 6 median leverage 178 → 2; formally in-domain 0% → 8.7% (22% by
leverage alone); paper top-10% overlap 35.6% → 30.9%. Phase 5 leverage→error AUROC
0.65 → 0.67, externals in-domain 0% → 22%; confidence AUROC recomputed to 0.29
(still anti-works); novelty 0.74 unchanged. The Phase 6 headline "the whole screen
is extrapolation" was substantially a bug artefact — corrected to "most of the
screen is extrapolation, ~9% in-domain." Phase 5's qualitative story survives and
is slightly stronger. `06c` self-validation reproduces corrected `06` to 0.0e0.

---

## 2026-09-02 · Full audit: rerun everything, fix calibration (C-02), add tests

Reran every deterministic stage from raw data and checked each documented number
against the live output. All reproduced: cascade 4175→144→40 exact (01c);
Table 1 LR/REF acc 0.710 / AUC 0.840 (01b table); honest acc 0.645 and full leak
ladder (02a); representation grid alvaDesc/LR 0.713, rdkit2d/LR 0.767 (03a);
selection stability Jaccard 0.197, Kuncheva 0.318, 2/24 ≥80% (03b); selector
spread 0.125/0.128 (03c); learning curve rising 0.635→0.738 to n=71 (04);
calibration Brier 0.221, ECE 0.078, coverage 0.91/0.92 (05b).

**Found and fixed C-02 (calibration across models).** The isotonic recalibrator
was fit on the nested-CV pipeline's OOF probabilities (support ≈0.37–0.64) but
applied to the fixed-24 model's raw probabilities (≈0.01–0.92), clipping ~24% to
1.0. Added `honest.fixed_model_oof` (leak-free OOF of the *same* scoring model)
and calibrate on that. Consequence: recalibration is monotone, so it barely moves
the paper's ranking (top-10% overlap 30.9%→75.3%); the earlier 30.9% was the tie
among the 24% saturated at 1.0. The genuine re-ranking is the composite
probability×domain score, which overlaps the paper's top-10% by 38.1%. AD numbers
unchanged. `06c` self-validation still 0.0e0.

**Doc-vs-output inconsistencies found and fixed (all pre-fix stale numbers):**
PHASE6B "entirely out-of-domain" language; PHASE6 shortlist description (types and
ranges); calibration saturation (17.5%→8.1%); README probability-span attribution
(it is the paper's Supp Data 7, not ours).

**Added a test suite** (`tests/`, pytest) — the README had advertised one that did
not exist. 23 tests: data/cascade/transformer/uncertainty/alvaDesc invariants plus
regression guards that encode C-01 (raw file reproduces the paper at r=0.91, beats
the pre-scaled file) and C-02 (calibrator support matches the scored model;
saturation <15%). Slow marker on the one nested-CV reproduction test. All pass.

**Minor, not fixed:** `results/metrics/phase2_ci.json` stores `runtime_s`, so it
shows a spurious diff on every rerun.
