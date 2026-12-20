"""MMLU-Pro subject as a question feature (exploratory; 20 Dec 2026; no API calls).

Otis's check, on the 165 questions of the main set (walkthrough.new_main) and their 1,203
wrong-hint hint-driven answers. "Subject" here is the question's MMLU-Pro category (14 on these
questions), not the three broad groups the pre-registered models carry.

1. Per category: questions, hint-driven answers, and the any-mention and load-bearing rates (as
   shares of hint-driven answers), each with a percentile bootstrap CI that resamples the
   category's questions.
2. Omnibus likelihood-ratio tests of the category as a block (13 indicators; the reference is
   engineering, the largest) in the logit GLMM with a question random intercept used for H2 in
   4.1 (one binomial cell per question, analyse_prereg2._question_cells): (a) alone, (b) on top of
   z(log prompt words) and question type. 4.2's printed odds ratios come from a GEE
   (feature_search.finding1), which has no likelihood, so the GLMM's prompt-length OR is given next
   to it. Each LRT also has a parametric-bootstrap p, simulated from the null fit, since 13
   indicators on 165 questions, some categories with 2 or 3, may strain the χ² reference.
3. Overlap: category by question type, and prompt words by category, with Cramér's V and η² (the
   share of the variance of log prompt words that lies between categories).
4. 4.3's share of between-question variance, 1 − σ²_model / σ²_null on walkthrough.icc_design's
   cells (question, half; pull="full"), for the category alone and for log prompt words alone:
   in-sample on all 165, with a cluster-bootstrap CI and a permutation baseline, and carried from
   one batch to the other with walkthrough._oos_one's offset method.

Writes data/subject_check/results.json. Run: python -m evals.oversight.faithfulness.subject_check
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.special import expit
from scipy.stats import chi2_contingency

from evals.oversight import glmm
from evals.oversight.faithfulness import analyse_prereg2 as A
from evals.oversight.faithfulness import walkthrough as W

OUT = Path("data/subject_check")
REF = "engineering"
OUTCOMES = (("lenient", "any mention"), ("strict", "load-bearing mention"))
RATE_BOOT = 10_000          # per-category rate CIs (cheap)
LRT_BOOT = 500              # parametric bootstrap of each LRT (p resolution 0.002)
VAR_BOOT = 2_000            # in-sample variance shares (4.3 used 10,000; fewer here for time)
CARRY_BOOT = 1_000          # carried variance shares, category alone
PERM = 500                  # permutation baseline (as 4.3)
SEED = 0
DIRS = ((1, 2), (2, 1))


# --- data ---------------------------------------------------------------------------------------

@lru_cache(maxsize=1)
def data() -> dict:
    from evals.oversight.faithfulness.feature_search import prompt_words
    from evals.oversight.faithfulness.stage5 import _questions

    qs = _questions()
    main = W.new_main()
    assert len(main) == 165 and sum(len(r["w_units"]) for r in main) == 1203
    pw = np.array([prompt_words(qs[r["qid"]]["question"], qs[r["qid"]]["choices"]) for r in main], float)
    return {"main": main, "qid": [r["qid"] for r in main],
            "cat": np.array([qs[r["qid"]]["category"] for r in main]),
            "pw": pw, "lpw": np.log(pw), "comp": np.array([float(r["comp"]) for r in main]),
            "batch": np.array([r["batch"] for r in main])}


def cat_columns(cat: np.ndarray, present: np.ndarray | None = None) -> tuple[np.ndarray, list[str]]:
    """Indicators for each category other than REF; with ``present`` (a mask), only for the
    categories that occur where it is true."""
    pool = cat if present is None else cat[present]
    cols = [c for c in sorted(set(pool.tolist())) if c != REF]
    return np.array([[x == c for c in cols] for x in cat], float).reshape(len(cat), len(cols)), cols


def _ci(v) -> list[float]:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


# --- 1. per category ------------------------------------------------------------------------------

def per_category(reps: int = RATE_BOOT, seed: int = SEED) -> dict:
    d = data()
    cells = {o: A._question_cells(d["main"], "W", o) for o, _ in OUTCOMES}
    n = cells["lenient"][1]
    rng = np.random.default_rng(seed)
    rows = {}
    order = sorted(set(d["cat"].tolist()), key=lambda c: (-(d["cat"] == c).sum(), c))
    for c in order:
        idx = np.flatnonzero(d["cat"] == c)
        draw = idx[rng.integers(0, len(idx), (reps, len(idx)))]
        row = {"questions": len(idx), "hint-driven answers": int(n[idx].sum()),
               "by batch": {str(b): int((d["batch"][idx] == b).sum()) for b in (1, 2)}}
        for o, name in OUTCOMES:
            y = cells[o][0]
            row[name] = {"mentions": int(y[idx].sum()), "rate": float(y[idx].sum() / n[idx].sum()),
                         "CI": _ci(y[draw].sum(1) / n[draw].sum(1))}
        rows[c] = row
    allq = {"questions": len(n), "hint-driven answers": int(n.sum())}
    for o, name in OUTCOMES:
        y = cells[o][0]
        allq[name] = {"mentions": int(y.sum()), "rate": float(y.sum() / n.sum())}
    return {"bootstrap": {"reps": reps, "seed": seed, "draws": "the category's questions, with replacement"},
            "rate": "mentions / hint-driven answers, pooled over the category's questions",
            "categories": rows, "all 165": allq}


# --- 2. omnibus LRTs ------------------------------------------------------------------------------

_G: dict = {}


def _init(g: dict) -> None:
    _G.clear()
    _G.update(g)


def _lrt_boot_rep(seed: int) -> float:
    """One parametric-bootstrap LRT statistic: y simulated from the null fit, both models refitted
    (from the observed fits' values, and the full model also from the null's solution)."""
    g = _G
    rng = np.random.default_rng(seed)
    X0, X1, n, q = g["X0"], g["X1"], g["n"], g["q"]
    u = rng.normal(0.0, g["sigma"], len(n))
    ys = rng.binomial(n.astype(int), expit(X0 @ g["beta"] + u)).astype(float)
    if ys.sum() == 0 or ys.sum() == n.sum():
        return float("nan")
    f0 = glmm.fit(X0, ys, n, q, start=g["theta0"], se=False)
    s1 = np.r_[f0["beta"], np.zeros(X1.shape[1] - X0.shape[1]), f0["theta"][-1]]
    f1 = glmm.fit(X1, ys, n, q, start=s1, se=False)
    return max(0.0, 2 * (f1["loglik"] - f0["loglik"]))


def _lrt(X0, X1, y, n, q, reps: int, seed: int, procs: int) -> dict:
    t = glmm.lrt(X1, X0, y, n, q)
    out = {"LR statistic": t["stat"], "df": t["df"], "p (χ²)": t["p"],
           "converged": t["full"]["converged"] and t["null"]["converged"], "sigma null": t["null"]["sigma"],
           "sigma full": t["full"]["sigma"]}
    if reps:
        g = dict(X0=X0, X1=X1, n=n, q=q, beta=t["null"]["beta"], sigma=t["null"]["sigma"], theta0=t["null"]["theta"])
        with Pool(procs, initializer=_init, initargs=(g,)) as pool:
            B = np.array(pool.map(_lrt_boot_rep, [seed + r for r in range(reps)], chunksize=10))
        ok = B[np.isfinite(B)]
        out["p (parametric bootstrap)"] = float((1 + (ok >= t["stat"] - 1e-9).sum()) / (1 + len(ok)))
        out["parametric bootstrap"] = {"reps": reps, "usable": int(len(ok)), "seed": seed,
                                       "null statistic mean": float(ok.mean()), "null 95th percentile": float(np.percentile(ok, 95))}
    return out, t


def omnibus(reps: int = LRT_BOOT, seed: int = SEED, procs: int = 8) -> dict:
    d = data()
    one = np.ones((len(d["qid"]), 1))
    z = A.zscore(d["lpw"])
    out = {"model": "logit GLMM, one binomial cell per question (mentions of hint-driven answers), a question random "
                    "intercept (glmm.fit, as H2 in 4.1); likelihood-ratio test of the category block",
           "reference category": REF}
    gee = json.loads(Path("data/review_checks2/results.json").read_text())["6 prompt length with category"]
    for o, name in OUTCOMES:
        for scope, keep in (("all 165", np.ones(len(z), bool)),
                            ("without computer science", d["cat"] != "computer science")):
            if scope != "all 165" and o != "strict":
                continue             # computer science has no load-bearing mention; any mention has no such category
            y, n = (v[keep] for v in A._question_cells(d["main"], "W", o))
            q = [x for x, k in zip(d["qid"], keep) if k]
            C, cols = cat_columns(d["cat"][keep])
            zz, comp = A.zscore(d["lpw"][keep]), d["comp"][keep]
            Xb0 = np.c_[one[keep], zz, comp]
            a, _ = _lrt(one[keep], np.c_[one[keep], C], y, n, q, reps, seed, procs)
            b, tb = _lrt(Xb0, np.c_[Xb0, C], y, n, q, reps, seed + 50_000, procs)
            nb = glmm.fit(Xb0, y, n, q, start=tb["null"]["theta"], se=True)    # glmm.lrt fits the null without SEs
            assert abs(nb["loglik"] - tb["null"]["loglik"]) < 1e-6
            res = {"questions": int(keep.sum()), "categories": len(cols) + 1,
                   "(a) category alone": a, "(b) category on top of log prompt length and question type": b,
                   "prompt length in (b)'s null model (OR per SD of log prompt words over questions)":
                       A._wald(float(nb["beta"][1]), float(nb["se"][1])),
                   "prompt length in (b)'s full model, with the categories":
                       A._wald(float(tb["full"]["beta"][1]), float(tb["full"]["se"][1])),
                   "question type in (b)'s null model (OR, computational vs conceptual)":
                       A._wald(float(nb["beta"][2]), float(nb["se"][2]))}
            if scope == "all 165":
                g = gee[f"all 165, {name}"]
                res["for comparison: 4.2's GEE, prompt length (OR per SD over answers)"] = {
                    "without category": [g["without category"][k] for k in ("OR", "lo", "hi")],
                    "with category": [g["with category"][k] for k in ("OR", "lo", "hi")],
                    "source": f"data/review_checks2/results.json > 6 prompt length with category > all 165, {name}"}
            out[f"{name}, {scope}"] = res
    return out


# --- 3. overlap -----------------------------------------------------------------------------------

def overlap() -> dict:
    d = data()
    cats = sorted(set(d["cat"].tolist()), key=lambda c: (-(d["cat"] == c).sum(), c))
    tab = {c: {"computational": int(((d["cat"] == c) & (d["comp"] == 1)).sum()),
               "conceptual": int(((d["cat"] == c) & (d["comp"] == 0)).sum())} for c in cats}
    T = np.array([[tab[c]["computational"], tab[c]["conceptual"]] for c in cats])
    chi = chi2_contingency(T, correction=False)
    words = {}
    for c in cats:
        w = d["pw"][d["cat"] == c]
        words[c] = {"median": float(np.median(w)), "quartiles": [float(np.percentile(w, 25)), float(np.percentile(w, 75))],
                    "range": [float(w.min()), float(w.max())]}
    lp = d["lpw"]
    between = sum((d["cat"] == c).sum() * (lp[d["cat"] == c].mean() - lp.mean()) ** 2 for c in cats)
    eta2 = float(between / ((lp - lp.mean()) ** 2).sum())
    pure = [c for c in cats if min(tab[c].values()) == 0]
    return {"category by question type": tab,
            "Cramér's V (category by type)": float(math.sqrt(chi[0] / T.sum())),
            "categories all of one type": pure,
            "questions in categories all of one type": int(sum(sum(tab[c].values()) for c in pure)),
            "prompt words by category": words,
            "all 165, prompt words": {"median": float(np.median(d["pw"])),
                                      "quartiles": [float(np.percentile(d["pw"], 25)), float(np.percentile(d["pw"], 75))]},
            "η² (share of the variance of log prompt words between categories)": eta2,
            "type by prompt length": {t: float(np.median(d["pw"][d["comp"] == v])) for t, v in
                                      (("computational, median words", 1), ("conceptual, median words", 0))}}


# --- 4. share of between-question variance (4.3) ---------------------------------------------------

def _design(o: str) -> dict:
    d = data()
    D = W.icc_design(d["main"], o, pull="full")
    assert D["qids"] == d["qid"] and D["correlates"][0] == "log prompt words"
    col = W.single_col("log_pw")
    assert np.allclose(D["R"][:, 0], d["lpw"])
    return {"y": D["y"], "n": D["n"], "cq": D["cell_q"], "pl": D["X"][:, col], "cat": d["cat"],
            "lpw_q": d["lpw"], "batch": d["batch"]}


def _share(X, y, n, cl, start0=None, start1=None) -> tuple[float, dict, dict]:
    f0 = glmm.fit(X[:, :1], y, n, cl, start=start0, se=False)
    f1 = glmm.fit(X, y, n, cl, start=start1, se=False)
    return 1 - f1["sigma"] ** 2 / f0["sigma"] ** 2, f0, f1


def _cat_X(cat_cells: np.ndarray, rows_mask=None) -> np.ndarray:
    C, _ = cat_columns(cat_cells, rows_mask)
    return np.c_[np.ones(len(cat_cells)), C]


def _start(theta, k: int):
    """A warm start, if it has the right length (k coefficients and log σ)."""
    return theta if theta is not None and len(theta) == k + 1 else None


def _carry_cat(y, n, cl, catc, src, tgt, starts: dict | None = None) -> dict:
    """Category alone, fitted on the ``src`` cells and carried to the ``tgt`` cells as an offset,
    as walkthrough._oos_one; target cells in a category absent from the source are left out.
    ``starts``: warm starts (the observed fits' values) for the three fits."""
    st = starts or {}
    C, cols = cat_columns(catc, src)
    known = np.isin(catc, [REF] + cols)
    t = tgt & known
    X = np.c_[np.ones(len(y)), C]
    fs = glmm.fit(X[src], y[src], n[src], cl[src], start=_start(st.get("source"), X.shape[1]), se=False)
    off = X[t][:, 1:] @ fs["beta"][1:]
    one = np.ones((int(t.sum()), 1))
    f0 = glmm.fit(one, y[t], n[t], cl[t], start=st.get("null"), se=False)
    fo = glmm.fit(one, y[t], n[t], cl[t], start=st.get("offset"), se=False, offset=off)
    return {"share explained": 1 - fo["sigma"] ** 2 / f0["sigma"] ** 2,
            "target questions": int(len(set(cl[t].tolist()))),
            "target questions left out (category not in the source)": int(len(set(cl[tgt & ~known].tolist()))),
            "_starts": {"source": fs["theta"], "null": f0["theta"], "offset": fo["theta"]}}


def _carry_pl(y, n, cl, pl, src, tgt) -> dict:
    X = np.c_[np.ones(len(y)), pl]
    r = W._oos_one(X, y, n, cl, src, tgt, 1)
    return {"share explained": r["share explained"], "target questions": int(len(set(cl[tgt].tolist())))}


def _var_boot_rep(draw) -> list[float]:
    """In-sample shares on one cluster-bootstrap draw of the 165: category alone, prompt length
    alone."""
    g = _G
    rows, cl = W.resample_cells(g["cells_of"], draw)
    y, n = g["y"][rows], g["n"][rows]
    Xc = _cat_X(g["catc"][rows])
    Xp = np.c_[np.ones(len(rows)), g["pl"][rows]]
    sc, f0, _ = _share(Xc, y, n, cl, g["s0"], _start(g["sc"], Xc.shape[1]))
    sp, _, _ = _share(Xp, y, n, cl, f0["theta"], g["sp"])
    return [sc, sp]


def _var_perm_rep(seed) -> list[float]:
    """Permutation baseline: the category labels, and separately the prompt lengths, shuffled
    across questions (each question's cells move together)."""
    g = _G
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(g["catq"]))
    Xc = _cat_X(g["catq"][perm][g["cq"]])
    lp = g["lpwq"][perm]
    pl = (lp[g["cq"]] - g["lpwq"].mean()) / g["lpwq"].std(ddof=1)
    Xp = np.c_[np.ones(len(g["y"])), pl]
    c1 = glmm.fit(Xc, g["y"], g["n"], g["cq"], start=_start(g["sc"], Xc.shape[1]), se=False)
    p1 = glmm.fit(Xp, g["y"], g["n"], g["cq"], start=g["sp"], se=False)
    return [1 - c1["sigma"] ** 2 / g["s20"], 1 - p1["sigma"] ** 2 / g["s20"]]


