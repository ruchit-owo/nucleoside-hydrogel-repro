"""
Phase 1 - A-01 check: do the deposited alvaDesc descriptors correspond to the
deposited SMILES?

We cannot recompute alvaDesc descriptors without the licence, but alvaDesc and
RDKit both compute a number of standard constitutional descriptors whose
definitions are unambiguous (molecular weight, atom counts, ring counts, etc.).
If those agree molecule-by-molecule between the deposit and a fresh RDKit
calculation from the deposited SMILES, we can trust that the descriptor matrix
and the structure list are in register. If they disagree, everything downstream
inherits an undetectable error.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem import Descriptors, rdMolDescriptors, Lipinski

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "data" / "raw" / "upstream_repo" / "data" / "Original data"

raw = pd.read_csv(UP / "Raw_data.csv", index_col=0)
X = pd.read_csv(UP / "X_original_data.csv", index_col=0, low_memory=False)
assert list(raw.index) == list(X.index), "row order mismatch between Raw_data and X_original"

# alvaDesc descriptor name -> RDKit function computing the same quantity.
# alvaDesc names from Todeschini & Consonni; these are the unambiguous ones.
CHECKS = {
    "MW":   ("molecular weight",        lambda m: Descriptors.MolWt(m)),
    "AMW":  ("average molecular weight",lambda m: Descriptors.MolWt(m) / m.GetNumAtoms()),
    "nAT":  ("number of atoms",         lambda m: m.GetNumAtoms()),
    "nSK":  ("number of non-H atoms",   lambda m: m.GetNumHeavyAtoms()),
    "nBT":  ("number of bonds",         lambda m: m.GetNumBonds(onlyHeavy=False)),
    "nH":   ("number of H atoms",       lambda m: sum(a.GetTotalNumHs() for a in m.GetAtoms())
                                                  + sum(1 for a in m.GetAtoms() if a.GetSymbol()=="H")),
    "nC":   ("number of C atoms",       lambda m: sum(1 for a in m.GetAtoms() if a.GetSymbol()=="C")),
    "nN":   ("number of N atoms",       lambda m: sum(1 for a in m.GetAtoms() if a.GetSymbol()=="N")),
    "nO":   ("number of O atoms",       lambda m: sum(1 for a in m.GetAtoms() if a.GetSymbol()=="O")),
    "nX":   ("number of halogens",      lambda m: sum(1 for a in m.GetAtoms() if a.GetSymbol() in ("F","Cl","Br","I"))),
    "nRing":("number of rings",         lambda m: rdMolDescriptors.CalcNumRings(m)),
    "nHDon":("H-bond donors",           lambda m: Lipinski.NumHDonors(m)),
    "nHAcc":("H-bond acceptors",        lambda m: Lipinski.NumHAcceptors(m)),
    "RBN":  ("rotatable bonds",         lambda m: rdMolDescriptors.CalcNumRotatableBonds(m)),
}

# Add explicit H so H counts and nAT match alvaDesc's all-atom convention.
mols = {}
for idx, smi in raw["Chemdraw_smiles"].items():
    m = Chem.MolFromSmiles(smi)
    mols[idx] = Chem.AddHs(m) if m is not None else None

n_bad_smiles = sum(v is None for v in mols.values())
print(f"SMILES that RDKit could not parse: {n_bad_smiles} / {len(mols)}")

present = [d for d in CHECKS if d in X.columns]
print(f"alvaDesc descriptors checkable against RDKit and present in deposit: {len(present)}")
print(f"  {present}\n")

rows = []
for desc in present:
    _, fn = CHECKS[desc]
    dep, rec, ok = [], [], []
    for idx in raw.index:
        m = mols[idx]
        if m is None:
            continue
        d_val = X.loc[idx, desc]
        try:
            r_val = float(fn(m))
        except Exception:
            r_val = np.nan
        dep.append(float(d_val)); rec.append(r_val)
        ok.append(np.isfinite(r_val) and abs(float(d_val) - r_val) <= 0.51)
    dep, rec, ok = np.array(dep), np.array(rec), np.array(ok, bool)
    agree = ok.mean()
    corr = np.corrcoef(dep, rec)[0, 1] if len(dep) > 2 else np.nan
    rows.append((desc, len(dep), agree, corr, dep[~ok][:3], rec[~ok][:3]))

print(f"{'descriptor':10s} {'n':>4s} {'agree':>7s} {'corr':>7s}   examples (deposit vs recomputed)")
print("-" * 78)
allpass = True
for desc, n, agree, corr, dbad, rbad in rows:
    flag = "" if agree >= 0.90 else "  <-- LOW"
    if agree < 0.90:
        allpass = False
    ex = ""
    if len(dbad):
        ex = "  " + ", ".join(f"{d:g}/{r:g}" for d, r in zip(dbad, rbad))
    print(f"{desc:10s} {n:4d} {agree:7.1%} {corr:7.3f}{flag}{ex}")

print("\n" + ("PASS" if allpass else "REVIEW") +
      f": deposited descriptors are {'consistent' if allpass else 'NOT fully consistent'} with deposited SMILES.")
