# Phase 6b — the alvaDesc like-for-like arm (prepared; trial-gated)

Phase 6 screened the paper's own 7,257 PubChem molecules in the paper's 24
alvaDesc descriptor space, using the **deposited** descriptor matrix — so it
needed no licence. This arm extends that screen to **fresh** PubChem molecules
the paper never saw, scored in the *same* alvaDesc space. Computing alvaDesc
descriptors for new structures is the one step that needs the software, so it is
gated on the one-month alvaDesc trial.

Everything that does **not** need the licence is built and tested now, so the
trial month is spent only on descriptor calculation.

## Status

| step | needs licence | state |
|---|---|---|
| Fresh PubChem pull (structures only) | no | **done** — 6,453 fresh molecules, `experiments/06b_fresh_pubchem_pull.py` |
| Scoring harness | no | **built + validated** — `experiments/06c_score_alvadesc_arm.py` reproduces `06_screen.py` to 0.0e0 on the deposited pool |
| alvaDesc descriptor calculation on the fresh pool | **yes** | **done** — alvaDesc 3.0.16, 24 descriptors, 8 blocks (see `nhgpm.alvadesc.BLOCKS`) |
| Score the fresh arm, write deliverables | no | **done** — 6,452 molecules scored (1 dropped for an incomplete descriptor row) |

## Result

alvaDesc **3.0.16** (the paper used 2.0.12; see D-11) computed the 24
optimal-model descriptors for the 6,453 fresh molecules. Scored through the honest
recalibrated model in the paper's exact descriptor space:

- **7.2% formally in-domain** (464 / 6,452), median leverage 2, median novelty 0.48.
- This sits just below the corrected deposited screen (**8.7%** in-domain, median
  leverage 2) — the fresh molecules are a touch more novel, as expected for a
  newer PubChem pull, but the two are on the same footing.

The independent confirmation this arm was built for: on molecules **neither the
paper nor this project had ever seen**, computed from scratch under our own
alvaDesc licence, the model's applicability-domain behaviour matches the corrected
deposited screen — most of nucleoside chemical space is extrapolation for this
model, with a small in-domain minority. Deliverables:
`results/tables/screen_fresh_shortlist.csv`, `screen_fresh_do_not_trust.csv`,
`screen_fresh_full.csv`.

> This arm is also what exposed the Phase 5/6 scaling bug (BUGS.md C-01): its
> from-scratch raw descriptors did not match the pre-scaled deposited file the
> screen had been reading, which is how the double-scaling came to light.

## How the fresh pool is built (matches the paper)

The paper's Methods (*Collection of nucleoside derivative structures*): search
the five basic nucleosides — uridine, thymidine, adenosine, guanosine, cytidine
— then take derivatives by **PubChem3D similarity** (shape-Tanimoto ≥ 0.80,
color-Tanimoto ≥ 0.50), commercially available; 11,406 → 7,257.

`06b` re-runs that selection against today's PubChem via PUG-REST
`fastsimilarity_3d` (the PubChem3D "similar conformers" neighbour set), unions
the five neighbour lists, and **subtracts the deposited 7,260 CIDs** — leaving
only molecules the paper never scored. It writes:

- `data/interim/fresh_pull/candidates_fresh.csv` — `cid, Iso_smiles, Canonical_smiles, Type`
- `data/interim/fresh_pull/alvadesc_input.smi` — `canonical-SMILES<TAB>CID`, the alvaDesc input
- `data/interim/fresh_pull/pull_manifest.json` — query parameters + counts

The PUG-REST neighbour set approximates the paper's explicit ST/CT cutoffs; see
`DEVIATIONS.md` **D-03**. This is a deliberate, documented approximation, not a
silent one.

## When the alvaDesc trial is active — the turnkey checklist

1. **Install alvaDesc** and activate the trial licence.
2. **Load** `data/interim/fresh_pull/alvadesc_input.smi` (SMILES + name = CID).
   All 24 optimal-model descriptors are **2D**, so 2D input is sufficient — no
   conformer generation is required.
3. **Enable exactly these calculation blocks** (they cover all 24; keeps the
   export small). The mapping lives in `src/nhgpm/alvadesc.py::BLOCKS`:
   - 2D Atom Pairs — `B09[O-O]`, `F07[N-O]`, `F05[N-N]`, `F10[O-O]`
   - Atom-centred fragments — `H-052`, `C-016`, `nN(CO)2`
   - CATS 2D — `CATS2D_06_DL`, `_03_DL`, `_04_AA`, `_05_DA`, `_05_DL`, `_09_DA`
   - P_VSA-like — `P_VSA_charge_7`, `P_VSA_charge_4`
   - 2D autocorrelations — `MATS3p`, `GATS6i`, `GATS7s`
   - Edge adjacency — `VE1sign_Dz(v)`, `VE3sign_D/Dt`, `SM10_AEA(dm)`,
     `SpDiam_AEA(ed)`, `VE1sign_B(p)`, `SpMAD_EA(ri)`
4. **Export** to CSV with the molecule name (CID) as the first column and
   **unabbreviated descriptor names** as headers. Save as
   `data/interim/fresh_pull/alvadesc_export.csv`.
5. **Score**:
   ```
   python experiments/06c_score_alvadesc_arm.py \
       --alvadesc data/interim/fresh_pull/alvadesc_export.csv
   ```
   `nhgpm.alvadesc.load_export` refuses to proceed if any of the 24 names is
   missing, so a wrong export configuration fails loudly rather than silently
   corrupting the screen.

Outputs mirror Phase 6, prefixed `fresh_`:
`results/tables/screen_fresh_shortlist.csv`, `_do_not_trust.csv`, `_full.csv`.

## Version alignment

The paper used alvaDesc **2.0.12**; the trial licence provided **3.0.16**, which
is what was used here (deviation **D-11**). The descriptor definitions for the 8
blocks involved are stable across these releases: the 24 descriptors computed by
3.0.16 for the 71 training molecules match the deposited 2.0.12 training values
closely (e.g. SM10_AEA(dm) 11.50 vs 11.64, SpDiam_AEA(ed) 6.45 vs 6.45, GATS6i
0.97 vs 0.99), and it was this agreement that revealed the deposited *screening*
file `X_test_data.csv` to be pre-scaled (BUGS.md C-01). Cite **Mauri, A. (2020)**
*alvaDesc: A Tool to Calculate and Analyze Molecular Descriptors and Fingerprints*
in the write-up, noting the 3.0.16 version.

## What this arm can and cannot show

It answers one question the deposited screen cannot: **do the paper's model and
its applicability-domain verdict behave the same on molecules outside the
deposited 7,257?** The fresh pool behaves like the deposited one: 7.2% formally
in-domain against the deposited screen's 8.7%, with the same median leverage (2).
On structures neither the paper nor this project had seen, the model extrapolates
on most of nucleoside chemical space while a small minority sits inside the
training domain — an independent, out-of-sample echo of the corrected Phase 6
finding. It remains a *prediction* arm; only the bench closes it.
