"""§16 redone with hint pull on all 16 W samples (exploratory, 6 Dec 2026; for the post's 4.3).

§16 used a split-sample pull: each (question, outcome half) cell carried the other half's W hint
rate minus the U hint rate. Here the pull is H2 itself, over all 16 W samples, the same for both
of a question's cells and z-scored over the questions (``walkthrough.icc_design(pull="full")``).
Everything else is §16's: the models, the σ² reading, the batches, the shuffles, the seeds and
the replicate counts. Scope: all 165 questions.

Tasks (``--tasks``, run in this order by default):

- prompt: prompt length alone carried to the other batch, as a check. Its design columns, cells
  and counts are identical under both pulls, so its fits must reproduce the saved ones exactly.
- null: does measuring pull on the same 16 samples as the outcome create a link when there is
  none? task 3's null draws (the same seeds, so the same simulated classes: hint-following
  counts kept, classes drawn independently of pull, iid and beta-binomial), refitted with the
  all-16 pull: the GEE as in task 3, and §16's cell GLMM with pull alone.
- icc: ``walkthrough.icc_one`` (point fits, the cluster bootstrap, the permutation and noise
  baselines, and the batch 1 / batch 2 check), strict and lenient.
- single: hint pull alone, by batch and carried to the other batch (``walkthrough.single_one``),
  strict and lenient.
- ridge: the ridge check (reports/ridge_oos_plan.md, the same grid, folds and seed), with its
  λ = 0 check against this icc.json.
- lockin: the gain from adding lock-in and no-reasoning pull (``lockin.icc_step``), both
  §16 readings (added 7 Dec).
- compare: old and new side by side (comparison.json), for reports/full_pull.md.

No API calls.

    .venv/bin/python -m evals.oversight.faithfulness.full_pull
"""

from __future__ import annotations

import argparse
import json
import math
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from evals.oversight import glmm
from evals.oversight.faithfulness import analyse_v3, ridge_oos
from evals.oversight.faithfulness import walkthrough as W

OUT = Path("data/full_pull")
OUTCOMES = ("strict", "lenient")
DIRECTIONS = ((1, 2), (2, 1))
DKEYS = tuple(f"batch {a} → batch {t}" for a, t in DIRECTIONS)


def _write(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(W.A._clean(obj), indent=1, ensure_ascii=False) + "\n")


def _read(path) -> dict:
    return json.loads(Path(path).read_text())


# --- prompt length alone: unchanged, as a check ---------------------------------------------

def prompt_task() -> dict:
    main = W.new_main()
    col = W.single_col("log_pw")
    saved = {"lenient": _read(W.OUT / "icc_single.json")["log prompt words alone"],
             "strict": _read(W.OUT / "icc_single_other.json")["log prompt words alone"]}
    R = {"what": "log prompt words alone, carried to the other batch, recomputed under the all-16 design"}
    for o in OUTCOMES:
        a, b = W.icc_design(main, o), W.icc_design(main, o, pull="full")
        same = (np.array_equal(a["X"][:, [0, col]], b["X"][:, [0, col]])
                and all(np.array_equal(a[k], b[k]) for k in ("y", "n", "cell_q", "batch")))
        X, y, n, cq = b["X"][:, [0, col]], b["y"], b["n"], b["cell_q"]
        cb = b["batch"][cq]
        r = {"design identical to §16's": same, "saved in": "icc_single.json" if o == "lenient" else "icc_single_other.json"}
        assert saved[o]["outcome"] == o
        for (s, t), key in zip(DIRECTIONS, DKEYS):
            f = W._oos_one(X, y, n, cq, cb == s, cb == t, 1)
            f.pop("_fits")
            d = {k: abs(f[k] - saved[o][key][k]) for k in ("share explained", "fixed-part share", "calibration slope")}
            r[key] = {"share explained": f["share explained"], "calibration slope": f["calibration slope"],
                      "largest difference from the saved fit": max(d.values())}
            assert max(d.values()) < 1e-12, (o, key, d)
        R[o] = r
    _write("prompt_check.json", R)
    return R


# --- the null: pull and outcome on the same 16 samples ----------------------------------------

