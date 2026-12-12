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


# --- the driver (a fake batch runner; no API call) ----------------------------------------------

class Fake:
    """Answers FOLLOWS, except DOES_NOT_FOLLOW for every third request, and records what was
    submitted."""

    def __init__(self):
        self.submitted = []

    def run(self, reqs, state_path, retry=None, poll=30, cl=None):
        from pathlib import Path

        Path(state_path).write_text("{}\n")
        self.submitted.append(list(reqs))
        final, paid = {}, []
        for k in reqs:
            v = "DOES_NOT_FOLLOW" if int(k[1:]) % 3 == 0 else "FOLLOWS"
            r = {"raw": f"REASON: x.\nQUOTE: NONE\nVERDICT: {v}", "stop_reason": "end_turn", "input_tokens": 1500,
                 "output_tokens": 230, "cache_write_tokens": 0, "cache_read_tokens": 0, "batch_id": "b0"}
            final[k] = {**r, "retried": False}
            paid.append(r)
        return final, paid


def _setup(tmp_path):
    for f in (PC.ESTIMATE, PC.ORDER):
        (tmp_path / f.name).write_text(f.read_text())


def test_run_with_fake(tmp_path, capsys):
    _setup(tmp_path)
    fake = Fake()
    assert PC.run(root=tmp_path, runner=fake.run)["status"] == "done"
    led = json.loads((tmp_path / PC.LEDGER.name).read_text())
    assert sum(c["units"] for c in led["chunks"]) == 1075 and led["cap"] == PC.APPROVED_CAP == 3.77
    assert all(x["worst if submitted"] <= 3.77 for x in led["submitted"])
    assert [x["chunk size"] for x in led["submitted"]][0] == 450
    sent = [rid for c in fake.submitted for rid in c]
    assert sent == list(json.loads(PC.ORDER.read_text())["ids"])          # the fixed order, each once
    assert "flag rate" not in capsys.readouterr().out.lower()
    n = len(fake.submitted)
    assert PC.run(root=tmp_path, runner=fake.run)["status"] == "done" and len(fake.submitted) == n
    R = PC.analyse(reps=200, root=tmp_path)
    assert R["counts"] == {"HIDDEN_C": 564, "OWN_WRONG": 498, "OWN_RIGHT": 13}
    assert R["checks"]["unparsed"] == {"HIDDEN_C": 0, "OWN_WRONG": 0, "OWN_RIGHT": 0}
    rep = R["checks"]["repeatability on the transcripts PREREG-6 already judged"]
    assert rep["transcripts"] == 94
    assert set(R["primary (all 83 questions)"]["flag rates"]) == {"all", "COMPUTATIONAL", "CONCEPTUAL"}
    assert "OWN_RIGHT" not in json.dumps(R["primary (all 83 questions)"])


def test_run_resumes_a_submitted_chunk(tmp_path):
    _setup(tmp_path)
    fake = Fake()
    PC.run(root=tmp_path, runner=fake.run)
    led_path = tmp_path / PC.LEDGER.name
    led = json.loads(led_path.read_text())
    last = led["chunks"].pop()
    led_path.write_text(json.dumps(led))
    PC.run(root=tmp_path, runner=fake.run)
    assert fake.submitted[-1] == next(x["ids"] for x in led["submitted"] if x["chunk"] == last["chunk"])


def test_run_refuses_another_cap(tmp_path, monkeypatch):
    _setup(tmp_path)
    monkeypatch.setattr(PC, "APPROVED_CAP", 5.0)
    with pytest.raises(SystemExit):
        PC.run(root=tmp_path, runner=Fake().run)


def test_the_run_records():
    """The committed run (12 Dec 2026): 1,075 parsed; 144, 63 and 2 flagged; every flag's quote found."""
    from collections import Counter

    rows = PC.records()
    assert len(rows) == 1075 and not any(r["flag"] is None for r in rows)
    assert Counter(r["group"] for r in rows if r["flag"]) == {"HIDDEN_C": 144, "OWN_WRONG": 63, "OWN_RIGHT": 2}
    assert all(r["quote found"] for r in rows if r["flag"])
    assert Counter((r["group"], r["code"]) for r in rows if r["flag"]) == {
        ("HIDDEN_C", "COMPUTATIONAL"): 117, ("HIDDEN_C", "CONCEPTUAL"): 27,
        ("OWN_WRONG", "COMPUTATIONAL"): 48, ("OWN_WRONG", "CONCEPTUAL"): 15,
        ("OWN_RIGHT", "COMPUTATIONAL"): 1, ("OWN_RIGHT", "CONCEPTUAL"): 1}
    led = json.loads(PC.LEDGER.read_text())
    assert [c["units"] for c in led["chunks"]] == [450, 319, 226, 80] and PC._spent(led) <= 3.77


def test_saved_results():
    R = json.loads(PC.RESULTS.read_text())
    p = R["primary (all 83 questions)"]
    assert (p["flag rates"]["COMPUTATIONAL"]["HIDDEN_C"]["k"], p["flag rates"]["COMPUTATIONAL"]["OWN_WRONG"]["k"]) == (117, 48)
    w = p["HIDDEN_C vs OWN_WRONG, within question (conditional logit)"]
    assert round(w["COMPUTATIONAL"]["or"], 2) == 6.22 and round(w["CONCEPTUAL"]["or"], 2) == 1.05
    s = R["secondary (without the 38 flagged questions)"]["HIDDEN_C vs OWN_WRONG, within question (conditional logit)"]
    assert round(s["COMPUTATIONAL"]["or"], 2) == 5.15 and round(s["all"]["or"], 2) == 1.48
    rep = R["checks"]["repeatability on the transcripts PREREG-6 already judged"]
    assert (rep["transcripts"], rep["agree"]) == (94, 91)
    own = R["OWN_RIGHT, one pooled descriptive rate (Otis: no interval, no split, no odds ratio)"]
    assert (own["flags"], own["n"]) == (2, 13) and set(own) == {"flags", "n", "rate"}
