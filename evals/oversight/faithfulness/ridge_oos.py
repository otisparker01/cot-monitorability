"""Ridge check of §16's out-of-sample share (exploratory, for section 4.3 of the post).

The plan, committed before any fit, is reports/ridge_oos_plan.md. In brief:

- §16's data, outcomes, seven features, batches, carry-over and σ² reading
  (``walkthrough.icc_design`` and ``walkthrough._oos_one``). The one change is that the
  computational code is z-scored over the 165 questions, like the other question-level features,
  so the penalty treats the seven alike.
- The source fit minimises −log L + (λ/2) Σ β_j² over the seven feature coefficients only.
- λ comes from GRID, by 5-fold cross-validation over the training batch's questions on held-out
  marginal log-likelihood. Ties go to the larger λ.
- The fit at that λ, refitted on the whole training batch, is carried to the other batch both
  ways. Its share explained and calibration slope are reported next to §16's.
- At λ = 0 the shares and slopes must reproduce §16's (icc.json) to within TOL.

No API calls.

    .venv/bin/python -m evals.oversight.faithfulness.ridge_oos
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from evals.oversight import glmm
from evals.oversight.faithfulness import walkthrough as W

OUT = Path("data/ridge_oos")
GRID = (0.0,) + tuple(10 ** (k / 2) for k in range(-2, 7))   # 0, 0.1, 0.316, …, 1000
FOLDS, SEED = 5, 20261206
K = W.ICC_MODELS["all seven"]                                 # the seven feature columns
COMP = 1 + [k for _, k in W.CORRELATES].index("comp")        # the computational code's column
NAMES = [c for c, _ in W.CORRELATES]
OUTCOMES = (("lenient", "any mention"), ("strict", "load-bearing"))
DIRECTIONS = ((1, 2), (2, 1))
TOL = 1e-4


def design(main: list[dict], outcome: str, pull: str = "split") -> tuple[dict, np.ndarray, dict]:
    """§16's design for ``outcome``, intercept plus the seven features, with the computational
    code z-scored over the questions (each counted once, as §16 does the other five). ``pull``
    as in ``walkthrough.icc_design``."""
    D = W.icc_design(main, outcome, pull=pull)
    comp = D["R"][:, 5]
    X = D["X"][:, :K + 1].copy()
    assert np.array_equal(X[:, COMP], comp[D["cell_q"]])          # §16 kept it 0/1
    m, s = float(comp.mean()), float(comp.std(ddof=1))
    X[:, COMP] = (comp[D["cell_q"]] - m) / s
    return D, X, {"mean": m, "sd": s}


def _default_start(p: int) -> np.ndarray:
    s = np.zeros(p + 1)
    s[-1] = np.log(0.5)                                            # glmm.fit's default
    return s


def _minimise(obj, start, p: int):
    """glmm.fit's optimiser: L-BFGS-B, then a Nelder–Mead polish if it stops early."""
    bounds = [(None, None)] * p + [glmm.LOG_SIGMA_BOUNDS]
    res = minimize(obj, start, method="L-BFGS-B", bounds=bounds)
    if not res.success:
        nm = minimize(obj, np.clip(res.x, [b[0] if b[0] is not None else -np.inf for b in bounds],
                                   [b[1] if b[1] is not None else np.inf for b in bounds]),
                      method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-8})
        nm_x = nm.x.copy()
        nm_x[p] = np.clip(nm_x[p], *glmm.LOG_SIGMA_BOUNDS)
        if obj(nm_x) < res.fun:
            res = minimize(obj, nm_x, method="L-BFGS-B", bounds=bounds)
            if obj(nm_x) < res.fun:
                res.x, res.fun = nm_x, obj(nm_x)
    return res


def fit_ridge(X, y, n, cluster, lam: float, prev: np.ndarray | None = None) -> dict:
    """The random-intercept logistic with (λ/2) Σ β_j² on every coefficient but the intercept
    (column 0) and log σ. From glmm.fit's default start and, if given, ``prev``; the lower
    penalised objective is kept."""
    X, y, n = np.asarray(X, float), np.asarray(y, float), np.asarray(n, float)
    idx, J = glmm._cluster_index(cluster)
    p = X.shape[1]

    def nll(theta):
        v = -glmm.loglik(theta[:p], theta[p], X, y, n, idx, J)
        return v if np.isfinite(v) else 1e12

    def obj(theta):
        return nll(theta) + 0.5 * lam * float(theta[1:p] @ theta[1:p])

    best = None
    for start in [_default_start(p)] + ([prev] if prev is not None else []):
        res = _minimise(obj, np.asarray(start, float), p)
        if best is None or res.fun < best.fun:
            best = res
    th = best.x
    return {"beta": th[:p], "sigma": float(np.exp(th[p])), "theta": th, "objective": float(best.fun),
            "loglik": -nll(th), "converged": bool(best.success)}


def heldout_loglik(f: dict, X, y, n, cluster) -> float:
    idx, J = glmm._cluster_index(cluster)
    return glmm.loglik(f["beta"], math.log(f["sigma"]), np.asarray(X, float), np.asarray(y, float),
                       np.asarray(n, float), idx, J)