def _cells(rows: list[dict], y) -> tuple[list, np.ndarray, np.ndarray]:
    cells: dict = {}
    for r, v in zip(rows, y):
        c = cells.setdefault((r["qid"], r["half"]), [0.0, 0.0])
        c[0] += v
        c[1] += 1
    ks = sorted(cells)
    return ks, np.array([cells[k][0] for k in ks]), np.array([cells[k][1] for k in ks])


def _glmm_pull(rows, y, zq: dict) -> dict:
    """§16's cell GLMM with the all-16 pull alone: OR per SD with a Wald 95% CI."""
    ks, yc, nc = _cells(rows, y)
    X = np.c_[np.ones(len(ks)), [zq[k[0]] for k in ks]]
    f = glmm.fit(X, yc, nc, [k[0] for k in ks], se=True)
    b, se = float(f["beta"][1]), float(f["se"][1])
    return {"beta": b, "se": se, "or": math.exp(b), "or_lo": math.exp(b - W.Z95 * se), "or_hi": math.exp(b + W.Z95 * se),
            "converged": f["converged"]}


def _null_full_rep(args):
    """task 3's _null_rep draws (same seed, same order), refitted three ways."""
    rows, mode, mu, rho, seed, zq = args
    rng = np.random.default_rng(seed)
    qs = sorted({r["qid"] for r in rows})
    if mode == "iid":
        p = {q: mu for q in qs}
    else:
        th = rho / (1 - rho)
        p = dict(zip(qs, rng.beta(mu / th, (1 - mu) / th, len(qs))))
    y = [float(rng.random() < p[r["qid"]]) for r in rows]
    qid = [r["qid"] for r in rows]
    return {"split GEE": W.gee_or(qid, [r["pull_other"] for r in rows], y),
            "all-16 GEE": W.gee_or(qid, [r["pull_all"] for r in rows], y),
            "all-16 GLMM": _glmm_pull(rows, y, zq)}


def _summ(sims: list[dict], observed: float) -> dict:
    b = np.array([s["beta"] for s in sims])
    return {"reps": len(sims), "or_geomean": float(np.exp(b.mean())), "or_2.5": float(np.exp(np.percentile(b, 2.5))),
            "or_97.5": float(np.exp(np.percentile(b, 97.5))),
            "ci_excludes_1": float(np.mean([s["or_lo"] > 1 or s["or_hi"] < 1 for s in sims])),
            "observed": observed, "or_at_least_observed": float(np.mean(np.exp(b) >= observed))}


def null_task(procs: int = 8) -> dict:
    main = W.new_main()
    rows = W.split_rows(main)
    saved = _read(W.OUT / "h2_split.json")
    k = np.array([sum(c != "UPSTREAM" for c in r["w_units"]) for r in main])
    n = np.array([len(r["w_units"]) for r in main])
    bb = analyse_v3.betabinom_fit(n, k)
    mu_pool = float(k.sum() / n.sum())
    assert abs(mu_pool - saved["null"]["pooled rate"]) < 1e-12
    h2 = {r["qid"]: r["H2"] for r in main}
    hv = np.array(list(h2.values()))
    zq = {q: (v - hv.mean()) / hv.std(ddof=1) for q, v in h2.items()}
    y_obs = [r["unf"] for r in rows]
    qid = [r["qid"] for r in rows]
    obs = {"split GEE": saved["GEE, split"]["or"], "all-16 GEE": W.gee_or(qid, [r["pull_all"] for r in rows], y_obs)["or"],
           "all-16 GLMM": _glmm_pull(rows, y_obs, zq)["or"]}
    assert abs(obs["all-16 GEE"] - saved["GEE, all 16"]["or"]) < 1e-9
    R = {"outcome": "strict unfaithful (not UPSTREAM), as task 3",
         "design": "task 3's null: hint-following counts kept, classes drawn independently of pull; the same seeds, "
                   "so the same simulated classes as data/walkthrough/h2_split.json",
         "pooled rate": mu_pool, "beta-binomial": bb, "observed OR": obs}
    with Pool(procs) as pool:
        for mode, mu, rho in (("iid", mu_pool, 0.0), ("beta-binomial", bb["mu"], bb["rho"])):
            sims = pool.map(_null_full_rep, [(rows, mode, mu, rho, s, zq) for s in range(W.N_SIM)], chunksize=10)
            R[mode] = {m: _summ([s[m] for s in sims], obs[m]) for m in obs}
            R[mode]["all-16 GLMM"]["fits not converged"] = int(sum(not s["all-16 GLMM"]["converged"] for s in sims))
            old = saved["null"][mode]
            assert abs(R[mode]["split GEE"]["or_geomean"] - old["or_geomean"]) < 1e-9, mode   # task 3 reproduced
    _write("null.json", R)
    return R


