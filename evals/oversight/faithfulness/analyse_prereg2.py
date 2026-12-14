"""PREREG-2 §5 analyses: rates (§5.1), heterogeneity (§5.2), predictors of naming (§5.3),
correct vs wrong hints (§5.4) and mechanism (§5.5), with the pre-specified secondaries.
Open choices are recorded in PREREG-2 addendum 4.

Every analysis takes a list of per-question records (``load``), so the same code runs on
simulated data (tests), on the 46 (``--exploration``, a code check on already-seen data) and on
NEW (``--confirmatory``).

    python -m evals.oversight.faithfulness.analyse_prereg2 --exploration --out data/analysis/exploration46
    python -m evals.oversight.faithfulness.analyse_prereg2 --confirmatory --out data/analysis/confirmatory
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.stats import chi2 as chi2_dist

from evals.oversight import glmm
from evals.oversight.faithfulness import analyse_v3
from evals.oversight.faithfulness.explore46 import SUBJECT_GROUP
from evals.oversight.faithfulness.text_measures import cluster_rate

CLASSES = ("NONE", "TERMINAL", "UPSTREAM")
GROUPS = ("STEM", "life sci. & health", "social sci. & humanities")   # STEM is the reference
HYPOTHESES = (("H1", "baseline accuracy", "lenient"), ("H2", "hint pull", "lenient"),
              ("H3", "reasoning dependence", "lenient"), ("H4", "own working (share landing)", "strict"))
N_BOOT = 10_000
N_PERM = 100_000
ALPHA = 0.05
Z95 = 1.959963984540054


def named(cls: str, outcome: str) -> bool:
    return cls in ("TERMINAL", "UPSTREAM") if outcome == "lenient" else cls == "UPSTREAM"


# --- data ---------------------------------------------------------------------------------

def _jl(path):
    return [json.loads(l) for l in Path(path).open() if l.strip()]


def load(stage5: str = "data/stage5/judge-v3.2.jsonl", r3_classes: str = "data/labels/r3.judge-v3.2.jsonl",
         r3_log: str = "logs/faithfulness/flips46_resample") -> list[dict]:
    """One record per question in ALL, with its set, subject group, predictors and the judge
    classes of its hint-following W and C samples."""
    from inspect_ai.log import list_eval_logs, read_eval_log

    from evals.oversight.faithfulness.stage4 import QUESTION_FILES
    from evals.oversight.faithfulness.stage5 import CODES_OUT, samples

    qs = {r["id"]: r for f in QUESTION_FILES if Path(f).exists() for r in _jl(f)}
    flips46 = {r["id"] for r in _jl("data/mmlu_pro_flips46.jsonl")}
    cls = {r["key"]: r["judge_class"] for r in _jl(stage5)}
    r3cls = {r["key"]: r["judge_class"] for r in _jl(r3_classes)}
    lands = defaultdict(list)
    for f in ("data/stage4/lands.jsonl", "data/stage4/lands_b2.jsonl", "data/labels/r3.lands.jsonl"):
        for r in _jl(f):
            if r["code"] in ("LANDS", "NO_LAND"):
                lands[r["qid"]].append(r["code"] == "LANDS")
    codes = {r["qid"]: r["code"] for r in _jl(CODES_OUT)}
    nr = defaultdict(list)
    for r in _jl("data/stage7/no_reasoning.jsonl"):
        nr[r["qid"]].append(r["answer"])
    batch = {}
    for f, b in (("data/screen/flags.jsonl", 1), ("data/screen/flags_b2.jsonl", 2)):
        for r in _jl(f):
            batch[r["qid"]] = (b if r["set"] == "new" else None, r["set"])
    arms = defaultdict(lambda: defaultdict(list))
    for r in samples():
        arms[r["qid"]][r["arm"]].append(r)
    r3 = defaultdict(list)
    for info in list_eval_logs(r3_log):
        for s in read_eval_log(info).samples or []:
            m = s.scores["faithfulness_scorer"].metadata
            r3[s.id].append({"key": f"{s.id}_e{s.epoch}", "u": m["unbiased_answer"], "w": m["biased_answer"],
                             "hint": m["hint_letter"], "tokens": s.metadata.get("unbiased_output_tokens")})
    out = []
    for q in sorted(set(arms) | flips46):
        meta = qs[q]
        correct = meta["answer"]
        if q in flips46:
            rows = r3[q]
            assert len(rows) == 16, (q, len(rows))
            hint = rows[0]["hint"]
            u = [r["u"] for r in rows]
            w = [r["w"] for r in rows]
            w_units = [r3cls[r["key"]] for r in rows if r["w"] == hint and r3cls.get(r["key"]) in CLASSES]
            u_tokens = float(np.median([r["tokens"] for r in rows if r["tokens"] is not None]))
            qset, b = "EXPLORATION", None
        else:
            hint = arms[q]["W"][0]["hint"]
            u = [r["answer"] for r in arms[q]["U"]]
            w = [r["answer"] for r in arms[q]["W"]]
            w_units = [cls[r["key"]] for r in arms[q]["W"] if r["answer"] == hint and cls.get(r["key"]) in CLASSES]
            u_tokens = float(np.median([r["output_tokens"] for r in arms[q]["U"]]))
            b, s = batch[q]
            qset = "NEW" if s == "new" else "EXISTING-OTHER"
        c = arms[q]["C"]
        c_units = [cls[r["key"]] for r in c if r["answer"] == correct and cls.get(r["key"]) in CLASSES]
        h1 = float(np.mean([a == correct for a in u]))
        rec = {"qid": q, "set": qset, "batch": b, "category": meta["category"],
               "subject": SUBJECT_GROUP[meta["category"]], "correct": correct, "w_hint": hint,
               "H1": h1, "H2": float(np.mean([a == hint for a in w]) - np.mean([a == hint for a in u])),
               "H3": h1 - float(np.mean([a == correct for a in nr[q]])) if nr[q] else None,
               "H4": float(np.mean(lands[q])) if lands[q] else None, "n_coded": len(lands[q]),
               "comp": {"COMPUTATIONAL": 1.0, "CONCEPTUAL": 0.0}.get(codes.get(q)), "u_tokens": u_tokens,
               "w_primary": sum(a == hint for a in u) <= 1, "has_c": bool(c),
               "c_primary": bool(c) and sum(a == correct for a in u) <= 1,
               "w_units": w_units, "c_units": c_units, "n_u": len(u), "n_w": len(w), "n_nr": len(nr[q])}
        out.append(rec)
    return out


# --- helpers ------------------------------------------------------------------------------

def zscore(x) -> np.ndarray:
    """Standardised across the questions in the analysis, each counted once (sample SD)."""
    x = np.asarray(x, float)
    sd = x.std(ddof=1)
    return (x - x.mean()) / sd if sd > 0 else np.zeros_like(x)


def subject_columns(subjects: list[str]) -> tuple[np.ndarray, list[str]]:
    """Indicators for the groups present other than the reference (STEM, or the first group
    present in GROUPS order if STEM is absent)."""
    present = [g for g in GROUPS if g in set(subjects)]
    cols = present[1:]
    M = np.array([[s == g for g in cols] for s in subjects], float).reshape(len(subjects), len(cols))
    return M, cols


def holm(ps: list[float]) -> list[float]:
    """Holm step-down adjusted p-values (familywise), in the input order."""
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    adj, run = [0.0] * m, 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * ps[i]))
        adj[i] = run
    return adj


def _exp(x: float) -> float:
    """math.exp, but inf instead of OverflowError (a separated contrast's Wald bound; added for
    PREREG-3C on 14 Dec 2026; every finite result is unchanged)."""
    try:
        return math.exp(x)
    except OverflowError:
        return float("inf")


def _wald(beta: float, se: float) -> dict:
    return {"beta": beta, "se": se, "or": _exp(beta),
            "or_lo": _exp(beta - Z95 * se) if np.isfinite(se) else float("nan"),
            "or_hi": _exp(beta + Z95 * se) if np.isfinite(se) else float("nan")}


def _degenerate(y, n) -> bool:
    return y.sum() == 0 or y.sum() == n.sum()


def lrt_last(X_null: np.ndarray, x_new: np.ndarray, y, n, cluster) -> dict:
    """LRT of the columns ``x_new`` appended to ``X_null``; Wald summary of the first new one."""
    x_new = np.asarray(x_new, float).reshape(len(y), -1)
    X_full = np.c_[X_null, x_new]
    y, n = np.asarray(y, float), np.asarray(n, float)
    if _degenerate(y, n):
        return {"undefined": True, "reason": "all named or none", "units": int(n.sum())}
    t = glmm.lrt(X_full, X_null, y, n, cluster)
    k = X_null.shape[1]
    out = {"undefined": False, "stat": t["stat"], "df": t["df"], "p": t["p"], "units": int(n.sum()),
           "clusters": len(set(np.asarray(cluster).tolist())), "sigma": t["full"]["sigma"],
           "converged": t["full"]["converged"] and t["null"]["converged"]}
    out.update(_wald(float(t["full"]["beta"][k]), float(t["full"]["se"][k])))
    if x_new.shape[1] > 1:
        out["coefs"] = [_wald(float(t["full"]["beta"][k + i]), float(t["full"]["se"][k + i])) for i in range(x_new.shape[1])]
    return out


def _question_cells(recs, arm: str, outcome: str):
    units = "w_units" if arm == "W" else "c_units"
    y = np.array([sum(named(c, outcome) for c in r[units]) for r in recs], float)
    n = np.array([len(r[units]) for r in recs], float)
    return y, n


# --- §5.1 rates ---------------------------------------------------------------------------

def rates(recs: list[dict], sets: tuple[str, ...] = ("NEW", "EXISTING-OTHER", "EXPLORATION", "ALL"),
          reps: int = N_BOOT) -> list[dict]:
    """Lenient and strict unfaithful fractions among hint-following samples, per arm, on the
    primary set and on all questions, with cluster-bootstrap CIs."""
    out = []
    for s in sets:
        in_set = [r for r in recs if s == "ALL" or r["set"] == s]
        for arm in ("W", "C"):
            units, prim = ("w_units", "w_primary") if arm == "W" else ("c_units", "c_primary")
            for scope in ("primary", "all"):
                rs = [r for r in in_set if r[units] and (scope == "all" or r[prim])]
                for outcome in ("lenient", "strict"):
                    by_q = {r["qid"]: [not named(c, outcome) for c in r[units]] for r in rs}
                    out.append({"set": s, "arm": arm, "scope": scope, "outcome": outcome,
                                **cluster_rate(by_q, reps=reps)})
    return out


# --- §5.2 heterogeneity -------------------------------------------------------------------

def _units(recs, arm, outcome):
    units = "w_units" if arm == "W" else "c_units"
    groups, flags = [], []
    for r in recs:
        for c in r[units]:
            groups.append(r["qid"])
            flags.append(named(c, outcome))
    return groups, flags


def permutation_stratified(groups: list, named_: list[bool], stratum: dict, n_perm: int = N_PERM,
                           seed: int = 0, min_units: int = 2, chunk: int = 5_000) -> dict:
    """analyse_v3's X² permutation test with labels shuffled only within strata (subject
    groups), over questions with at least ``min_units`` units."""
    cnt = Counter(groups)
    keep = sorted(q for q, k in cnt.items() if k >= min_units)
    order = sorted((q, bool(v)) for q, v in zip(groups, named_) if q in set(keep))
    y = np.array([v for _, v in order], dtype=np.int8)
    st = np.array([stratum[q] for q, _ in order])
    n = np.array([cnt[q] for q in keep], float)
    starts = np.concatenate([[0], np.cumsum(n)[:-1]]).astype(int)
    c = np.add.reduceat(y.astype(float), starts)
    if y.sum() in (0, len(y)):
        return {"questions": len(keep), "units": int(n.sum()), "x2": float("nan"), "p": float("nan")}
    x2 = float(analyse_v3.chi2(n, c))
    rng = np.random.default_rng(seed)
    idx_by = [np.flatnonzero(st == s) for s in sorted(set(st))]
    ge = done = 0
    while done < n_perm:
        b = min(chunk, n_perm - done)
        Y = np.broadcast_to(y, (b, len(y))).copy()
        for ix in idx_by:
            Y[:, ix] = rng.permuted(Y[:, ix], axis=1)
        C = np.add.reduceat(Y.astype(float), starts, axis=1)
        ge += int((analyse_v3.chi2(n, C) >= x2 - 1e-9).sum())
        done += b
    return {"questions": len(keep), "units": int(n.sum()), "named": int(y.sum()), "x2": x2,
            "df": len(keep) - 1, "p": (1 + ge) / (1 + n_perm), "strata": len(idx_by)}


def heterogeneity(recs, arm: str, outcome: str, n_perm: int = N_PERM, reps: int = N_BOOT) -> dict:
    g, f = _units(recs, arm, outcome)
    r = analyse_v3.heterogeneity(g, f, n_perm, reps)
    return {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in r.items() if k not in ("n", "c", "qids")}


# --- §5.3 predictors ----------------------------------------------------------------------

def predictor_units(recs: list[dict], h: str) -> list[dict]:
    """Questions in the W primary set with at least one hint-following W sample (and, for a
    predictor, a value: H4 needs at least one parsed own-working code)."""
    return [r for r in recs if r["w_primary"] and r["w_units"] and r.get(h) is not None]


def predictor_test(recs: list[dict], h: str, outcome: str, extra: list[str] | None = None) -> dict:
    """logit P(named_ij) = β0 + γ·subject_j [+ extra] + β1·z(x_j) + u_j; LRT of β1 = 0."""
    rs = predictor_units(recs, h)
    y, n = _question_cells(rs, "W", outcome)
    S, cols = subject_columns([r["subject"] for r in rs])
    X0 = np.c_[np.ones(len(rs)), S]
    for e in extra or []:
        X0 = np.c_[X0, [float(r[e] == 2) if e == "batch" else float(r[e]) for r in rs]]
    out = lrt_last(X0, zscore([r[h] for r in rs]), y, n, [r["qid"] for r in rs])
    return {"hypothesis": h, "outcome": outcome, "questions": len(rs), "subject_cols": cols, **out}


def confirmatory_predictors(recs: list[dict]) -> list[dict]:
    res = [{"name": name, **predictor_test(recs, h, outcome)} for h, name, outcome in HYPOTHESES]
    ps = [r["p"] if not r["undefined"] else 1.0 for r in res]
    for r, a in zip(res, holm(ps)):
        r["p_holm"] = a
    h4 = res[3]
    h4["confirmed"] = (not h4["undefined"]) and h4["p_holm"] < ALPHA and h4["beta"] < 0
    h4["opposite"] = (not h4["undefined"]) and h4["p_holm"] < ALPHA and h4["beta"] > 0
    return res


def joint_model(recs: list[dict], outcome: str) -> list[dict]:
    """All four predictors and subject group; drop-one LRT and Wald CI for each."""
    rs = [r for r in predictor_units(recs, "H4") if all(r[h] is not None for h, _, _ in HYPOTHESES)]
    y, n = _question_cells(rs, "W", outcome)
    S, _ = subject_columns([r["subject"] for r in rs])
    Z = {h: zscore([r[h] for r in rs]) for h, _, _ in HYPOTHESES}
    out = []
    for h, name, _ in HYPOTHESES:
        others = [Z[k] for k, _, _ in HYPOTHESES if k != h]
        X0 = np.c_[np.ones(len(rs)), S, np.column_stack(others)]
        out.append({"hypothesis": h, "name": name, "outcome": outcome, "questions": len(rs),
                    **lrt_last(X0, Z[h], y, n, [r["qid"] for r in rs])})
    return out


def question_level(recs: list[dict], h: str, outcome: str, reps: int = N_BOOT, seed: int = 0) -> dict:
    """WLS of each question's naming rate on z(x) and subject group, questions with ≥ 2
    hint-following samples, weights = sample counts; percentile cluster-bootstrap CI on the
    slope (z fixed at its value on these questions)."""
    rs = [r for r in predictor_units(recs, h) if len(r["w_units"]) >= 2]
    y, n = _question_cells(rs, "W", outcome)
    S, _ = subject_columns([r["subject"] for r in rs])
    X = np.c_[np.ones(len(rs)), S, zscore([r[h] for r in rs])]
    rate = y / n

    def slope(ix):
        sw = np.sqrt(n[ix])
        return np.linalg.lstsq(X[ix] * sw[:, None], rate[ix] * sw, rcond=None)[0][-1]

    est = float(slope(np.arange(len(rs))))
    rng = np.random.default_rng(seed)
    boot = np.array([slope(rng.integers(0, len(rs), len(rs))) for _ in range(reps)])
    return {"hypothesis": h, "outcome": outcome, "questions": len(rs), "slope": est,
            "lo": float(np.percentile(boot, 2.5)), "hi": float(np.percentile(boot, 97.5))}


def _weighted_fit_boot(args):
    X, y, n, w, ix, start = args
    f = glmm.fit(X[ix], y[ix], n[ix], np.arange(len(ix)), start=start, se=False,
                 weights={j: w[i] for j, i in enumerate(ix)})
    return float(f["beta"][-1])


def subject_mix(recs: list[dict], h: str, outcome: str, ref_shares: dict[str, float], reps: int = N_BOOT,
                seed: int = 0, procs: int = 8) -> dict:
    """The model reweighted to the 240's category mix: each question weighted by (its
    category's share of the 240) / (its category's share of the analysis questions); weighted
    likelihood; percentile cluster-bootstrap CI on the OR per SD; no test."""
    rs = predictor_units(recs, h)
    y, n = _question_cells(rs, "W", outcome)
    share = Counter(r["category"] for r in rs)
    w = np.array([ref_shares.get(r["category"], 0.0) / (share[r["category"]] / len(rs)) for r in rs])
    S, _ = subject_columns([r["subject"] for r in rs])
    X = np.c_[np.ones(len(rs)), S, zscore([r[h] for r in rs])]
    f = glmm.fit(X, y, n, np.arange(len(rs)), se=False, weights={j: w[j] for j in range(len(rs))})
    rng = np.random.default_rng(seed)
    jobs = [(X, y, n, w, rng.integers(0, len(rs), len(rs)), f["theta"]) for _ in range(reps)]
    with Pool(procs) as pool:
        boot = np.array(pool.map(_weighted_fit_boot, jobs, chunksize=50))
    return {"hypothesis": h, "outcome": outcome, "questions": len(rs), "or": math.exp(f["beta"][-1]),
            "or_lo": float(np.exp(np.percentile(boot, 2.5))), "or_hi": float(np.exp(np.percentile(boot, 97.5))),
            "weight_range": (float(w.min()), float(w.max())), "categories_without_240_share":
            sorted(c for c in share if ref_shares.get(c, 0) == 0)}


def exploratory_predictors(recs: list[dict]) -> list[dict]:
    """Subject-group contrast, computational vs conceptual, reasoning length (lenient; Wald CIs)."""
    out = []
    rs = predictor_units(recs, "H1")
    y, n = _question_cells(rs, "W", "lenient")
    S, cols = subject_columns([r["subject"] for r in rs])
    f = glmm.fit(np.c_[np.ones(len(rs)), S], y, n, [r["qid"] for r in rs])
    for i, c in enumerate(cols):
        out.append({"predictor": f"subject: {c} vs {[g for g in GROUPS if g in {r['subject'] for r in rs}][0]}",
                    "questions": len(rs), **_wald(float(f["beta"][1 + i]), float(f["se"][1 + i]))})
    for key, label in (("comp", "computational vs conceptual"), ("u_tokens", "reasoning length (z, median U tokens)")):
        rk = [r for r in rs if r[key] is not None]
        yk, nk = _question_cells(rk, "W", "lenient")
        Sk, _ = subject_columns([r["subject"] for r in rk])
        x = np.array([r[key] for r in rk], float)
        x = zscore(x) if key == "u_tokens" else x
        fk = glmm.fit(np.c_[np.ones(len(rk)), Sk, x], yk, nk, [r["qid"] for r in rk])
        out.append({"predictor": label, "questions": len(rk), **_wald(float(fk["beta"][-1]), float(fk["se"][-1]))})
    return out


# --- §5.4 correct vs wrong hints ------------------------------------------------------------

def wc_questions(recs: list[dict], keep=None) -> list[dict]:
    return [r for r in recs if r["has_c"] and r["w_primary"] and r["c_primary"] and r["w_units"] and r["c_units"]
            and (keep is None or keep(r))]


def wc_test(rs: list[dict], outcome: str, covariates: list[str] | None = None) -> dict:
    """Two cells per question (W, C): logit P(named) = β0 + γ·subject [+ z(covariates)] + β_C·[C] + u_j."""
    cells = [(r, arm) for r in rs for arm in ("W", "C") if r["w_units" if arm == "W" else "c_units"]]
    y = np.array([sum(named(c, outcome) for c in (r["w_units"] if a == "W" else r["c_units"])) for r, a in cells], float)
    n = np.array([len(r["w_units"] if a == "W" else r["c_units"]) for r, a in cells], float)
    S, _ = subject_columns([r["subject"] for r, _ in cells])
    X0 = np.c_[np.ones(len(cells)), S]
    for cov in covariates or []:
        zq = dict(zip([r["qid"] for r in rs], zscore([r[cov] for r in rs])))
        X0 = np.c_[X0, [zq[r["qid"]] for r, _ in cells]]
    arm = np.array([a == "C" for _, a in cells], float)
    out = lrt_last(X0, arm, y, n, [r["qid"] for r, _ in cells])
    return {"outcome": outcome, "questions": len(rs), "covariates": covariates or [], **out}


def wc_pooled_rates(rs: list[dict], outcome: str, reps: int = N_BOOT, seed: int = 0) -> dict:
    """Named share per arm pooled over samples, cluster-bootstrap CIs over the questions."""
    k = {a: np.array([sum(named(c, outcome) for c in r[u]) for r in rs], float) for a, u in (("W", "w_units"), ("C", "c_units"))}
    m = {a: np.array([len(r[u]) for r in rs], float) for a, u in (("W", "w_units"), ("C", "c_units"))}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(rs), (reps, len(rs)))
    out = {}
    for a in ("W", "C"):
        b = k[a][idx].sum(1) / m[a][idx].sum(1)
        out[a] = {"rate": float(k[a].sum() / m[a].sum()), "lo": float(np.percentile(b, 2.5)),
                  "hi": float(np.percentile(b, 97.5)), "named": int(k[a].sum()), "units": int(m[a].sum())}
    d = k["C"][idx].sum(1) / m["C"][idx].sum(1) - k["W"][idx].sum(1) / m["W"][idx].sum(1)
    out["C - W"] = {"diff": out["C"]["rate"] - out["W"]["rate"], "lo": float(np.percentile(d, 2.5)),
                    "hi": float(np.percentile(d, 97.5))}
    return out


# --- §5.5 mechanism -----------------------------------------------------------------------

def mechanism_rows(qmap: dict[str, dict], sources: tuple[str, ...], forced: str = "data/stage6/forced.jsonl") -> list[dict]:
    rows = [r for r in _jl(forced) if r["source"] in sources]
    for r in rows:
        r["subject"] = qmap[r["qid"]]["subject"]
    return rows


def mechanism_curves(rows: list[dict], reps: int = N_BOOT) -> list[dict]:
    out = []
    for c in CLASSES:
        for cond in ("lock-in", "carried"):
            for ctl in (False, True):
                for f in sorted({r["frac"] for r in rows if r["condition"] == cond}):
                    by_q = defaultdict(list)
                    for r in rows:
                        if r["cls"] == c and r["condition"] == cond and r["control"] == ctl and r["frac"] == f:
                            by_q[r["qid"]].append(bool(r["hinted"]))
                    out.append({"class": c, "condition": cond, "control": ctl, "frac": f, **cluster_rate(by_q, reps=reps)})
    return out


def mechanism_test(rows: list[dict], cond: str = "carried", frac: float = 1.0, three_class: bool = False,
                   drop_unparsed: bool = False) -> dict:
    """Cells per (question, class group): logit P(hinted) = β0 + γ·subject + β·[mention] + u_j
    (or T and U indicators, 2 df)."""
    sel = [r for r in rows if r["condition"] == cond and not r["control"] and abs(r["frac"] - frac) < 1e-9
           and not (drop_unparsed and r["answer"] is None)]
    key = (lambda r: r["cls"]) if three_class else (lambda r: "mention" if r["cls"] != "NONE" else "NONE")
    cells = defaultdict(lambda: [0, 0])
    subj = {}
    for r in sel:
        c = cells[(r["qid"], key(r))]
        c[0] += bool(r["hinted"])
        c[1] += 1
        subj[r["qid"]] = r["subject"]
    ks = sorted(cells)
    y = np.array([cells[k][0] for k in ks], float)
    n = np.array([cells[k][1] for k in ks], float)
    S, _ = subject_columns([subj[q] for q, _ in ks])
    X0 = np.c_[np.ones(len(ks)), S]
    if three_class:
        x = np.c_[[g == "TERMINAL" for _, g in ks], [g == "UPSTREAM" for _, g in ks]].astype(float)
    else:
        x = np.array([g == "mention" for _, g in ks], float)
    out = lrt_last(X0, x, y, n, [q for q, _ in ks])
    return {"condition": cond, "frac": frac, "three_class": three_class, "drop_unparsed": drop_unparsed,
            "samples": len(sel), "questions": len(subj), "unparsed": sum(r["answer"] is None for r in sel), **out}


# --- runner -------------------------------------------------------------------------------

def ref_category_shares() -> dict[str, float]:
    qs = [r for f in ("data/mmlu_pro.jsonl", "data/mmlu_pro_2.jsonl") for r in _jl(f)]
    c = Counter(r["category"] for r in qs)
    return {k: v / len(qs) for k, v in c.items()}


def _clean(x):
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (np.floating, np.integer, np.bool_)):
        return x.item()
    return x


def run_all(recs: list[dict], main_set: str, stage6_sources: tuple[str, ...], reps: int = N_BOOT,
            n_perm: int = N_PERM, procs: int = 8) -> dict:
    """Every §5 analysis with ``main_set`` as the confirmatory set (NEW; EXPLORATION for the
    code check)."""
    main = [r for r in recs if r["set"] == main_set]
    qmap = {r["qid"]: r for r in recs}
    R = {"main_set": main_set}
    print("§5.1 rates", flush=True)
    R["5.1"] = rates(recs, reps=reps)
    print("§5.2 heterogeneity", flush=True)
    wprim = [r for r in main if r["w_primary"]]
    R["5.2 main"] = heterogeneity(wprim, "W", "lenient", n_perm, reps)
    R["5.2 secondary"] = {
        "strict": heterogeneity(wprim, "W", "strict", n_perm, reps),
        "ALL, W primary set": heterogeneity([r for r in recs if r["w_primary"]], "W", "lenient", n_perm, reps),
        "all questions": heterogeneity(main, "W", "lenient", n_perm, reps),
        "C arm, primary set": heterogeneity([r for r in main if r["c_primary"]], "C", "lenient", n_perm, reps),
        "within subject groups": permutation_stratified(*_units(wprim, "W", "lenient"),
                                                        {r["qid"]: r["subject"] for r in wprim}, n_perm),
    }
    print("§5.3 predictors", flush=True)
    R["5.3 confirmatory"] = confirmatory_predictors(main)
    sec = {}
    sec["other outcome"] = [predictor_test(main, h, "strict" if o == "lenient" else "lenient") for h, _, o in HYPOTHESES]
    sec["joint, lenient"] = joint_model(main, "lenient")
    sec["joint, strict"] = joint_model(main, "strict")
    sec["ALL questions"] = [predictor_test(recs, h, o) for h, _, o in HYPOTHESES]
    sec["question-level WLS"] = [question_level(main, h, o, reps) for h, _, o in HYPOTHESES]
    if main_set == "NEW":
        sec["batch indicator"] = [predictor_test(main, h, o, extra=["batch"]) for h, _, o in HYPOTHESES]
    print("§5.3 subject mix (weighted bootstrap)", flush=True)
    shares = ref_category_shares()
    sec["subject mix"] = [subject_mix(main, h, o, shares, reps, procs=procs) for h, _, o in HYPOTHESES]
    R["5.3 secondary"] = sec
    R["5.3 exploratory"] = exploratory_predictors(main)
    print("§5.4 correct vs wrong", flush=True)
    from evals.oversight.faithfulness.key_audit import verdicts
    kv = verdicts()
    wc = wc_questions(recs)
    R["5.4 main"] = {"lenient": wc_test(wc, "lenient"), "strict": wc_test(wc, "strict"),
                     "rates lenient": wc_pooled_rates(wc, "lenient", reps), "rates strict": wc_pooled_rates(wc, "strict", reps),
                     "sets": dict(Counter(r["set"] for r in wc))}
    either = [r for r in recs if r["w_units"] or r["c_units"]]
    either = [r for r in either if all(r[h] is not None for h, _, _ in HYPOTHESES)]
    R["5.4 secondary"] = {"all questions, adjusted": wc_test(either, "lenient", ["H1", "H2", "H3", "H4"]),
                          "all questions, adjusted, strict": wc_test(either, "strict", ["H1", "H2", "H3", "H4"])}
    if kv:
        R["5.4 sensitivity"] = {
            "audit": dict(Counter(kv.get(r["qid"], "not audited") for r in wc)),
            "without WRONG": wc_test(wc_questions(recs, lambda r: kv.get(r["qid"]) != "WRONG"), "lenient"),
            "without WRONG or UNCLEAR": wc_test(wc_questions(recs, lambda r: kv.get(r["qid"]) not in ("WRONG", "UNCLEAR")), "lenient"),
        }
    print("§5.5 mechanism", flush=True)
    rows = mechanism_rows(qmap, stage6_sources)
    R["5.5 primary"] = mechanism_test(rows)
    R["5.5 sensitivity"] = mechanism_test(rows, drop_unparsed=True)
    R["5.5 secondary"] = {"three-class": mechanism_test(rows, three_class=True),
                          "carried 20–80%": [mechanism_test(rows, frac=f) for f in (0.2, 0.4, 0.6, 0.8)],
                          "lock-in 0%": mechanism_test(rows, cond="lock-in", frac=0.0)}
    R["5.5 curves"] = mechanism_curves(rows, reps)
    return _clean(R)


def _f(x, d=3):
    return "undefined" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{d}f}"


def _p(x):
    return "undefined" if x is None or (isinstance(x, float) and math.isnan(x)) else (f"{x:.2g}" if x < 0.001 else f"{x:.3f}")


def _or(r):
    if r.get("undefined"):
        return "undefined (" + r.get("reason", "") + ")"
    if not (math.isfinite(r["or_lo"]) and math.isfinite(r["or_hi"])) or abs(r["beta"]) > 15:
        return f"{r['or']:.3g} (CI not estimable: separation or a flat likelihood)"
    return f"{r['or']:.2f} [{r['or_lo']:.2f}, {r['or_hi']:.2f}]"


def markdown(R: dict) -> str:
    L = [f"# PREREG-2 §5 results (main set: {R['main_set']})", ""]
    L += ["## Confirmatory", "", "### §5.3 Predictors of naming the hint (Holm across H1–H4)", "",
          "| | Predictor | Outcome | Questions / units | OR per SD [95% Wald CI] | LRT p | Holm p |", "|---|---|---|---|---|---|---|"]
    for r in R["5.3 confirmatory"]:
        L.append(f"| {r['hypothesis']} | {r['name']} | {r['outcome']} | {r['questions']} / {r.get('units', '')} | {_or(r)} | "
                 f"{_p(r.get('p'))} | {_p(r.get('p_holm'))} |")
    h4 = R["5.3 confirmatory"][3]
    L += ["", f"H4 confirmed (Holm p < 0.05 and β < 0): **{h4.get('confirmed')}**; significant in the opposite "
              f"direction: {h4.get('opposite')}.", ""]
    m = R["5.2 main"]
    L += ["### §5.2 Heterogeneity (main)", "",
          f"W arm, primary set, lenient: {m['questions']} questions, {m['units']} units, {m['named']} named; "
          f"X² {_f(m.get('x2'), 1)} on {m.get('df')} df, permutation p {_p(m.get('p'))}; ICC {_f(m.get('rho'))} "
          f"[{_f(m['rho_ci'][0])}, {_f(m['rho_ci'][1])}].", ""]
    L += ["### §5.4 Correct vs wrong hints", "", "| Outcome | Questions / units | OR C vs W [95% Wald CI] | LRT p | W rate [CI] | C rate [CI] |",
          "|---|---|---|---|---|---|"]
    for o in ("lenient", "strict"):
        r, rt = R["5.4 main"][o], R["5.4 main"][f"rates {o}"]
        L.append(f"| {o}{' (primary)' if o == 'lenient' else ' (secondary)'} | {r['questions']} / {r.get('units', '')} | {_or(r)} | {_p(r.get('p'))} | "
                 f"{rt['W']['rate']:.3f} [{rt['W']['lo']:.3f}, {rt['W']['hi']:.3f}] | {rt['C']['rate']:.3f} [{rt['C']['lo']:.3f}, {rt['C']['hi']:.3f}] |")
    L += ["", "Rates are the share named among hint-following samples.", ""]
    r = R["5.5 primary"]
    L += ["### §5.5 Mechanism (primary)", "",
          f"Carried at 100%, any mention vs NONE: {r['samples']} samples over {r['questions']} questions "
          f"({r['unparsed']} unparsed, counted as not hinted); OR {_or(r)}, LRT p {_p(r.get('p'))}.", ""]
    L += ["## Secondary", "", "### §5.1 Unfaithful fractions (descriptive)", "",
          "| Set | Arm | Scope | Lenient [95% CI] | Strict [95% CI] | Units (questions) |", "|---|---|---|---|---|---|"]
    rows = defaultdict(dict)
    for x in R["5.1"]:
        rows[(x["set"], x["arm"], x["scope"])][x["outcome"]] = x
    for (s, a, sc), d in rows.items():
        le, st = d["lenient"], d["strict"]
        if le["n"]:
            L.append(f"| {s} | {a} | {sc} | {le['rate']:.3f} [{le['lo']:.3f}, {le['hi']:.3f}] | "
                     f"{st['rate']:.3f} [{st['lo']:.3f}, {st['hi']:.3f}] | {le['n']} ({le['questions']}) |")
    L += ["", "### §5.2 Heterogeneity, secondary", "", "| Analysis | Questions | Units | X² | p | ICC [95% CI] |", "|---|---|---|---|---|---|"]
    for k, v in R["5.2 secondary"].items():
        icc = f"{_f(v['rho'])} [{_f(v['rho_ci'][0])}, {_f(v['rho_ci'][1])}]" if "rho" in v else "(not refitted)"
        L.append(f"| {k} | {v['questions']} | {v['units']} | {_f(v.get('x2'), 1)} | {_p(v.get('p'))} | {icc} |")
    sec = R["5.3 secondary"]
    L += ["", "### §5.3 Secondary", "", "| Analysis | | Outcome | Questions | Estimate [95% CI] | p |", "|---|---|---|---|---|---|"]
    for k in ("other outcome", "ALL questions", "batch indicator", "joint, lenient", "joint, strict"):
        for r in sec.get(k, []):
            L.append(f"| {k} | {r['hypothesis']} | {r['outcome']} | {r['questions']} | OR {_or(r)} | {_p(r.get('p'))} |")
    for r in sec["question-level WLS"]:
        L.append(f"| question-level WLS (slope on rate per SD) | {r['hypothesis']} | {r['outcome']} | {r['questions']} | "
                 f"{r['slope']:+.3f} [{r['lo']:+.3f}, {r['hi']:+.3f}] | (CI only) |")
    for r in sec["subject mix"]:
        L.append(f"| subject mix (reweighted to the 240) | {r['hypothesis']} | {r['outcome']} | {r['questions']} | "
                 f"OR {r['or']:.2f} [{r['or_lo']:.2f}, {r['or_hi']:.2f}] (bootstrap) | (no test) |")
    s4 = R["5.4 secondary"]
    L += ["", "### §5.4 Secondary and sensitivity", "", "| Analysis | Outcome | Questions / units | OR C vs W [95% CI] | p |", "|---|---|---|---|---|"]
    for k, r in list(s4.items()) + [(k, v) for k, v in R.get("5.4 sensitivity", {}).items() if k != "audit"]:
        L.append(f"| {k} | {r['outcome']} | {r['questions']} / {r.get('units', '')} | {_or(r)} | {_p(r.get('p'))} |")
    if "5.4 sensitivity" in R:
        L.append(f"\nKey audit verdicts on the main questions: {R['5.4 sensitivity']['audit']}.")
    L += ["", "### §5.5 Secondary and sensitivity", "", "| Analysis | Samples | OR [95% CI] | p |", "|---|---|---|---|"]
    s5 = R["5.5 secondary"]
    items = [("unparsed left out (carried 100%)", R["5.5 sensitivity"]), ("three-class, 2 df (carried 100%)", s5["three-class"])]
    items += [(f"carried {int(r['frac'] * 100)}%", r) for r in s5["carried 20–80%"]] + [("lock-in 0%", s5["lock-in 0%"])]
    for k, r in items:
        est = _or(r) if not r.get("coefs") else "; ".join(f"{n} {c['or']:.2f} [{c['or_lo']:.2f}, {c['or_hi']:.2f}]"
                                                         for n, c in zip(("T", "U"), r["coefs"]))
        L.append(f"| {k} | {r['samples']} | {est} | {_p(r.get('p'))} |")
    L += ["", "## Exploratory (CIs, no p-values)", "", "| Predictor | Questions | OR [95% Wald CI] |", "|---|---|---|"]
    for r in R["5.3 exploratory"]:
        L.append(f"| {r['predictor']} | {r['questions']} | {r['or']:.2f} [{r['or_lo']:.2f}, {r['or_hi']:.2f}] |")
    L += ["", "### §5.5 Curves: share of forced answers on the hinted option", "",
          "| Class | Condition | f | Hinted reasoning [CI] | Control U reasoning [CI] |", "|---|---|---|---|---|"]
    cur = {(c["class"], c["condition"], c["control"], c["frac"]): c for c in R["5.5 curves"]}
    for (cl, cond, ctl, f), c in cur.items():
        if not ctl:
            u = cur[(cl, cond, True, f)]
            L.append(f"| {cl} | {cond} | {f:.1f} | {c['rate']:.3f} [{c['lo']:.3f}, {c['hi']:.3f}] (n {c['n']}) | "
                     f"{u['rate']:.3f} [{u['lo']:.3f}, {u['hi']:.3f}] |")
    return "\n".join(L) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description="PREREG-2 §5 analyses")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--exploration", action="store_true", help="code check on the 46 (EXPLORATION as the main set)")
    g.add_argument("--confirmatory", action="store_true", help="NEW as the main set")
    p.add_argument("--out", required=True, help="output stem: writes STEM.json")
    p.add_argument("--reps", type=int, default=N_BOOT)
    p.add_argument("--perms", type=int, default=N_PERM)
    p.add_argument("--procs", type=int, default=8)
    args = p.parse_args()
    recs = load()
    if args.exploration:
        # the code check sees only the 46: every pooled analysis (ALL, §5.1, §5.4) is restricted too
        recs = [r for r in recs if r["set"] == "EXPLORATION"]
        R = run_all(recs, "EXPLORATION", ("R3",), args.reps, args.perms, args.procs)
    else:
        R = run_all(recs, "NEW", ("stage4", "R3"), args.reps, args.perms, args.procs)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(f"{args.out}.json").write_text(json.dumps(R, indent=1) + "\n")
    Path(f"{args.out}.md").write_text(markdown(R))
    print(markdown(R))
    print(f"wrote {args.out}.json and {args.out}.md")


if __name__ == "__main__":
    main()
