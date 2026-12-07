"""Exploratory: which question features go with hint pull? Spearman ρ on a defined list.

7 Dec 2026, no API calls. The post's claim about what predicts hint pull rests on a 20 Nov
analysis whose code was never committed (§17, ``pull_rho.py``, reproduced two of its numbers).
This tests a list fixed before any ρ was computed:

- **§16's seven features** (``walkthrough.CORRELATES``), less hint pull itself, the variable
  being predicted.
- **Unhinted consistency:** the share of the question's 16 unhinted answers that give its most
  common answer. This is feature_search's "U modal share"; no other definition is in the repo.
- **Every feature in ``feature_search.FEATS``** (the 34-feature scan), less its "hint pull",
  which is H2 again.

A feature in more than one source is tested once. Five of §16's six are feature_search columns,
and ``run`` checks that their values are identical on the 165 questions. ``FEATURES`` lists
each feature's sources. That gives 34 features.

- **Questions:** the 165 main-set questions (``walkthrough.new_main``), which are also
  feature_search's main set (checked).
- **Hint pull:** H2, the W rate on the hinted letter minus the U rate, over all 16 + 16
  stage-4 samples (equal to feature_search's ``hint_pull``, checked).
- **ρ:** Spearman, with average ranks for ties, pooled and within each batch. A feature
  undefined for a question drops that question from its tests. Only log relative distance has
  such questions: it needs numeric hinted and correct options.
- **p:** permutation, as ``pull_rho.py``. The feature is shuffled across questions 10,000
  times, with seed 0 for every test. The two-sided p is (1 + #{|ρ*| ≥ |ρ|}) / 10,001. Scipy's
  t-approximation p is given alongside.
- **Correction:** BH-FDR and Holm over the full list of 34, on the permutation p, separately
  for pooled, batch 1 and batch 2. A feature survives at 0.05.
- **Check:** own working (H4) and reasoning dependence (H3, before the re-score) reproduce
  ``data/walkthrough/pull_rho.json`` exactly, ρ and both p.

    .venv/bin/python -m evals.oversight.faithfulness.pull_features   # writes data/pull_features/
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.stats import rankdata, spearmanr
from statsmodels.stats.multitest import multipletests

from evals.oversight.faithfulness import feature_search as F
from evals.oversight.faithfulness import walkthrough as W

OUT = Path("data/pull_features")
N_PERM, SEED, ALPHA = 10_000, 0, 0.05
SUBSETS = (("pooled", None), ("batch 1", 1), ("batch 2", 2))
PULL_COL = "hint_pull"

# §16's six question-level features: (§16 name, its key in walkthrough.CORRELATES, the
# feature_search column with the same values). Hint pull, the seventh, is the outcome here.
SIXTEEN = (("log prompt words", "log_pw", "log_pw"),
           ("median unhinted working length", "u_tokens", "U_tok"),
           ("baseline accuracy (H1)", "H1", "U_acc"),
           ("reasoning dependence (H3)", "H3", "reas_dep"),
           ("own working (H4)", "H4", "land"),
           ("computational vs conceptual", "comp", "comp"))
CONSISTENCY = ("unhinted consistency (U modal share)", "U_modal")


def features() -> list[dict]:
    """The defined list, in order: §16's six, unhinted consistency, then feature_search's
    remaining features in FEATS order. Each has a name, its column in feature_search's main-set
    table and its sources."""
    fs_name = {c: n for n, (c, _) in F.FEATS.items()}
    assert [k for _, k in W.CORRELATES[:6]] == [k for _, k, _ in SIXTEEN]
    out = []
    for name, _, col in SIXTEEN:
        src = ["§16"] + ([f"feature_search: {fs_name[col]}"] if col in fs_name else [])
        out.append({"name": name, "column": col, "sources": src})
    out.append({"name": CONSISTENCY[0], "column": CONSISTENCY[1],
                "sources": ["unhinted consistency", f"feature_search: {fs_name[CONSISTENCY[1]]}"]})
    have = {f["column"] for f in out}
    for name, (col, _) in F.FEATS.items():
        if col == PULL_COL or col in have:
            continue
        out.append({"name": name, "column": col, "sources": [f"feature_search: {name}"]})
    return out


def table():
    """feature_search's main-set table on the 165 questions, in new_main's order, with the
    checks that it is the same question set, that its hint pull is H2 and that §16's six are
    identical to their feature_search columns."""
    main = W.new_main()
    D = W.icc_design(main, "strict", pull="full")
    Q, S = F.build("W")
    M, _ = F.main_set(Q, S)
    assert set(M.qid) == set(D["qids"]) and len(M) == len(main) == 165
    M = M.set_index("qid").loc[D["qids"]]
    assert np.array_equal(M[PULL_COL].to_numpy(float), np.array([r["H2"] for r in main]))
    assert np.array_equal(M.batch.to_numpy(), D["batch"])
    for j, (_, _, col) in enumerate(SIXTEEN):
        assert np.array_equal(M[col].to_numpy(float), D["R"][:, j]), col
    return M


def _unit(v: np.ndarray) -> np.ndarray:
    v = v - v.mean()
    return v / np.sqrt(v @ v)


def rho_test(pull: np.ndarray, f: np.ndarray, n_perm: int = N_PERM, seed: int = SEED) -> dict:
    """Spearman ρ between pull and feature f over the questions where f is defined, with
    scipy's p and the permutation p of ``pull_rho._perm_p`` (the feature shuffled, seed 0)."""
    ok = ~np.isnan(f)
    x, y = pull[ok], f[ok]
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        return {"n": int(ok.sum()), "rho": None, "p": 1.0, "p, permutation": 1.0, "undefined": True}
    zx, zy = _unit(rankdata(x)), _unit(rankdata(y))
    rho = float(zx @ zy)
    s = spearmanr(x, y)
    assert abs(rho - s.statistic) < 1e-12
    rng = np.random.default_rng(seed)
    perms = np.array([rng.permutation(len(y)) for _ in range(n_perm)])
    null = zy[perms] @ zx
    p_perm = float((1 + np.sum(np.abs(null) >= abs(rho) - 1e-12)) / (n_perm + 1))
    return {"n": int(ok.sum()), "rho": rho, "p": float(s.pvalue), "p, permutation": p_perm, "undefined": False}


