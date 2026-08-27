"""Phase 5 figures: the key external experiment, risk-coverage, reliability."""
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

GOOD, FLAG, MUTE, INK, ACC = "#2F6B4F", "#9B3B32", "#8892A0", "#15191F", "#2B4C6F"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#444",
                     "axes.spines.top": False, "axes.spines.right": False})


def main() -> int:
    ext = pd.read_csv(T / "external_uncertainty.csv")
    key = json.loads((M / "phase5_key.json").read_text())
    rc = pd.read_csv(T / "phase5_riskcov.csv")
    internal = json.loads((M / "phase5_internal.json").read_text())

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4))

    # --- Panel A: predicted prob vs novelty, errors highlighted (THE key panel) ---
    ax = axes[0]
    ok = ext[~ext["is_error"]]; err = ext[ext["is_error"]]
    ax.scatter(ok["p_gel_model"], ok["novelty"], s=48, color=ACC, alpha=0.7,
               edgecolor="white", label=f"correct ({len(ok)})", zorder=3)
    ax.scatter(err["p_gel_model"], err["novelty"], s=120, color=FLAG, marker="D",
               edgecolor="white", label=f"model error ({len(err)})", zorder=4)
    for _, r in err.iterrows():
        ax.annotate(r["name"], (r["p_gel_model"], r["novelty"]),
                    textcoords="offset points", xytext=(6, 4), fontsize=8, color=FLAG)
    ax.axvline(0.5, ls="--", lw=1, color=MUTE)
    ax.set_xlabel("model P(gelator)")
    ax.set_ylabel("structural novelty  (1 − max Tanimoto to train)")
    auroc = key["signals"]["novelty"]["auroc_error_detection"]
    ax.set_title(f"Errors are novel, not un-confident\nnovelty AUROC {auroc:.2f} · confidence "
                 f"{key['signals']['confidence']['auroc_error_detection']:.2f}", fontsize=10, loc="left")
    ax.legend(frameon=False, loc="lower left", fontsize=8.5)

    # --- Panel B: risk-coverage (internal selective prediction) ---
    ax = axes[1]
    ax.plot(rc["coverage"], rc["risk_confidence"], color=GOOD, lw=2, label="abstain by confidence")
    ax.plot(rc["coverage"], rc["risk_hybrid"], color=FLAG, lw=1.5, ls="--", label="+ novelty")
    ax.set_xlabel("coverage (fraction predicted)")
    ax.set_ylabel("risk (error rate)")
    ax.set_title(f"Selective prediction (in-distribution)\nabstain 40%: acc "
                 f"{internal['acc_full']:.2f}→{internal['acc_keep_top60pct_confidence']:.2f}",
                 fontsize=10, loc="left")
    ax.legend(frameon=False, loc="upper left", fontsize=8.5)

    # --- Panel C: reliability ---
    ax = axes[2]
    rel = pd.read_csv(T / "phase5_reliability.csv").dropna()
    ax.plot([0, 1], [0, 1], ls="--", color=MUTE, lw=1)
    ax.plot(rel["confidence"], rel["accuracy"], "-o", color=ACC, zorder=3)
    for _, r in rel.iterrows():
        ax.annotate(f"n={int(r['count'])}", (r["confidence"], r["accuracy"]),
                    textcoords="offset points", xytext=(4, -9), fontsize=7.5, color=MUTE)
    ax.set_xlabel("predicted P(gelator)")
    ax.set_ylabel("observed fraction gelator")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.set_title(f"Calibration (honest OOF)\nBrier {internal['brier']:.2f} · ECE {internal['ece']:.2f}",
                 fontsize=10, loc="left")

    fig.tight_layout()
    for e in ("pdf", "png"):
        fig.savefig(F / f"fig_uncertainty.{e}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote fig_uncertainty")
    return 0


if __name__ == "__main__":
    sys.exit(main())
