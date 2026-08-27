"""Phase 4 figure: honest vs leaky learning curves with the power-law fit."""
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

GOOD, FLAG, MUTE, INK = "#2F6B4F", "#9B3B32", "#8892A0", "#15191F"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#444",
                     "axes.spines.top": False, "axes.spines.right": False})


def main() -> int:
    agg = pd.read_csv(T / "learning_curve_agg.csv")
    fit = json.loads((M / "phase4_fit.json").read_text())
    base = fit["baseline"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4))

    # --- panel 1: accuracy, honest vs leaky ---
    for pipe, color in [("honest", GOOD), ("leaky", FLAG)]:
        s = agg[agg.pipeline == pipe].sort_values("n")
        ax1.plot(s["n"], s["acc_mean"], "-o", color=color, label=pipe, zorder=3)
        ax1.fill_between(s["n"], s["acc_mean"] - s["acc_std"], s["acc_mean"] + s["acc_std"],
                         color=color, alpha=0.15, zorder=2)
    ax1.axhline(base, ls="--", lw=1, color=MUTE)
    ax1.text(71, base + 0.005, f"baseline {base:.2f}", ha="right", va="bottom", color=MUTE, fontsize=8)
    ax1.set_xlabel("dataset size n (molecules)")
    ax1.set_ylabel("accuracy")
    ax1.set_title("Honest vs leaky accuracy fan apart as n shrinks", fontsize=10.5, loc="left")
    ax1.legend(frameon=False, loc="lower right")

    # --- panel 2: honest AUC with power-law extrapolation ---
    s = agg[agg.pipeline == "honest"].sort_values("n")
    ax2.errorbar(s["n"], s["auc_mean"], yerr=s["auc_std"], fmt="o", color=GOOD, zorder=3, capsize=3)
    if "params" in fit:
        a, b, c = (fit["params"][k] for k in ("a_asymptote", "b", "c"))
        # fit was to accuracy; refit visually to auc for the panel is overkill --
        # instead annotate the accuracy ceiling/targets in text.
        pass
    ax2.axhline(0.5, ls="--", lw=1, color=MUTE)
    ax2.set_xlabel("dataset size n (molecules)")
    ax2.set_ylabel("honest AUC")
    ax2.set_title("Honest AUC rises slowly with n", fontsize=10.5, loc="left")

    txt = []
    if "asymptotic_accuracy" in fit:
        txt.append(f"accuracy ceiling ≈ {fit['asymptotic_accuracy']:.2f}")
        for k, lab in [("n_for_0.80", "80%"), ("n_for_0.90", "90%")]:
            v = fit.get(k)
            txt.append(f"n for {lab}: " + ("unreachable" if v is None else f"≈{v:.0f}"))
    ax2.text(0.02, 0.02, "\n".join(txt), transform=ax2.transAxes, fontsize=8.5,
             va="bottom", ha="left", color=INK,
             bbox=dict(boxstyle="round,pad=0.4", fc="#EEF2F6", ec="#C9D3DD"))

    fig.tight_layout()
    for e in ("pdf", "png"):
        fig.savefig(F / f"fig_learning_curve.{e}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote fig_learning_curve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
