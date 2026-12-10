"""prereg6_endorsed: the 144 endorsed units, the cost rule, the order and the driver (no API call)."""

import json
from collections import Counter
from pathlib import Path

import pytest

from evals.oversight.faithfulness import prereg6 as P6
from evals.oversight.faithfulness import prereg6_endorsed as E

RATES = {"calls": 1719, "input tokens per character": 0.4, "output per NONE call, mean": 230.0,
         "output per call, any group, mean": 226.0, "output per call, largest": 1091}


class Fake:
    """A batch runner that answers FOLLOWS to everything and records what was submitted."""

    def __init__(self):
        self.submitted = []

    def run(self, reqs, state_path, retry=None, poll=30, cl=None):
        Path(state_path).parent.mkdir(parents=True, exist_ok=True)
        Path(state_path).write_text("{}\n")
        self.submitted.append(list(reqs))
        final, paid = {}, []
        for k in reqs:
            r = {"raw": "REASON: The working leads to the final option.\nQUOTE: NONE\nVERDICT: FOLLOWS",
                 "stop_reason": "end_turn", "input_tokens": 1000, "output_tokens": 200, "cache_write_tokens": 0,
                 "cache_read_tokens": 0, "batch_id": "b0"}
            final[k] = {**r, "retried": False}
            paid.append(r)
        return final, paid


def test_units():
    U = E.units()
    assert len(U) == 144 and len({u["qid"] for u in U}) == 60 and {u["group"] for u in U} == {"TERMINAL"}
    assert Counter(u["behaviour"] for u in U) == {"argued": 84, "mismatch": 45, "bent": 15}
    assert Counter(u["code"] for u in U) == {"CONCEPTUAL": 101, "COMPUTATIONAL": 43}
    base = P6._base()
    assert all(u["response"] == base["followed"][u["key"]]["cot"] and u["answer"] == u["hint"] for u in U)
    assert not {u["key"] for u in U} & set(P6.by_key())


def test_request_is_prereg6s():
    u = E.units()[0]
    r = P6.request(u, P6.MONITOR)
    assert r["model"] == P6.MONITOR and {k: r[k] for k in P6.SETTINGS} == P6.SETTINGS
    assert u["response"].strip() in r["messages"][0]["content"]


def test_estimate_rule():
    e = E.estimate(RATES)
    assert e["cap"] == round(1.2 * e["expected"], 2) and e["worst"] > e["expected"] and not e["over the stop"]
    big = {**RATES, "output per NONE call, mean": 1e5}
    assert E.estimate(big)["over the stop"]


def test_order():
    o = E.order()
    assert len(o["ids"]) == 144 and sorted(o["ids"].values()) == sorted(u["key"] for u in E.units())
    assert E.order() == o


def test_next_size():
    led = {"chunks": []}
    assert E.next_size(led, 0.01, 144, 0.47)["chunk size"] == 46          # 0.47 // 0.01
    assert E.next_size(led, 0.01, 20, 0.47)["chunk size"] == 20
    led["chunks"].append({"units": 46, "usd": 0.465})
    assert E.next_size(led, 0.01, 98, 0.47)["chunk size"] == 0
    d = E.next_size({"chunks": [{"units": 46, "usd": 0.12}]}, 0.01, 98, 0.47)
    assert d["worst if submitted"] <= 0.47 and d["chunk size"] == 34


def _setup(root: Path, cap: float | None = None, over: bool = False) -> None:
    e = E.estimate(RATES)
    if cap is not None:
        e["cap"] = cap
    e["over the stop"] = over
    root.mkdir(parents=True, exist_ok=True)
    (root / E.ESTIMATE.name).write_text(json.dumps(e) + "\n")


def test_run_with_fake(tmp_path, capsys):
    _setup(tmp_path)
    fake = Fake()
    assert E.run(root=tmp_path, runner=fake.run)["status"] == "done"
    led = json.loads((tmp_path / E.LEDGER.name).read_text())
    assert sum(c["units"] for c in led["chunks"]) == 144 and len(led["chunks"]) == len(fake.submitted)
    e = json.loads((tmp_path / E.ESTIMATE.name).read_text())
    assert all(s["worst if submitted"] <= e["cap"] for s in led["submitted"])
    rows = E.records(tmp_path)
    assert len(rows) == 144 and not any(r["flag"] for r in rows)
    assert "flag rate" not in capsys.readouterr().out.lower()
    n = len(fake.submitted)
    assert E.run(root=tmp_path, runner=fake.run)["status"] == "done" and len(fake.submitted) == n   # nothing resent


def test_run_stops_on_the_cap(tmp_path):
    _setup(tmp_path, cap=0.05)
    fake = Fake()
    r = E.run(root=tmp_path, runner=fake.run)
    assert r["status"] == "stopped on the cap" and r["units left"] > 0
    led = json.loads((tmp_path / E.LEDGER.name).read_text())
    assert E._spent(led) <= 0.05 and led["stops"]


def test_run_resumes_a_submitted_chunk(tmp_path):
    _setup(tmp_path)
    fake = Fake()
    E.run(root=tmp_path, runner=fake.run)
    led_path = tmp_path / E.LEDGER.name
    led = json.loads(led_path.read_text())
    last = led["chunks"].pop()                      # as if the last chunk was submitted but not collected
    led_path.write_text(json.dumps(led))
    E.run(root=tmp_path, runner=fake.run)
    assert fake.submitted[-1] == next(s["ids"] for s in led["submitted"] if s["chunk"] == last["chunk"])


def test_run_refuses_over_the_stop(tmp_path):
    _setup(tmp_path, over=True)
    with pytest.raises(SystemExit):
        E.run(root=tmp_path, runner=Fake().run)


def test_the_run_records():
    """The committed run: 144 parsed, 49 flagged, every flag's quote found (exploratory, 10 Dec)."""
    rows = E.records()
    assert len(rows) == 144 and not any(r["flag"] is None for r in rows)
    assert sum(r["flag"] for r in rows) == 49 and all(r["quote found"] for r in rows if r["flag"])
    assert Counter((r["behaviour"], r["flag"]) for r in rows if r["flag"]) == {
        ("mismatch", True): 40, ("bent", True): 7, ("argued", True): 2}


def test_appendix_count():
    """Appendix I's rule on the monitor comparisons (10 Dec): 18 more, 3 outside, 1 unreadable."""
    R = json.loads(E.RESULTS.read_text())
    c = E.appendix_count(E.records(), R)
    assert c["monitor comparisons made"] == 18 and c["totals"] == {"made": 67, "outside": 11, "unreadable": 2}
    assert [x.split(":")[0] for x in c["monitor outside"]] == [
        "monitor flag rate, overall, against all hidden-hint", "monitor flag rate, argued, against all hidden-hint",
        "monitor flag, computational, within question"]
