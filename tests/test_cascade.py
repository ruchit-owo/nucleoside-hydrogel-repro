"""The feature-selection cascade must reproduce the deposited intermediates
(Phase 1 faithfulness): 4175 -> 144 (rank-sum) -> 40 (Spearman) >= 24 (optimal)."""
from __future__ import annotations

import pandas as pd

from nhgpm import data
from nhgpm.transformers import RankSumFilter, SpearmanDecorrelator


def _deposited_cols(up, fname):
    df = pd.read_csv(up / fname, index_col=0, low_memory=False)
    return [c for c in df.columns if c != "Hydrogel-forming ability"]


def test_ranksum_reproduces_144(up, labels):
    fs = data.load_feature_sets()
    kept = RankSumFilter(alpha=0.05).fit(fs["4175"], labels.values).columns_
    assert len(kept) == 144
    assert set(kept) == set(_deposited_cols(up, "X_scaled_data.csv"))


def test_spearman_reproduces_40(up, labels):
    fs = data.load_feature_sets()
    kept144 = RankSumFilter(alpha=0.05).fit(fs["4175"], labels.values).columns_
    X144 = fs["4175"][kept144]
    kept40 = SpearmanDecorrelator(0.80).fit(X144).columns_
    assert len(kept40) == 40
    assert set(kept40) == set(_deposited_cols(up, "ML_data.csv"))


def test_optimal_24_is_subset_of_40(up, desc24):
    dep40 = set(_deposited_cols(up, "ML_data.csv"))
    assert len(desc24) == 24
    assert set(desc24).issubset(dep40)
