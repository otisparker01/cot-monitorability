"""Each of the seven features alone, carried between batches (carryover_single.py, 21 Dec 2026;
exploratory, no calls).

The bootstrap is not rerun: the point estimates are recomputed and compared with
data/review_checks3/carryover_single.json, and the four pairs taken from earlier runs are compared
with their files."""
import json
from pathlib import Path

import pytest

from evals.oversight.faithfulness import carryover_single as C
from evals.oversight.faithfulness import walkthrough as W

R = json.loads((C.OUT / C.NAME).read_text())
FEATS = [f for f, _ in C.FEATURES]


def test_settings_and_coverage():
    assert (R["reps"], R["seed"]) == (10_000, 1)
    for o, name in C.OUTCOMES:
        by = R["by outcome"][name]
        assert by["outcome"] == o and [f for f in by if f != "outcome"] == FEATS
        for f in FEATS:
            for d in C.DIRS:
                lo, hi = by[f][d]["share explained CI"]
                assert lo < hi


@pytest.fixture(scope="module", params=[o for o, _ in C.OUTCOMES])
def design(request):
    return request.param, W.icc_design(W.new_main(), request.param, pull="full")


def test_point_estimates_reproduce(design):
    o, D = design
    name = dict(C.OUTCOMES)[o]
    cb = D["batch"][D["cell_q"]]
    for f, key in C.FEATURES:
        rec = R["by outcome"][name][f]
        X = D["X"][:, [0, W.single_col(key)]]
        for (a, t), d in zip(((1, 2), (2, 1)), C.DIRS):
            r = W._oos_one(X, D["y"], D["n"], D["cell_q"], cb == a, cb == t, 1)
            assert r["share explained"] == pytest.approx(rec[d]["share explained"], abs=1e-6), (f, d)


def test_reused_pairs_equal_their_files():
    for (key, o), (f, top, sub) in C.STORED.items():
        feat = dict((k, n) for n, k in C.FEATURES)[key]
        rec = R["by outcome"][dict(C.OUTCOMES)[o]][feat]
        s = json.loads(Path(f).read_text())[top]
        s = s[sub] if sub else s
        assert rec["taken from"].startswith(f)
        for d in C.DIRS:
            assert rec[d]["share explained"] == s[d]["share explained"]
            assert rec[d]["share explained CI"] == s[d]["share explained CI"]


def test_answers_follow_from_the_results():
    assert json.loads(json.dumps(C.answers(R), default=float)) == R["answers"]
    a = R["answers"]
    assert a["1 any mention: prompt length alone carries over better than every other single feature"]
    assert a["1 any mention: prompt length alone carries over better than all seven together"]
    assert a["2 load-bearing: features with a positive share in both directions"] == ["log prompt words"]
