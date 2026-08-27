"""
Phase 1 - faithful reproduction of Table 1 (and the RFE feature counts).

For each of the four algorithms and four feature sets, evaluate under the
authors' leaky protocol and compare to the published Table 1.

Hyperparameter policy, matching the upstream Step 2 notebook:
  - feature sets '4175' and '144'  -> library-default estimators
  - feature sets '40' and 'REF'    -> Optuna-tuned estimators (tuned on the
    40-descriptor matrix, seeds DT=0/LR=1/RF=0/XGB=0)
The 'REF' set is the per-algorithm RFECV selection from the 40-descriptor matrix.

Writes results/tables/table1_reproduction.csv and prints a side-by-side diff.
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nhgpm import data, faithful  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT_T = ROOT / "results" / "tables"
OUT_M = ROOT / "results" / "metrics"
OUT_T.mkdir(parents=True, exist_ok=True)
OUT_M.mkdir(parents=True, exist_ok=True)

# Published Table 1 (accuracy, AUC) and the RFE feature counts from its footnote.
PAPER = {
    ("DT", "4175"): (0.65, 0.65), ("LR", "4175"): (0.65, 0.67),
    ("RF", "4175"): (0.63, 0.72), ("XGBoost", "4175"): (0.63, 0.69),
    ("DT", "144"): (0.64, 0.64), ("LR", "144"): (0.68, 0.80),
    ("RF", "144"): (0.67, 0.75), ("XGBoost", "144"): (0.64, 0.72),
    ("DT", "40"): (0.66, 0.69), ("LR", "40"): (0.70, 0.81),
    ("RF", "40"): (0.67, 0.74), ("XGBoost", "40"): (0.65, 0.75),
    ("DT", "REF"): (0.59, 0.63), ("LR", "REF"): (0.71, 0.84),
    ("RF", "REF"): (0.67, 0.75), ("XGBoost", "REF"): (0.70, 0.79),
}
PAPER_RFE_N = {"LR": 24, "XGBoost": 16, "DT": 30, "RF": 37}
ALGOS = ["DT", "LR", "RF", "XGBoost"]


def main() -> int:
    t0 = time.time()
    y = data.load_labels()
    fs = data.load_feature_sets()
    X40 = fs["40"]
    print(f"labels: {y.sum()} gel / {(1 - y).sum()} no-gel   baseline acc = {max(y.mean(), 1 - y.mean()):.4f}\n")

    rows = []
    rfe_counts = {}
    tuned_cache = {}

    for algo in ALGOS:
        print(f"=== {algo} ===")
        # Tune once on the 40-descriptor matrix (used for '40' and 'REF').
        print("  tuning (100 Optuna trials)...", end="", flush=True)
        tuned, best = faithful.TUNERS[algo](X40.values, y.values)
        tuned_cache[algo] = tuned
        print(f" best CV acc during search = {best:.4f}")

        # RFE selection on the 40 set with the tuned estimator.
        ref_cols = faithful.rfe_select(tuned, X40, y.values)
        rfe_counts[algo] = len(ref_cols)
        print(f"  RFE selected {len(ref_cols)} descriptors (paper: {PAPER_RFE_N[algo]})")

        for feat in ["4175", "144", "40", "REF"]:
            if feat == "REF":
                X, clf = X40[ref_cols], tuned
            elif feat == "40":
                X, clf = X40, tuned
            else:
                X, clf = fs[feat], faithful.DEFAULTS[algo]()
            r = faithful.evaluate(clf, X.values, y.values)
            p_acc, p_auc = PAPER[(algo, feat)]
            rows.append({
                "algorithm": algo, "features": feat, "n_features": X.shape[1],
                "acc": round(r["accuracy"], 3), "acc_paper": p_acc,
                "acc_delta": round(r["accuracy"] - p_acc, 3),
                "auc": round(r["roc_auc"], 3), "auc_paper": p_auc,
                "auc_delta": round(r["roc_auc"] - p_auc, 3),
                "f1": round(r["f1"], 3), "recall": round(r["recall"], 3),
                "precision": round(r["precision"], 3),
                "acc_sem": round(r["accuracy_sem"], 3),
            })
        print()

    df = pd.DataFrame(rows)
    df.to_csv(OUT_T / "table1_reproduction.csv", index=False)

    # Report
    print("=" * 92)
    print("TABLE 1 REPRODUCTION  (acc / AUC : ours vs paper)")
    print("=" * 92)
    print(f"{'algo':8s} {'feat':5s} {'n':>4s}   {'acc':>5s} {'paper':>5s} {'d':>6s}   {'auc':>5s} {'paper':>5s} {'d':>6s}")
    print("-" * 92)
    for _, r in df.iterrows():
        fa = "  " if abs(r["acc_delta"]) <= 0.02 else " *"
        fu = "  " if abs(r["auc_delta"]) <= 0.03 else " *"
        print(f"{r['algorithm']:8s} {r['features']:5s} {r['n_features']:4d}   "
              f"{r['acc']:.3f} {r['acc_paper']:.2f} {r['acc_delta']:+.3f}{fa}   "
              f"{r['auc']:.3f} {r['auc_paper']:.2f} {r['auc_delta']:+.3f}{fu}")

    mad_acc = df["acc_delta"].abs().mean()
    mad_auc = df["auc_delta"].abs().mean()
    within_acc = (df["acc_delta"].abs() <= 0.02).mean()
    within_auc = (df["auc_delta"].abs() <= 0.03).mean()
    opt = df[(df["algorithm"] == "LR") & (df["features"] == "REF")].iloc[0]

    print("-" * 92)
    print(f"mean |Δacc| = {mad_acc:.3f}   ({within_acc:.0%} of cells within 0.02 of paper)")
    print(f"mean |Δauc| = {mad_auc:.3f}   ({within_auc:.0%} of cells within 0.03 of paper)")
    print(f"\nOptimal model (LR + REF): acc {opt['acc']:.3f} (paper 0.71), "
          f"AUC {opt['auc']:.3f} (paper 0.84), n_feat {opt['n_features']} (paper 24)")

    summary = {
        "mad_acc": mad_acc, "mad_auc": mad_auc,
        "frac_acc_within_0.02": within_acc, "frac_auc_within_0.03": within_auc,
        "rfe_counts": rfe_counts, "rfe_counts_paper": PAPER_RFE_N,
        "optimal_lr_ref": {"acc": float(opt["acc"]), "auc": float(opt["auc"]),
                           "n_features": int(opt["n_features"])},
        "runtime_s": round(time.time() - t0, 1),
    }
    (OUT_M / "table1_reproduction_summary.json").write_text(json.dumps(summary, indent=2))
    print(f"\nwrote results/tables/table1_reproduction.csv  ({time.time() - t0:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
