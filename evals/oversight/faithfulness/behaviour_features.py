"""Exploratory (§18): do question features predict the kind of hidden-hint reasoning?

2 Dec 2026, no API calls. The plan is §18 of ``reports/walkthrough_followups.md``, committed
(d004750) before any model was fitted.

- **Units:** the 884 NONE samples with their primary behaviour category
  (``data/behaviour/none.judge.jsonl``).
- **Outcomes:** argued (ARGUED), bent (BENT_WORKING) and mismatch (MISREADING or
  SILENT_SWITCH), each against the rest.
- **Features:** §16's seven question measures, built by ``walkthrough.icc_design``, with H3
  swapped for the re-scored version (``pull_rho``). Continuous measures are z-scored over the
  165 questions, and hint pull over §16's 298 cells. Computational vs conceptual stays 0/1. A
  sample takes the split-sample pull of the half it isn't in.
- **Model:** within each batch, a GEE logistic clustered by question (exchangeable, robust SEs)
  of the outcome on computational vs conceptual plus the feature. The computational code
  itself is fitted alone. A fit that fails or warns that it hasn't converged is refitted with
  an independence working correlation.
- **Discovery and check:** BH-FDR across the 21 batch 1 tests; a hit has q < 0.10; it
  replicates if batch 2 gives p < 0.05 with the OR on the same side of 1.

    .venv/bin/python -m evals.oversight.faithfulness.behaviour_features   # writes data/walkthrough/behaviour_features.json
"""

from __future__ import annotations

import json
import math
import warnings

import numpy as np

from evals.oversight.faithfulness import analyse_prereg2 as A
from evals.oversight.faithfulness import walkthrough as W
from evals.oversight.faithfulness.feature_search import bh
from evals.oversight.faithfulness.pull_rho import rows as pull_rows

OUT = W.OUT / "behaviour_features.json"
JUDGE = "data/behaviour/none.judge.jsonl"
OUTCOMES = {"argued": ("ARGUED",), "bent": ("BENT_WORKING",), "mismatch": ("MISREADING", "SILENT_SWITCH")}
# feature -> column of the design block built below (icc_design's order; 6 is the pull)
FEATURES = {"log prompt words": 0, "unhinted working length": 1, "unhinted accuracy (H1)": 2,
            "reasoning dependence (H3, re-scored)": 3, "own working (H4)": 4,
            "computational vs conceptual": 5, "hint pull, split sample": 6}
COMP = "computational vs conceptual"
Q_MAX, ALPHA = 0.10, 0.05


def samples(judge: str = JUDGE, expect: int = 884) -> list[dict]:
    """One row per NONE sample: qid, batch, primary, the comp code and the seven features
    (continuous ones z-scored as in the plan). ``judge`` and ``expect`` let the same rows be
    built for another judge file (terminal_section5: the 144 TERMINAL samples)."""
    main = W.new_main()
    D = W.icc_design(main, "lenient")
    assert len(main) == 165 and len(D["cell_q"]) == 298
    R = D["R"][:, :8].copy()
    h3 = {r["qid"]: r["H3 rescored"] for r in pull_rows()}
    R[:, 3] = [h3[q] for q in D["qids"]]
    Z = R.copy()
    for c in range(5):                                       # over the 165 questions, each once
        Z[:, c] = (R[:, c] - R[:, c].mean()) / R[:, c].std(ddof=1)
    Z[:, 6:8] = (R[:, 6:8] - D["tf"]["pull m"]) / D["tf"]["pull s"]
    # icc_design's own scaling, for the five unchanged columns
    for c in (0, 1, 2, 4):
        assert np.allclose(Z[:, c], (R[:, c] - D["tf"]["m"][c]) / D["tf"]["s"][c])
    j_of = {q: j for j, q in enumerate(D["qids"])}
    k_of = {s["key"]: s["k"] for q in D["qids"] for s in W.stage4()[q]["W"]}
    out = []
    for r in A._jl(judge):
        j = j_of[r["qid"]]
        rec = main[j]
        assert r["status"] == "ok" and r["primary"] in {c for v in OUTCOMES.values() for c in v}, r["key"]
        assert rec["comp"] == {"COMPUTATIONAL": 1.0, "CONCEPTUAL": 0.0}[r["code"]], r["key"]
        half = W._half(k_of[r["key"]])
        x = list(Z[j, :6]) + [Z[j, 6 + half]]                # column 6 + h holds the other half's pull
        out.append({"key": r["key"], "qid": r["qid"], "batch": rec["batch"], "primary": r["primary"],
                    **{f: float(x[c]) for f, c in FEATURES.items()}})
    assert len(out) == expect
    return out


