"""Random-intercept logistic fitter: quadrature accuracy and parameter recovery (no API)."""

import numpy as np
from scipy.integrate import quad
from scipy.special import expit
from scipy.stats import binom, norm

from evals.oversight import glmm


def test_loglik_matches_numerical_integration():
    rng = np.random.default_rng(0)
    J = 5
    cluster = np.repeat(np.arange(J), 2)
    X = np.c_[np.ones(2 * J), np.tile([0.0, 1.0], J)]
    n = rng.integers(1, 17, 2 * J).astype(float)
    y = np.minimum(n, rng.integers(0, 17, 2 * J)).astype(float)
    beta, sigma = np.array([-0.4, 0.7]), 1.6
    exact = 0.0
    for j in range(J):
        rows = cluster == j
        f = lambda u: np.prod(binom.pmf(y[rows], n[rows], expit(X[rows] @ beta + u))) * norm.pdf(u, 0, sigma)
        exact += np.log(quad(f, -12, 12, limit=200)[0])
    ll = glmm.loglik(beta, np.log(sigma), X, y, n, cluster, J)
    assert abs(ll - exact) < 1e-4


def test_recovers_parameters():
    rng = np.random.default_rng(1)
    J = 400
    x = rng.normal(size=J)
    u = rng.normal(0, 1.2, J)
    n = rng.integers(2, 17, J)
    y = rng.binomial(n, expit(-0.5 + 0.6 * x + u))
    f = glmm.fit(np.c_[np.ones(J), x], y, n, np.arange(J))
    assert abs(f["beta"][1] - 0.6) < 0.15 and abs(f["beta"][0] + 0.5) < 0.2 and abs(f["sigma"] - 1.2) < 0.2
    assert 0 < f["se"][1] < 0.2


def test_lrt_null_calibration_and_power():
    rng = np.random.default_rng(2)
    ps, ps_alt = [], []
    for _ in range(60):
        J = 80
        x = rng.normal(size=J)
        n = rng.integers(1, 15, J)
        u = rng.normal(0, 1.0, J)
        X1, X0 = np.c_[np.ones(J), x], np.ones((J, 1))
        ps.append(glmm.lrt(X1, X0, rng.binomial(n, expit(-0.7 + u)), n, np.arange(J))["p"])
        ps_alt.append(glmm.lrt(X1, X0, rng.binomial(n, expit(-0.7 + 0.8 * x + u)), n, np.arange(J))["p"])
    assert 0.0 <= np.mean(np.array(ps) < 0.05) <= 0.15      # size near 0.05
    assert np.mean(np.array(ps_alt) < 0.05) > 0.8          # a large effect is found
