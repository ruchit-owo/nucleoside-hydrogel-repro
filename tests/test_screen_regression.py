"""Regression guards for the two Phase 5/6 defects found in the audit.

These encode the exact conditions that were violated, so a reintroduction fails
loudly rather than silently changing the screen.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from nhgpm import honest


def _fixed_model(Xtr24, labels):
    scaler = StandardScaler().fit(Xtr24.values)
    clf = LogisticRegression(C=0.03, solver="liblinear", random_state=0,
                             max_iter=1000).fit(scaler.transform(Xtr24.values),
                                                labels.values)
    return scaler, clf


def test_c01_raw_candidate_matrix_reproduces_paper(up, supp, desc24, Xtr24, labels):
    """C-01: the screen must score the RAW candidate matrix. The raw file
    reproduces the paper's Supplementary Data 7 probabilities far better than the
    pre-scaled file; feeding the pre-scaled file (the original bug) drops the
    agreement sharply."""
    scaler, clf = _fixed_model(Xtr24, labels)
    sd7 = pd.read_excel(supp / "MOESM10_ESM.xlsx", skiprows=1)
    sd7 = sd7.rename(columns={sd7.columns[0]: "cid", sd7.columns[2]: "paper_p"})
    sd7 = sd7[["cid", "paper_p"]].dropna()
    sd7["cid"] = sd7["cid"].astype(int)
    sd7 = sd7.set_index("cid")

    def corr_with_paper(fname):
        X = pd.read_csv(up / fname).set_index("cid")[desc24]
        p = pd.Series(clf.predict_proba(scaler.transform(X.values))[:, 1], index=X.index)
        j = sd7.join(p.rename("mine"), how="inner").dropna()
        return j["paper_p"].corr(j["mine"])

    r_raw = corr_with_paper("X_test_original_data.csv")
    r_scaled = corr_with_paper("X_test_data.csv")
    assert r_raw > 0.85                 # raw reproduces the paper
    assert r_raw > r_scaled + 0.10      # and clearly beats the pre-scaled file


def test_c02_calibrator_support_matches_scored_model(up, desc24, Xtr24, labels):
    """C-02: the isotonic calibrator must be fit on the SAME model's out-of-fold
    probabilities as it scores. Then its support covers the candidate range and
    saturation is modest -- unlike the cross-model version, which clipped ~24% to
    1.0."""
    scaler, clf = _fixed_model(Xtr24, labels)
    Xpc = pd.read_csv(up / "X_test_original_data.csv").set_index("cid")[desc24]
    p_raw = clf.predict_proba(scaler.transform(Xpc.values))[:, 1]

    oof = honest.fixed_model_oof(Xtr24, labels.values, fixed_C=0.03)
    # the calibrator's training support should span most of the candidate range
    assert oof.min() < 0.15
    assert oof.max() > 0.80

    p_cal = IsotonicRegression(out_of_bounds="clip").fit(oof, labels.values).predict(p_raw)
    assert (p_cal == 1.0).mean() < 0.15          # was ~0.24 under the cross-model bug
    # isotonic is monotone: it must not reorder candidates relative to p_raw
    order_raw = np.argsort(p_raw, kind="stable")
    assert np.all(np.diff(p_cal[order_raw]) >= -1e-9)
