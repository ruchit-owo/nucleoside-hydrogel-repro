"""
A generic leak-free nested-CV evaluator, used across representations and
classifiers in Phase 3.

Everything data-dependent - feature selection, scaling, classifier
hyperparameters - lives inside an sklearn Pipeline that is refit within each
outer training fold via GridSearchCV. The outer folds therefore never influence
selection or fitting, so the reported scores are honest by construction. This is
the multi-representation analogue of nhgpm.honest (which is hand-rolled and
LR-specific for the leak-ablation ladder).

Reported statistics:
  - out-of-fold pooled accuracy and AUC (predictions collected across all outer
    folds of all repeats, then scored once - avoids the fold-averaging that
    inflates apparent precision)
  - bootstrap 95% CI over molecules (not folds)
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import SelectKBest, VarianceThreshold, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, roc_auc_score
import xgboost as xgb


def _base_classifier(name: str):
    if name == "LR":
        return LogisticRegression(solver="liblinear", random_state=0, max_iter=1000)
    if name == "RF":
        return RandomForestClassifier(random_state=0, n_jobs=1)
    if name == "SVM":
        return SVC(probability=True, random_state=0)
    if name == "XGBoost":
        return xgb.XGBClassifier(random_state=0, n_jobs=1, verbosity=0,
                                 eval_metric="logloss")
    raise ValueError(name)


def _param_grid(name: str, k_values):
    grid = {"select__k": list(k_values)}
    if name == "LR":
        grid["clf__C"] = [0.03, 0.1, 0.3, 1.0, 3.0]
    elif name == "RF":
        grid["clf__n_estimators"] = [200, 500]
        grid["clf__max_depth"] = [3, 5, None]
    elif name == "SVM":
        grid["clf__C"] = [0.3, 1.0, 3.0]
        grid["clf__gamma"] = ["scale", "auto"]
    elif name == "XGBoost":
        grid["clf__n_estimators"] = [100, 300]
        grid["clf__learning_rate"] = [0.03, 0.1]
        grid["clf__max_depth"] = [2, 3]
    return grid


def _pipeline(name: str):
    return Pipeline([
        ("var", VarianceThreshold(0.0)),
        ("select", SelectKBest(score_func=f_classif, k=20)),
        ("scale", StandardScaler()),
        ("clf", _base_classifier(name)),
    ])


def nested_evaluate(X: pd.DataFrame, y, classifier: str = "LR", *,
                    k_values=(10, 20, 40), outer_splits=5, outer_repeats=10,
                    inner_splits=5, base_seed=0, bootstrap=2000) -> dict:
    """Honest nested-CV evaluation of (representation X, classifier)."""
    y = np.asarray(y)
    Xv = X.values.astype(float)
    n = len(y)
    # cap k grid at the feature count
    kv = tuple(k for k in k_values if k <= X.shape[1]) or (X.shape[1],)

    oof_pred = np.full(n * outer_repeats, np.nan)
    oof_prob = np.full(n * outer_repeats, np.nan)
    oof_true = np.full(n * outer_repeats, np.nan)
    oof_mol = np.zeros(n * outer_repeats, dtype=int)
    fold_auc = []
    ptr = 0

    for rep in range(outer_repeats):
        okf = StratifiedKFold(n_splits=outer_splits, shuffle=True,
                              random_state=base_seed + rep)
        for tr, te in okf.split(Xv, y):
            icv = StratifiedKFold(n_splits=inner_splits, shuffle=True,
                                  random_state=base_seed + 1000 + rep)
            gs = GridSearchCV(_pipeline(classifier), _param_grid(classifier, kv),
                              scoring="roc_auc", cv=icv, n_jobs=-1, refit=True)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                gs.fit(Xv[tr], y[tr])
                pred = gs.predict(Xv[te])
                prob = gs.predict_proba(Xv[te])[:, 1]
            m = len(te)
            oof_pred[ptr:ptr + m] = pred
            oof_prob[ptr:ptr + m] = prob
            oof_true[ptr:ptr + m] = y[te]
            oof_mol[ptr:ptr + m] = te
            ptr += m
            try:
                fold_auc.append(roc_auc_score(y[te], prob))
            except ValueError:
                pass

    oof_true, oof_pred, oof_prob = oof_true[:ptr], oof_pred[:ptr], oof_prob[:ptr]
    oof_mol = oof_mol[:ptr]
    acc = accuracy_score(oof_true, oof_pred)
    auc = roc_auc_score(oof_true, oof_prob)

    # Bootstrap CI over molecules: aggregate each molecule to its mean accuracy
    # across repeats, then resample molecules.
    mol_correct = np.full(n, np.nan)
    for i in range(n):
        mask = oof_mol == i
        if mask.any():
            mol_correct[i] = np.mean(oof_pred[mask] == oof_true[mask])
    valid = ~np.isnan(mol_correct)
    mc = mol_correct[valid]
    rng = np.random.default_rng(base_seed)
    boots = [np.mean(rng.choice(mc, size=len(mc), replace=True)) for _ in range(bootstrap)]
    ci = (float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5)))

    return {
        "classifier": classifier, "n_features": int(X.shape[1]),
        "acc": float(acc), "auc": float(auc),
        "acc_ci": ci, "acc_mol_mean": float(np.mean(mc)),
        "fold_auc_mean": float(np.mean(fold_auc)),
        "k_values": kv,
    }
