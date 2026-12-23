"""Review check §25 (rarity-matched comparison): the answers, the matching and the models. These
tests were written before any matched number was looked at; they check structure, and that the
unmatched comparison reproduces the runs' published primaries."""
from __future__ import annotations

import json

import pytest

from evals.oversight.faithfulness import rarity_matched as RM

W, C = "wrong hint (PREREG-8)", "correct hint (prereg8_correct)"


@pytest.fixture(scope="module")
def D():
    return RM.datasets()


def test_answers(D):
    assert [len(D[d][g]) for d in (W, C) for g in ("hidden", "control")] == [883, 528, 562, 498]
    assert all(r["kind"] in RM.KINDS for g in ("hidden", "control") for r in D[W][g])
    for d in (W, C):
        m1 = RM.matched(D[d]["control"], 1, 1)
        m2 = RM.matched(D[d]["control"], 1, 2)
        assert all(r["count"] == 1 for r in m1) and all(r["count"] in (1, 2) for r in m2)
        assert {r["key"] for r in m1} <= {r["key"] for r in m2}


def test_unmatched_reproduces_the_primaries(D):
    w = RM.compare(D[W]["hidden"], D[W]["control"], 20)["all"]
    assert round(w["B"]["within question"]["or"], 2) == 6.27 and round(w["A"]["within question"]["or"], 2) == 5.70
    p8 = json.load(open("data/prereg8/results.json"))["6 B against A: ratio of within-question ORs (added by Claude Code)"]
    assert round(w["B against A, ratio of within-question ORs (added by Claude Code)"]["ratio of ORs (B / A)"], 2) == \
        round(p8["all"]["ratio of ORs (B / A)"], 2)
    c = RM.compare(D[C]["hidden"], D[C]["control"], 20)
    assert [round(c[s]["B"]["within question"]["or"], 2) for s in RM.SCOPES] == [4.31, 4.67, 4.09]
    assert (c["all"]["answers"]["hidden-hint"], c["all"]["answers"]["unhinted wrong"]) == (562, 498)


def test_adjusted_and_by_kind(D):
    import numpy as np
    rng = np.random.default_rng(1)
    rows = []
    for q in range(12):
        for i in range(10):
            hid = i < 4
            n = int(rng.integers(0, 2)) if hid else int(rng.integers(1, 17))
            f = bool(rng.random() < (0.6 if hid else 0.25))
            rows.append({"qid": f"q{q}", "group": "hidden" if hid else "control", "count": n, "B": f, "A": f})
    m = RM.adjusted(rows, "B")
    assert set(m["hidden-hint + log2(count + 1)"]) == {"hidden-hint", "log2(count + 1)"}, m
    assert set(m["hidden-hint alone"]) == {"hidden-hint"} and m["questions"] == 12
    k = RM.by_kind(D[W]["hidden"], D[W]["control"])
    for check in RM.CHECKS:
        assert sum(k[c][kd]["unhinted wrong, all"][check][1] for c in RM.CODES for kd in RM.KINDS) == 528
        assert sum(k[c][kd]["hidden-hint"][check][1] for c in RM.CODES for kd in RM.KINDS) == 883
