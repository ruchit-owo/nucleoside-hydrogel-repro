"""
Phase 2a - leak-ablation ladder and honest confidence intervals.

Runs the pipeline at each rung of the cumulative leak ladder (leak_k = 0..4)
under nested cross-validation with inner C-tuning, plus the winner's-curse rung
(M-02). Reports:

  * accuracy and AUC at each rung, and the increment each leak buys
  * the honest point estimate with a Wilson binomial interval and a
    molecule-level bootstrap interval -- the contrast to the paper's
    SEM-across-correlated-folds CI (BUGS M-03)

Writes results/tables/leak_ladder.csv and results/metrics/phase2_ci.json.
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nhgpm import data, honest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
(OUT_T := ROOT / "results" / "tables").mkdir(parents=True, exist_ok=True)
(OUT_M := ROOT / "results" / "metrics").mkdir(parents=True, exist_ok=True)

RUNG_LABEL = {
    0: "honest (nested CV, no leak)",
    1: "+ leaked univariate filter",
    2: "+ leaked scaler",
    3: "+ leaked de-correlation",
    4: "+ leaked RFE identities (= paper protocol)",
}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d


def molecule_level_correct(res: dict):
    """Per-molecule fraction-correct across repeats, then a 0/1 majority vote.

    Each molecule is predicted once per repeat; we average those predictions to
    a mean probability of a correct call, then threshold at 0.5 for a single
    binary outcome per molecule. Returns a length-71 array of {0,1}.
    """
    pred = res["pred_by_mol"]          # (n_mol, repeats)
    y = res["y"][:, None]
    correct = (pred == y).astype(float)
    frac_correct = np.nanmean(correct, axis=1)     # per molecule
    return (frac_correct >= 0.5).astype(float), frac_correct


def bootstrap_ci(correct_by_mol: np.ndarray, n_boot: int = 2000, seed: int = 0):
    rng = np.random.default_rng(seed)
    n = len(correct_by_mol)
    means = [correct_by_mol[rng.integers(0, n, n)].mean() for _ in range(n_boot)]
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def main() -> int:
    t0 = time.time()
    y = data.load_labels()
    X = data.load_feature_sets()["4175"]
    n = len(y)
    baseline = max(y.mean(), 1 - y.mean())
    print(f"n={n}  baseline acc={baseline:.4f}\n")

    rows = []
    honest_res = None
    for k in range(5):
        t = time.time()
        r = honest.nested_cv(X, y, leak_k=k, outer_repeats=10, tune=True)
        if k == 0:
            honest_res = r
        rows.append({"rung": k, "label": RUNG_LABEL[k],
                     "acc": round(r["acc_mean"], 4), "acc_sem_folds": round(r["acc_sem"], 4),
                     "auc": round(r["auc_mean"], 4)})
        print(f"  leak_k={k}: acc={r['acc_mean']:.4f}  auc={r['auc_mean']:.4f}  "
              f"({time.time()-t:.0f}s)  {RUNG_LABEL[k]}")

    # winner's-curse rung (M-02): tune C on the reported CV and report its max.
    t = time.time()
    wc = honest.winners_curse_score(X, y, splits=5, repeats=10)
    rows.append({"rung": 5, "label": "+ winner's curse (tuned == reported CV) = full paper",
                 "acc": round(wc, 4), "acc_sem_folds": None, "auc": None})
    print(f"  winner's curse: acc={wc:.4f}  ({time.time()-t:.0f}s)")

    df = pd.DataFrame(rows)
    df["increment"] = df["acc"].diff().round(4)
    df.to_csv(OUT_T / "leak_ladder.csv", index=False)

    # --- honest confidence intervals (molecule-level, n=71) ---
    correct, frac_correct = molecule_level_correct(honest_res)
    acc_h = float(honest_res["acc_mean"])       # mean over folds (headline)
    acc_mol = float(correct.mean())             # molecule-majority accuracy
    k_correct = int(correct.sum())
    wl, wu = wilson(k_correct, n)
    bl, bu = bootstrap_ci(correct)              # bootstrap over 71 molecules

    total_leak = df.loc[df.rung == 4, "acc"].iloc[0] - df.loc[df.rung == 0, "acc"].iloc[0]
    wc_gap = wc - df.loc[df.rung == 0, "acc"].iloc[0]

    print("\n" + "=" * 72)
    print("LEAK LADDER")
    print("=" * 72)
    for _, r in df.iterrows():
        inc = "" if pd.isna(r["increment"]) else f"  ({r['increment']:+.3f})"
        print(f"  rung {int(r['rung'])}: acc {r['acc']:.3f}{inc:>10s}   {r['label']}")
    print("-" * 72)
    print(f"total leak (rung0 -> rung4): {total_leak:+.3f} accuracy points")
    print(f"honest -> full paper protocol: {wc_gap:+.3f} points")
    print(f"\nHONEST POINT ESTIMATE: acc = {acc_h:.3f} (mean over folds)   "
          f"/ {acc_mol:.3f} (molecule majority)   baseline {baseline:.3f}, paper 0.71")
    print(f"  Wilson 95% CI (n=71):   [{wl:.3f}, {wu:.3f}]")
    print(f"  bootstrap 95% CI:       [{bl:.3f}, {bu:.3f}]  (resampling 71 molecules)")
    print(f"  paper's reported CI:    [0.69, 0.73]  (SEM over 50 correlated folds)")

    summary = {
        "n": n, "baseline_acc": baseline,
        "honest_acc": acc_h, "honest_acc_molecule": acc_mol, "honest_auc": honest_res["auc_mean"],
        "wilson_ci": [wl, wu], "bootstrap_ci": [bl, bu],
        "paper_acc": 0.71, "paper_ci": [0.69, 0.73],
        "total_leak_points": float(total_leak),
        "honest_to_paper_points": float(wc_gap),
        "winners_curse_acc": wc,
        "ladder": rows,
        "runtime_s": round(time.time() - t0, 1),
    }
    (OUT_M / "phase2_ci.json").write_text(json.dumps(summary, indent=2))
    print(f"\nwrote results/tables/leak_ladder.csv  ({time.time()-t0:.0f}s total)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