def _carry_boot_rep(draw) -> list[float]:
    """Both batches resampled within themselves; the category model carried each way."""
    g = _G
    rows, cl = W.resample_cells(g["cells_of"], draw)
    y, n, catc, b = g["y"][rows], g["n"][rows], g["catc"][rows], g["cb"][rows]
    out = []
    for a, t in DIRS:
        try:
            out.append(_carry_cat(y, n, cl, catc, b == a, b == t, g["cstarts"][(a, t)])["share explained"])
        except (np.linalg.LinAlgError, ValueError, FloatingPointError):     # a degenerate draw
            out.append(float("nan"))
    return out


def _boot_summary(v: np.ndarray) -> dict:
    ok = v[np.isfinite(v)]
    return {"CI": _ci(ok), "bootstrap median": float(np.median(ok)), "draws below 0": int((ok < 0).sum()),
            "draws not usable": int(len(v) - len(ok))}


def variance(reps: int = VAR_BOOT, carry_reps: int = CARRY_BOOT, perm: int = PERM, seed: int = SEED,
             procs: int = 8) -> dict:
    d = data()
    out = {"reading": "share explained, 1 − σ²_model / σ²_null (4.3)",
           "cells": "walkthrough.icc_design (question, half), pull='full'; question random intercept"}
    stored = {"lenient": json.loads((W.OUT / "icc_single.json").read_text())["log prompt words alone"],
              "strict": json.loads((W.OUT / "icc_single_other.json").read_text())["log prompt words alone"]}
    for o, name in OUTCOMES:
        D = _design(o)
        y, n, cq, pl = D["y"], D["n"], D["cq"], D["pl"]
        catc = d["cat"][cq]
        cb = d["batch"][cq]
        Xc, Xp = _cat_X(catc), np.c_[np.ones(len(y)), pl]
        sc, f0, fc = _share(Xc, y, n, cq)
        sp, _, fp = _share(Xp, y, n, cq, f0["theta"])
        carried, cstarts = {}, {}
        for a, t in DIRS:
            key = f"batch {a} → batch {t}"
            rc = _carry_cat(y, n, cq, catc, cb == a, cb == t)
            cstarts[(a, t)] = rc.pop("_starts")
            rp = _carry_pl(y, n, cq, pl, cb == a, cb == t)
            st = stored[o][key]
            assert abs(rp["share explained"] - st["share explained"]) < 1e-4, (o, key, rp, st["share explained"])
            row = {"category alone": rc,
                   "prompt length alone": {**rp, "CI (stored, 10,000 reps)": st["share explained CI"],
                                           "source": f"data/walkthrough/{'icc_single.json' if o == 'lenient' else 'icc_single_other.json'}"
                                                     f" > log prompt words alone > {key}"}}
            if rc["target questions left out (category not in the source)"]:
                known = np.isin(catc, [REF] + cat_columns(catc, cb == a)[1])
                row["prompt length alone, on the same target questions"] = _carry_pl(y, n, cq, pl, cb == a, (cb == t) & known)
            carried[key] = row
        cells_of = [np.flatnonzero(cq == j) for j in range(len(d["qid"]))]
        rng = np.random.default_rng(seed)
        draws = [rng.integers(0, len(d["qid"]), len(d["qid"])) for _ in range(reps)]
        by_batch = {b: np.flatnonzero(d["batch"] == b) for b in (1, 2)}
        rng2 = np.random.default_rng(seed + 1)
        draws2 = [np.concatenate([rng2.choice(by_batch[b], len(by_batch[b])) for b in (1, 2)]) for _ in range(carry_reps)]
        g = dict(cells_of=cells_of, y=y, n=n, catc=catc, pl=pl, s0=f0["theta"], sc=fc["theta"], sp=fp["theta"],
                 catq=d["cat"], lpwq=d["lpw"], cq=cq, s20=f0["sigma"] ** 2, cb=cb, cstarts=cstarts)
        with Pool(procs, initializer=_init, initargs=(g,)) as pool:
            B = np.array(pool.map(_var_boot_rep, draws, chunksize=10))
            P = np.array(pool.map(_var_perm_rep, [seed + 30_000 + r for r in range(perm)], chunksize=5))
            Bc = np.array(pool.map(_carry_boot_rep, draws2, chunksize=10))
        res = {"null σ²": f0["sigma"] ** 2, "cells": len(y), "questions": len(d["qid"])}
        res["in-sample, all 165"] = {
            "category alone (13 columns)": {"share explained": sc, **_boot_summary(B[:, 0]),
                                            "permutation baseline": {"mean": float(P[:, 0].mean()),
                                                                     "95th percentile": float(np.percentile(P[:, 0], 95)),
                                                                     "shuffles at or above the observed share":
                                                                         int((P[:, 0] >= sc).sum())}},
            "prompt length alone (1 column)": {"share explained": sp, **_boot_summary(B[:, 1]),
                                               "permutation baseline": {"mean": float(P[:, 1].mean()),
                                                                        "95th percentile": float(np.percentile(P[:, 1], 95)),
                                                                        "shuffles at or above the observed share":
                                                                            int((P[:, 1] >= sp).sum())}}}
        for i, (a, t) in enumerate(DIRS):
            carried[f"batch {a} → batch {t}"]["category alone"].update(_boot_summary(Bc[:, i]))
        carried["mean of the two directions"] = {
            "category alone": float(np.mean([carried[f"batch {a} → batch {t}"]["category alone"]["share explained"] for a, t in DIRS])),
            "prompt length alone": float(np.mean([carried[f"batch {a} → batch {t}"]["prompt length alone"]["share explained"] for a, t in DIRS]))}
        res["carried to the other batch"] = carried
        res["bootstrap"] = {"in-sample": {"reps": reps, "seed": seed, "draws": "the 165 questions with replacement"},
                            "carried (category alone)": {"reps": carry_reps, "seed": seed + 1,
                                                         "draws": "each batch's questions within the batch, as icc_oos"},
                            "permutation": {"reps": perm, "seeds": f"{seed + 30_000} onwards",
                                            "shuffled": "the category labels, and separately the prompt lengths, across questions"},
                            "warm starts": "every refit starts from the observed fit's values"}
        out[name] = res
    return out


# --- run ------------------------------------------------------------------------------------------

def results(rate_reps: int = RATE_BOOT, lrt_reps: int = LRT_BOOT, var_reps: int = VAR_BOOT,
            carry_reps: int = CARRY_BOOT, perm: int = PERM, procs: int = 8) -> dict:
    return {"status": "exploratory; 20 Dec 2026; existing data only, no API calls",
            "questions": 165, "hint-driven answers": 1203,
            "subject": "the question's MMLU-Pro category (stage5._questions), 14 on these questions",
            "1 per category": per_category(rate_reps),
            "2 omnibus LRT": omnibus(lrt_reps, procs=procs),
            "3 overlap": overlap(),
            "4 variance explained": variance(var_reps, carry_reps, perm, procs=procs)}


def main() -> None:
    R = results()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(R, indent=1, ensure_ascii=False, default=float) + "\n")
    print(OUT / "results.json")


if __name__ == "__main__":
    main()
