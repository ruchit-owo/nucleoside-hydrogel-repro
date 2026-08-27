"""
Phase 4 - how does performance change with 20, 30, 40, 50 training molecules?

For each dataset size n, draw many stratified subsamples of the 71 molecules,
run the honest pipeline (leak_k=0) and the leaky pipeline (leak_k=4) on each,
and record accuracy and AUC. This gives:

  * an honest learning curve with an error band (spread over subsamples)
  * the leaky learning curve alongside it -- leakage bias grows as n shrinks,
    so the two curves fan apart toward the left, which makes the whole Phase 2
    argument legible in one picture
  * a power-law fit to the honest curve, extrapolated to estimate how many
    labelled molecules would be needed for 80% / 90% accuracy

Both pipelines use a fixed C (no inner tuning) so the curves are comparable and
the run is fast; the leak comparison, not absolute tuning, is the point (A-11).
Writes results/tables/learning_curve.csv and results/metrics/phase4_fit.json.
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from sklearn.model_selection import StratifiedShuffleSplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nhgpm import data, honest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
(OUT_T := ROOT / "results" / "tables").mkdir(parents=True, exist_ok=True)
(OUT_M := ROOT / "results" / "metrics").mkdir(parents=True, exist_ok=True)

SIZES = [20, 30, 40, 50, 60, 71]
N_SUB = 25            # stratified subsamples per size
FIXED_C = 0.03
SEED = 20260828


def subsample_indices(y, n, seed):
    """A stratified subsample of size n (indices into the full 71)."""
    if n >= len(y):
        return np.arange(len(y))
    sss = StratifiedShuffleSplit(n_splits=1, train_size=n, random_state=seed)
    idx, _ = next(sss.split(np.zeros(len(y)), y))
    return idx


def main() -> int:
    t0 = time.time()
    y = data.load_labels()
    X = data.load_feature_sets()["4175"]
    yv = y.values
    baseline = max(y.mean(), 1 - y.mean())
    rng = np.random.default_rng(SEED)

    rows = []
    for n in SIZES:
        # Always N_SUB draws. For n>=71 every draw is the full set, but base_seed
        # d still varies the CV splits, giving a spread at the right-hand point.
        for d in range(N_SUB):
            seed = int(rng.integers(0, 1_000_000))
            idx = subsample_indices(yv, n, seed)
            Xs, ys = X.iloc[idx], yv[idx]
            for leak_k, tag in [(0, "honest"), (4, "leaky")]:
                r = honest.nested_cv(Xs, ys, leak_k=leak_k, outer_repeats=1,
                                     tune=False, fixed_C=FIXED_C, base_seed=d)
                rows.append({"n": n, "draw": d, "pipeline": tag,
                             "acc": r["acc_mean"], "auc": r["auc_mean"]})
        # progress line
        sub = pd.DataFrame(rows)
        cur = sub[(sub.n == n)]
        h = cur[cur.pipeline == "honest"]; l = cur[cur.pipeline == "leaky"]
        print(f"  n={n:3d}: honest acc {h.acc.mean():.3f}±{h.acc.std():.3f} auc {h.auc.mean():.3f} | "
              f"leaky acc {l.acc.mean():.3f} auc {l.auc.mean():.3f}  ({time.time()-t0:.0f}s)", flush=True)
        pd.DataFrame(rows).to_csv(OUT_T / "learning_curve.csv", index=False)

    df = pd.DataFrame(rows)

    # aggregate
    agg = (df.groupby(["n", "pipeline"])
             .agg(acc_mean=("acc", "mean"), acc_std=("acc", "std"),
                  auc_mean=("auc", "mean"), auc_std=("auc", "std"))
             .reset_index())
    agg.to_csv(OUT_T / "learning_curve_agg.csv", index=False)

    # power-law fit to the honest accuracy curve: acc(n) = a - b * n^(-c)
    hon = agg[agg.pipeline == "honest"].sort_values("n")
    xs, ys_ = hon["n"].values.astype(float), hon["acc_mean"].values

    def model(n, a, b, c):
        return a - b * np.power(n, -c)

    fit = {"baseline": baseline, "honest_acc_at_71": float(hon[hon.n == 71]["acc_mean"].iloc[0])}
    try:
        popt, _ = curve_fit(model, xs, ys_, p0=[0.75, 1.0, 0.5],
                            bounds=([0.5, 0, 0], [1.0, 50, 3]), maxfev=20000)
        a, b, c = popt
        fit["params"] = {"a_asymptote": float(a), "b": float(b), "c": float(c)}

        def n_for(target):
            if target >= a:
                return None
            return float(np.power(b / (a - target), 1.0 / c))
        fit["asymptotic_accuracy"] = float(a)
        fit["n_for_0.80"] = n_for(0.80)
        fit["n_for_0.90"] = n_for(0.90)
    except Exception as e:
        fit["fit_error"] = str(e)

    (OUT_M / "phase4_fit.json").write_text(json.dumps(fit, indent=2))

    print("\n" + "=" * 64)
    print("LEARNING CURVE (honest)")
    print("=" * 64)
    for _, r in hon.iterrows():
        print(f"  n={int(r['n']):3d}  acc {r['acc_mean']:.3f} ± {r['acc_std']:.3f}   auc {r['auc_mean']:.3f}")
    if "params" in fit:
        a = fit["asymptotic_accuracy"]
        print(f"\npower-law fit: acc(n) = {a:.3f} - {fit['params']['b']:.2f}·n^(-{fit['params']['c']:.2f})")
        print(f"  asymptotic accuracy ceiling: {a:.3f}")
        for tgt in ("n_for_0.80", "n_for_0.90"):
            v = fit.get(tgt)
            print(f"  molecules needed for {tgt.split('_')[-1]}: "
                  + ("unreachable (ceiling below target)" if v is None else f"{v:.0f}"))
    print(f"\nruntime {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
