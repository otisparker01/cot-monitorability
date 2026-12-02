"""Exploratory: §5.4's correct vs wrong hints as pooled odds and risk ratios, against egan's gap.

2 Dec 2026, no API calls. On the 44 §5.4 questions (``analyse_prereg2.wc_questions``), for
strict (UPSTREAM) and lenient (any mention):

- **Pooled OR and RR, C vs W,** from the pooled rates (named over hint-following units in
  each arm).
- **Cluster-bootstrap 95% CIs:** whole questions resampled, both arms together, 10,000 draws,
  seed 0. These are the same draws as §5.4's ``wc_pooled_rates``, so its rate CIs are
  reproduced and checked.
- **The egan ceiling:** the OR closest to 1 that an absolute gap of d points allows,
  ((0.5 − d/2) / (0.5 + d/2))², reached when the two rates straddle 0.5. d is 19 points for
  strict and 21 for lenient. The share of bootstrap draws with the pooled OR at or below it
  is reported.
- **The GLMM ORs** (§5.4's model, ``wc_test``), refitted and checked against
  ``data/analysis/confirmatory.json``, with their CIs to three decimals.

    .venv/bin/python -m evals.oversight.faithfulness.c_vs_w     # writes data/walkthrough/c_vs_w.json
"""

from __future__ import annotations

import json

import numpy as np

from evals.oversight.faithfulness import analyse_prereg2 as A
from evals.oversight.faithfulness import walkthrough as W

OUT = W.OUT / "c_vs_w.json"
CONFIRMATORY = "data/analysis/confirmatory.json"
REPS, SEED = 10_000, 0
GAP = {"strict": 0.19, "lenient": 0.21}                      # egan's absolute gap, in points / 100
CEILING_GIVEN = {"strict": 0.463, "lenient": 0.426}


def ceiling(d: float) -> float:
    return ((0.5 - d / 2) / (0.5 + d / 2)) ** 2


def _odds(p):
    return p / (1 - p)


def pooled(rs: list[dict], outcome: str) -> dict:
    k = {a: np.array([sum(A.named(c, outcome) for c in r[u]) for r in rs], float) for a, u in (("W", "w_units"), ("C", "c_units"))}
    m = {a: np.array([len(r[u]) for r in rs], float) for a, u in (("W", "w_units"), ("C", "c_units"))}
    rng = np.random.default_rng(SEED)                        # as wc_pooled_rates: one draw matrix per outcome
    idx = rng.integers(0, len(rs), (REPS, len(rs)))
    p = {a: k[a].sum() / m[a].sum() for a in k}
    b = {a: k[a][idx].sum(1) / m[a][idx].sum(1) for a in k}
    assert all(((x > 0) & (x < 1)).all() for x in b.values())  # no draw with a rate of 0 or 1
    OR, RR = _odds(p["C"]) / _odds(p["W"]), p["C"] / p["W"]
    bOR, bRR = _odds(b["C"]) / _odds(b["W"]), b["C"] / b["W"]
    ci = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]  # noqa: E731
    c = ceiling(GAP[outcome])
    assert round(c, 3) == CEILING_GIVEN[outcome], (outcome, c)
    return {"questions": len(rs),
            "rate W": {"rate": float(p["W"]), "named": int(k["W"].sum()), "units": int(m["W"].sum()), "ci": ci(b["W"])},
            "rate C": {"rate": float(p["C"]), "named": int(k["C"].sum()), "units": int(m["C"].sum()), "ci": ci(b["C"])},
            "pooled OR, C vs W": {"OR": float(OR), "ci": ci(bOR), "bootstrap median": float(np.median(bOR))},
            "pooled RR, C vs W": {"RR": float(RR), "ci": ci(bRR), "bootstrap median": float(np.median(bRR))},
            "egan ceiling": {"gap": GAP[outcome], "OR": c,
                             "share of draws with OR at or below it": float(np.mean(bOR <= c))},
            "draws": REPS, "seed": SEED}


def glmm(rs: list[dict], outcome: str, stored: dict) -> dict:
    t = A.wc_test(rs, outcome)
    for f in ("or", "or_lo", "or_hi", "p"):
        assert abs(t[f] - stored[f]) < 1e-6, (outcome, f, t[f], stored[f])
    return {"OR": t["or"], "ci": [t["or_lo"], t["or_hi"]], "p": t["p"], "units": t["units"], "questions": t["questions"],
            "converged": t["converged"]}


def analyse() -> dict:
    rs = A.wc_questions(list(W.recs()))
    stored = json.load(open(CONFIRMATORY))["5.4 main"]
    assert len(rs) == 44
    out = {}
    for o in ("strict", "lenient"):
        d = pooled(rs, o)
        for a in ("W", "C"):                                 # §5.4's committed rates and CIs
            s = stored[f"rates {o}"][a]
            assert abs(d[f"rate {a}"]["rate"] - s["rate"]) < 1e-12 and np.allclose(d[f"rate {a}"]["ci"], [s["lo"], s["hi"]])
        d["GLMM OR, C vs W"] = glmm(rs, o, stored[o])
        out[o] = d
    return out


def main() -> None:
    res = analyse()
    OUT.write_text(json.dumps(A._clean(res), indent=1) + "\n")
    f = lambda v: f"[{v[0]:.3f}, {v[1]:.3f}]"  # noqa: E731
    for o, d in res.items():
        print(o, f"W {d['rate W']['rate']:.3f} ({d['rate W']['named']}/{d['rate W']['units']})",
              f"C {d['rate C']['rate']:.3f} ({d['rate C']['named']}/{d['rate C']['units']})")
        print("  pooled OR", f"{d['pooled OR, C vs W']['OR']:.3f}", f(d['pooled OR, C vs W']['ci']),
              " RR", f"{d['pooled RR, C vs W']['RR']:.3f}", f(d['pooled RR, C vs W']['ci']))
        e = d["egan ceiling"]
        print("  ceiling", f"{e['OR']:.4f}", "share at or below", f"{e['share of draws with OR at or below it']:.4f}")
        g = d["GLMM OR, C vs W"]
        print("  GLMM", f"{g['OR']:.3f}", f(g["ci"]), f"p {g['p']:.3f}")


if __name__ == "__main__":
    main()
