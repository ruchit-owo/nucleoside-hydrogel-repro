"""The rank-sum p-values and Spearman de-correlation must match their references."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import ranksums

from nhgpm.transformers import (RankSumFilter, SpearmanDecorrelator,
                                ranksum_pvalues)


def test_ranksum_pvalues_match_scipy():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(71, 8))
    y = np.array([0] * 33 + [1] * 38)
    ours = ranksum_pvalues(X, y)
    for j in range(X.shape[1]):
        ref = ranksums(X[y == 0, j], X[y == 1, j]).pvalue
        assert abs(ours[j] - ref) < 1e-9


def test_ranksum_filter_min_keep_fallback():
    # Random features vs labels: almost nothing is significant, so min_keep holds.
    rng = np.random.default_rng(1)
    X = pd.DataFrame(rng.normal(size=(71, 50)), columns=[f"f{i}" for i in range(50)])
    y = np.array([0] * 33 + [1] * 38)
    kept = RankSumFilter(alpha=0.001, min_keep=5).fit(X, y).columns_
    assert len(kept) >= 5


def test_spearman_decorrelator_drops_a_perfect_copy():
    rng = np.random.default_rng(2)
    a = rng.normal(size=71)
    X = pd.DataFrame({"a": a, "a_copy": a, "b": rng.normal(size=71)})
    kept = SpearmanDecorrelator(0.80).fit(X).columns_
    assert "a" in kept and "a_copy" not in kept and "b" in kept
