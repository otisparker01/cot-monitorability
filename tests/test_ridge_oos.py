"""The ridge check's penalised fit (evals/oversight/faithfulness/ridge_oos.py), on synthetic data."""

import numpy as np

from evals.oversight import glmm
from evals.oversight.faithfulness import ridge_oos as RO


def _data(seed=0, J=60, k=3):
    rng = np.random.default_rng(seed)
    Z = rng.normal(size=(J, k))
    u = rng.normal(scale=1.0, size=J)
    n = rng.integers(2, 9, size=J).astype(float)
    eta = 0.3 + Z @ np.array([0.8, -0.5, 0.0][:k]) + u
    y = rng.binomial(n.astype(int), 1 / (1 + np.exp(-eta))).astype(float)
    return np.c_[np.ones(J), Z], y, n, np.arange(J)


def test_lambda_zero_is_glmm_fit():
    X, y, n, cl = _data()
    a = RO.fit_ridge(X, y, n, cl, 0.0)
    b = glmm.fit(X, y, n, cl, se=False)
    assert np.allclose(a["beta"], b["beta"]) and np.isclose(a["sigma"], b["sigma"])


def test_penalty_shrinks_features_not_intercept():
    X, y, n, cl = _data()
    norms, prev = [], None
    for lam in RO.GRID:
        f = RO.fit_ridge(X, y, n, cl, lam, prev)
        prev = f["theta"]
        norms.append(float(np.sum(f["beta"][1:] ** 2)))
    assert all(a >= b - 1e-6 for a, b in zip(norms, norms[1:]))
    assert norms[-1] < 0.05 * norms[0]
    # the intercept is free: at λ = 1000 it still tracks the overall rate
    f = RO.fit_ridge(X, y, n, cl, RO.GRID[-1])
    assert abs(f["beta"][0]) > 0.05


def test_grid_and_folds():
    assert RO.GRID[0] == 0.0 and len(RO.GRID) == 10 and np.isclose(RO.GRID[-1], 1000)
    D = {"batch": np.array([1] * 76 + [2] * 89)}
    for b, size in ((1, 76), (2, 89)):
        fo = RO.folds(D, b)
        assert len(fo) == size and fo == RO.folds(D, b)
        counts = np.bincount(list(fo.values()))
        assert len(counts) == RO.FOLDS and counts.max() - counts.min() <= 1
