"""
alvaDesc like-for-like arm — descriptor spec and export loader.

The Phase 6 screen ran in the paper's exact 24-descriptor space using the
*deposited* alvaDesc matrix, so it needed no licence. The like-for-like arm
extends that screen to *fresh* PubChem molecules by computing the same 24
alvaDesc descriptors for them under a one-month alvaDesc trial. This module
holds the one thing both stages must agree on — the exact descriptor names —
and a loader that turns a raw alvaDesc export into the model-ready 24-column
matrix, failing loudly if any descriptor is missing or misnamed.

Nothing here needs an alvaDesc licence: `DESC24` is read from the deposited
Supplementary Data 5, and `load_export` only parses a file the trial produces.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SUPP = ROOT / "data" / "raw" / "supplementary"


def desc24() -> list[str]:
    """The 24 optimal-model descriptor names, in the paper's order.

    Read from Supplementary Data 5 (MOESM8) so there is a single source of
    truth shared with `experiments/06_screen.py`.
    """
    opt = pd.read_excel(SUPP / "MOESM8_ESM.xlsx", skiprows=2)
    return opt[opt.columns[0]].dropna().tolist()


# alvaDesc (verified against the 3.0.x GUI block list) files these 24 descriptors
# across the following 8 calculation blocks. Enabling exactly these blocks is
# enough to produce all 24 and keeps the export small. All are 2D blocks, so no
# 3D coordinates are required. The GUI block number is given for convenience.
BLOCKS = {
    "2D matrix-based descriptors [7]": ["VE1sign_Dz(v)", "VE3sign_D/Dt", "VE1sign_B(p)"],
    "2D autocorrelations [8]": ["MATS3p", "GATS6i", "GATS7s"],
    "P_VSA-like descriptors [10]": ["P_VSA_charge_7", "P_VSA_charge_4"],
    "Edge adjacency indices [12]": ["SM10_AEA(dm)", "SpDiam_AEA(ed)", "SpMAD_EA(ri)"],
    "Functional group counts [21]": ["nN(CO)2"],
    "Atom-centred fragments [22]": ["H-052", "C-016"],
    "Pharmacophore descriptors [24]": [  # alvaDesc files CATS2D here
        "CATS2D_06_DL", "CATS2D_03_DL", "CATS2D_04_AA", "CATS2D_05_DA",
        "CATS2D_05_DL", "CATS2D_09_DA",
    ],
    "2D Atom Pairs [25]": ["B09[O-O]", "F07[N-O]", "F05[N-N]", "F10[O-O]"],
}


def load_export(path: str | Path, cid_col: str | None = None) -> pd.DataFrame:
    """Load an alvaDesc descriptor export and return the 24-column matrix.

    Parameters
    ----------
    path : the CSV/TSV alvaDesc writes (one row per molecule, one column per
        descriptor). alvaDesc uses ';' or '\\t' delimiters depending on export
        settings; both are handled.
    cid_col : name of the column holding the PubChem CID (the molecule id).
        If None, a 'NAME' column is used if present (alvaDesc's molecule-name
        column), otherwise the first column.

    Raises
    ------
    ValueError if any of the 24 descriptors is absent from the export — this is
        the guard that catches a wrong export configuration before it silently
        corrupts the screen.
    """
    path = Path(path)
    # alvaDesc's delimiter varies (tab, ';', ','), and the file extension does
    # not reliably indicate it — detect from the header line by frequency.
    with open(path, encoding="utf-8", errors="replace") as fh:
        header = fh.readline()
    sep = max(("\t", ";", ","), key=header.count)
    df = pd.read_csv(path, sep=sep, low_memory=False)

    if cid_col is None:
        cid_col = "NAME" if "NAME" in df.columns else df.columns[0]
    # alvaDesc prepends a row-number column ('No.'); drop it so it can't be
    # mistaken for a descriptor or the id.
    df = df.drop(columns=[c for c in ("No.",) if c in df.columns and c != cid_col])
    df = df.rename(columns={cid_col: "cid"})
    df["cid"] = pd.to_numeric(df["cid"], errors="coerce").astype("Int64")
    df = df.dropna(subset=["cid"]).set_index("cid")

    need = desc24()
    missing = [d for d in need if d not in df.columns]
    if missing:
        raise ValueError(
            f"alvaDesc export at {path} is missing {len(missing)} of the 24 "
            f"descriptors: {missing}. Re-export with the blocks in "
            f"nhgpm.alvadesc.BLOCKS enabled and descriptor names unabbreviated."
        )
    X = df[need].apply(pd.to_numeric, errors="coerce")
    return X
