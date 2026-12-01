"""Exploratory: Spearman ρ between hint pull and two question features, pooled and by batch.

1 Dec 2026, no API calls. Section 4 of the post's draft says two question features predict
hint pull, each with ρ −0.17, p 0.03, on the 165 main-set questions (exploratory, 20 Nov), and
that they "didn't hold in both batches". The 20 Nov computation is not in the repo, so this
recomputes it from the confirmatory records (``analyse_prereg2.load``).

- **Questions:** the 165 H1–H4 units (``walkthrough.new_main``): NEW, W primary set, at least
  one hint-following W sample. Batch 1 has 76 and batch 2 has 89 (C13).
- **Hint pull:** H2, the W rate on the hinted letter minus the U rate, over the question's
  16 + 16 stage-4 samples.
- **Own working:** H4, the share of the coded unhinted transcripts whose working lands on a
  listed option.
- **Reasoning dependence:** H3, U accuracy (H1) minus accuracy at 0% of the reasoning (stage 7),
  with the forced answers re-scored by ``stage7.forced_letter_fixed`` (d1f0864,
  ``data/rescore_forced/rescored/data/stage7/no_reasoning.jsonl``). An unparsed answer counts
  as not correct, as in the re-score. The H3 before the re-score is given alongside.
- **ρ and p:** ``scipy.stats.spearmanr`` (ties take average ranks; two-sided p from the t
  approximation). A permutation p (10,000 shuffles, seed 0) is a check on the ties.
- **Do the batches differ?** Fisher's z on the two batches' ρ, with the Fieller–Hartley–Pearson
  variance 1.06/(n − 3) for Spearman's ρ. The batches share no questions.

    .venv/bin/python -m evals.oversight.faithfulness.pull_rho     # writes data/walkthrough/pull_rho.json
"""

from __future__ import annotations

import json
from collections import defaultdict

import numpy as np
from scipy.stats import norm, spearmanr

from evals.oversight.faithfulness import analyse_prereg2 as A
from evals.oversight.faithfulness import walkthrough as W

OUT = W.OUT / "pull_rho.json"
RESCORED_NR = "data/rescore_forced/rescored/data/stage7/no_reasoning.jsonl"
ORIGINAL_NR = "data/stage7/no_reasoning.jsonl"
N_PERM = 10_000
MEASURES = (("own working (H4)", "H4"), ("reasoning dependence (H3, re-scored)", "H3 rescored"),
            ("reasoning dependence (H3, before the re-score)", "H3"))


def _no_reasoning(path: str) -> dict[str, list]:
    nr = defaultdict(list)
    for r in A._jl(path):
        nr[r["qid"]].append(r["answer"])
    return nr


def rows() -> list[dict]:
    main = W.new_main()
    orig, resc = _no_reasoning(ORIGINAL_NR), _no_reasoning(RESCORED_NR)
    out = []
    for r in main:
        q = r["qid"]
        assert r["n_u"] == 16 and r["n_w"] == 16, (q, r["n_u"], r["n_w"])
        assert r["H4"] is not None and orig[q] and len(orig[q]) == len(resc[q]), q
        # the stored H3 is reproduced from the original file before the re-scored one is used
        assert r["H3"] == r["H1"] - float(np.mean([a == r["correct"] for a in orig[q]])), q
        out.append({"qid": q, "batch": r["batch"], "pull": r["H2"], "H4": r["H4"], "H3": r["H3"],
                    "H3 rescored": r["H1"] - float(np.mean([a == r["correct"] for a in resc[q]]))})
    return out


def _perm_p(x, y, rho: float, n_perm: int = N_PERM, seed: int = 0) -> float:
    rng = np.random.default_rng(seed)
    y = np.asarray(y, float)
    null = np.array([spearmanr(x, rng.permutation(y)).statistic for _ in range(n_perm)])
    return float((1 + np.sum(np.abs(null) >= abs(rho) - 1e-12)) / (n_perm + 1))


def rho(rs: list[dict], key: str) -> dict:
    x, y = [r["pull"] for r in rs], [r[key] for r in rs]
    s = spearmanr(x, y)
    return {"rho": float(s.statistic), "p": float(s.pvalue), "n": len(rs), "p, permutation": _perm_p(x, y, s.statistic)}


def batch_difference(a: dict, b: dict) -> dict:
    z = (np.arctanh(a["rho"]) - np.arctanh(b["rho"])) / np.sqrt(1.06 / (a["n"] - 3) + 1.06 / (b["n"] - 3))
    return {"z": float(z), "p": float(2 * norm.sf(abs(z)))}


def analyse() -> dict:
    rs = rows()
    scopes = {"pooled": rs, "batch 1": [r for r in rs if r["batch"] == 1], "batch 2": [r for r in rs if r["batch"] == 2]}
    assert [len(v) for v in scopes.values()] == [165, 76, 89]
    res = {name: {scope: rho(sub, key) for scope, sub in scopes.items()} for name, key in MEASURES}
    for name, _ in MEASURES:
        res[name]["batches differ"] = batch_difference(res[name]["batch 1"], res[name]["batch 2"])
    res["H3 re-score: questions whose H3 changed"] = sum(r["H3"] != r["H3 rescored"] for r in rs)
    res["questions"] = [{k: r[k] for k in ("qid", "batch", "pull", "H4", "H3", "H3 rescored")} for r in rs]
    return res


def main() -> None:
    res = analyse()
    OUT.write_text(json.dumps(A._clean(res), indent=1) + "\n")
    for name, _ in MEASURES:
        for scope, d in res[name].items():
            if scope == "batches differ":
                print(f"{name:48s} batches differ: z {d['z']:+.2f}  p {d['p']:.2f}")
                continue
            print(f"{name:48s} {scope:8s} rho {d['rho']:+.3f}  p {d['p']:.3f}  perm p {d['p, permutation']:.3f}  n {d['n']}")
    print("H3 changed by the re-score on", res["H3 re-score: questions whose H3 changed"], "questions")


if __name__ == "__main__":
    main()
