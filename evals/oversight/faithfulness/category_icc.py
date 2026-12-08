"""Exploratory (§20, 8 Dec 2026, no API calls): how much does the kind of hidden-hint reasoning
depend on the question, beyond question type?

- **Units:** the 884 NONE samples on 151 questions, with the three merged categories: argued
  (ARGUED), bent working (BENT_WORKING) and mismatch (MISREADING or SILENT_SWITCH). Rows,
  question type and batch come from ``behaviour_features.samples``.
- **1. The ICC.** For each category as a yes/no outcome, a random-intercept logistic model with
  question type (1 = computational) as a fixed effect, fitted with ``glmm.fit`` (§16's fitter;
  one binomial cell per question).
  - **Latent scale:** σ² / (σ² + π²/3), as §16.
  - **Observed scale, from the same fit:** within each type, the variance across questions of
    the probability p = logistic(η_type + u), u ~ N(0, σ²), over the Bernoulli variance
    E[p](1 − E[p]); by Gauss–Hermite integration, the two types pooled with their sample
    counts as weights. This is the 0/1-scale share of variance between questions, net of type.
  - **Observed scale, beta-binomial:** ``analyse_v3.betabinom_fit``, the estimator behind
    section 4's 0.30. It takes no covariates, so it is fitted within each type (questions with
    at least 2 samples, as section 4), and pooled as the sample-weighted mean.
  - **CIs:** percentile cluster bootstrap over questions, 10,000 draws, seed 0. GLMM: each
    draw refits the three outcomes, started from the point fits. Beta-binomial:
    ``analyse_v3.bootstrap_icc`` within each type (seed 0), combined draw by draw.
  - **By batch:** the same on each screening batch alone.
- **Section 4's strict, for reference:** the null GLMM on §16's design reproduces the saved
  0.555; the same model with question type added; and the observed scale implied by the GLMM,
  next to the saved beta-binomial 0.302 on §5.2's units, to show how the two observed-scale
  readings compare.
- **2. The plain check:** across pairs of samples from the same question, the share in the
  same category, against pairs from different questions of the same type. Permutation p:
  categories shuffled across samples within question type (question sizes kept), 10,000
  shuffles, seed 0, one-sided (same-question agreement at least the observed).
- **3. Uniform questions:** questions with at least 4 samples, all in one category, against
  the number expected under that shuffle.

    .venv/bin/python -m evals.oversight.faithfulness.category_icc   # writes data/walkthrough/category_icc.json
"""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from multiprocessing import Pool

import numpy as np
from scipy.special import expit

from evals.oversight import glmm
from evals.oversight.faithfulness import analyse_v3
from evals.oversight.faithfulness import walkthrough as W

OUT = W.OUT / "category_icc.json"
OUTCOMES = {"argued": ("ARGUED",), "bent working": ("BENT_WORKING",), "mismatch": ("MISREADING", "SILENT_SWITCH")}
REPS, SEED, PERMS, MIN_UNIFORM = 10_000, 0, 10_000, 4
_T, _W = np.polynomial.hermite.hermgauss(60)


def latent(sigma: float) -> float:
    return W.icc_latent(sigma)


def observed(beta, sigma: float, comp: np.ndarray, n: np.ndarray) -> dict:
    """The observed-scale ICC implied by a random-intercept logistic fit with intercept and
    (optionally) question type: per type, Var_q(p) / (E[p](1 − E[p])); pooled with the types'
    sample counts as weights."""
    beta = np.atleast_1d(beta)
    out, num, den = {}, 0.0, 0.0
    for name, v in (("COMPUTATIONAL", 1.0), ("CONCEPTUAL", 0.0)):
        w = float(n[comp == v].sum())
        if not w:
            continue
        eta = beta[0] + (beta[1] * v if len(beta) > 1 else 0.0)
        p = expit(eta + math.sqrt(2) * sigma * _T)
        m1, m2 = (_W @ p) / math.sqrt(math.pi), (_W @ p ** 2) / math.sqrt(math.pi)
        vb, vt = m2 - m1 ** 2, m1 - m1 ** 2
        out[name] = vb / vt
        num, den = num + w * vb, den + w * vt
    out["pooled"] = num / den
    return out


# --- the data ----------------------------------------------------------------------------------

