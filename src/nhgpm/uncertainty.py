"""
Uncertainty and applicability-domain tools for Phase 5.

Three families of "should we trust this prediction" signal, which make different
bets about *which* molecules are unreliable:

  confidence   |p - 0.5|            -- distance from the decision boundary
  domain       leverage, kNN dist,  -- distance from the training set
               ECFP4 Tanimoto
  conformal    nonconformity p      -- calibrated set-valued prediction

The Phase 5 key experiment asks which of these, if any, would have flagged the
four external molecules where the paper's model disagreed with the bench result.
Those errors sit at the *extremes* of predicted probability, so confidence-type
signals are expected to miss them; domain-type signals may catch them.
"""
from __future__ import annotations

import numpy as np
from rdkit import Chem, DataStructs
from rdkit.Chem.rdFingerprintGenerator import GetMorganGenerator


# --- calibration -------------------------------------------------------------

def brier(y, p) -> float:
    y, p = np.asarray(y, float), np.asarray(p, float)
    return float(np.mean((p - y) ** 2))


def expected_calibration_error(y, p, n_bins: int = 10) -> float:
    y, p = np.asarray(y, float), np.asarray(p, float)
    edges = np.linspace(0, 1, n_bins + 1)
    ece, n = 0.0, len(y)
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & (p < hi) if hi < 1 else (p >= lo) & (p <= hi)
        if m.sum() == 0:
            continue
        conf, acc = p[m].mean(), y[m].mean()
        ece += (m.sum() / n) * abs(conf - acc)
    return float(ece)


def reliability_bins(y, p, n_bins: int = 10):
    y, p = np.asarray(y, float), np.asarray(p, float)
    edges = np.linspace(0, 1, n_bins + 1)
    mids, accs, confs, counts = [], [], [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & (p < hi) if hi < 1 else (p >= lo) & (p <= hi)
        mids.append((lo + hi) / 2)
        if m.sum():
            accs.append(y[m].mean()); confs.append(p[m].mean()); counts.append(int(m.sum()))
        else:
            accs.append(np.nan); confs.append(np.nan); counts.append(0)
    return np.array(mids), np.array(accs), np.array(confs), np.array(counts)


# --- applicability domain ----------------------------------------------------

def leverage(X_train: np.ndarray, X_query: np.ndarray) -> np.ndarray:
    """Hat-matrix leverage h = x (X'X)^-1 x' for each query row.

    The Williams-plot warning threshold is h* = 3p/n (p features, n train rows).
    """
    Xt = X_train
    G = Xt.T @ Xt
    Ginv = np.linalg.pinv(G)
    return np.einsum("ij,jk,ik->i", X_query, Ginv, X_query)


def leverage_threshold(n_train: int, n_features: int) -> float:
    return 3.0 * n_features / n_train


def knn_distance(X_train: np.ndarray, X_query: np.ndarray, k: int = 5) -> np.ndarray:
    """Mean Euclidean distance to the k nearest training points (standardised space)."""
    d = np.sqrt(((X_query[:, None, :] - X_train[None, :, :]) ** 2).sum(-1))
    d.sort(axis=1)
    return d[:, :k].mean(axis=1)


def _morgan(smiles):
    gen = GetMorganGenerator(radius=2, fpSize=2048)
    fps = []
    for s in smiles:
        m = Chem.MolFromSmiles(s)
        fps.append(gen.GetFingerprint(m) if m is not None else None)
    return fps


def nearest_tanimoto(train_smiles, query_smiles):
    """For each query, the max ECFP4 Tanimoto to any training molecule."""
    tr = [f for f in _morgan(train_smiles) if f is not None]
    out = []
    for f in _morgan(query_smiles):
        if f is None:
            out.append(np.nan); continue
        out.append(max(DataStructs.BulkTanimotoSimilarity(f, tr)))
    return np.array(out)


# --- selective prediction ----------------------------------------------------

def risk_coverage(y, p, confidence):
    """Risk (error rate) as a function of coverage, ordering by descending
    confidence. Returns (coverage, risk, aurc)."""
    y, p, c = np.asarray(y), np.asarray(p), np.asarray(confidence)
    err = (p >= 0.5).astype(int) != y
    order = np.argsort(-c)                 # most confident first
    err_sorted = err[order]
    cov = np.arange(1, len(y) + 1) / len(y)
    risk = np.cumsum(err_sorted) / np.arange(1, len(y) + 1)
    aurc = float(np.mean(risk))
    return cov, risk, aurc
