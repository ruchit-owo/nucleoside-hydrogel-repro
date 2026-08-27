"""
Phase 2b - label-permutation null for the honest and leaky pipelines.

Shuffle the labels many times and run each pipeline end-to-end. Two things come
out of this:

  1. A real p-value for the honest model: P(null accuracy >= observed).
  2. A direct measurement of the leak's bias *under the null*. With shuffled
     labels there is by construction no signal, so an honest pipeline's null
     centres on the majority-class baseline. A leaky pipeline's null centres
     ABOVE baseline -- that displacement is the leakage bias, measured with no
     appeal to the real labels at all.

Everything runs under one lean protocol (single 5-fold, fixed C, no inner
tuning) so the observed statistic and the null are directly comparable, and so
1000 permutations are tractable. Writes results/metrics/phase2_permutation.json
and the raw null arrays to results/metrics/phase2_null_*.npy.
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nhgpm import data, honest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
(OUT_M := ROOT / "results" / "metrics").mkdir(parents=True, exist_ok=True)

N_PERM = 1000
SEED = 20260827


def run_once(X, y):
    """Lean single-pass evaluation of both pipelines. Returns dict of scalars."""
    h = honest.nested_cv(X, y, leak_k=0, outer_repeats=1, tune=False)
    l = honest.nested_cv(X, y, leak_k=4, outer_repeats=1, tune=False)
    return (h["acc_mean"], h["auc_mean"], l["acc_mean"], l["auc_mean"])


def main() -> int:
    t0 = time.time()
    y = data.load_labels().values
    X = data.load_feature_sets()["4175"]
    baseline = max(y.mean(), 1 - y.mean())

    obs = run_once(X, y)
    print(f"observed (lean protocol):  honest acc={obs[0]:.3f} auc={obs[1]:.3f} | "
          f"leaky acc={obs[2]:.3f} auc={obs[3]:.3f}")
    print(f"baseline={baseline:.3f}   running {N_PERM} permutations...\n")

    rng = np.random.default_rng(SEED)
    null = np.full((N_PERM, 4), np.nan)
    for i in range(N_PERM):
        yp = rng.permutation(y)
        null[i] = run_once(X, yp)
        if (i + 1) % 50 == 0:
            el = time.time() - t0
            print(f"  {i+1:4d}/{N_PERM}  ({el:.0f}s, {el/(i+1):.2f}s/perm)  "
                  f"honest-null acc so far mean={np.nanmean(null[:i+1,0]):.3f}  "
                  f"leaky-null acc mean={np.nanmean(null[:i+1,2]):.3f}", flush=True)

    labels = ["honest_acc", "honest_auc", "leaky_acc", "leaky_auc"]
    out = {"n_perm": N_PERM, "baseline_acc": float(baseline),
           "observed": dict(zip(labels, [float(o) for o in obs]))}
    for j, lab in enumerate(labels):
        col = null[:, j]
        p = (1 + int((col >= obs[j]).sum())) / (1 + N_PERM)
        out[lab] = {
            "observed": float(obs[j]),
            "null_mean": float(np.nanmean(col)),
            "null_std": float(np.nanstd(col)),
            "null_q95": float(np.nanpercentile(col, 95)),
            "p_value": p,
        }
    # The key derived quantity: how far the leaky null sits above the honest null.
    out["leak_bias_under_null_acc"] = float(np.nanmean(null[:, 2]) - np.nanmean(null[:, 0]))

    np.save(OUT_M / "phase2_null_acc.npy", null[:, [0, 2]])
    np.save(OUT_M / "phase2_null_auc.npy", null[:, [1, 3]])
    (OUT_M / "phase2_permutation.json").write_text(json.dumps(out, indent=2))

    print("\n" + "=" * 68)
    print("PERMUTATION NULL")
    print("=" * 68)
    for lab in labels:
        d = out[lab]
        print(f"  {lab:12s} obs={d['observed']:.3f}  null={d['null_mean']:.3f}"
              f"±{d['null_std']:.3f}  q95={d['null_q95']:.3f}  p={d['p_value']:.4f}")
    print("-" * 68)
    print(f"leak bias under the null (leaky_acc - honest_acc null means): "
          f"{out['leak_bias_under_null_acc']:+.3f}")
    print(f"honest null accuracy mean {out['honest_acc']['null_mean']:.3f} vs baseline {baseline:.3f}")
    print(f"\nruntime {time.time()-t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
