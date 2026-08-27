"""
Phase 3, Q2(b) - how sensitive is honest performance to the feature-selection
method?

Holding the representation (alvaDesc 4175) and classifier (logistic regression)
fixed, we swap the selector and measure honest nested-CV performance. Every
selector is fit inside the outer training fold. If accuracy/AUC barely move
across very different selectors, the choice of selection method is not where the
signal lives; if the paper's univariate filter is markedly worse than, say,
L1 selection, that is itself a finding.

Selectors compared (all inside-fold):
  rank-sum(f)   : SelectKBest by ANOVA F (the honest analogue of the paper's filter)
  mutual-info   : SelectKBest by mutual information
  lasso         : L1-logistic selection (SelectFromModel)
  elasticnet    : L1/L2 saga selection
  none          : no selection (all 4175, L2 regularised LR only)
  variance      : top-k by variance (unsupervised control)
"""
from __future__ import annotations
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_selection import (SelectFromModel, SelectKBest, f_classif,
                                       mutual_info_classif, VarianceThreshold)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nhgpm import data  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT_T = ROOT / "results" / "tables"
OUT_M = ROOT / "results" / "metrics"


def make_pipeline(selector: str, k: int = 24) -> Pipeline:
    lr = LogisticRegression(C=0.1, solver="liblinear", random_state=0, max_iter=1000)
    steps = [("var", VarianceThreshold(0.0)), ("scale", StandardScaler())]
    if selector == "rank-sum(f)":
        steps.append(("sel", SelectKBest(f_classif, k=k)))
    elif selector == "mutual-info":
        steps.append(("sel", SelectKBest(
            lambda X, y: mutual_info_classif(X, y, random_state=0), k=k)))
    elif selector == "lasso":
        steps.append(("sel", SelectFromModel(
            LogisticRegression(C=0.5, penalty="l1", solver="liblinear",
                               random_state=0, max_iter=2000), max_features=k)))
    elif selector == "elasticnet":
        steps.append(("sel", SelectFromModel(
            LogisticRegression(C=0.5, penalty="elasticnet", l1_ratio=0.5,
                               solver="saga", random_state=0, max_iter=3000),
            max_features=k)))
    elif selector == "variance":
        steps.append(("sel", SelectKBest(lambda X, y: np.var(X, axis=0), k=k)))
    elif selector == "none":
        pass
    steps.append(("clf", lr))
    return Pipeline(steps)


def honest_eval(pipe, X, y, repeats=10, splits=5, seed=0):
    y = np.asarray(y); Xv = X.values.astype(float)
    trues, preds, probs = [], [], []
    fold_auc = []
    for rep in range(repeats):
        kf = StratifiedKFold(n_splits=splits, shuffle=True, random_state=seed + rep)
        for tr, te in kf.split(Xv, y):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                pipe.fit(Xv[tr], y[tr])
                pr = pipe.predict(Xv[te])
                pb = pipe.predict_proba(Xv[te])[:, 1]
            trues.append(y[te]); preds.append(pr); probs.append(pb)
            try:
                fold_auc.append(roc_auc_score(y[te], pb))
            except ValueError:
                pass
    t = np.concatenate(trues); p = np.concatenate(preds); q = np.concatenate(probs)
    return accuracy_score(t, p), roc_auc_score(t, q), float(np.mean(fold_auc))


def main() -> int:
    y = data.load_labels()
    X = data.load_feature_sets()["4175"]
    selectors = ["rank-sum(f)", "mutual-info", "lasso", "elasticnet", "variance", "none"]
    rows = []
    print(f"{'selector':14s} {'acc':>6s} {'auc':>6s} {'fold_auc':>9s}")
    print("-" * 40)
    for s in selectors:
        pipe = make_pipeline(s, k=24)
        acc, auc, fauc = honest_eval(pipe, X, y.values)
        rows.append({"selector": s, "acc": round(acc, 4), "auc": round(auc, 4),
                     "fold_auc_mean": round(fauc, 4)})
        print(f"{s:14s} {acc:6.3f} {auc:6.3f} {fauc:9.3f}")

    df = pd.DataFrame(rows)
    OUT_T.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_T / "selector_sensitivity.csv", index=False)
    spread_acc = df["acc"].max() - df["acc"].min()
    spread_auc = df["auc"].max() - df["auc"].min()
    print("-" * 40)
    print(f"spread across selectors: acc {spread_acc:.3f}, auc {spread_auc:.3f}")
    import json
    json.dump({"spread_acc": float(spread_acc), "spread_auc": float(spread_auc),
               "rows": rows}, open(OUT_M / "selector_sensitivity.json", "w"), indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