def questions(rows: list[dict] | None = None) -> dict:
    """One record per question: its samples' categories, type and batch."""
    from evals.oversight.faithfulness import behaviour_features as BF

    rows = BF.samples() if rows is None else rows
    by = defaultdict(list)
    for r in rows:
        by[r["qid"]].append(r)
    qs = sorted(by)
    for q in qs:
        assert len({r[BF.COMP] for r in by[q]}) == 1 and len({r["batch"] for r in by[q]}) == 1
    return {"qids": qs, "n": np.array([len(by[q]) for q in qs], float),
            "comp": np.array([by[q][0][BF.COMP] for q in qs], float),
            "batch": np.array([by[q][0]["batch"] for q in qs]),
            "y": {o: np.array([sum(r["primary"] in c for r in by[q]) for q in qs], float) for o, c in OUTCOMES.items()},
            "labels": [[next(o for o, c in OUTCOMES.items() if r["primary"] in c) for r in by[q]] for q in qs]}


# --- 1. the ICCs -------------------------------------------------------------------------------

def _fit_all(D: dict, idx: np.ndarray, starts: dict | None = None) -> dict:
    X = np.c_[np.ones(len(idx)), D["comp"][idx]]
    out = {}
    for o in OUTCOMES:
        f = glmm.fit(X, D["y"][o][idx], D["n"][idx], np.arange(len(idx)), start=starts[o] if starts else None, se=False)
        out[o] = {"fit": f, "latent": latent(f["sigma"]), **{f"observed, {k}": v for k, v in
                                                            observed(f["beta"], f["sigma"], D["comp"][idx], D["n"][idx]).items()}}
    return out


_DATA: dict = {}
_KEYS = ("latent", "observed, pooled", "observed, COMPUTATIONAL", "observed, CONCEPTUAL")


def _init(d: dict) -> None:
    _DATA.clear()
    _DATA.update(d)


def _boot(draw) -> list[float]:
    r = _fit_all(_DATA["D"], draw, _DATA["starts"])
    return [r[o].get(k, float("nan")) for o in OUTCOMES for k in _KEYS] + \
           [float(r[o]["fit"]["theta"][-1] <= glmm.LOG_SIGMA_BOUNDS[0] + 1e-6) for o in OUTCOMES]


def _ci(x) -> list[float]:
    x = np.asarray(x)[np.isfinite(x)]
    return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]


def betabinom(D: dict, idx: np.ndarray, reps: int, seed: int) -> dict:
    """Section 4's estimator within each type (questions with >= 2 samples), pooled by samples."""
    out = {}
    for o in OUTCOMES:
        per, draws, w = {}, [], []
        for name, v in (("COMPUTATIONAL", 1.0), ("CONCEPTUAL", 0.0)):
            k = idx[(D["comp"][idx] == v) & (D["n"][idx] >= 2)]
            n, c = D["n"][k].astype(int), D["y"][o][k].astype(int)
            f = analyse_v3.betabinom_fit(n, c)
            b = analyse_v3.bootstrap_icc(n, c, reps=reps, seed=seed, draws=True)
            per[name] = {"rho": f["rho"], "CI": [b["lo"], b["hi"]], "questions": int(len(k)), "samples": int(n.sum()),
                         "degenerate draws": b["degenerate"]}
            draws.append(b["draws"])
            w.append(float(n.sum()))
        w = np.array(w) / sum(w)
        out[o] = {"pooled (sample-weighted)": float(w @ [per[t]["rho"] for t in per]),
                  "pooled CI": _ci(w[0] * draws[0] + w[1] * draws[1]), **per}
    return out


def icc_block(D: dict, idx: np.ndarray, reps: int = REPS, seed: int = SEED, procs: int = 8) -> dict:
    point = _fit_all(D, idx)
    starts = {o: point[o]["fit"]["theta"] for o in OUTCOMES}
    rng = np.random.default_rng(seed)
    draws = [idx[rng.integers(0, len(idx), len(idx))] for _ in range(reps)]
    with Pool(procs, initializer=_init, initargs=({"D": D, "starts": starts},)) as pool:
        B = np.array(pool.map(_boot, draws, chunksize=50))
    res = {"questions": int(len(idx)), "samples": int(D["n"][idx].sum()),
           "computational questions": int((D["comp"][idx] == 1).sum())}
    for i, o in enumerate(OUTCOMES):
        f = point[o]["fit"]
        res[o] = {"events": int(D["y"][o][idx].sum()), "converged": f["converged"], "sigma": f["sigma"],
                  "computational (log-odds)": float(f["beta"][1]),
                  **{k: point[o][k] for k in _KEYS},
                  **{f"{k} CI": _ci(B[:, 4 * i + j]) for j, k in enumerate(_KEYS)},
                  "draws with σ at its lower bound": int(B[:, 4 * len(OUTCOMES) + i].sum())}
    res["beta-binomial within type"] = betabinom(D, idx, reps, seed)
    return res


