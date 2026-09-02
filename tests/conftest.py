"""Shared fixtures. Adds src/ to the path and loads the deposited data once."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

UP = ROOT / "data" / "raw" / "upstream_repo" / "data" / "Original data"
SUPP = ROOT / "data" / "raw" / "supplementary"


def _require(path: Path):
    if not path.exists():
        pytest.skip(f"deposited file missing: {path} (run experiments/00_acquire_data.py)")


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def up() -> Path:
    _require(UP)
    return UP


@pytest.fixture(scope="session")
def supp() -> Path:
    _require(SUPP)
    return SUPP


@pytest.fixture(scope="session")
def labels():
    from nhgpm import data
    _require(UP / "Raw_data.csv")
    return data.load_labels()


@pytest.fixture(scope="session")
def desc24():
    from nhgpm import alvadesc
    _require(SUPP / "MOESM8_ESM.xlsx")
    return alvadesc.desc24()


@pytest.fixture(scope="session")
def Xtr24(labels, desc24):
    """The 71 training molecules in the paper's 24 (raw) descriptors."""
    _require(UP / "X_NAomit_data.csv")
    X = pd.read_csv(UP / "X_NAomit_data.csv", index_col=0, low_memory=False)
    if "Hydrogel-forming ability" in X.columns:
        X = X.drop(columns=["Hydrogel-forming ability"])
    return X.loc[labels.index, desc24]
