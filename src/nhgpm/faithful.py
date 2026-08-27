"""
The published (leaky) protocol, reproduced faithfully.

This deliberately reproduces the methodology of Li et al. (2024) including its
data leakage: feature selection (rank-sum, scaling, Spearman) is done once on
all 71 molecules before any cross-validation, hyperparameters are tuned by
Optuna on the full 40-descriptor matrix, RFE is fitted on the full matrix, and
performance is reported by cross_validate over the same molecules.

This module is the *control condition* for the whole project. It is not how the
model should be evaluated; it is how the paper evaluated it. The leak-free
counterpart lives in nhgpm.honest (Phase 2).
"""
from __future__ import annotations
import math
import warnings

import optuna
import pandas as pd
import xgboost as xgb
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import RFECV
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (RepeatedStratifiedKFold, cross_val_score,
                                     cross_validate)
from sklearn.tree import DecisionTreeClassifier

optuna.logging.set_verbosity(optuna.logging.WARNING)

# The three RepeatedStratifiedKFold splitters, with the exact seeds from the
# upstream Step 2 notebook (cell 5).
CV_OPTUNA = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=0)
CV_MODEL = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=0)
CV_RFECV = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=1)
SCORING = ("accuracy", "f1", "precision", "recall", "roc_auc")


def evaluate(clf, X, y, cv=CV_MODEL) -> dict:
    """Reproduce the authors' Model_results: leaky cross_validate, SEM over folds."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        s = cross_validate(clf, X, y, cv=cv, scoring=SCORING,
                           return_train_score=True, n_jobs=-1)
    out: dict[str, float] = {}
    for m in SCORING:
        t = s[f"test_{m}"]
        out[m] = t.mean()
        out[m + "_sem"] = t.std() / math.sqrt(len(t))   # authors' SEM-over-folds
    out["accuracy_train"] = s["train_accuracy"].mean()
    return out


# --- Optuna objectives, transcribed from Step 2 cells 10/21/33/44 -------------

def _tune_dt(X, y):
    def obj(t):
        m = DecisionTreeClassifier(
            max_depth=t.suggest_int("max_depth", 3, 5),
            max_features=t.suggest_int("max_features", 10, 20),
            min_samples_split=t.suggest_int("min_samples_split", 2, 25),
            random_state=1)
        return cross_val_score(m, X, y, scoring="accuracy", cv=CV_OPTUNA, n_jobs=-1).mean()
    st = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=0))
    st.optimize(obj, n_trials=100, show_progress_bar=False)
    return DecisionTreeClassifier(**st.best_params, random_state=1), st.best_value


def _tune_lr(X, y):
    def obj(t):
        # l1_ratio is still *drawn* so the TPE sampler explores the identical
        # parameter space (same seed, same trial trajectory as the original),
        # but it is NOT passed to the estimator. In the paper it was passed but
        # silently ignored under solver='liblinear' + l2 (BUGS B-01); under
        # scikit-learn 1.9 passing it forces penalty='elasticnet' and raises
        # (DEVIATIONS D-01). Omitting it reproduces the original's *effective*
        # behaviour exactly, while drawing it keeps the search trajectory faithful.
        c = t.suggest_float("logreg_c", 1e-3, 1e3, log=True)
        mi = t.suggest_int("max_iter", 100, 2000)
        _ = t.suggest_float("l1_ratio", 0.1, 1.0)  # drawn for fidelity, unused
        m = LogisticRegression(C=c, max_iter=mi, solver="liblinear", random_state=1)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return cross_val_score(m, X, y, scoring="accuracy", cv=CV_OPTUNA, n_jobs=-1).mean()
    st = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=1))
    st.optimize(obj, n_trials=100, show_progress_bar=False)
    p = st.best_params
    # Final estimator built as in cell 26: l1_ratio dropped, random_state=0.
    return LogisticRegression(C=p["logreg_c"], max_iter=p["max_iter"],
                              solver="liblinear", random_state=0), st.best_value


def _tune_rf(X, y):
    def obj(t):
        m = RandomForestClassifier(
            n_estimators=t.suggest_int("n_estimators", 100, 1000),
            max_depth=t.suggest_int("max_depth", 5, 20),
            max_features=t.suggest_int("max_features", 5, 30),
            min_impurity_decrease=t.suggest_float("min_impurity_decrease", 0.0, 5.0),
            random_state=0, n_jobs=-1)
        return cross_val_score(m, X, y, scoring="accuracy", cv=CV_OPTUNA, n_jobs=-1).mean()
    st = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=0))
    st.optimize(obj, n_trials=100, show_progress_bar=False)
    return RandomForestClassifier(**st.best_params, random_state=0, n_jobs=-1), st.best_value


def _tune_xgb(X, y):
    def obj(t):
        m = xgb.XGBClassifier(
            reg_lambda=t.suggest_float("lambda", 1e-3, 10.0, log=True),
            alpha=t.suggest_float("alpha", 1e-3, 10.0, log=True),
            colsample_bytree=t.suggest_float("colsample_bytree", 0.3, 1.0, step=0.1),
            subsample=t.suggest_float("subsample", 0.4, 1.0, step=0.1),
            learning_rate=t.suggest_float("learning_rate", 0.0001, 0.2, step=0.005),
            n_estimators=t.suggest_int("n_estimators", 50, 1000),
            random_state=1, n_jobs=-1, verbosity=0)
        return cross_val_score(m, X, y, scoring="accuracy", cv=CV_OPTUNA, n_jobs=-1).mean()
    st = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=0))
    st.optimize(obj, n_trials=100, show_progress_bar=False)
    p = st.best_params
    return xgb.XGBClassifier(
        reg_lambda=p["lambda"], alpha=p["alpha"], colsample_bytree=p["colsample_bytree"],
        subsample=p["subsample"], learning_rate=p["learning_rate"],
        n_estimators=p["n_estimators"], random_state=1, n_jobs=-1, verbosity=0), st.best_value


TUNERS = {"DT": _tune_dt, "LR": _tune_lr, "RF": _tune_rf, "XGBoost": _tune_xgb}

DEFAULTS = {
    "DT": lambda: DecisionTreeClassifier(random_state=0),
    "LR": lambda: LogisticRegression(solver="liblinear", random_state=0),
    "RF": lambda: RandomForestClassifier(random_state=0, n_jobs=-1),
    "XGBoost": lambda: xgb.XGBClassifier(random_state=0, n_jobs=-1, verbosity=0),
}


def rfe_select(tuned_clf, X40: pd.DataFrame, y) -> list[str]:
    """Leaky RFECV on the 40-descriptor matrix, exactly as Step 2 does."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = RFECV(estimator=tuned_clf, step=1, cv=CV_RFECV, scoring="accuracy",
                  min_features_to_select=5, n_jobs=-1)
        r.fit(X40.values, y)
    return X40.columns[r.support_].tolist()