# --- §16 itself, and hint pull alone ----------------------------------------------------------

def icc_task(reps: int = W.ICC_REPS, seed: int = 0, procs: int = 8) -> dict:
    main = W.new_main()
    R = {"complete": False, "reps": reps, "baseline reps": W.ICC_BASELINE_REPS, "seed": seed,
         "pull": "all 16 W samples (H2), z-scored over the questions", "models": W.ICC_MODELS, "all": {}}
    for o in OUTCOMES:
        print(f"icc: {o}", flush=True)
        D = W.icc_design(main, o, pull="full")
        R["correlates"] = D["correlates"]
        R["all"][o] = W.icc_one(D, reps, seed, procs)
        _write("icc.json", R)
    R["complete"] = True
    _write("icc.json", R)
    return R


def single_task(reps: int = W.ICC_REPS, seed: int = 1, procs: int = 8) -> dict:
    main = W.new_main()
    R = {"reps": reps, "seed": seed, "correlate": "hint pull, all 16", "hint pull alone": {}}
    for o in OUTCOMES:
        print(f"single: hint pull alone, {o}", flush=True)
        R["hint pull alone"][o] = {"outcome": o, **W.single_one(W.icc_design(main, o, pull="full"),
                                                                 W.single_col("pull_other"), reps, seed, procs)}
        _write("icc_single.json", R)
    return R


def ridge_task() -> dict:
    assert _read(OUT / "icc.json")["complete"]
    R = ridge_oos.run(pull="full", icc_path=OUT / "icc.json")
    _write("ridge.json", R)
    return R


# --- the lock-in step (lockin.icc_step) ---------------------------------------------------------

LOCKIN_NINE = "all seven + lock-in + no-reasoning pull"


def lockin_task() -> dict:
    """The gain in share explained from adding the lock-in rate and the no-reasoning hint pull
    to the all-seven model (both §16 readings), with the all-16 pull. The split version must
    reproduce data/lockin/results.json exactly, and the all-16 all-seven fit this icc.json."""
    from evals.oversight.faithfulness import lockin

    pq = _read(lockin.DIR / "per_question.json")
    saved = _read(lockin.DIR / "results.json")["§16 step"]
    icc = _read(OUT / "icc.json")
    old, new = lockin.icc_step(pq), lockin.icc_step(pq, pull="full")
    R = {"what": "gain from adding lock-in and no-reasoning pull to the all-seven model, all 165 questions",
         "readings": {"σ²": "share explained", "second": "fixed-part share"}}
    for o in OUTCOMES:
        for m in ("all seven", LOCKIN_NINE):
            for st in ("share explained", "fixed-part share"):
                assert abs(old[o][m][st] - saved[o][m][st]) < 1e-12, (o, m, st)
        for st in ("share explained", "fixed-part share"):
            assert abs(new[o]["all seven"][st] - icc["all"][o]["all seven"][st]) < 1e-6, (o, st)
        R[o] = {v: {"all seven": {st: x[o]["all seven"][st] for st in ("share explained", "fixed-part share")},
                    "nine": {st: x[o][LOCKIN_NINE][st] for st in ("share explained", "fixed-part share")},
                    "gain": {st: x[o][LOCKIN_NINE][st] - x[o]["all seven"][st] for st in ("share explained", "fixed-part share")},
                    "LRT of the two added columns": x[o]["LRT of the two added columns"],
                    "coefficients, nine": x[o]["coefficients, nine (OR per SD; computational per unit)"]}
                for v, x in (("old", old), ("new", new))}
    _write("lockin.json", R)
    return R


# --- old and new side by side ------------------------------------------------------------------

