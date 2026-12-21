"""Each of 4.3's seven features alone, carried between the batches (exploratory; 21 Dec 2026; no
API calls).

Otis's check for 4.3. The carry-over fits existed for all seven features together
(data/full_pull/icc.json) and for hint pull and log prompt words alone (data/full_pull/icc_single.json,
data/walkthrough/icc_single*.json). This runs every one of the seven alone, for both outcomes,
exactly as data/full_pull/icc_single.json was run: walkthrough.single_one on
walkthrough.icc_design(main, outcome, pull="full") (hint pull over all 16 W samples), 10,000
within-batch bootstrap draws, seed 1. It adds, for reference, each feature's in-sample share on all
165 questions (walkthrough._icc_fits, as 4.3's in-sample bar).

The four pairs run before (hint pull and log prompt words, each outcome) used this same design,
seed and number of draws, so they are taken from their files rather than rerun (about 2 hours
saved). Their point estimates are recomputed here and must match, which checks the design.

Writes data/review_checks3/carryover_single.json after each feature and outcome (a rerun resumes).
Run: python -m evals.oversight.faithfulness.carryover_single
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np

from evals.oversight.faithfulness import walkthrough as W

OUT = Path("data/review_checks3")
NAME = "carryover_single.json"
REPS, SEED = W.ICC_REPS, 1
OUTCOMES = (("lenient", "any mention"), ("strict", "load-bearing mention"))
DIRS = ("batch 1 → batch 2", "batch 2 → batch 1")
# The seven, in walkthrough.CORRELATES order; with pull="full" the last column is the all-16 pull.
FEATURES = (("log prompt words", "log_pw"), ("median unhinted working length", "u_tokens"),
            ("baseline accuracy (H1)", "H1"), ("reasoning dependence (H3)", "H3"), ("own working (H4)", "H4"),
            ("computational vs conceptual", "comp"), ("hint pull, all 16", "pull_other"))
# Earlier runs of the same design: (file, top-level key, outcome key or None).
STORED = {("log_pw", "lenient"): ("data/walkthrough/icc_single.json", "log prompt words alone", None),
          ("log_pw", "strict"): ("data/walkthrough/icc_single_other.json", "log prompt words alone", None),
          ("pull_other", "lenient"): ("data/full_pull/icc_single.json", "hint pull alone", "lenient"),
          ("pull_other", "strict"): ("data/full_pull/icc_single.json", "hint pull alone", "strict")}


def _in_sample(D: dict, col: int) -> dict:
    """The feature alone on all 165 questions: 1 − σ²_model / σ²_null (no bootstrap)."""
    X = D["X"][:, [0, col]]
    st = W._icc_stats(W._icc_fits(X, D["y"], D["n"], D["cell_q"], models={"alone": 1}), models={"alone": 1})
    return {"share explained": st["alone"]["share explained"], "fixed-part share": st["alone"]["fixed-part share"]}


def _stored(D: dict, key: str, o: str) -> dict:
    """An earlier run of the same design, with its point estimates recomputed and checked."""
    f, top, sub = STORED[(key, o)]
    s = json.loads(Path(f).read_text())
    assert (s["reps"], s["seed"]) == (REPS, SEED)
    rec = s[top][sub] if sub else s[top]
    assert rec.get("outcome", o) == o
    X = D["X"][:, [0, W.single_col(key)]]
    cb = D["batch"][D["cell_q"]]
    diffs = {}
    for (a, t), d in zip(((1, 2), (2, 1)), DIRS):
        r = W._oos_one(X, D["y"], D["n"], D["cell_q"], cb == a, cb == t, 1)
        for k in ("share explained", "fixed-part share", "calibration slope"):
            diffs[f"{d} > {k}"] = abs(r[k] - rec[d][k])
    assert max(diffs.values()) < 1e-6, (key, o, diffs)
    return {**{k: v for k, v in rec.items() if k not in ("outcome", "correlate")},
            "taken from": f"{f} > {top}" + (f" > {sub}" if sub else ""),
            "point estimates recomputed": {"largest difference": max(diffs.values()), "same": True}}


def run(procs: int = 8, reps: int = REPS, seed: int = SEED, path: Path | None = None) -> dict:
    path = path or OUT / NAME
    R = json.loads(path.read_text()) if path.exists() else {}
    if R and (R.get("reps"), R.get("seed")) != (reps, seed):
        raise ValueError(f"{path} was run with other settings")
    R.update({"status": "exploratory; 21 Dec 2026; existing data only, no API calls", "reps": reps, "seed": seed,
              "design": "walkthrough.single_one on walkthrough.icc_design(main, outcome, pull='full'); cells "
                        "(question, half); question random intercept; carried = the source batch's fixed part as an "
                        "offset on the target batch, with a free intercept (walkthrough._oos_one)",
              "bootstrap": "each batch's questions resampled within the batch, the source refitted (as icc_oos)",
              "in-sample (all 165)": "1 − σ²_model / σ²_null on all 165, no bootstrap (as 4.3's in-sample bar)"})
    R.setdefault("by outcome", {})
    main = W.new_main()
    for o, oname in OUTCOMES:
        D = W.icc_design(main, o, pull="full")
        assert D["correlates"] == [f for f, _ in FEATURES]
        R["by outcome"].setdefault(oname, {"outcome": o})
        for feat, key in FEATURES:
            if feat in R["by outcome"][oname]:
                continue
            t = time.time()
            col = W.single_col(key)
            if (key, o) in STORED and (reps, seed) == (REPS, SEED):
                rec = {"key": key, **_stored(D, key, o)}
            else:
                rec = {"key": key, **W.single_one(D, col, reps, seed, procs)}
            rec["in-sample (all 165)"] = _in_sample(D, col)
            rec["seconds"] = round(time.time() - t)
            R["by outcome"][oname][feat] = rec
            print(f"{oname}: {feat}: {rec['seconds']} s", flush=True)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(R, indent=1, ensure_ascii=False, default=float) + "\n")
    R["all seven together (data/full_pull/icc.json)"] = all_seven()
    R["answers"] = answers(R)
    path.write_text(json.dumps(R, indent=1, ensure_ascii=False, default=float) + "\n")
    return R


def all_seven() -> dict:
    icc = json.loads(Path("data/full_pull/icc.json").read_text())
    assert icc["complete"] and icc["pull"].startswith("all 16")
    out = {}
    for o, oname in OUTCOMES:
        a = icc["all"][o]
        out[oname] = {"in-sample (all 165)": a["all seven"]["share explained"],
                      **{d: {k: a["out of sample"][d]["all seven"][k] for k in ("share explained", "share explained CI")}
                         for d in DIRS}}
    return out


def answers(R: dict) -> dict:
    """The two questions, read off the results."""
    by = R["by outcome"]
    seven = R["all seven together (data/full_pull/icc.json)"]
    out = {}
    lm = by["any mention"]
    pl = lm["log prompt words"]
    others = {f: r for f, r in lm.items() if f not in ("outcome", "log prompt words")}
    rows = {}
    for d in DIRS:
        rows[d] = {"prompt length": pl[d]["share explained"],
                   "best other single feature": max(((f, r[d]["share explained"]) for f, r in others.items()), key=lambda x: x[1]),
                   "all seven": seven["any mention"][d]["share explained"]}
    out["1 any mention: prompt length alone carries over better than every other single feature"] = all(
        rows[d]["prompt length"] > rows[d]["best other single feature"][1] for d in DIRS)
    out["1 any mention: prompt length alone carries over better than all seven together"] = all(
        rows[d]["prompt length"] > rows[d]["all seven"] for d in DIRS)
    out["1 any mention: by direction"] = rows
    lb = by["load-bearing mention"]
    pos = {f: [r[d]["share explained"] for d in DIRS] for f, r in lb.items() if f != "outcome"}
    both = [f for f, v in pos.items() if all(x > 0 for x in v)]
    out["2 load-bearing: features with a positive share in both directions"] = both
    out["2 load-bearing: prompt length is the only one"] = both == ["log prompt words"]
    out["2 load-bearing: shares by direction"] = pos
    return out


def main() -> None:
    run()
    print(OUT / NAME)


if __name__ == "__main__":
    main()
