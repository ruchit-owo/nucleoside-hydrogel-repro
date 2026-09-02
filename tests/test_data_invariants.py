"""Foundational counts that every downstream number depends on."""
from __future__ import annotations

import pandas as pd
from rdkit import Chem


def test_dataset_size_and_balance(labels):
    assert len(labels) == 71
    assert int((labels == 1).sum()) == 38          # gelators
    assert int((labels == 0).sum()) == 33          # non-gelators


def test_majority_baseline(labels):
    baseline = max((labels == 1).mean(), (labels == 0).mean())
    assert baseline == 38 / 71
    assert round(float(baseline), 4) == 0.5352


def test_all_training_smiles_parse():
    from nhgpm import data
    smi = data.load_smiles()
    assert len(smi) == 71
    assert all(Chem.MolFromSmiles(s) is not None for s in smi)


def test_deposited_feature_matrices_align(labels):
    from nhgpm import data
    fs = data.load_feature_sets()
    assert set(fs) == {"4175", "144", "40"}
    for key, expected in [("4175", 4175), ("144", 144), ("40", 40)]:
        assert fs[key].shape == (71, expected)
        assert list(fs[key].index) == list(labels.index)
