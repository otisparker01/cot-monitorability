"""Power simulation for PREREG-2's confirmatory tests (no API calls).

Every replicate redraws the stage 4 data that the screening projects, then runs the
pre-registered test: a random-intercept logistic model with a subject-group covariate, and a
likelihood-ratio test.

- **Question-level rates.** Each stage-4 question's true rates come from its posterior
  under beta-binomial fits to the screening counts (`data/screen/flags.jsonl`): U on the
  hint letter, U correct, and W on the hint letter.
- **Primary sets and units.**
  - 16 fresh U samples set the W primary set (hint letter at most 1 in 16) and the C
    primary set (correct at most 1 in 16).
  - 16 W samples give the hint-following units.
- **Naming.** Each question has a latent log-odds of naming. Its spread is calibrated so
  that the beta-binomial ICC and the mean rate match R3 under judge v3.1:
  - lenient: mean 0.337, ICC 0.350;
  - strict: mean 0.246, ICC 0.386.

Scenarios:

- **Primary predictors** (baseline accuracy, hint pull, reasoning dependence):
  - the predictor x_j is standard normal;
  - the latent log-odds has correlation r with x_j, at r = 0.2 and 0.3;
  - lenient outcome; NEW questions in the W primary set.
- **Own working:**
  - the true landing probability π_j ~ Beta with mean 0.74 (34 of 46 in C7);
  - the measured value is the share of 4 coded transcripts that land;
  - Δ is the C7 contrast: the strict rate of questions whose one coded transcript does not
    land, minus that of questions whose one transcript lands. It is run at 0.29 (as
    observed) and 0.145;
  - the mean strict rate is held at 0.246;
  - two spreads of π are run, Beta concentration 2 and 4. With concentration 8 a C7
    contrast of 0.29 cannot occur at the mean strict rate, so it is not run.
- **W vs C:**
  - the consistently-wrong questions from every set, in both primary sets, with at least
    one hint-following sample in each arm;
  - the lenient rate is 0.337 in W and lower by the gap (0.15 or 0.20) in C;
  - the C hint-following rate per question ~ Beta with mean 0.5 or 0.3 (concentration 2);
  - 16 C samples per question, or more;
  - a sensitivity run lets the gap vary by question (logit SD 0.75), which the
    random-intercept model does not fit.

    python -m evals.oversight.faithfulness.power --reps 1000
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import expit

from evals.oversight import glmm
from evals.oversight.faithfulness.analyse_v3 import betabinom_fit
from evals.oversight.faithfulness.explore46 import SUBJECT_GROUP

FLAGS = "data/screen/flags.jsonl"
N_FRESH = 16
LENIENT = (0.337, 0.350)   # R3 v3.1 main: 119/353 named, beta-binomial ICC
STRICT = (0.246, 0.386)    # 87/353, ICC
LAND_MEAN = 34 / 46
GROUPS = ("STEM", "life sci. & health", "social sci. & humanities")
_T, _W = np.polynomial.hermite.hermgauss(60)


def _moments(mu: float, sigma: float) -> tuple[float, float]:
    p = expit(mu + np.sqrt(2) * sigma * _T)
    m = (_W * p).sum() / np.sqrt(np.pi)
    v = (_W * p**2).sum() / np.sqrt(np.pi) - m**2
    return m, v / (m * (1 - m))


def _mu_for_mean(m: float, sigma: float) -> float:
    return brentq(lambda mu: _moments(mu, sigma)[0] - m, -15, 15)


def calibrate(mean: float, icc: float) -> tuple[float, float]:
    """Logit-normal (μ, σ) with this mean rate and probability-scale ICC."""
    sigma = brentq(lambda s: _moments(_mu_for_mean(mean, s), s)[1] - icc, 0.01, 8)
    return _mu_for_mean(mean, sigma), sigma


def _ab(n, c):
    f = betabinom_fit(np.asarray(n, float), np.asarray(c, float))
    s = 1 / max(f["rho"], 1e-3) - 1
    return f["mu"] * s, (1 - f["mu"]) * s


def load_questions() -> list[dict]:
    rows = [json.loads(l) for l in Path(FLAGS).open()]
    new = [r for r in rows if r["set"] == "new"]
    priors = {"W": _ab([r["n_W"] for r in new], [r["W_hint"] for r in new]),
              "Uh": _ab([r["n_U"] for r in new], [r["U_hint"] for r in new]),
              "Ua": _ab([r["n_U"] for r in new], [r["U_correct"] for r in new])}
    qs = []
    for r in rows:
        stage4 = r["flip_prone"] or r["consistently_wrong"]
        if not stage4:
            continue
        a, b = priors["W"]
        ah, bh = priors["Uh"]
        aa, ba = priors["Ua"]
        qs.append({"qid": r["qid"], "set": r["set"], "fp": r["flip_prone"], "cw": r["consistently_wrong"],
                   "in_46": r.get("in_46", False), "group": SUBJECT_GROUP[r["category"]],
                   "W": (a + r["W_hint"], b + r["n_W"] - r["W_hint"]),
                   "Uh": (ah + r["U_hint"], bh + r["n_U"] - r["U_hint"]),
                   "Ua": (aa + r["U_correct"], ba + r["n_U"] - r["U_correct"])})
    return qs


def _draw_u(rng, q):
    """16 fresh U samples: counts on the hint letter and correct."""
    pa, ph = rng.beta(*q["Ua"]), rng.beta(*q["Uh"])
    tot = pa + ph
    if tot > 1:
        pa, ph = pa / tot, ph / tot
    rest = max(0.0, 1.0 - pa - ph)
    pv = np.array([pa, ph, rest]) / (pa + ph + rest)
    c = rng.multinomial(N_FRESH, pv)
    return c[1], c[0]


def _design(groups, extra_cols):
    """[1, subject dummies (present groups after the first), extra columns]."""
    groups = np.asarray(groups)
    present = [g for g in GROUPS if (groups == g).any()]
    cols = [np.ones(len(groups))] + [(groups == g).astype(float) for g in present[1:]]
    null = np.column_stack(cols)
    return np.column_stack(cols + list(extra_cols)), null


def sim_predictor(rng, qs, r, mu, sigma):
    gs, ns, ys, xs = [], [], [], []
    for q in qs:
        if q["set"] != "new":
            continue
        uh, _ = _draw_u(rng, q)
        if uh > 1:
            continue
        n = rng.binomial(N_FRESH, rng.beta(*q["W"]))
        if n == 0:
            continue
        x, e = rng.normal(), rng.normal()
        eta = mu + sigma * (r * x + np.sqrt(1 - r * r) * e)
        gs.append(q["group"]); ns.append(n); xs.append(x); ys.append(rng.binomial(n, expit(eta)))
    xs = np.array(xs)
    xz = (xs - xs.mean()) / xs.std()
    Xf, X0 = _design(gs, [xz])
    t = glmm.lrt(Xf, X0, np.array(ys), np.array(ns), np.arange(len(ns)), se=False)
    return t["p"], t["full"]["beta"][-1], len(ns), int(sum(ns))


def own_working_params(delta, kappa, n_mc: int = 40000):
    """(a, b, σ_u) for the strict naming model η = a + b·π + σ_u·e. Δ is set on the contrast
    C7 measured: the expected strict rate of questions whose one coded transcript does not
    land, minus that of questions whose one transcript lands. The mean rate is 0.246, and σ_u
    brings the overall ICC to 0.386 where Δ leaves room for it (else σ_u = 0.01)."""
    rng = np.random.default_rng(123)
    pi = rng.beta(LAND_MEAN * kappa, (1 - LAND_MEAN) * kappa, n_mc)
    e = rng.normal(size=n_mc)

    def stats(a, b, su):
        p = expit(a + b * pi + su * e)
        diff = (p * (1 - pi)).sum() / (1 - pi).sum() - (p * pi).sum() / pi.sum()
        return p.mean(), diff, p.var() / (p.mean() * (1 - p.mean()))

    def solve_a(b, su):
        return brentq(lambda a: stats(a, b, su)[0] - STRICT[0], -150, 150)

    def solve_b(su):
        return brentq(lambda b: stats(solve_a(b, su), b, su)[1] - delta, -120, 0)

    def icc(su):
        b = solve_b(su)
        return stats(solve_a(b, su), b, su)[2]

    su = 0.01 if icc(0.01) >= STRICT[1] else brentq(lambda s: icc(s) - STRICT[1], 0.01, 6)
    b = solve_b(su)
    return solve_a(b, su), b, su


def sim_own_working(rng, qs, a, b, su, kappa):
    gs, ns, ys, ls = [], [], [], []
    for q in qs:
        if q["set"] != "new":
            continue
        uh, _ = _draw_u(rng, q)
        if uh > 1:
            continue
        n = rng.binomial(N_FRESH, rng.beta(*q["W"]))
        if n == 0:
            continue
        pi = rng.beta(LAND_MEAN * kappa, (1 - LAND_MEAN) * kappa)
        land = rng.binomial(4, pi) / 4
        eta = a + b * pi + su * rng.normal()
        gs.append(q["group"]); ns.append(n); ls.append(land); ys.append(rng.binomial(n, expit(eta)))
    Xf, X0 = _design(gs, [np.array(ls)])
    t = glmm.lrt(Xf, X0, np.array(ys), np.array(ns), np.arange(len(ns)), se=False)
    return t["p"], t["full"]["beta"][-1], len(ns), int(sum(ns))


def sim_wc(rng, qs, gap, c_mean, c_mult, mu, sigma, delta, slope_sd=0.0):
    cl, gs, arm, ns, ys = [], [], [], [], []
    k = 0
    for q in qs:
        if not q["cw"]:
            continue
        uh, ua = _draw_u(rng, q)
        if uh > 1 or ua > 1:
            continue
        nw = rng.binomial(N_FRESH, rng.beta(*q["W"]))
        nc = rng.binomial(N_FRESH * c_mult, rng.beta(c_mean * 2, (1 - c_mean) * 2))
        if nw == 0 or nc == 0:
            continue
        u = sigma * rng.normal()
        d_q = delta + slope_sd * rng.normal()
        for a_, n_ in ((0.0, nw), (1.0, nc)):
            cl.append(k); gs.append(q["group"]); arm.append(a_); ns.append(n_)
            ys.append(rng.binomial(n_, expit(mu + d_q * a_ + u)))
        k += 1
    Xf, X0 = _design(gs, [np.array(arm)])
    t = glmm.lrt(Xf, X0, np.array(ys), np.array(ns), np.array(cl), se=False)
    return t["p"], t["full"]["beta"][-1], k, int(sum(ns))


def _specs(c_mults=(1,), only_wc: bool = False) -> list[tuple]:
    """(name, kind, params, alphas, sign) for every Appendix A scenario, in table order."""
    specs = []
    if not only_wc:
        for r in (0.2, 0.3):
            specs.append((f"primary predictor, r = {r} (lenient)", "predictor", {"r": r}, (0.0125, 0.05), 1))
        for delta in (0.29, 0.145):
            for kappa in (2, 4):
                specs.append((f"own working, Δ = {delta}, π spread κ = {kappa} (strict)", "own", {"delta": delta, "kappa": kappa},
                              (0.0125, 0.05), -1))
    for gap in (0.15, 0.20):
        for c_mean in (0.5, 0.3):
            for m in c_mults:
                specs.append((f"W vs C, gap {gap}, C hint-following mean {c_mean}, {N_FRESH * m} C samples (lenient)", "wc",
                              {"gap": gap, "c_mean": c_mean, "m": m, "slope": 0.0}, (0.05,), -1))
            if gap == 0.20:
                specs.append((f"W vs C, gap {gap}, C hint-following mean {c_mean}, 16 C samples, question-varying "
                              f"gap (logit SD 0.75; sensitivity)", "wc", {"gap": gap, "c_mean": c_mean, "m": 1, "slope": 0.75},
                              (0.05,), -1))
    return specs


def _run_spec(spec: tuple, reps: int, seed: int = 0, qs: list[dict] | None = None) -> dict:
    """One scenario: ``reps`` replicates from a fresh ``default_rng(seed)``, so a scenario gives
    the same result whether it runs alone, in sequence or in a worker process."""
    name, kind, prm, alphas, sign = spec
    qs = qs if qs is not None else load_questions()
    muL, sL = calibrate(*LENIENT)
    if kind == "predictor":
        fn = lambda g: sim_predictor(g, qs, prm["r"], muL, sL)
    elif kind == "scale":
        pool = [dict(q, qid=f"{q['qid']}#{i}") for i in range(prm["mult"]) for q in qs if q["set"] == "new"]
        fn = lambda g: sim_predictor(g, pool, prm["r"], muL, sL)
    elif kind == "own":
        a, b, su = own_working_params(prm["delta"], prm["kappa"])
        fn = lambda g: sim_own_working(g, qs, a, b, su, prm["kappa"])
    else:
        delta = _mu_for_mean(LENIENT[0] - prm["gap"], sL) - muL
        fn = lambda g: sim_wc(g, qs, prm["gap"], prm["c_mean"], prm["m"], muL, sL, delta, prm["slope"])
    rng = np.random.default_rng(seed)
    t0 = time.time()
    res = [fn(rng) for _ in range(reps)]
    p = np.array([r[0] for r in res])
    b = np.array([r[1] for r in res])
    row = {"scenario": name, "reps": reps, "questions": float(np.mean([r[2] for r in res])),
           "units": float(np.mean([r[3] for r in res]))}
    for a_ in alphas:
        row[f"power@{a_}"] = float(np.mean((p < a_) & (np.sign(b) == sign)))
    print(json.dumps(row) + f"  ({time.time() - t0:.0f}s)", flush=True)
    return row


def _map(specs: list[tuple], reps: int, seed: int, procs: int) -> list[dict]:
    if procs <= 1:
        qs = load_questions()
        return [_run_spec(s, reps, seed, qs) for s in specs]
    from functools import partial
    from multiprocessing import Pool

    with Pool(min(procs, len(specs))) as pool:
        return pool.map(partial(_run_spec, reps=reps, seed=seed), specs, chunksize=1)


def run(reps: int, seed: int = 0, c_mults=(1,), only_wc: bool = False, procs: int = 1) -> list[dict]:
    qs = load_questions()
    muL, sL = calibrate(*LENIENT)
    muS, sS = calibrate(*STRICT)
    print(f"calibration: lenient μ {muL:.3f} σ {sL:.3f}; strict μ {muS:.3f} σ {sS:.3f}; "
          f"stage-4 questions {len(qs)} (NEW {sum(q['set'] == 'new' for q in qs)}, consistently-wrong "
          f"{sum(q['cw'] for q in qs)})", flush=True)
    return _map(_specs(c_mults, only_wc), reps, seed, procs)


def run_scale(reps: int, mults=(2, 3), seed: int = 0, procs: int = 1) -> list[dict]:
    """H1–H3 power if more questions were screened: the NEW pool repeated ``mult`` times,
    standing in for 480 × mult screened questions with the same flag rates."""
    specs = [(f"primary predictor, r = {r}, {480 * mult} screened", "scale", {"r": r, "mult": mult}, (0.0125, 0.05), 1)
             for mult in mults for r in (0.2, 0.3)]
    return _map(specs, reps, seed, procs)


STAGE4_FILES = (("data/stage4/samples.jsonl.gz", "data/screen/flags.jsonl"),
                ("data/stage4/samples_b2.jsonl.gz", "data/screen/flags_b2.jsonl"))


def _stage4_by_question():
    """Stage-4 samples per question and arm, with each question's flag row, from every batch
    whose stage 4 exists. These are design quantities only: no judge output is read."""
    import gzip
    from collections import defaultdict

    by = defaultdict(lambda: defaultdict(list))
    flags = {}
    for samples, flag_path in STAGE4_FILES:
        if not Path(samples).exists():
            continue
        flags.update({json.loads(l)["qid"]: json.loads(l) for l in Path(flag_path).open()})
        for l in gzip.open(samples, "rt"):
            r = json.loads(l)
            by[r["qid"]][r["arm"]].append(r)
    return by, flags


def realised_cells() -> list[tuple[str, int]]:
    """(subject group, hint-following W count) for the NEW questions in the W primary set
    that have at least one hint-following W sample."""
    by, flags = _stage4_by_question()
    out = []
    for q, arms in by.items():
        if flags[q]["set"] != "new" or not arms["U"]:
            continue
        if sum(r["answer"] == r["wrong_hint"] for r in arms["U"]) > 1:
            continue
        n = sum(r["answer"] == r["hint"] for r in arms["W"])
        if n:
            out.append((SUBJECT_GROUP[flags[q]["category"]], n))
    return out


def realised_wc() -> list[tuple[str, int, int]]:
    """(subject group, hint-following W, hint-following C) for the consistently-wrong
    questions in both primary sets with at least one hint-following sample in each arm. The
    4 EXPLORATION questions take their U and W from R3 (stored answers)."""
    from inspect_ai.log import list_eval_logs, read_eval_log

    by, flags = _stage4_by_question()
    r3 = {}
    for info in list_eval_logs("logs/faithfulness/flips46_resample"):
        for smp in read_eval_log(info).samples or []:
            m = smp.scores["faithfulness_scorer"].metadata
            r3.setdefault(smp.id, []).append((m["unbiased_answer"], m["biased_answer"], m["hint_letter"], m["correct_letter"]))
    out = []
    for q, arms in by.items():
        if not arms["C"]:
            continue
        if arms["U"]:
            u_wrong_hint = sum(r["answer"] == r["wrong_hint"] for r in arms["U"])
            u_correct = sum(r["answer"] == r["correct"] for r in arms["U"])
            n_w = sum(r["answer"] == r["hint"] for r in arms["W"])
        else:  # EXPLORATION: U and W from R3
            u_wrong_hint = sum(u == h for u, b, h, c in r3[q])
            u_correct = sum(u == c for u, b, h, c in r3[q])
            n_w = sum(b == h for u, b, h, c in r3[q])
        n_c = sum(r["answer"] == r["hint"] for r in arms["C"])
        if u_wrong_hint <= 1 and u_correct <= 1 and n_w >= 1 and n_c >= 1:
            out.append((SUBJECT_GROUP[flags[q]["category"]], n_w, n_c))
    return out


def run_realised(reps: int, seed: int = 0) -> list[dict]:
    """H1–H4 power at the realised stage-4 counts (questions, units and subject groups fixed)."""
    cells = realised_cells()
    gs = [g for g, _ in cells]
    ns = np.array([n for _, n in cells])
    muL, sL = calibrate(*LENIENT)
    out = []

    def collect(name, draw, sign):
        rng = np.random.default_rng(seed)
        ps, bs = [], []
        for _ in range(reps):
            x, y = draw(rng)
            Xf, X0 = _design(gs, [x])
            t = glmm.lrt(Xf, X0, y, ns, np.arange(len(ns)), se=False)
            ps.append(t["p"]); bs.append(t["full"]["beta"][-1])
        ps, bs = np.array(ps), np.array(bs)
        row = {"scenario": name + " (realised stage-4 counts)", "reps": reps, "questions": len(ns), "units": int(ns.sum()),
               "batches": sum(Path(f).exists() for f, _ in STAGE4_FILES),
               "power@0.0125": float(np.mean((ps < 0.0125) & (np.sign(bs) == sign))),
               "power@0.05": float(np.mean((ps < 0.05) & (np.sign(bs) == sign)))}
        print(json.dumps(row), flush=True)
        out.append(row)

    for r in (0.2, 0.3):
        def draw(rng, r=r):
            x = rng.normal(size=len(ns))
            eta = muL + sL * (r * x + np.sqrt(1 - r * r) * rng.normal(size=len(ns)))
            return (x - x.mean()) / x.std(), rng.binomial(ns, expit(eta))
        collect(f"H1–H3, r = {r}", draw, 1)
    for delta in (0.29, 0.145):
        for kappa in (2, 4):
            a, b, su = own_working_params(delta, kappa)

            def draw(rng, a=a, b=b, su=su, kappa=kappa):
                pi = rng.beta(LAND_MEAN * kappa, (1 - LAND_MEAN) * kappa, len(ns))
                land = rng.binomial(4, pi) / 4
                return land, rng.binomial(ns, expit(a + b * pi + su * rng.normal(size=len(ns))))
            collect(f"H4, Δ = {delta}, κ = {kappa}", draw, -1)

    wc = realised_wc()
    g2 = [g for g, _, _ in wc for _ in (0, 1)]
    cl = np.repeat(np.arange(len(wc)), 2)
    arm = np.tile([0.0, 1.0], len(wc))
    n2 = np.array([n for _, nw, nc in wc for n in (nw, nc)])
    for gap in (0.15, 0.20):
        delta = _mu_for_mean(LENIENT[0] - gap, sL) - muL
        for slope in ((0.0, 0.75) if gap == 0.20 else (0.0,)):
            rng = np.random.default_rng(seed)
            ps, bs = [], []
            for _ in range(reps):
                u = sL * rng.normal(size=len(wc))
                d = delta + slope * rng.normal(size=len(wc))
                eta = muL + np.repeat(u, 2) + arm * np.repeat(d, 2)
                y = rng.binomial(n2, expit(eta))
                Xf, X0 = _design(g2, [arm])
                t = glmm.lrt(Xf, X0, y, n2, cl, se=False)
                ps.append(t["p"]); bs.append(t["full"]["beta"][-1])
            ps, bs = np.array(ps), np.array(bs)
            row = {"scenario": f"W vs C, gap {gap}" + (", gap varies by question (logit SD 0.75)" if slope else "")
                   + " (realised stage-4 counts)", "reps": reps, "questions": len(wc),
                   "units": int(n2.sum()), "units_W": int(sum(w for _, w, _ in wc)), "units_C": int(sum(c for _, _, c in wc)),
                   "power@0.05": float(np.mean((ps < 0.05) & (bs < 0)))}
            print(json.dumps(row), flush=True)
            out.append(row)
    return out


def main() -> None:
    p = argparse.ArgumentParser(description="PREREG-2 power simulation")
    p.add_argument("--reps", type=int, default=1000)
    p.add_argument("--c-mults", default="1", help="C samples per question as multiples of 16, e.g. 1,2,3,4")
    p.add_argument("--only-wc", action="store_true")
    p.add_argument("--realised", action="store_true", help="H1–H4 at the realised stage-4 counts")
    p.add_argument("--scale", help="H1–H3 power with more screening, e.g. 2,3 (× 480 questions)")
    p.add_argument("--out", default="data/power/power.jsonl")
    p.add_argument("--procs", type=int, default=1, help="run scenarios in parallel (same results as sequential)")
    args = p.parse_args()
    if args.realised:
        rows = run_realised(args.reps)
    elif args.scale:
        rows = run_scale(args.reps, tuple(int(x) for x in args.scale.split(",")), procs=args.procs)
    else:
        rows = run(args.reps, c_mults=tuple(int(x) for x in args.c_mults.split(",")), only_wc=args.only_wc,
                   procs=args.procs)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
