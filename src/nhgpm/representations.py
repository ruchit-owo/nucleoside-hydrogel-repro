"""
Molecular representations computed from SMILES with open-source tools only.

The paper's descriptors come from alvaDesc (commercial). To answer whether the
result depends on that specific representation - and to build something usable
without a licence for Phase 6 - we compute several alternatives from the same
deposited SMILES:

  rdkit2d   : ~200 RDKit 2D descriptors (physchem, topological, counts)
  mordred   : ~1600 Mordred 2D descriptors
  ecfp4     : 2048-bit Morgan fingerprint, radius 2
  ecfp6     : 2048-bit Morgan fingerprint, radius 3
  maccs     : 166-bit MACCS keys
  rdkitfp   : 2048-bit RDKit topological fingerprint
  atompair  : 2048-bit hashed atom-pair fingerprint

Each returns a DataFrame indexed by molecule ID, aligned to load_labels().
Non-finite descriptor columns are dropped; constant columns are dropped.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem, MACCSkeys, rdMolDescriptors
from rdkit.Chem import Descriptors as RDDesc
from rdkit.DataStructs import ConvertToNumpyArray

from .data import load_labels, load_smiles

RDLogger.DisableLog("rdApp.*")


def _mols() -> pd.Series:
    smi = load_smiles().loc[load_labels().index]
    mols = smi.apply(Chem.MolFromSmiles)
    if mols.isna().any():
        raise ValueError(f"unparseable SMILES: {smi[mols.isna()].index.tolist()}")
    return mols


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    """Drop non-finite and constant columns; the model input must be finite."""
    df = df.replace([np.inf, -np.inf], np.nan)
    df = df.dropna(axis=1, how="any")
    nunique = df.nunique(axis=0)
    return df.loc[:, nunique > 1]


def rdkit2d() -> pd.DataFrame:
    mols = _mols()
    names = [n for n, _ in RDDesc.descList]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rows = {idx: [f(m) for _, f in RDDesc.descList] for idx, m in mols.items()}
    return _clean(pd.DataFrame.from_dict(rows, orient="index", columns=names))


def mordred() -> pd.DataFrame:
    from mordred import Calculator, descriptors
    mols = _mols()
    calc = Calculator(descriptors, ignore_3D=True)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        df = calc.pandas(list(mols.values), nproc=1, quiet=True)
    df.index = mols.index
    # Mordred returns error objects for failures; coerce to numeric then clean.
    df = df.apply(pd.to_numeric, errors="coerce")
    return _clean(df)


def _fp_to_frame(mols: pd.Series, fp_func, n_bits: int, prefix: str) -> pd.DataFrame:
    arrs = {}
    for idx, m in mols.items():
        bv = fp_func(m)
        a = np.zeros((n_bits,), dtype=np.int8)
        ConvertToNumpyArray(bv, a)
        arrs[idx] = a
    cols = [f"{prefix}_{i}" for i in range(n_bits)]
    df = pd.DataFrame.from_dict(arrs, orient="index", columns=cols)
    # For fingerprints we keep all-zero columns out but do NOT drop by variance
    # per-fold; here we drop bits that are constant across all 71 molecules
    # (uninformative regardless of split).
    return df.loc[:, df.nunique(axis=0) > 1]


def ecfp4(n_bits: int = 2048) -> pd.DataFrame:
    mols = _mols()
    gen = AllChem.GetMorganGenerator(radius=2, fpSize=n_bits)
    return _fp_to_frame(mols, gen.GetFingerprint, n_bits, "ecfp4")


def ecfp6(n_bits: int = 2048) -> pd.DataFrame:
    mols = _mols()
    gen = AllChem.GetMorganGenerator(radius=3, fpSize=n_bits)
    return _fp_to_frame(mols, gen.GetFingerprint, n_bits, "ecfp6")


def maccs() -> pd.DataFrame:
    mols = _mols()
    return _fp_to_frame(mols, MACCSkeys.GenMACCSKeys, 167, "maccs")


def rdkitfp(n_bits: int = 2048) -> pd.DataFrame:
    mols = _mols()
    gen = AllChem.GetRDKitFPGenerator(fpSize=n_bits)
    return _fp_to_frame(mols, gen.GetFingerprint, n_bits, "rdkitfp")


def atompair(n_bits: int = 2048) -> pd.DataFrame:
    mols = _mols()
    gen = AllChem.GetAtomPairGenerator(fpSize=n_bits)
    return _fp_to_frame(mols, gen.GetFingerprint, n_bits, "atompair")


BUILDERS = {
    "rdkit2d": rdkit2d, "mordred": mordred,
    "ecfp4": ecfp4, "ecfp6": ecfp6, "maccs": maccs,
    "rdkitfp": rdkitfp, "atompair": atompair,
}


def build_all(out_dir=None) -> dict[str, pd.DataFrame]:
    """Compute every representation and (optionally) cache to parquet/csv."""
    from pathlib import Path
    reps = {}
    for name, fn in BUILDERS.items():
        df = fn()
        reps[name] = df
        if out_dir is not None:
            Path(out_dir).mkdir(parents=True, exist_ok=True)
            df.to_csv(Path(out_dir) / f"{name}.csv")
    return reps
