"""Leak-free evaluation invariants."""
from __future__ import annotations

import numpy as np
import pytest

from nhgpm import data, honest


def test_fixed_model_oof_is_probabilities(Xtr24, labels):
    oof = honest.fixed_model_oof(Xtr24, labels.values, fixed_C=0.03)
    assert oof.shape == (71,)
    assert np.isfinite(oof).all()
    assert ((oof >= 0) & (oof <= 1)).all()


def test_fixed_model_oof_is_deterministic(Xtr24, labels):
    a = honest.fixed_model_oof(Xtr24, labels.values, fixed_C=0.03, base_seed=0)
    b = honest.fixed_model_oof(Xtr24, labels.values, fixed_C=0.03, base_seed=0)
    assert np.array_equal(a, b)


@pytest.mark.slow
def test_honest_accuracy_reproduces(labels):
    """The re-analysis headline: honest nested-CV accuracy is ~0.645, well below
    the leaked/paper 0.71, and leaking the pipeline prefix raises it."""
    fs = data.load_feature_sets()
    X = fs["4175"]
    honest_res = honest.nested_cv(X, labels, leak_k=0, outer_repeats=10,
                                  tune=False, fixed_C=0.03)
    leaked_res = honest.nested_cv(X, labels, leak_k=4, outer_repeats=10,
                                  tune=False, fixed_C=0.03)
    assert abs(honest_res["acc_mean"] - 0.645) < 0.02
    assert leaked_res["acc_mean"] > honest_res["acc_mean"]     # leakage inflates
    assert honest_res["acc_mean"] > 0.5352                     # still beats baseline
