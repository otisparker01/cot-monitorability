"""The MMLU-Pro subject check (subject_check.py, 20 Dec 2026; exploratory, no calls).

The cheap parts (per-category rates, overlap, the LRT statistics) are recomputed and compared
with data/subject_check/results.json; the bootstraps are checked for their invariants only."""
import json
from pathlib import Path

import numpy as np
import pytest

from evals.oversight.faithfulness import subject_check as S

R = json.loads((S.OUT / "results.json").read_text())


def test_per_category_reproduces():
    new = S.per_category()
    assert json.loads(json.dumps(new, default=float)) == R["1 per category"]
    cats = R["1 per category"]["categories"]
    assert len(cats) == 14
    assert sum(c["questions"] for c in cats.values()) == 165
    assert sum(c["hint-driven answers"] for c in cats.values()) == 1203
    assert sum(c["any mention"]["mentions"] for c in cats.values()) == 319
    assert sum(c["load-bearing mention"]["mentions"] for c in cats.values()) == 175
    assert cats["computer science"]["load-bearing mention"]["mentions"] == 0


def test_overlap_reproduces():
    assert json.loads(json.dumps(S.overlap(), default=float, ensure_ascii=False)) == R["3 overlap"]
    tab = R["3 overlap"]["category by question type"]
    assert sum(v["computational"] for v in tab.values()) == 82
    assert sum(v["conceptual"] for v in tab.values()) == 83


@pytest.fixture(scope="module")
def omnibus_point():
    return S.omnibus(reps=0)              # the fits without the parametric bootstrap


@pytest.mark.parametrize("key", ["any mention, all 165", "load-bearing mention, all 165",
                                 "load-bearing mention, without computer science"])
def test_lrt_statistics_reproduce(omnibus_point, key):
    new = omnibus_point[key]
    old = R["2 omnibus LRT"][key]
    for t in ("(a) category alone", "(b) category on top of log prompt length and question type"):
        assert new[t]["df"] == old[t]["df"] == (12 if "without" in key else 13)
        assert new[t]["LR statistic"] == pytest.approx(old[t]["LR statistic"], abs=1e-4)
        assert 0 < old[t]["p (parametric bootstrap)"] <= 1
        assert old[t]["parametric bootstrap"]["usable"] >= 0.95 * old[t]["parametric bootstrap"]["reps"]


def test_variance_invariants():
    for o in ("any mention", "load-bearing mention"):
        v = R["4 variance explained"][o]
        assert v["questions"] == 165
        car = v["carried to the other batch"]
        assert car["batch 1 → batch 2"]["category alone"]["target questions left out (category not in the source)"] == 0
        # computer science (2) and health (3) are only in batch 1
        assert car["batch 2 → batch 1"]["category alone"]["target questions left out (category not in the source)"] == 5
        for k in ("batch 1 → batch 2", "batch 2 → batch 1"):
            p = car[k]["prompt length alone"]
            stored = json.loads(Path(p["source"].split(" > ")[0]).read_text())["log prompt words alone"][k]
            assert p["share explained"] == pytest.approx(stored["share explained"], abs=1e-4)
        ins = v["in-sample, all 165"]
        for k in ("category alone (13 columns)", "prompt length alone (1 column)"):
            assert ins[k]["draws not usable"] == 0
            assert 0 <= ins[k]["permutation baseline"]["mean"] < ins[k]["permutation baseline"]["95th percentile"]