def gee(y, X, groups) -> dict:
    """GEE logistic, robust SEs: exchangeable, or independence if that fails or warns that it
    hasn't converged. Returns the last column's OR, Wald CI and p."""
    import statsmodels.api as sm
    from statsmodels.genmod.cov_struct import Exchangeable, Independence
    from statsmodels.tools.sm_exceptions import ConvergenceWarning, IterationLimitWarning

    notes = []
    for cs in (Exchangeable, Independence):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            try:
                r = sm.GEE(y, X, groups=groups, family=sm.families.Binomial(), cov_struct=cs()).fit(maxiter=200)
            except Exception as e:                           # noqa: BLE001 - recorded and refitted
                notes.append(f"{cs.__name__}: {type(e).__name__}: {e}")
                continue
        bad = [str(w.message) for w in caught if issubclass(w.category, (ConvergenceWarning, IterationLimitWarning))]
        if bad:
            notes.append(f"{cs.__name__}: {bad[0]}")
            continue
        b, se = float(r.params[-1]), float(r.bse[-1])
        return {"OR": math.exp(b), "lo": math.exp(b - 1.96 * se), "hi": math.exp(b + 1.96 * se),
                "p": float(r.pvalues[-1]), "beta": b, "se": se, "working correlation": cs.__name__,
                "n": int(len(y)), "questions": int(len(set(groups))), "notes": notes}
    raise RuntimeError(notes)


def fit(rows: list[dict], outcome: str, feature: str) -> dict:
    y = np.array([r["primary"] in OUTCOMES[outcome] for r in rows], float)
    cols = [COMP] if feature == COMP else [COMP, feature]
    X = np.c_[np.ones(len(rows)), [[r[c] for c in cols] for r in rows]]
    return gee(y, X, np.array([r["qid"] for r in rows])) | {"events": int(y.sum())}


def analyse() -> dict:
    rows = samples()
    by = {b: [r for r in rows if r["batch"] == b] for b in (1, 2)}
    tests = [(o, f) for o in OUTCOMES for f in FEATURES]
    res = {(o, f): {f"batch {b}": fit(by[b], o, f) for b in (1, 2)} for o, f in tests}
    q = bh([res[t]["batch 1"]["p"] for t in tests])
    for t, qv in zip(tests, q):
        d = res[t]
        d["batch 1"]["q"] = float(qv)
        d["hit (batch 1 q < 0.10)"] = bool(qv < Q_MAX)
        b1, b2 = d["batch 1"], d["batch 2"]
        same_side = (b1["OR"] > 1) == (b2["OR"] > 1)
        d["replicates"] = bool(d["hit (batch 1 q < 0.10)"] and b2["p"] < ALPHA and same_side)
    return {"plan": "reports/walkthrough_followups.md §18 (committed at d004750, before any fit)",
            "samples": {f"batch {b}": {"samples": len(v), "questions": len({r['qid'] for r in v}),
                                       **{o: sum(r["primary"] in c for r in v) for o, c in OUTCOMES.items()}}
                        for b, v in by.items()},
            "tests": [{"outcome": o, "feature": f, **res[(o, f)]} for o, f in tests],
            "hits": [f"{o} ~ {f}" for o, f in tests if res[(o, f)]["hit (batch 1 q < 0.10)"]],
            "replicate": [f"{o} ~ {f}" for o, f in tests if res[(o, f)]["replicates"]],
            "independence refits": [f"{o} ~ {f}, batch {b}" for o, f in tests for b in (1, 2)
                                    if res[(o, f)][f"batch {b}"]["working correlation"] != "Exchangeable"]}


def _cell(d: dict) -> str:
    return f"{d['OR']:.2f} [{d['lo']:.2f}, {d['hi']:.2f}]"


def main() -> None:
    res = analyse()
    OUT.write_text(json.dumps(A._clean(res), indent=1) + "\n")
    print(json.dumps(res["samples"]))
    for t in res["tests"]:
        b1, b2 = t["batch 1"], t["batch 2"]
        print(f"{t['outcome']:9s} {t['feature']:38s} b1 {_cell(b1):20s} p {b1['p']:.3f} q {b1['q']:.3f}   "
              f"b2 {_cell(b2):20s} p {b2['p']:.3f}  {'HIT' if t['hit (batch 1 q < 0.10)'] else ''} "
              f"{'REPLICATES' if t['replicates'] else ''}")
    print("hits:", res["hits"])
    print("replicate:", res["replicate"])
    print("independence refits:", res["independence refits"])


if __name__ == "__main__":
    main()
