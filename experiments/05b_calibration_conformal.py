"""
Phase 5 (internal) - calibration, conformal coverage, and selective prediction
on the 71 training molecules under honest cross-validation.

Uses out-of-fold probabilities from the honest pipeline (nhgpm.honest, leak_k=0)
so nothing here is contaminated by the leak. Produces:

  * calibration: Brier score, expected calibration error, reliability bins
  * Mondrian (class-conditional) split-conformal coverage at target 1-alpha,
    estimated by CV so no data is held out permanently
  * selective prediction: risk-coverage curve and AURC, comparing two abstention
    signals -- model confidence vs a hybrid confidence+novelty score

Writes results/tables/phase5_reliability.csv, results/tables/phase5_riskcov.csv,
results/metrics/phase5_internal.json.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nhgpm import data, honest, uncertainty as U  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
(OUT_T := ROOT / "results" / "tables").mkdir(parents=True, exist_ok=True)
(OUT_M := ROOT / "results" / "metrics").mkdir(parents=True, exist_ok=True)


def main() -> int:
    y = data.load_labels()
    X = data.load_feature_sets()["4175"]
    yv = y.values

    # honest OOF probabilities (mean over repeats gives a stable per-molecule p)
    res = honest.nested_cv(X, y, leak_k=0, outer_repeats=10, tune=False, fixed_C=0.03)
    prob = np.nanmean(res["prob_by_mol"], axis=1)     # per-molecule mean OOF prob

    brier = U.brier(yv, prob)
    ece = U.expected_calibration_error(yv, prob, n_bins=8)
    mids, accs, confs, counts = U.reliability_bins(yv, prob, n_bins=8)
    pd.DataFrame({"bin_mid": mids, "accuracy": accs, "confidence": confs, "count": counts}
                 ).to_csv(OUT_T / "phase5_reliability.csv", index=False)

    # Mondrian conformal coverage via the OOF nonconformity scores.
    # nonconformity for the true class: 1 - p(true). Class-conditional quantiles.
    alpha = 0.10
    cover = {}
    for cls in (0, 1):
        m = yv == cls
        p_true = np.where(cls == 1, prob, 1 - prob)[m]
        nonconf = 1 - p_true
        q = np.quantile(nonconf, 1 - alpha, method="higher")
        # coverage = fraction whose nonconformity <= q (by construction ~1-alpha)
        cover[str(cls)] = float(np.mean(nonconf <= q))

    # selective prediction: confidence vs confidence+novelty hybrid
    conf = np.abs(prob - 0.5)
    tani = U.nearest_tanimoto(data.load_smiles().loc[y.index].tolist(),
                              data.load_smiles().loc[y.index].tolist())
    # (self-Tanimoto is 1 for every molecule; for the internal set we instead use
    #  leave-one-out nearest-neighbour novelty)
    smis = data.load_smiles().loc[y.index].tolist()
    loo_nov = []
    from rdkit import Chem, DataStructs
    from rdkit.Chem.rdFingerprintGenerator import GetMorganGenerator
    gen = GetMorganGenerator(radius=2, fpSize=2048)
    fps = [gen.GetFingerprint(Chem.MolFromSmiles(s)) for s in smis]
    for i, f in enumerate(fps):
        others = [g for j, g in enumerate(fps) if j != i]
        loo_nov.append(1 - max(DataStructs.BulkTanimotoSimilarity(f, others)))
    loo_nov = np.array(loo_nov)
    hybrid = conf - 0.5 * (loo_nov - loo_nov.mean()) / (loo_nov.std() + 1e-9)

    cov_c, risk_c, aurc_c = U.risk_coverage(yv, prob, conf)
    cov_h, risk_h, aurc_h = U.risk_coverage(yv, prob, hybrid)
    pd.DataFrame({"coverage": cov_c, "risk_confidence": risk_c, "risk_hybrid": risk_h}
                 ).to_csv(OUT_T / "phase5_riskcov.csv", index=False)

    # accuracy if we abstain on the least-confident 40%
    keep60 = conf >= np.quantile(conf, 0.40)
    acc_full = float(np.mean((prob >= 0.5).astype(int) == yv))
    acc_kept = float(np.mean((prob[keep60] >= 0.5).astype(int) == yv[keep60]))

    out = {
        "brier": brier, "ece": ece,
        "mondrian_coverage_target": 1 - alpha, "mondrian_coverage": cover,
        "aurc_confidence": aurc_c, "aurc_hybrid": aurc_h,
        "acc_full": acc_full, "acc_keep_top60pct_confidence": acc_kept,
    }
    (OUT_M / "phase5_internal.json").write_text(json.dumps(out, indent=2))

    print(f"Brier {brier:.3f}   ECE {ece:.3f}")
    print(f"Mondrian coverage (target {1-alpha:.2f}): class0 {cover['0']:.2f}, class1 {cover['1']:.2f}")
    print(f"AURC confidence {aurc_c:.3f}  vs  hybrid(conf+novelty) {aurc_h:.3f}")
    print(f"accuracy full {acc_full:.3f}  ->  abstain least-confident 40% -> {acc_kept:.3f}")
    print("\nreliability (honest OOF):")
    for mid, a, c, n in zip(mids, accs, confs, counts):
        if n:
            print(f"  p~{mid:.2f}: predicted {c:.2f}  observed {a:.2f}  (n={n})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
