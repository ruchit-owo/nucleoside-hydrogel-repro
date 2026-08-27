"""
Phase 3, Q3 - do molecular fingerprints outperform the original descriptors?

Every representation is evaluated from its RAW feature set (all descriptors /
all bits), with feature selection, scaling and classifier hyperparameters chosen
inside each outer training fold (nhgpm.evaluate.nested_evaluate). This is the
key to a fair comparison: feeding the paper's already-selected 40 alvaDesc
descriptors would smuggle its label leak into the baseline, so alvaDesc enters
here as the full 4175-column matrix, exactly like every other representation.

Grid: 8 representations x 4 classifiers. Results are written incrementally to
results/tables/representation_grid.csv so a long run can be resumed / inspected.
"""
from __future__ import annotations
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nhgpm import data, evaluate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REPS_DIR = ROOT / "data" / "processed" / "representations"
OUT = ROOT / "results" / "tables" / "representation_grid.csv"
OUT.parent.mkdir(parents=True, exist_ok=True)

CLASSIFIERS = ["LR", "RF", "SVM", "XGBoost"]
REP_ORDER = ["alvaDesc4175", "mordred", "rdkit2d",
             "ecfp4", "ecfp6", "atompair", "rdkitfp", "maccs"]


def load_representations() -> dict[str, pd.DataFrame]:
    y_index = data.load_labels().index
    reps = {"alvaDesc4175": data.load_feature_sets()["4175"]}
    for name in REP_ORDER:
        if name == "alvaDesc4175":
            continue
        df = pd.read_csv(REPS_DIR / f"{name}.csv", index_col=0)
        reps[name] = df.loc[y_index]
    return reps


def main() -> int:
    y = data.load_labels()
    reps = load_representations()
    baseline = max(y.mean(), 1 - y.mean())

    # resume support
    done = set()
    if OUT.exists():
        prev = pd.read_csv(OUT)
        done = set(zip(prev["representation"], prev["classifier"]))
        rows = prev.to_dict("records")
    else:
        rows = []

    print(f"baseline acc = {baseline:.3f}   |   {len(reps)} reps x {len(CLASSIFIERS)} clf")
    t0 = time.time()
    for rep_name in REP_ORDER:
        X = reps[rep_name]
        for clf in CLASSIFIERS:
            if (rep_name, clf) in done:
                continue
            tc = time.time()
            r = evaluate.nested_evaluate(
                X, y.values, clf, k_values=(10, 20, 40, 80),
                outer_repeats=10, bootstrap=2000, base_seed=0)
            rows.append({
                "representation": rep_name, "classifier": clf,
                "n_raw_features": X.shape[1],
                "acc": round(r["acc"], 4), "auc": round(r["auc"], 4),
                "acc_ci_lo": round(r["acc_ci"][0], 4), "acc_ci_hi": round(r["acc_ci"][1], 4),
                "fold_auc_mean": round(r["fold_auc_mean"], 4),
                "runtime_s": round(time.time() - tc, 1),
            })
            pd.DataFrame(rows).to_csv(OUT, index=False)
            print(f"  {rep_name:13s} {clf:8s} acc={r['acc']:.3f} auc={r['auc']:.3f} "
                  f"ci=[{r['acc_ci'][0]:.3f},{r['acc_ci'][1]:.3f}]  ({time.time()-tc:.0f}s)")

    df = pd.DataFrame(rows)
    print(f"\ntotal {time.time()-t0:.0f}s")
    print("\nbest per representation (by AUC):")
    for rep_name in REP_ORDER:
        sub = df[df["representation"] == rep_name].sort_values("auc", ascending=False)
        if len(sub):
            b = sub.iloc[0]
            print(f"  {rep_name:13s} {b['classifier']:8s} auc={b['auc']:.3f} acc={b['acc']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
