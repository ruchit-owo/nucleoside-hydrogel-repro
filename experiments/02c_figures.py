"""
Phase 2 figures: the leak ladder and the permutation null.

Reads results/tables/leak_ladder.csv, results/metrics/phase2_ci.json,
results/metrics/phase2_permutation.json and the null .npy arrays. Writes
PDF + PNG to results/figures/.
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
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#444", "svg.fonttype": "none",
                     "axes.spines.top": False, "axes.spines.right": False})


def fig_ladder():
    df = pd.read_csv(T / "leak_ladder.csv")
    ci = json.loads((M / "phase2_ci.json").read_text())
    base = ci["baseline_acc"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    x = range(len(df))
    colors = [GOOD] + [ACCENT] * 3 + [FLAG, "#6B2E28"]
    ax.bar(x, df["acc"], color=colors, width=0.66, zorder=3)
    ax.axhline(base, ls="--", lw=1.2, color=MUTE, zorder=2)
    ax.axhline(0.71, ls=":", lw=1.2, color=FLAG, zorder=2)
    # labels anchored to the left, in clear space above each reference line
    ax.text(-0.45, 0.712, "paper 0.71", ha="left", va="bottom", color=FLAG, fontsize=8.5)
    ax.text(-0.45, base + 0.004, f"baseline {base:.3f}", ha="left", va="bottom", color=MUTE, fontsize=8.5)
    for i, (a, inc) in enumerate(zip(df["acc"], df["increment"])):
        ax.text(i, a + 0.006, f"{a:.3f}", ha="center", fontsize=8.5, fontweight="bold")
        # increment printed low inside the bar (bars span from 0.50 upward)
        if not pd.isna(inc) and i > 0:
            ax.text(i, 0.515, f"{inc:+.3f}", ha="center", va="bottom", color="white", fontsize=8)
    ax.set_xticks(list(x))
    ax.set_xticklabels(["honest", "+filter", "+scaler", "+decorr", "+RFE\n(=paper)", "+winner's\ncurse"], fontsize=8.5)
    ax.set_ylabel("cross-validated accuracy")
    ax.set_ylim(0.5, 0.775)
    ax.margins(x=0.02)
    ax.set_title("Leak-ablation ladder: each rung adds one leak back", fontsize=11, loc="left")
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(F / f"fig_leak_ladder.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote fig_leak_ladder")


def fig_null():
    p = json.loads((M / "phase2_permutation.json").read_text())
    acc = np.load(M / "phase2_null_acc.npy")   # cols: honest, leaky
    base = p["baseline_acc"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    bins = np.linspace(0.35, 0.85, 46)
    ax.hist(acc[:, 0], bins=bins, color=GOOD, alpha=0.6, label="honest null", zorder=3)
    ax.hist(acc[:, 1], bins=bins, color=FLAG, alpha=0.55, label="leaky null", zorder=3)
    ax.axvline(base, ls="--", lw=1.2, color=MUTE, zorder=4)
    ax.axvline(p["honest_acc"]["observed"], color=GOOD, lw=2, zorder=5)
    ax.axvline(p["leaky_acc"]["observed"], color=FLAG, lw=2, zorder=5)
    ax.text(base, ax.get_ylim()[1] * 0.96, "baseline", rotation=90, va="top", ha="right", color=MUTE, fontsize=8)
    ax.text(p["honest_acc"]["observed"], ax.get_ylim()[1] * 0.7, f"  honest obs\n  {p['honest_acc']['observed']:.3f}\n  p={p['honest_acc']['p_value']:.3f}", color=GOOD, fontsize=8)
    ax.text(p["leaky_acc"]["observed"], ax.get_ylim()[1] * 0.45, f"  leaky obs\n  {p['leaky_acc']['observed']:.3f}", color=FLAG, fontsize=8)
    ax.set_xlabel("accuracy under permuted labels")
    ax.set_ylabel("permutations")
    ax.set_title("Permutation null: the leaky pipeline scores above baseline on pure noise",
                 fontsize=11, loc="left")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(F / f"fig_permutation_null.{ext}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote fig_permutation_null")


def main() -> int:
    fig_ladder()
    if (M / "phase2_permutation.json").exists():
        fig_null()
    else:
        print("(permutation null not yet available; skipping fig_permutation_null)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
