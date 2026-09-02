"""
Leak-free evaluation and the cumulative leak-ablation ladder.

The paper's four leaks are a *prefix* of the pipeline:

    filter -> scale -> decorrelate -> RFE -> logistic regression

so we can leak them cumulatively. `leak_k` = how many leading steps are fit on
all 71 molecules (leaked) before the honest remainder is cross-validated:

    leak_k = 0 : fully honest  (nothing sees the test fold)
    leak_k = 1 : rank-sum filter leaked
    leak_k = 2 : + scaler leaked
    leak_k = 3 : + Spearman de-correlation leaked
    leak_k = 4 : + RFE feature identities leaked  (== paper's protocol, minus M-02)

The winner's-curse rung (M-02) is a separate flag: report the inner tuning
score itself instead of an outer-fold score.

The RFE step selects a fixed number of features (default 24, the paper's optimal
count) rather than re-running RFECV per fold; this removes one noisy degree of
freedom so the ladder isolates the *identity* leak cleanly (ASSUMPTIONS A-10).
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from sklearn.feature_selection import RFE
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import StandardScaler

from .transformers import MinMaxScalerDF, RankSumFilter, SpearmanDecorrelator

STEP_NAMES = ["filter", "scale", "decorr", "rfe"]
C_GRID = np.logspace(-3, 2, 12)          # LR is determined by C alone (BUGS B-01/B-02)


def _make_prefix():
    return [RankSumFilter(alpha=0.05), MinMaxScalerDF(), SpearmanDecorrelator(0.80)]


def _fit_prefix(steps, X, y):
    Xc = X
    for s in steps:
        s.fit(Xc, y)
        Xc = s.transform(Xc)
    return Xc


def _apply_prefix(steps, X):
    Xc = X
    for s in steps:
        Xc = s.transform(Xc)
    return Xc


def _rfe_select(X: pd.DataFrame, y, n_features: int, C: float) -> list[str]:
    n = min(n_features, X.shape[1])
    # RFE needs at least 2 features to rank; with fewer (which happens under
    # permuted labels, where the honest filter keeps almost nothing) there is
    # nothing to select, so keep whatever survived.
    if X.shape[1] <= max(2, n):
        return list(X.columns)
    est = LogisticRegression(C=C, solver="liblinear", random_state=0, max_iter=1000)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = RFE(est, n_features_to_select=n, step=1).fit(X.values, y)
    return X.columns[r.support_].tolist()


def _tune_C(X: pd.DataFrame, y, inner_cv) -> tuple[float, float]:
    """Inner-loop C selection by mean accuracy. Returns (best_C, best_score)."""
    best_c, best_s = C_GRID[0], -1.0
    yv = np.asarray(y)
    for C in C_GRID:
        scores = []
        for tr, te in inner_cv.split(X.values, yv):
            est = LogisticRegression(C=C, solver="liblinear", random_state=0, max_iter=1000)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                est.fit(X.values[tr], yv[tr])
            scores.append(accuracy_score(yv[te], est.predict(X.values[te])))
        m = float(np.mean(scores))
        if m > best_s:
            best_s, best_c = m, C
    return best_c, best_s


def nested_cv(X: pd.DataFrame, y, *, leak_k: int = 0, n_features: int = 24,
              outer_splits: int = 5, outer_repeats: int = 10,
              inner_splits: int = 5, tune: bool = True, fixed_C: float = 0.03,
              base_seed: int = 0) -> dict:
    """
    Evaluate the pipeline with the leading `leak_k` steps leaked.

    Honest steps (filter/scale/decorr beyond leak_k, and RFE if not leaked, and
    the final LR) are fit inside each outer training fold; hyperparameter C is
    tuned in an inner CV (nested) when tune=True. Returns pooled out-of-fold
    accuracy and AUC plus per-fold arrays.
    """
    y = np.asarray(y)
    prefix = _make_prefix()

    # Leak the leading steps: fit them on ALL data, freeze, transform everything.
    leaked = prefix[:leak_k]
    honest_fs = prefix[leak_k:]
    Xf = _fit_prefix(leaked, X, y) if leak_k >= 1 else X
    rfe_leaked = leak_k >= 4
    if rfe_leaked:
        # RFE identities chosen on all data (uses a default C for the selector).
        cols = _rfe_select(Xf, y, n_features, C=fixed_C)
        Xf = Xf[cols]

    n_mol = len(y)
    # Per-molecule, per-repeat prediction and probability (each repeat is a full
    # partition, so every molecule is predicted exactly once per repeat). This
    # lets downstream code aggregate to 71 molecule-level outcomes for an honest
    # bootstrap, rather than treating the 10 repeats as independent samples.
    pred_by_mol = np.full((n_mol, outer_repeats), np.nan)
    prob_by_mol = np.full((n_mol, outer_repeats), np.nan)

    fold_acc, fold_auc, oof_true, oof_pred, oof_prob = [], [], [], [], []
    for rep in range(outer_repeats):
        okf = StratifiedKFold(n_splits=outer_splits, shuffle=True,
                              random_state=base_seed + rep)
        for tr, te in okf.split(Xf.values if hasattr(Xf, "values") else Xf, y):
            Xtr = Xf.iloc[tr] if hasattr(Xf, "iloc") else Xf[tr]
            Xte = Xf.iloc[te] if hasattr(Xf, "iloc") else Xf[te]
            ytr, yte = y[tr], y[te]

            # Honest feature-selection steps: fit on the training fold only.
            fs = _make_prefix()[leak_k:]  # fresh instances
            Xtr_c, Xte_c = Xtr, Xte
            for s in fs:
                s.fit(Xtr_c, ytr)
                Xtr_c, Xte_c = s.transform(Xtr_c), s.transform(Xte_c)

            if not rfe_leaked:
                cols = _rfe_select(Xtr_c, ytr, n_features, C=fixed_C)
                Xtr_c, Xte_c = Xtr_c[cols], Xte_c[cols]

            if tune:
                icv = StratifiedKFold(n_splits=inner_splits, shuffle=True,
                                      random_state=base_seed + 1000 + rep)
                C, _ = _tune_C(Xtr_c, ytr, icv)
            else:
                C = fixed_C

            est = LogisticRegression(C=C, solver="liblinear", random_state=0, max_iter=1000)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                est.fit(Xtr_c.values, ytr)
            pred = est.predict(Xte_c.values)
            prob = est.predict_proba(Xte_c.values)[:, 1]
            fold_acc.append(accuracy_score(yte, pred))
            try:
                fold_auc.append(roc_auc_score(yte, prob))
            except ValueError:
                fold_auc.append(np.nan)
            oof_true.append(yte); oof_pred.append(pred); oof_prob.append(prob)
            pred_by_mol[te, rep] = pred
            prob_by_mol[te, rep] = prob

    oof_true = np.concatenate(oof_true)
    oof_pred = np.concatenate(oof_pred)
    oof_prob = np.concatenate(oof_prob)
    return {
        "leak_k": leak_k,
        "fold_acc": np.array(fold_acc),
        "fold_auc": np.array(fold_auc),
        "acc_mean": float(np.mean(fold_acc)),
        "acc_sem": float(np.std(fold_acc) / np.sqrt(len(fold_acc))),
        "auc_mean": float(np.nanmean(fold_auc)),
        "oof_true": oof_true, "oof_pred": oof_pred, "oof_prob": oof_prob,
        "pred_by_mol": pred_by_mol, "prob_by_mol": prob_by_mol,
        "y": y, "n_folds": len(fold_acc),
    }


def fixed_model_oof(X: pd.DataFrame, y, *, fixed_C: float = 0.03,
                    splits: int = 5, repeats: int = 10, base_seed: int = 0) -> np.ndarray:
    """Leak-free out-of-fold probabilities of the *fixed-descriptor* scoring model.

    The Phase 6 screen scores candidates with StandardScaler + LR(C) fit on a
    FIXED descriptor set (the paper's 24), not the honest nested-CV pipeline that
    re-selects features per fold. To recalibrate that model honestly, the isotonic
    map must be fit on out-of-fold probabilities of the *same* model, on the same
    features and the same scaler family. This returns exactly those: per molecule,
    the mean over `repeats` stratified K-fold partitions of the held-out
    predict_proba, with the scaler and LR refit inside each training fold.

    (Using the nested-CV OOF probabilities instead would calibrate one model with
    another model's scores, on a different — and much narrower — support; see
    BUGS.md C-02.)
    """
    y = np.asarray(y)
    Xv = X.values.astype(float)
    n = len(y)
    oof = np.full((n, repeats), np.nan)
    for rep in range(repeats):
        skf = StratifiedKFold(n_splits=splits, shuffle=True, random_state=base_seed + rep)
        for tr, te in skf.split(Xv, y):
            sc = StandardScaler().fit(Xv[tr])
            est = LogisticRegression(C=fixed_C, solver="liblinear",
                                     random_state=0, max_iter=1000)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                est.fit(sc.transform(Xv[tr]), y[tr])
            oof[te, rep] = est.predict_proba(sc.transform(Xv[te]))[:, 1]
    return np.nanmean(oof, axis=1)


def winners_curse_score(X: pd.DataFrame, y, *, n_features: int = 24,
                        splits: int = 5, repeats: int = 10, base_seed: int = 0,
                        fixed_C: float = 0.03) -> float:
    """
    The paper's rung: leak all four steps, then *tune C on the same CV that is
    reported* and return that maximum. This is M-02 made concrete — the reported
    number is the best of the grid on the reporting CV.
    """
    y = np.asarray(y)
    prefix = _make_prefix()
    Xf = _fit_prefix(prefix, X, y)
    cols = _rfe_select(Xf, y, n_features, C=fixed_C)
    Xf = Xf[cols].values
    from sklearn.model_selection import RepeatedStratifiedKFold, cross_val_score
    cv = RepeatedStratifiedKFold(n_splits=splits, n_repeats=repeats, random_state=base_seed)
    best = -1.0
    for C in C_GRID:
        est = LogisticRegression(C=C, solver="liblinear", random_state=0, max_iter=1000)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            s = cross_val_score(est, Xf, y, scoring="accuracy", cv=cv, n_jobs=-1).mean()
        best = max(best, float(s))
    return best