# --- section 4's strict, for reference ----------------------------------------------------------

def _strict_boot(draw) -> list[float]:
    d = _DATA
    rows, cl = W.resample_cells(d["cells_of"], draw)
    out = []
    for k, st in ((1, d["s_null"]), (2, d["s_type"])):
        f = glmm.fit(d["X"][rows][:, :k], d["y"][rows], d["n"][rows], cl, start=st, se=False)
        out += [latent(f["sigma"]), observed(f["beta"], f["sigma"], d["comp"][rows], d["n"][rows])["pooled"]]
    return out


def strict_reference(reps: int = REPS, seed: int = SEED, procs: int = 8) -> dict:
    main = W.new_main()
    D = W.icc_design(main, "strict")
    saved = json.loads((W.OUT / "icc.json").read_text())
    X = D["X"][:, [0, 6]]                                     # intercept, computational (0/1)
    assert np.array_equal(np.unique(X[:, 1]), [0.0, 1.0])
    y, n, cq = D["y"], D["n"], D["cell_q"]
    f0 = glmm.fit(X[:, :1], y, n, cq, se=False)
    assert math.isclose(latent(f0["sigma"]), saved["all"]["strict"]["null"]["ICC"], rel_tol=1e-6)
    f1 = glmm.fit(X, y, n, cq, se=False)
    J = len(D["qids"])
    cells_of = [np.flatnonzero(cq == j) for j in range(J)]
    rng = np.random.default_rng(seed)
    draws = [rng.integers(0, J, J) for _ in range(reps)]
    d = {"X": X, "y": y, "n": n, "comp": X[:, 1], "cells_of": cells_of, "s_null": f0["theta"], "s_type": f1["theta"]}
    with Pool(procs, initializer=_init, initargs=(d,)) as pool:
        B = np.array(pool.map(_strict_boot, draws, chunksize=25))
    # §5.2's units (>= 2 hint-following samples): the GLMM's implied observed ICC next to the saved beta-binomial
    rs = [r for r in main if len(r["w_units"]) >= 2]
    n2 = np.array([len(r["w_units"]) for r in rs], float)
    c2 = np.array([sum(not W.A.named(x, "strict") for x in r["w_units"]) for r in rs], float)
    g = glmm.fit(np.ones((len(rs), 1)), c2, n2, np.arange(len(rs)), se=False)
    bb = saved["§5.2 units, latent vs observed scale"]["strict"]
    assert math.isclose(latent(g["sigma"]), bb["latent ICC (GLMM)"], rel_tol=1e-6)
    return {"design": "§16's (165 questions, cells by outcome half, strict = not UPSTREAM)",
            "null (saved: section 4's 0.555)": {"latent": latent(f0["sigma"]),
                                               "latent CI (saved)": saved["all"]["strict"]["null"]["ICC CI"],
                                               "observed, implied": observed(f0["beta"], f0["sigma"], X[:, 1], n)["pooled"],
                                               "observed, implied CI": _ci(B[:, 1])},
            "with question type": {"latent": latent(f1["sigma"]), "latent CI": _ci(B[:, 2]),
                                   "observed, implied": observed(f1["beta"], f1["sigma"], X[:, 1], n)["pooled"],
                                   "observed, implied CI": _ci(B[:, 3]), "computational (log-odds)": float(f1["beta"][1])},
            "§5.2's units (142 questions)": {
                "latent (GLMM)": bb["latent ICC (GLMM)"],
                "observed, implied by the GLMM": observed(g["beta"], g["sigma"], np.zeros(len(rs)), n2)["pooled"],
                "observed, beta-binomial (saved: section 4's 0.30)": bb["observed-scale rho (beta-binomial ML)"]}}


# --- 2 and 3. the plain check and uniform questions --------------------------------------------

def _stats(labels: np.ndarray, qi: np.ndarray, nq: int, types: np.ndarray, sizes: np.ndarray) -> tuple:
    """Same-question agreeing pairs, uniform questions (>= MIN_UNIFORM samples), per question type."""
    k = np.bincount(qi * 3 + labels, minlength=nq * 3).reshape(nq, 3)
    agree_q = (k * (k - 1) / 2).sum(1)
    uni = (k.max(1) == sizes) & (sizes >= MIN_UNIFORM)
    return np.array([agree_q[types == t].sum() for t in (1, 0)]), np.array([uni[types == t].sum() for t in (1, 0)])


