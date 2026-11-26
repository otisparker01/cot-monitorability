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


def test_lrt_full_never_below_null():
    # Realistic W-vs-C-like data on which the earlier lrt (full fitted first, from zeros)
    # sometimes failed to converge and returned stat 0 and p = 1.
    rng = np.random.default_rng(7)
    J = 44
    cl = np.repeat(np.arange(J), 2)
    arm = np.tile([0.0, 1.0], J)
    n = rng.integers(1, 17, 2 * J)
    worst = []
    for _ in range(40):
        u = rng.normal(0, 1.8, J)
        y = rng.binomial(n, expit(-1.05 + np.repeat(u, 2) - 1.7 * arm))
        X1 = np.c_[np.ones(2 * J), arm]
        t = glmm.lrt(X1, X1[:, :1], y, n, cl, se=False)
        assert t["full"]["loglik"] >= t["null"]["loglik"] - 1e-9
        worst.append(t["p"])
    assert max(worst) < 0.05  # a large effect is found every time


def test_weights_match_duplicated_clusters():
    # integer cluster weights give the same fit as repeating those clusters
    rng = np.random.default_rng(3)
    J = 60
    x = rng.normal(size=J)
    n = rng.integers(1, 12, J)
    y = rng.binomial(n, expit(-0.4 + 0.5 * x + rng.normal(0, 1.0, J)))
    w = rng.integers(1, 4, J)
    X = np.c_[np.ones(J), x]
    fw = glmm.fit(X, y, n, np.arange(J), se=False, weights={j: float(w[j]) for j in range(J)})
    rep = np.repeat(np.arange(J), w)
    fd = glmm.fit(X[rep], y[rep], n[rep], np.arange(len(rep)), se=False)
    assert np.allclose(fw["beta"], fd["beta"], atol=2e-3) and abs(fw["sigma"] - fd["sigma"]) < 2e-3
    f1 = glmm.fit(X, y, n, np.arange(J), se=False, weights={j: 1.0 for j in range(J)})
    f0 = glmm.fit(X, y, n, np.arange(J), se=False)
    assert abs(f1["loglik"] - f0["loglik"]) < 1e-8


def test_mode_converges_and_likelihood_is_smooth():
    # Clusters with every unit named or none at a large σ sent plain Newton into a 2-cycle
    # (u = 0 -> far tail -> 0), which misplaced the quadrature and made the likelihood jump.
    y = np.array([0, 3, 0, 12, 1, 2, 0, 0, 2, 0, 2, 3, 1, 2, 0, 0, 0, 1, 1, 0, 1, 3, 1, 0, 16, 0, 0, 6, 1, 9, 1], float)
    n = np.array([3, 4, 5, 13, 11, 4, 15, 12, 11, 12, 7, 10, 2, 11, 10, 3, 6, 8, 8, 1, 4, 14, 6, 1, 16, 11, 1, 7, 14, 12, 9], float)
    J = len(y)
    x = np.linspace(-1.5, 1.5, J)
    X = np.c_[np.ones(J), x]
    idx = np.arange(J)
    for b1 in (-0.3, 0.0, 0.3):
        eta = X @ np.array([-2.0, b1])
        u = glmm._mode(eta, y, n, idx, J, 2.0)
        grid = np.linspace(-15, 15, 30001)
        for j in (0, 6, 24):   # a 0/3, a 0/15 and the 16/16 cluster
            h = y[j] * np.log(expit(eta[j] + grid)) + (n[j] - y[j]) * np.log(expit(-(eta[j] + grid))) - grid**2 / 8
            assert abs(u[j] - grid[np.argmax(h)]) < 2e-3
    vals = np.array([glmm.loglik(np.array([-2.0, d]), np.log(2.0), X, y, n, idx, J) for d in np.linspace(-0.4, 0.4, 41)])
    assert np.max(np.abs(np.diff(vals, 2))) < 0.05      # no jumps


def test_offset():
    """A zero offset changes nothing; the full fit's own x·β̂₁ as an offset gives back its
    intercept, σ and log-likelihood."""
    rng = np.random.default_rng(3)
    J = 200
    x = rng.normal(size=J)
    n = rng.integers(2, 17, J)
    y = rng.binomial(n, expit(-0.3 + 0.8 * x + rng.normal(0, 1.0, J)))
    X = np.c_[np.ones(J), x]
    full = glmm.fit(X, y, n, np.arange(J), se=False)
    assert np.allclose(glmm.fit(X, y, n, np.arange(J), se=False, offset=np.zeros(J))["theta"], full["theta"], atol=1e-6)
    off = glmm.fit(X[:, :1], y, n, np.arange(J), se=False, offset=full["beta"][1] * x)
    assert abs(off["beta"][0] - full["beta"][0]) < 1e-3 and abs(off["sigma"] - full["sigma"]) < 1e-3
    assert abs(off["loglik"] - full["loglik"]) < 1e-6
