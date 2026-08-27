"""
Feature-selection steps as fit/transform objects, so each can be fit on a
training fold only (honest) or pre-fit on all data (leaked). Kept deliberately
simple and pandas-based so the Spearman de-correlation can preserve the exact
column-ordering behaviour of the upstream trimm_correlated.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import rankdata
from scipy.special import ndtr
from sklearn.preprocessing import MinMaxScaler


def ranksum_pvalues(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """
    Vectorised two-sided Wilcoxon rank-sum p-values for every column of X,
    matching scipy.stats.ranksums(ng_col, g_col) exactly (normal approximation,
    no continuity or tie correction). ~100x faster than looping scipy over
    thousands of columns, which matters for the permutation null.
    """
    y = np.asarray(y)
    ng_mask = (y == 0)
    n1 = int(ng_mask.sum())          # size of the group passed first to ranksums
    n2 = int((~ng_mask).sum())
    ranks = np.apply_along_axis(rankdata, 0, X)     # average ranks per column
    s = ranks[ng_mask].sum(axis=0)                  # rank-sum of the non-gelator group
    expected = n1 * (n1 + n2 + 1) / 2.0
    std = np.sqrt(n1 * n2 * (n1 + n2 + 1) / 12.0)
    z = (s - expected) / std
    return 2.0 * ndtr(-np.abs(z))                    # two-sided normal p


class RankSumFilter:
    """Keep descriptors whose Wilcoxon rank-sum p-value vs the label is < alpha.

    Reproduces Step 1 of the paper (scipy.stats.ranksums, two-sided, no
    correction). Optionally keep at least `min_keep` by smallest p, so a
    training fold that yields nothing significant still has features to work
    with (relevant only in the honest per-fold setting).
    """

    def __init__(self, alpha: float = 0.05, min_keep: int = 5):
        self.alpha = alpha
        self.min_keep = min_keep

    def fit(self, X: pd.DataFrame, y):
        y = np.asarray(y)
        p = pd.Series(ranksum_pvalues(X.values, y), index=X.columns).sort_values()
        kept = p[p < self.alpha].index.tolist()
        if len(kept) < self.min_keep:
            kept = p.index[:self.min_keep].tolist()
        self.columns_ = kept
        self.pvalues_ = p
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        return X[self.columns_]


class MinMaxScalerDF:
    """MinMaxScaler that keeps the DataFrame wrapper (columns/index)."""

    def fit(self, X: pd.DataFrame, y=None):
        self.scaler_ = MinMaxScaler().fit(X.values)
        self.columns_ = list(X.columns)
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame(self.scaler_.transform(X[self.columns_].values),
                            columns=self.columns_, index=X.index)


class SpearmanDecorrelator:
    """Drop one of each Spearman-correlated pair (|rho| > threshold).

    Verbatim behaviour of the upstream trimm_correlated: mask the lower
    triangle, keep a column iff it has no above-threshold correlation with any
    *earlier* column. Survivor is therefore decided by incoming column order.
    """

    def __init__(self, threshold: float = 0.80):
        self.threshold = threshold

    def fit(self, X: pd.DataFrame, y=None):
        corr = X.corr(method="spearman")
        mask = np.tril(np.ones(corr.shape, dtype=bool))
        not_corr = ~(corr.mask(mask).abs() > self.threshold).any()
        self.columns_ = not_corr.loc[not_corr[not_corr.index] == True].index.tolist()  # noqa: E712
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        return X[self.columns_]
