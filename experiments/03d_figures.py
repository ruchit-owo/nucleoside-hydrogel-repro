"""
Phase 3 figures: representation comparison, selection stability, selector sweep.

Reads results/tables/representation_grid.csv, results/tables/selection_frequency.csv,
results/metrics/selection_stability.json, results/tables/selector_sensitivity.csv.
Writes PDF+PNG to results/figures/. Skips any panel whose inputs are missing so
it can be run while the representation grid is still filling in.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
T, M, F = ROOT / "results" / "tables", ROOT / "results" / "metrics", ROOT / "results" / "figures"
F.mkdir(parents=True, exist_ok=True)

INK, ACCENT, FLAG, GOOD, MUTE = "#15191F", "#2B4C6F", "#9B3B32", "#2F6B4F", "#8892A0"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#444",
                     "axes.spines.top": False, "axes.spines.right": False})
BASELINE = 0.5352
ALVA_AUC = 0.7134


def fig_representation():
    df = pd.read_csv(T / "representation_grid.csv")
    # best classifier per representation by AUC
    best = df.sort_values("auc", ascending=False).groupby("representation", as_index=False).first()
    order = best.sort_values("auc", ascending=True)
    fig, ax = plt.subplots(figsize=(8, 4.4))
    y = range(len(order))
    is_fp = order["representation"].str.contains("ecfp|maccs|rdkitfp|atompair|morgan")
    colors = [ACCENT if not f else GOOD for f in is_fp]
    colors = [FLAG if r == "alvaDesc4175" else c for r, c in zip(order["representation"], colors)]
    ax.barh(list(y), order["auc"], color=colors, zorder=3, height=0.66)
    ax.axvline(0.5, ls="--", lw=1, color=MUTE)
    ax.axvline(ALVA_AUC, ls=":", lw=1.3, color=FLAG)
    ax.text(ALVA_AUC, len(order) - 0.3, " alvaDesc/LR", color=FLAG, fontsize=8, va="top")
    for i, (_, r) in enumerate(order.iterrows()):
        ax.text(r["auc"] + 0.004, i, f"{r['auc']:.3f} ({r['classifier']})", va="center", fontsize=8)
    ax.set_yticks(list(y))
    ax.set_yticklabels(order["representation"])
    ax.set_xlabel("honest nested-CV AUC (best classifier per representation)")
    ax.set_xlim(0.5, 0.85)
    ax.set_title("Q3 · Does the representation matter? Best model per feature set",
                 fontsize=11, loc="left")
    fig.tight_layout()
    for e in ("pdf", "png"):
        fig.savefig(F / f"fig_representation_grid.{e}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote fig_representation_grid")


def fig_stability():
    freq = pd.read_csv(T / "selection_frequency.csv", index_col=0)["frequency"]
    st = json.loads((M / "selection_stability.json").read_text())
    sd5 = pd.read_excel(ROOT / "data" / "raw" / "supplementary" / "MOESM8_ESM.xlsx", skiprows=2)
    paper24 = sd5[sd5.columns[0]].dropna().tolist()
    pf = pd.Series({d: freq.get(d, 0.0) for d in paper24}).sort_values()
    fig, ax = plt.subplots(figsize=(7.5, 6.2))
    colors = [GOOD if v >= 0.8 else ACCENT if v >= 0.5 else FLAG for v in pf]
    ax.barh(range(len(pf)), pf.values, color=colors, zorder=3, height=0.72)
    ax.axvline(0.5, ls="--", lw=1, color=MUTE)
    ax.axvline(0.8, ls=":", lw=1, color=GOOD)
    ax.set_yticks(range(len(pf)))
    ax.set_yticklabels(pf.index, fontsize=7.5)
    ax.set_xlabel("fraction of 200 bootstrap resamples that re-select the descriptor")
    ax.set_xlim(0, 1)
    ax.set_title(f"Q2 · The paper's 24 descriptors are largely sample-dependent\n"
                 f"mean Jaccard {st['mean_pairwise_jaccard']:.2f} · Kuncheva {st['kuncheva_index']:.2f} · "
                 f"only {st['paper24_ge80pct']}/24 stable (≥80%)", fontsize=10.5, loc="left")
    fig.tight_layout()
    for e in ("pdf", "png"):
        fig.savefig(F / f"fig_selection_stability.{e}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote fig_selection_stability")


def fig_selector():
    df = pd.read_csv(T / "selector_sensitivity.csv")
    fig, ax = plt.subplots(figsize=(7.4, 4.0))
    x = range(len(df))
    colors = [FLAG if s == "rank-sum(f)" else ACCENT for s in df["selector"]]
    ax.bar(x, df["auc"], color=colors, width=0.6, zorder=3)
    ax.axhline(0.5, ls="--", lw=1, color=MUTE)
    for i, r in df.iterrows():
        ax.text(i, r["auc"] + 0.006, f"{r['auc']:.3f}", ha="center", fontsize=8)
    ax.set_xticks(list(x))
    ax.set_xticklabels(df["selector"], rotation=20, ha="right", fontsize=8.5)
    ax.set_ylabel("honest AUC")
    ax.set_ylim(0.5, max(0.82, df["auc"].max() + 0.06))
    spread = df["auc"].max() - df["auc"].min()
    ax.set_title(f"Q2 · The selector matters ({spread:.2f} AUC spread) — "
                 f"the paper's rank-sum filter is among the worst",
                 fontsize=10, loc="left")
    fig.tight_layout()
    for e in ("pdf", "png"):
        fig.savefig(F / f"fig_selector_sensitivity.{e}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote fig_selector_sensitivity")


def main() -> int:
    if (T / "representation_grid.csv").exists():
        fig_representation()
    if (T / "selection_frequency.csv").exists() and (M / "selection_stability.json").exists():
        fig_stability()
    if (T / "selector_sensitivity.csv").exists():
        fig_selector()
    return 0


if __name__ == "__main__":
    sys.exit(main())