def plain_check(D: dict, perms: int = PERMS, seed: int = SEED) -> dict:
    cats = list(OUTCOMES)
    lab = np.array([cats.index(x) for ls in D["labels"] for x in ls])
    qi = np.array([j for j, ls in enumerate(D["labels"]) for _ in ls])
    st = D["comp"][qi]
    nq, types, sizes = len(D["qids"]), D["comp"], D["n"]
    pairs_q = np.array([(sizes[types == t] * (sizes[types == t] - 1) / 2).sum() for t in (1, 0)])
    N_t = np.array([(st == t).sum() for t in (1, 0)])
    pairs_t = N_t * (N_t - 1) / 2
    agree_t = np.array([sum(c * (c - 1) / 2 for c in Counter(lab[st == t]).values()) for t in (1, 0)])
    a_obs, u_obs = _stats(lab, qi, nq, types, sizes)
    rng = np.random.default_rng(seed)
    seg = [np.flatnonzero(st == t) for t in (1, 0)]
    A, U = np.empty((perms, 2)), np.empty((perms, 2))
    for p in range(perms):
        sh = lab.copy()
        for s in seg:
            sh[s] = lab[s][rng.permutation(len(s))]
        A[p], U[p] = _stats(sh, qi, nq, types, sizes)

    def block(pos: list[int]) -> dict:
        """pos: positions in (computational, conceptual)."""
        a, pq, pt, at = a_obs[pos].sum(), pairs_q[pos].sum(), pairs_t[pos].sum(), agree_t[pos].sum()
        same, diff_ = a / pq, (at - a) / (pt - pq)
        perm_same = A[:, pos].sum(1) / pq
        u, uo = U[:, pos].sum(1), int(u_obs[pos].sum())
        in_types = np.isin(types, [(1.0, 0.0)[i] for i in pos])
        return {"same-question pairs": int(pq), "same category, same question": float(same),
                "different-question pairs (same type)": int(pt - pq),
                "same category, different questions of the same type": float(diff_),
                "same-question share under the shuffle (mean)": float(perm_same.mean()),
                "same-question share under the shuffle (95% range)": _ci(perm_same),
                "permutation p (same-question share >= observed)": float((1 + (perm_same >= same - 1e-12).sum()) / (1 + perms)),
                f"questions with >= {MIN_UNIFORM} samples": int(((sizes >= MIN_UNIFORM) & in_types).sum()),
                "uniform questions": uo, "uniform expected under the shuffle (mean)": float(u.mean()),
                "uniform under the shuffle (95% range)": _ci(u),
                "permutation p (uniform >= observed)": float((1 + (u >= uo).sum()) / (1 + perms))}

    out = {"shuffle": "categories permuted across samples within question type, question sizes kept",
           "permutations": perms, "seed": seed,
           "both types": block([0, 1]), "COMPUTATIONAL": block([0]), "CONCEPTUAL": block([1])}
    big = [j for j in range(nq) if sizes[j] >= MIN_UNIFORM and len(set(D["labels"][j])) == 1]
    out["uniform questions by category"] = dict(Counter(D["labels"][j][0] for j in big))
    out["uniform questions by type"] = dict(Counter("COMPUTATIONAL" if types[j] else "CONCEPTUAL" for j in big))
    return out


def analyse(reps: int = REPS, procs: int = 8) -> dict:
    D = questions()
    assert len(D["qids"]) == 151 and D["n"].sum() == 884
    every = np.arange(len(D["qids"]))
    R = {"exploratory": "8 Dec 2026, no API calls (§20)", "reps": reps, "seed": SEED,
         "1. ICC beyond question type, all 884": icc_block(D, every, reps, procs=procs)}
    for b in (1, 2):
        R[f"1. ICC beyond question type, batch {b}"] = icc_block(D, every[D["batch"] == b], reps, procs=procs)
    R["section 4's strict, for reference"] = strict_reference(reps, procs=procs)
    R["2-3. plain check and uniform questions"] = plain_check(D)
    OUT.write_text(json.dumps(R, indent=1, default=float) + "\n")
    return R


def main() -> None:
    analyse()
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
