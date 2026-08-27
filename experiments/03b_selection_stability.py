"""
Phase 3, Q2(a) - how stable is the descriptor selection?

The paper interprets its 24 selected descriptors chemically. That interpretation
is only meaningful if a different sample of molecules would have selected roughly
the same descriptors. We test this by re-running the paper's own three-step
selection (rank-sum -> scale -> Spearman -> RFE-to-24) on bootstrap resamples of
the 71 molecules, and measuring how often each descriptor reappears.

Stability metrics:
  - selection frequency of each of the paper's 24 descriptors
  - mean pairwise Jaccard between the selected sets across resamples
  - Kuncheva index (chance-corrected stability; 1 = identical, 0 = chance)

A low value means the identity of the "important" descriptors is largely an
artefact of which 71 molecules happened to be in the dataset.
"""
from __future__ import annotations
import sys
import warnings
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ranksums
from sklearn.feature_selection import RFE
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import MinMaxScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nhgpm import data  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ORIG = ROOT / "data" / "raw" / "upstream_repo" / "data" / "Original data"
SUPP = ROOT / "data" / "raw" / "supplementary"
OUT_T = ROOT / "results" / "tables"
OUT_M = ROOT / "results" / "metrics"


def trimm_correlated(df: pd.DataFrame, threshold: float) -> list[str]:
    corr = df.corr(method="spearman")
    mask = np.tril(np.ones(corr.shape, dtype=bool))
    not_corr = ~(corr.mask(mask).abs() > threshold).any()
    return not_corr.loc[not_corr[not_corr.index] == True].index.tolist()  # noqa: E712


def three_step_select(X: pd.DataFrame, y: np.ndarray, n_final: int = 24) -> list[str]:
    """The paper's pipeline: rank-sum(p<.05) -> minmax -> Spearman(.8) -> RFE(24)."""
    g, ng = X[y == 1], X[y == 0]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pvals = pd.Series({c: ranksums(ng[c], g[c]).pvalue for c in X.columns})
    keep = pvals[pvals < 0.05].sort_values().index.tolist()
    if len(keep) < 2:
        return keep
    Xr = X[keep]
    Xs = pd.DataFrame(MinMaxScaler().fit_transform(Xr), columns=keep, index=Xr.index)
    forty = trimm_correlated(Xs, 0.80)
    if len(forty) <= n_final:
        return forty
    est = LogisticRegression(C=0.03, solver="liblinear", random_state=0, max_iter=1000)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = RFE(est, n_features_to_select=n_final, step=1).fit(Xs[forty].values, y)
    return list(np.array(forty)[r.support_])


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if (a or b) else 1.0


def kuncheva(sets: list[set], total_features: int) -> float:
    """Kuncheva consistency index averaged over all pairs (needs equal sizes)."""
    ks = []
    for a, b in combinations(sets, 2):
        k = len(a)
        if k == 0 or k == total_features:
            continue
        r = len(a & b)
        expected = k * k / total_features
        denom = k - expected
        if denom != 0:
            ks.append((r - expected) / denom)
    return float(np.mean(ks)) if ks else np.nan


def main() -> int:
    y = data.load_labels()
    X = pd.read_csv(ORIG / "X_NAomit_data.csv", index_col=0, low_memory=False)
    if "Hydrogel-forming ability" in X.columns:
        X = X.drop(columns=["Hydrogel-forming ability"])
    X = X.loc[y.index]
    yv = y.values

    sd5 = pd.read_excel(SUPP / "MOESM8_ESM.xlsx", skiprows=2)
    paper24 = set(sd5[sd5.columns[0]].dropna().tolist())

    # sanity: full-data selection should recover ~the paper's set
    base = set(three_step_select(X, yv))
    print(f"full-data reselection overlaps paper's 24: {len(base & paper24)}/24")

    n_boot = 200
    rng = np.random.default_rng(20260827)
    sel_sets, counts = [], {}
    print(f"running {n_boot} bootstrap reselections...")
    for b in range(n_boot):
        idx = rng.choice(len(yv), size=len(yv), replace=True)
        Xb, yb = X.iloc[idx], yv[idx]
        if yb.sum() < 5 or (len(yb) - yb.sum()) < 5:
            continue
        s = set(three_step_select(Xb.reset_index(drop=True), yb))
        sel_sets.append(s)
        for d in s:
            counts[d] = counts.get(d, 0) + 1

    freq = pd.Series(counts).sort_values(ascending=False) / len(sel_sets)
    mean_jac = float(np.mean([jaccard(a, b) for a, b in combinations(sel_sets, 2)]))
    kunch = kuncheva(sel_sets, total_features=X.shape[1])

    # how often do the paper's 24 reappear?
    paper_freq = pd.Series({d: freq.get(d, 0.0) for d in paper24}).sort_values(ascending=False)

    print(f"\nresamples used: {len(sel_sets)}")
    print(f"mean pairwise Jaccard: {mean_jac:.3f}")
    print(f"Kuncheva index:        {kunch:.3f}")
    print(f"\npaper's 24 descriptors, reselection frequency across bootstraps:")
    print(f"  median {paper_freq.median():.2f}  |  >=50% of resamples: "
          f"{(paper_freq >= 0.5).sum()}/24  |  >=80%: {(paper_freq >= 0.8).sum()}/24")
    print(paper_freq.round(2).to_string())

    OUT_T.mkdir(parents=True, exist_ok=True)
    OUT_M.mkdir(parents=True, exist_ok=True)
    freq.to_csv(OUT_T / "selection_frequency.csv", header=["frequency"])
    import json
    json.dump({
        "n_bootstrap": len(sel_sets),
        "full_data_overlap_paper24": len(base & paper24),
        "mean_pairwise_jaccard": mean_jac,
        "kuncheva_index": kunch,
        "paper24_median_frequency": float(paper_freq.median()),
        "paper24_ge50pct": int((paper_freq >= 0.5).sum()),
        "paper24_ge80pct": int((paper_freq >= 0.8).sum()),
    }, open(OUT_M / "selection_stability.json", "w"), indent=2)
    print(f"\nwrote selection_frequency.csv and selection_stability.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
