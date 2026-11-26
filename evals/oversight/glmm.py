"""Random-intercept logistic regression by maximum likelihood (adaptive Gauss–Hermite).

    logit P(y = 1 | cluster j, x) = x·β + u_j,   u_j ~ N(0, σ²)

The data are binomial cells: (cluster, covariate row, successes, trials). Several cells may
share a cluster, as with two arms per question. For each cluster the integral over u_j is
approximated by adaptive Gauss–Hermite quadrature, centred on the mode of the cluster's
integrand and scaled by its curvature (``NODES`` points). (β, log σ) are fitted by L-BFGS-B
(scipy). Tests are likelihood-ratio tests between nested fits.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, gammaln, log_expit
from scipy.stats import chi2

NODES = 15
_T, _W = np.polynomial.hermite.hermgauss(NODES)
LOG_SIGMA_BOUNDS = (-6.0, 3.0)


def _cluster_index(cluster) -> tuple[np.ndarray, int]:
    _, idx = np.unique(np.asarray(cluster), return_inverse=True)
    return idx, int(idx.max()) + 1


def _mode(eta, y, n, idx, J, sigma, max_iter: int = 100, tol: float = 1e-10) -> np.ndarray:
    """Mode of h_j(u) = Σ_cells [y log p + (n − y) log(1 − p)] − u² / (2σ²) per cluster, by
    damped Newton: each step is halved until h_j does not decrease. Plain Newton can fall into
    a 2-cycle here (from u = 0 to far in the tail, where the curvature is only the prior's, and
    back), which misplaces the quadrature and makes the likelihood jump."""
    def obj(u):
        lin = eta + u[idx]
        return np.bincount(idx, y * log_expit(lin) + (n - y) * log_expit(-lin), J) - u**2 / (2 * sigma**2)

    u = np.zeros(J)
    f = obj(u)
    for _ in range(max_iter):
        p = expit(eta + u[idx])
        g = np.bincount(idx, y - n * p, J) - u / sigma**2
        h = -np.bincount(idx, n * p * (1 - p), J) - 1 / sigma**2
        step = -g / h
        t = np.ones(J)
        u_new = u + step
        f_new = obj(u_new)
        for _ in range(60):
            bad = f_new < f
            if not bad.any():
                break
            t = np.where(bad, t * 0.5, t)
            u_new = u + t * step
            f_new = obj(u_new)
        keep = f_new < f
        u_next = np.where(keep, u, u_new)
        f = np.where(keep, f, f_new)
        done = np.max(np.abs(u_next - u)) < tol
        u = u_next
        if done:
            break
    return u


def loglik(beta: np.ndarray, log_sigma: float, X: np.ndarray, y: np.ndarray, n: np.ndarray,
           idx: np.ndarray, J: int, newton: int = 8, w: np.ndarray | None = None) -> float:
    """Marginal log-likelihood; ``w`` (one weight per cluster, in ``idx`` order) gives the
    weighted likelihood Σ_j w_j log L_j used by PREREG-2's subject-mix reweighting.
    ``newton`` is kept for compatibility; the mode is now found to convergence (``_mode``)."""
    sigma = float(np.exp(log_sigma))
    eta = X @ beta
    u = _mode(eta, y, n, idx, J, sigma)
    p = expit(eta + u[idx])
    h = -np.bincount(idx, n * p * (1 - p), J) - 1 / sigma**2
    s = 1 / np.sqrt(-h)
    nodes = u[:, None] + np.sqrt(2) * s[:, None] * _T[None, :]            # J × K
    lin = eta[:, None] + nodes[idx]                                       # cells × K
    ll_cells = y[:, None] * log_expit(lin) + (n - y)[:, None] * log_expit(-lin)
    ll = np.zeros((J, len(_T)))
    np.add.at(ll, idx, ll_cells)
    ll += -nodes**2 / (2 * sigma**2) + _T[None, :] ** 2
    m = ll.max(1, keepdims=True)
    integral = m[:, 0] + np.log((_W[None, :] * np.exp(ll - m)).sum(1)) + np.log(np.sqrt(2) * s)
    lc = gammaln(n + 1) - gammaln(y + 1) - gammaln(n - y + 1)
    if w is None:
        return float(integral.sum() - J * np.log(np.sqrt(2 * np.pi) * sigma) + lc.sum())
    w = np.asarray(w, float)
    return float(w @ integral - w.sum() * np.log(np.sqrt(2 * np.pi) * sigma) + (w[idx] * lc).sum())


def fit(X, y, n, cluster, start: np.ndarray | None = None, se: bool = True,
        weights: dict | None = None, offset=None) -> dict:
    """``weights``: optional cluster label -> weight, for a weighted likelihood.
    ``offset``: optional per-cell term added to the linear predictor with its coefficient
    fixed at 1 (carried as an extra column of X whose coefficient is held at 1)."""
    X = np.asarray(X, float)
    y = np.asarray(y, float)
    n = np.asarray(n, float)
    Xl = X if offset is None else np.c_[X, np.asarray(offset, float)]
    fixed = np.zeros(0) if offset is None else np.ones(1)
    idx, J = _cluster_index(cluster)
    w = None
    if weights is not None:
        labels = np.unique(np.asarray(cluster))
        w = np.array([weights[c] for c in labels], float)
    p = X.shape[1]
    if start is None:
        start = np.zeros(p + 1)
        start[-1] = np.log(0.5)

    def nll(theta):
        v = -loglik(np.r_[theta[:p], fixed], theta[p], Xl, y, n, idx, J, w=w)
        return v if np.isfinite(v) else 1e12   # a non-finite step during a line search is just very bad

    bounds = [(None, None)] * p + [LOG_SIGMA_BOUNDS]
    res = minimize(nll, start, method="L-BFGS-B", bounds=bounds)
    if not res.success:
        # L-BFGS-B with finite-difference gradients can stop early in a line search; polish
        # from where it stopped with Nelder–Mead and keep whichever point is better.
        nm = minimize(nll, np.clip(res.x, [b[0] if b[0] is not None else -np.inf for b in bounds],
                                   [b[1] if b[1] is not None else np.inf for b in bounds]),
                      method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-8})
        nm_x = nm.x.copy()
        nm_x[p] = np.clip(nm_x[p], *LOG_SIGMA_BOUNDS)
        if nll(nm_x) < res.fun:
            res = minimize(nll, nm_x, method="L-BFGS-B", bounds=bounds)
            if nll(nm_x) < res.fun:
                res.x, res.fun = nm_x, nll(nm_x)
    beta, ls = res.x[:p], res.x[p]
    out = {"beta": beta, "sigma": float(np.exp(ls)), "loglik": -float(res.fun), "converged": bool(res.success),
           "theta": res.x}
    if not se:
        return out
    # Wald SEs from a finite-difference Hessian of the negative log-likelihood
    try:
        H = _hessian(nll, res.x)
        cov = np.linalg.inv(H)
        out["se"] = np.sqrt(np.clip(np.diag(cov)[:p], 0, None))
    except np.linalg.LinAlgError:
        out["se"] = np.full(p, np.nan)
    return out


def _hessian(f, x, eps=1e-4):
    k = len(x)
    H = np.zeros((k, k))
    for i in range(k):
        for j in range(i, k):
            e_i, e_j = np.eye(k)[i] * eps, np.eye(k)[j] * eps
            H[i, j] = H[j, i] = (f(x + e_i + e_j) - f(x + e_i - e_j) - f(x - e_i + e_j) + f(x - e_i - e_j)) / (4 * eps**2)
    return H


def lrt(X_full, X_null, y, n, cluster, se: bool = True) -> dict:
    """Likelihood-ratio test of the columns of X_full not in X_null (df = the difference).

    X_null must be the first columns of X_full. The null model is fitted first. The full
    model is then fitted from two starts, the null solution (extra coefficients 0) and the
    default, and the better is kept. Its likelihood therefore cannot fall below the null's."""
    if not _is_prefix(X_null, X_full):
        raise ValueError("X_null must be the leading columns of X_full")
    k_null = np.asarray(X_null).shape[1]
    k_full = np.asarray(X_full).shape[1]
    null = fit(X_null, y, n, cluster, se=False)
    start = np.r_[null["beta"], np.zeros(k_full - k_null), null["theta"][-1]]
    full = fit(X_full, y, n, cluster, start=start, se=se)
    alt = fit(X_full, y, n, cluster, se=False)
    if alt["loglik"] > full["loglik"] + 1e-9:
        full = fit(X_full, y, n, cluster, start=alt["theta"], se=se) if se else alt
    stat = max(0.0, 2 * (full["loglik"] - null["loglik"]))
    df = np.asarray(X_full).shape[1] - k_null
    return {"stat": stat, "df": df, "p": float(chi2.sf(stat, df)), "full": full, "null": null}


def _is_prefix(Xn, Xf) -> bool:
    Xn, Xf = np.asarray(Xn), np.asarray(Xf)
    return Xn.shape[0] == Xf.shape[0] and np.array_equal(Xn, Xf[:, : Xn.shape[1]])