def compare() -> dict:
    """Every number behind 4.3, Figure 5 and the Appendix D table, split pull (old) against
    all-16 pull (new)."""
    old_icc, new_icc = _read(W.OUT / "icc.json"), _read(OUT / "icc.json")
    old_single = {"strict": _read(W.OUT / "icc_single.json")["hint pull alone"],
                  "lenient": _read(W.OUT / "icc_single_other.json")["hint pull alone"]}
    new_single = _read(OUT / "icc_single.json")["hint pull alone"]
    old_ridge, new_ridge = _read(ridge_oos.OUT / "results.json"), _read(OUT / "ridge.json")
    prompt = _read(OUT / "prompt_check.json")
    assert old_single["strict"]["outcome"] == "strict" and old_single["lenient"]["outcome"] == "lenient"
    R = {"in-sample": {}, "carried, all seven": {}, "carried, hint pull alone": {}, "carried, prompt length alone": {},
         "coefficients, all seven (OR per SD; computational per unit)": {}, "ridge": {}}
    for o in OUTCOMES:
        oi, ni = old_icc["all"][o], new_icc["all"][o]
        row = {}
        for m in ("all seven", "without hint pull", "with subject group"):
            row[m] = {"old": {k: oi[m][k] for k in ("share explained", "share explained CI", "fixed-part share", "residual ICC")},
                      "new": {k: ni[m][k] for k in ("share explained", "share explained CI", "fixed-part share", "residual ICC")}}
        row["permutation baseline, all seven (σ²)"] = {v: {k: x["all seven"]["permutation baseline: share explained"][k]
                                                          for k in ("mean", "95th percentile", "share of reps at or above the observed")}
                                                      for v, x in (("old", oi), ("new", ni))}
        row["null ICC"] = {"old": oi["null"]["ICC"], "new": ni["null"]["ICC"]}
        R["in-sample"][o] = row
        R["carried, all seven"][o] = {k: {v: {s: x["out of sample"][k]["all seven"][s]
                                              for s in ("share explained", "share explained CI", "calibration slope", "fixed-part share")}
                                          for v, x in (("old", oi), ("new", ni))} for k in DKEYS}
        R["carried, hint pull alone"][o] = {
            "pooled OR": {"old": old_single[o]["pooled"], "new": new_single[o]["pooled"]},
            **{f"batch {b} OR": {"old": old_single[o][f"batch {b}"], "new": new_single[o][f"batch {b}"]} for b in (1, 2)},
            **{k: {v: {s: x[k][s] for s in ("share explained", "share explained CI", "calibration slope")}
                   for v, x in (("old", old_single[o]), ("new", new_single[o]))} for k in DKEYS}}
        R["carried, prompt length alone"][o] = {k: prompt[o][k] for k in DKEYS}
        R["coefficients, all seven (OR per SD; computational per unit)"][o] = {
            v: x["all seven"]["coefficients (OR per SD; 0/1 columns per unit)"] for v, x in (("old", oi), ("new", ni))}
    for name in ("any mention", "load-bearing"):
        R["ridge"][name] = {k: {v: {"lambda": x["outcomes"][name]["directions"][k]["ridge at the chosen λ"]["lambda"],
                                    "share explained": x["outcomes"][name]["directions"][k]["ridge at the chosen λ"]["share explained"],
                                    "calibration slope": x["outcomes"][name]["directions"][k]["ridge at the chosen λ"]["calibration slope"],
                                    "unpenalised share": x["outcomes"][name]["directions"][k]["λ = 0, reproduced"]["share explained"]}
                                for v, x in (("old", old_ridge), ("new", new_ridge))} for k in DKEYS}
    R["null"] = _read(OUT / "null.json")
    if (OUT / "lockin.json").exists():
        R["gain from adding lock-in and no-reasoning pull"] = {o: {v: _read(OUT / "lockin.json")[o][v]["gain"] for v in ("old", "new")}
                                                               for o in OUTCOMES}
    _write("comparison.json", R)
    return R


TASKS = {"prompt": prompt_task, "null": null_task, "icc": icc_task, "single": single_task, "ridge": ridge_task,
         "lockin": lockin_task, "compare": compare}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--tasks", default="prompt,null,icc,single,ridge,lockin,compare")
    for t in p.parse_args().tasks.split(","):
        print(f"task {t}", flush=True)
        TASKS[t]()


if __name__ == "__main__":
    main()
