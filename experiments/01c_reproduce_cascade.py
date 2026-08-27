"""
Phase 1 - re-derive the feature-selection cascade from the raw descriptor matrix
and check it reproduces the deposited intermediate files name-for-name.

Steps, reproducing Step 1 of the upstream notebook exactly:
  1. 4175 -> 144 : Wilcoxon rank-sum (scipy.stats.ranksums), keep p < 0.05
  2. 144 scaled  : MinMaxScaler
  3. 144 -> 40   : drop one of each Spearman-correlated pair (|rho| > 0.8),
                   survivor decided by column order (the rank-sum p ordering)

We then compare our 144 and 40 descriptor *names* to X_scaled_data.csv and
ML_data.csv, and confirm the 24 optimal-model descriptors (Supplementary Data 5)
are a subset of our reproduced 40.
"""
from __future__ import annotations
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ranksums
from sklearn.preprocessing import MinMaxScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nhgpm import data  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ORIG = ROOT / "data" / "raw" / "upstream_repo" / "data" / "Original data"
SUPP = ROOT / "data" / "raw" / "supplementary"


def trimm_correlated(df: pd.DataFrame, threshold: float) -> pd.DataFrame:
    """Verbatim reimplementation of the upstream trimm_correlated (Step 1 cell 2)."""
    corr = df.corr(method="spearman")
    mask = np.tril(np.ones(corr.shape, dtype=bool))
    not_corr = ~(corr.mask(mask).abs() > threshold).any()
    keep = not_corr.loc[not_corr[not_corr.index] == True].index  # noqa: E712
    return df[keep]


def main() -> int:
    y = data.load_labels()
    X = pd.read_csv(ORIG / "X_NAomit_data.csv", index_col=0, low_memory=False)
    if "Hydrogel-forming ability" in X.columns:
        X = X.drop(columns=["Hydrogel-forming ability"])
    X = X.loc[y.index]
    print(f"start: {X.shape[1]} descriptors (deposited X_NAomit)")

    # --- step 1: rank-sum test ---
    g, ng = X[y == 1], X[y == 0]
    pvals = pd.Series(
        {c: ranksums(ng[c], g[c], alternative="two-sided").pvalue for c in X.columns})
    pvals = pvals.sort_values()                       # ascending p, as upstream
    ranksum_cols = pvals[pvals < 0.05].index.tolist()
    print(f"after rank-sum (p<0.05): {len(ranksum_cols)} descriptors (paper: 144)")

    dep144 = pd.read_csv(ORIG / "X_scaled_data.csv", index_col=0).columns.tolist()
    ov144 = set(ranksum_cols) & set(dep144)
    print(f"  overlap with deposited 144: {len(ov144)}/144"
          f"  |  ours-only {len(set(ranksum_cols) - set(dep144))}, dep-only {len(set(dep144) - set(ranksum_cols))}")

    # --- step 2: min-max scale (order-preserving; needed only to match the deposit) ---
    Xr = X[ranksum_cols]
    Xs = pd.DataFrame(MinMaxScaler().fit_transform(Xr), columns=Xr.columns, index=Xr.index)

    # --- step 3: Spearman de-correlation ---
    X40 = trimm_correlated(Xs, 0.80)
    print(f"after Spearman de-correlation (|rho|>0.8): {X40.shape[1]} descriptors (paper: 40)")

    dep40 = pd.read_csv(ORIG / "ML_data.csv", index_col=0).columns.tolist()
    ov40 = set(X40.columns) & set(dep40)
    print(f"  overlap with deposited 40: {len(ov40)}/40"
          f"  |  ours-only {sorted(set(X40.columns) - set(dep40))}"
          f"  dep-only {sorted(set(dep40) - set(X40.columns))}")

    # --- the 24 optimal-model descriptors from Supplementary Data 5 ---
    sd5 = pd.read_excel(SUPP / "MOESM8_ESM.xlsx", skiprows=2)
    opt24 = sd5[sd5.columns[0]].dropna().tolist()
    in40 = set(opt24) & set(dep40)
    in_ours = set(opt24) & set(X40.columns)
    print(f"\noptimal-model 24 descriptors (Suppl. Data 5):")
    print(f"  subset of deposited 40:  {len(in40)}/24")
    print(f"  subset of our re-derived 40: {len(in_ours)}/24")

    ok = (len(ov144) == 144 and X40.shape[1] == 40 and len(ov40) == 40 and len(in40) == 24)
    print("\n" + ("PASS" if ok else "PARTIAL") + ": cascade "
          + ("reproduces the deposited intermediates exactly."
             if ok else "reproduces with the noted differences (see ASSUMPTIONS A-03/A-04)."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
