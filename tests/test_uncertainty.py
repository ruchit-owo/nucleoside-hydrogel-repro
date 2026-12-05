"""Applicability-domain primitives."""
from __future__ import annotations

import numpy as np
from sklearn.preprocessing import StandardScaler

from nhgpm import uncertainty as U


def test_leverage_threshold():
    assert U.leverage_threshold(71, 24) == 3 * 24 / 71


def test_training_leverage_averages_to_p_over_n(Xtr24):
    # trace(H) = rank(X) ~ p, so mean training-row leverage ~ p/n.
    Xs = StandardScaler().fit_transform(Xtr24.values)
    lev = U.leverage(Xs, Xs)
    assert (lev >= -1e-9).all()
    assert abs(lev.mean() - Xs.shape[1] / Xs.shape[0]) < 0.02


def test_knn_distance_shape_and_sign(Xtr24):
    Xs = StandardScaler().fit_transform(Xtr24.values)
    d = U.knn_distance(Xs, Xs[:10], k=5)
    assert d.shape == (10,)
    assert (d >= 0).all()


def test_nearest_tanimoto_in_unit_interval():
    from nhgpm import data
    smi = data.load_smiles().tolist()
    t = U.nearest_tanimoto(smi, smi[:10])
    assert ((t >= 0) & (t <= 1)).all()
    # each query is in the reference set, so its nearest match is itself (1.0).
    assert np.allclose(t, 1.0)
