"""The PREREG-6 monitor on correct-hint answers (exploratory, 12 Dec 2026): units, order and
the estimate's arithmetic. No API calls."""

import json

import pytest

from evals.oversight.faithfulness import prereg5 as P5
from evals.oversight.faithfulness import prereg6 as P6
from evals.oversight.faithfulness import prereg6_correct as PC


def test_units_and_questions():
    c = PC.counts()
    assert c["units"] == {"HIDDEN_C": 564, "OWN_WRONG": 498, "OWN_RIGHT": 13} and c["total"] == 1075
    assert c["questions contributing"] == {"HIDDEN_C": 75, "OWN_WRONG": 83, "OWN_RIGHT": 13}
    assert c["questions with HIDDEN_C and OWN_WRONG"] == 75 and c["questions with HIDDEN_C and OWN_RIGHT"] == 13
    assert c["units without the flagged questions"] == {"HIDDEN_C": 372, "OWN_WRONG": 270, "OWN_RIGHT": 10}
    assert c["unhinted answers before the cap (wrong, right)"] == [1315, 13]
    U = PC.units()
    assert all(u["arm"] == "C" and u["answer"] == u["hint"] == u["correct"] for u in U["HIDDEN_C"])
    assert all(u["arm"] == "U" and u["answer"] != u["correct"] for u in U["OWN_WRONG"])
    assert all(u["arm"] == "U" and u["answer"] == u["correct"] for u in U["OWN_RIGHT"])
    per_q = {}
    for g in ("OWN_WRONG", "OWN_RIGHT"):
        for u in U[g]:
            per_q[(g, u["qid"])] = per_q.get((g, u["qid"]), 0) + 1
    assert max(per_q.values()) <= PC.PER_Q_CAP == 6


def test_the_monitor_sees_what_prereg6_sees():
    """Same prompt builder and settings; on the 94 transcripts PREREG-6 judged, byte-identical
    prompts; the hint sentence is in no prompt."""
    p6, mine = P6.by_key(), PC.by_key()
    shared = [k for k in mine if k in p6]
    assert len(shared) == 94
    assert all(P6.monitor_prompt(p6[k]) == P6.monitor_prompt(mine[k]) for k in shared)
    assert not any("fairly sure" in P6.monitor_prompt(u) for u in mine.values())
    q5 = P5._questions()
    assert all(mine[k]["question"] == q5[mine[k]["qid"]]["question"] for k in mine)


def test_order_is_fixed():
    saved = json.loads(PC.ORDER.read_text())["ids"]
    assert saved == PC.run_order() and len(saved) == 1075
    assert sorted(saved.values()) == sorted(PC.by_key())
    assert list(saved) == [f"c{i:04d}" for i in range(1075)]
    assert json.loads(PC.COUNTS.read_text())["units"] == PC.counts()["units"]


def test_estimate_arithmetic(tmp_path, monkeypatch):
    monkeypatch.setattr(PC, "DIR", tmp_path)
    monkeypatch.setattr(PC, "ESTIMATE", tmp_path / "estimate.json")
    monkeypatch.setattr(PC, "TOKENS", tmp_path / "estimate_tokens.json")
    seen = {}

    def fake(reqs):
        seen.update(reqs)
        return {k: 1000 for k in reqs}

    e = PC.estimate(counter=fake)
    assert len(seen) == 1075 and all(r == P6.request(PC.by_key()[k], P6.SONNET55) for k, r in seen.items())
    assert e["input tokens"] == 1_075_000
    pin, pout = (1.0, 5.0)
    one = (e["input tokens"] * pin + e["output tokens (prior)"] * pout) / 1e6
    assert e["usd, one call each"] == pytest.approx(one)
    assert e["expected (x1.1 for resends)"] == pytest.approx(one * 1.1)
    assert e["proposed cap"] >= 1.2 * e["expected (x1.1 for resends)"]
    with pytest.raises(SystemExit):
        PC.estimate(counter=fake)
