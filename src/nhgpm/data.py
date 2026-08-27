"""Loaders for the deposited data. All paths are resolved from the repo root."""
from __future__ import annotations
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ORIG = ROOT / "data" / "raw" / "upstream_repo" / "data" / "Original data"


def load_labels() -> pd.Series:
    """Return the binary label vector (1 = gelator), indexed by molecule ID."""
    raw = pd.read_csv(ORIG / "Raw_data.csv", index_col=0)
    y = (raw["Hydrogel-forming ability"] == "Gelator").astype(int)
    y.name = "gelator"
    return y


def load_feature_sets() -> dict[str, pd.DataFrame]:
    """
    The three deposited descriptor matrices that define the columns of Table 1.

      '4175' : all descriptors surviving NA removal   (X_NAomit_data.csv)
      '144'  : rank-sum survivors, min-max scaled      (X_scaled_data.csv)
      '40'   : Spearman-de-correlated survivors         (ML_data.csv)

    The per-algorithm RFE ('REF') sets are computed downstream, not loaded here.
    Every matrix is realigned to the label index and returned as a DataFrame.
    """
    y_index = load_labels().index
    out: dict[str, pd.DataFrame] = {}
    for key, fname in [("4175", "X_NAomit_data.csv"),
                       ("144", "X_scaled_data.csv"),
                       ("40", "ML_data.csv")]:
        df = pd.read_csv(ORIG / fname, index_col=0, low_memory=False)
        # X_NAomit_data carries a trailing label column appended by Step 1 cell 10.
        if "Hydrogel-forming ability" in df.columns:
            df = df.drop(columns=["Hydrogel-forming ability"])
        out[key] = df.loc[y_index]
    return out


def load_smiles() -> pd.Series:
    raw = pd.read_csv(ORIG / "Raw_data.csv", index_col=0)
    return raw["Chemdraw_smiles"]