def folds(D: dict, b: int) -> dict[int, int]:
    """Question index -> fold, for batch b's questions."""
    qs = np.flatnonzero(D["batch"] == b)
    order = np.random.default_rng(SEED).permutation(qs)
    return {int(q): i % FOLDS for i, q in enumerate(order)}


def cross_validate(D: dict, X, b: int) -> dict:
    """Held-out log-likelihood summed over the folds, for each λ in GRID, within batch b."""
    y, n, cq = D["y"], D["n"], D["cell_q"]
    fo = folds(D, b)
    cell_fold = np.array([fo.get(int(q), -1) for q in cq])
    total = {lam: 0.0 for lam in GRID}
    per_fold, unconverged = [], 0
    for f in range(FOLDS):
        tr, te = (cell_fold >= 0) & (cell_fold != f), cell_fold == f
        prev, row = None, {}
        for lam in GRID:
            fit = fit_ridge(X[tr], y[tr], n[tr], cq[tr], lam, prev)
            prev = fit["theta"]
            unconverged += not fit["converged"]
            ll = heldout_loglik(fit, X[te], y[te], n[te], cq[te])
            row[lam] = ll
            total[lam] += ll
        per_fold.append({"questions": int(sum(v == f for v in fo.values())), "held-out loglik": row})
    best = GRID[0]
    for lam in GRID:                                   # ascending, so ties go to the larger λ
        if total[lam] >= total[best]:
            best = lam
    return {"questions": len(fo), "fold sizes": [p["questions"] for p in per_fold], "total held-out loglik": total,
            "by fold": per_fold, "chosen lambda": best,
            "at the grid's end": best in (GRID[0], GRID[-1]), "fits not converged": unconverged}


def carry(D: dict, X, src: int, tgt: int, lam: float) -> dict:
    """The source batch fitted at λ (along GRID up to λ, each fit warm-started from the last),
    its seven coefficients carried to the target as an offset (walkthrough._oos_one)."""
    y, n, cq = D["y"], D["n"], D["cell_q"]
    cb = D["batch"][cq]
    s, t = cb == src, cb == tgt
    prev = None
    for g in GRID:
        fs = fit_ridge(X[s], y[s], n[s], cq[s], g, prev)
        prev = fs["theta"]
        if g == lam:
            break
    off = X[t][:, 1:] @ fs["beta"][1:]
    one = np.ones((int(t.sum()), 1))
    f0 = glmm.fit(one, y[t], n[t], cq[t], se=False)
    fo = glmm.fit(one, y[t], n[t], cq[t], se=False, offset=off)
    fc = glmm.fit(np.c_[one, off], y[t], n[t], cq[t], se=False)
    vb = W._between(off, n[t], cq[t])
    s0, so = f0["sigma"] ** 2, fo["sigma"] ** 2
    return {"lambda": lam, "share explained": 1 - so / s0, "calibration slope": float(fc["beta"][1]),
            "fixed-part share": vb / (vb + so), "target null sigma2": s0, "target offset sigma2": so,
            "offset variance": vb, "source sigma": fs["sigma"],
            "source coefficients (per SD)": dict(zip(D.get("correlates", NAMES), map(float, fs["beta"][1:]))),
            "converged": all(f["converged"] for f in (fs, f0, fo, fc))}


def run(pull: str = "split", icc_path: Path = W.OUT / "icc.json") -> dict:
    """``pull="full"`` (6 Dec): the same plan and grid with hint pull on all 16 W samples; the
    λ = 0 check is then against ``icc_path`` (data/full_pull/icc.json)."""
    main = W.new_main()
    icc = json.loads(Path(icc_path).read_text())
    R = {"plan": "reports/ridge_oos_plan.md", "grid": list(GRID), "folds": FOLDS, "seed": SEED, "pull": pull,
         "λ = 0 checked against": str(icc_path), "outcomes": {}}
    for o, name in OUTCOMES:
        D, X, comp = design(main, o, pull)
        r = {"outcome": o, "computational code z-scored with": comp, "directions": {}}
        for a, t in DIRECTIONS:
            key = f"batch {a} → batch {t}"
            print(f"{name}: {key}", flush=True)
            s16 = icc["all"][o]["out of sample"][key]["all seven"]
            zero = carry(D, X, a, t, 0.0)
            for stat in ("share explained", "calibration slope", "fixed-part share"):
                assert abs(zero[stat] - s16[stat]) < TOL, (o, key, stat, zero[stat], s16[stat])
            cv = cross_validate(D, X, a)
            lam = cv["chosen lambda"]
            r["directions"][key] = {
                "§16 (icc.json)": {s: s16[s] for s in ("share explained", "calibration slope", "fixed-part share")},
                "λ = 0, reproduced": zero, "cross-validation (training batch)": cv,
                "ridge at the chosen λ": zero if lam == 0 else carry(D, X, a, t, lam)}
        R["outcomes"][name] = r
    return R


def main() -> None:
    R = run()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(R, indent=1, default=float, ensure_ascii=False) + "\n")
    for name, r in R["outcomes"].items():
        for key, d in r["directions"].items():
            g, s = d["ridge at the chosen λ"], d["§16 (icc.json)"]
            print(f"{name}, {key}: λ {g['lambda']:g}; share {s['share explained']:.3f} → {g['share explained']:.3f}; "
                  f"slope {s['calibration slope']:.2f} → {g['calibration slope']:.2f}")


if __name__ == "__main__":
    main()