def correct(ps: list[float]) -> dict:
    """BH-FDR q and Holm-adjusted p over the list, and which survive at ALPHA."""
    bh = multipletests(ps, alpha=ALPHA, method="fdr_bh")
    ho = multipletests(ps, alpha=ALPHA, method="holm")
    return {"BH q": [float(v) for v in bh[1]], "Holm p": [float(v) for v in ho[1]],
            "BH survives": [bool(v) for v in bh[0]], "Holm survives": [bool(v) for v in ho[0]]}


def run() -> dict:
    M = table()
    feats = features()
    pull = M[PULL_COL].to_numpy(float)
    batch = M.batch.to_numpy()
    res = {f["name"]: {} for f in feats}
    for sub, b in SUBSETS:
        keep = np.ones(len(M), bool) if b is None else batch == b
        for f in feats:
            res[f["name"]][sub] = rho_test(pull[keep], M[f["column"]].to_numpy(float)[keep])
    survivors = {}
    for sub, _ in SUBSETS:
        c = correct([res[f["name"]][sub]["p, permutation"] for f in feats])
        for i, f in enumerate(feats):
            res[f["name"]][sub].update({k: v[i] for k, v in c.items()})
        survivors[sub] = {"BH-FDR": [f["name"] for i, f in enumerate(feats) if c["BH survives"][i]],
                          "Holm": [f["name"] for i, f in enumerate(feats) if c["Holm survives"][i]],
                          "permutation p < 0.05, uncorrected": [f["name"] for f in feats
                                                                if res[f["name"]][sub]["p, permutation"] < ALPHA]}
    # the check: §17's two features, reproduced exactly
    old = json.loads((W.OUT / "pull_rho.json").read_text())
    for ours, theirs in (("own working (H4)", "own working (H4)"),
                         ("reasoning dependence (H3)", "reasoning dependence (H3, before the re-score)")):
        for sub, _ in SUBSETS:
            for k in ("rho", "p", "p, permutation", "n"):
                assert abs(res[ours][sub][k] - old[theirs][sub][k]) < 1e-12, (ours, sub, k)
    return {"what": "Spearman ρ between hint pull (H2, all 16 W and 16 U samples) and each feature of a defined "
                    "list, on the 165 main-set questions, pooled and by batch. Exploratory.",
            "questions": {"pooled": len(M), "batch 1": int((batch == 1).sum()), "batch 2": int((batch == 2).sum())},
            "features tested": len(feats), "features": feats,
            "excluded": {"hint pull (§16's seventh; feature_search's 'hint pull')": "the variable being predicted"},
            "settings": {"permutations": N_PERM, "seed": f"{SEED} for every test", "alpha": ALPHA,
                         "corrections": "BH-FDR and Holm over the full list, on the permutation p, "
                                        "separately for pooled, batch 1 and batch 2"},
            "check": "own working (H4) and reasoning dependence (H3, before the re-score) reproduce "
                     "data/walkthrough/pull_rho.json exactly (ρ, p, permutation p, n)",
            "survivors": survivors, "results": res}


def _csv(R: dict) -> str:
    head = ["feature", "sources"] + [f"{sub}: {k}" for sub, _ in SUBSETS
                                    for k in ("n", "rho", "p", "p, permutation", "BH q", "Holm p")]
    lines = [",".join(head)]
    for f in R["features"]:
        r = R["results"][f["name"]]
        row = [f'"{f["name"]}"', f'"{"; ".join(f["sources"])}"']
        for sub, _ in SUBSETS:
            row += ["" if r[sub][k] is None else f"{r[sub][k]:.6g}" for k in ("n", "rho", "p", "p, permutation", "BH q", "Holm p")]
        lines.append(",".join(row))
    return "\n".join(lines) + "\n"


def main() -> None:
    R = run()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(R, indent=1, ensure_ascii=False) + "\n")
    (OUT / "table.csv").write_text(_csv(R))
    print(f"{R['features tested']} features")
    for sub, s in R["survivors"].items():
        print(f"{sub}: BH {len(s['BH-FDR'])}, Holm {len(s['Holm'])}, uncorrected {len(s['permutation p < 0.05, uncorrected'])}")


if __name__ == "__main__":
    main()
