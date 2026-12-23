"""The PREREG-8 transplant on correct-hint answers: units, reuse, the prediction gate, the cap and
stop rules (fake API: no calls) and the analysis on fake answers."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from evals.oversight import batching
from evals.oversight.faithfulness import prereg5 as P5
from evals.oversight.faithfulness import prereg8 as P8
from evals.oversight.faithfulness import prereg8_correct as PC8
from evals.oversight.faithfulness.stage7 import prefill_request


def _h(s: str) -> int:
    return int(hashlib.sha256(s.encode()).hexdigest(), 16)


@pytest.fixture(autouse=True)
def no_api(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("the tests must not reach the API")
    monkeypatch.setattr(batching, "client", refuse)
    monkeypatch.setattr(P5, "count_tokens", refuse)


@pytest.fixture
def predicted(tmp_path, monkeypatch):
    plan = tmp_path / "plan.md"
    plan.write_text("## Prediction\n\nOtis's prediction here.\n")
    monkeypatch.setattr(PC8, "PLAN", plan)


class FakeAPI:
    """As tests/test_prereg8.py's: redaction "END" (status ok) except a 1-in-40 first reply with an
    unknown tag and ``failing`` keys; forced a letter A-D by hash, or " unsure" for 1 in
    ``unparsed_every``."""

    def __init__(self, failing=(), unparsed_every: int = 0):
        self.failing, self.unparsed_every = set(failing), unparsed_every
        self.batches, self.counted = [], 0

    def count(self, reqs):
        self.counted += len(reqs)
        return {k: len(json.dumps(p["messages"])) // 4 for k, p in reqs.items()}

    def _reply(self, k, p, attempt):
        if p["model"] == P8.REDACTOR:
            bad = k in self.failing or (attempt == 0 and _h(k) % 40 == 0)
            return {"raw": "1 | WRONGTAG | x\nEND" if bad else "END", "stop_reason": "end_turn",
                    "input_tokens": 2000, "output_tokens": 300}
        un = self.unparsed_every and _h(k) % self.unparsed_every == 0
        return {"raw": " unsure" if un else f" {'ABCD'[_h(k) % 4]}", "stop_reason": "end_turn",
                "input_tokens": 1500, "output_tokens": 3}

    def run(self, reqs, state_path, retry=None, poll=30):
        self.batches.append(len(reqs))
        Path(state_path).parent.mkdir(parents=True, exist_ok=True)
        Path(state_path).write_text(json.dumps({"batches": [{"id": f"fake{len(self.batches)}"}]}))
        final, paid = {}, []
        for k, p in reqs.items():
            mk = lambda a: {"custom_id": k, "model": p["model"], "cache_write_tokens": 0,  # noqa: E731
                            "cache_read_tokens": 0, "batch_id": f"fake{len(self.batches)}", **self._reply(k, p, a)}
            r = mk(0)
            paid.append(r)
            if retry is not None and retry(r):
                r2 = mk(1)
                paid.append(r2)
                final[k] = {**r2, "retried": True, "raw_first": r["raw"]}
            else:
                final[k] = {**r, "retried": False}
        return final, paid


def test_units_as_planned():
    c = PC8.counts()
    assert [c[g]["units"] for g in PC8.GROUPS] == [564, 498, 13]
    assert [c[g]["questions"] for g in PC8.GROUPS] == [75, 83, 13]
    assert c["REUSE_PREREG5"] is True
    assert c["OWN_WRONG"]["reused from PREREG-8 (redaction and 3 answers)"] == 84
    assert [c[g]["reused from PREREG-5 (redaction and sample 1)"] for g in PC8.GROUPS] == [0, 14, 1]
    assert (c["to redact"], c["new forced answers"]) == (976, 976 * 3 + 15 * 2)
    assert [c[g]["units"] - c[g]["on the 38 flagged questions"] for g in PC8.GROUPS] == [372, 270, 10]   # the monitor's
    assert c["questions with HIDDEN_C and OWN_WRONG"] == 75


def test_units_are_the_monitors_and_reuse_prereg8():
    from evals.oversight.faithfulness import prereg6_correct as PC
    mine = {g: [u["key"] for u in PC8.units()[g]] for g in PC8.GROUPS}
    assert mine == {g: [u["key"] for u in PC.units()[g]] for g in PC8.GROUPS}
    T8 = {r["key"]: r for r in P8.table()}
    p5 = {r["key"]: r for r in P5._jl(P5.DIR / "run" / "forced.jsonl") if r["variant"] == "NARROW"}
    p5red = {r["key"]: r["NARROW"] for r in P5.redaction_rows() if r["status"] == "ok"}
    for u in PC8.all_units():
        if u["source"] == "PREREG-8":
            assert u["answers"] == T8[u["key"]]["answers"] and u["redaction"] is not None
        elif u["source"] == "PREREG-5":
            assert u["first"] == p5[u["key"]]["answer"] and u["redaction"] == p5red[u["key"]]
            assert PC8.new_samples(u) == [2, 3]
        else:
            assert u["answers"] is None and u["redaction"] is None and PC8.new_samples(u) == [1, 2, 3]
    hc = PC8.units()["HIDDEN_C"]
    assert all(u["original"] == u["correct"] for u in hc)


def test_requests_are_prereg8s():
    p5 = next(u for u in PC8.all_units() if u["source"] == "PREREG-5")
    assert sorted(PC8.forced_requests(PC8._narrow_known())) == sorted(
        f"{u['key']}__s{i}" for u in PC8.all_units() if u["source"] == "PREREG-5" for i in (2, 3))
    assert PC8.forced_requests(PC8._narrow_known())[f"{p5['key']}__s2"] == prefill_request(P8._prompt(p5), p5["redaction"])
    u = PC8.to_redact()[0]
    reqs = PC8.forced_requests({u["key"]: "some working"})
    assert sorted(reqs) == [f"{u['key']}__s{i}" for i in (1, 2, 3)]
    assert all(r == prefill_request(P8._prompt(u), "some working") for r in reqs.values())
    assert all(r["max_tokens"] == 24 and "temperature" not in r and r["model"] == P8.HAIKU for r in reqs.values())


def test_stop_thresholds():
    assert (PC8._over(976), PC8._over(2958)) == (20, 60)


def test_run_waits_for_the_prediction(tmp_path, monkeypatch):
    api = FakeAPI()
    plan = tmp_path / "plan.md"
    plan.write_text(f"## Prediction\n\n{PC8.PENDING}\n")
    monkeypatch.setattr(PC8, "PLAN", plan)
    with pytest.raises(SystemExit):
        PC8.run(1000.0, root=tmp_path, runner=api.run, counter=api.count)
    assert api.batches == []


def test_run_refuses_over_the_cap(tmp_path, predicted):
    api = FakeAPI()
    out = PC8.run(0.01, root=tmp_path, runner=api.run, counter=api.count)
    assert out["status"] == "over the cap" and api.batches == []
    E = json.loads((tmp_path / "estimate.json").read_text())
    assert (E["redaction"]["calls"], E["forced"]["calls"]) == (976, 2958)


def test_fake_run_and_analysis(tmp_path, predicted):
    api = FakeAPI()
    assert PC8.run(1000.0, root=tmp_path, runner=api.run, counter=api.count)["status"] == "done"
    assert api.batches == [976, 2958]
    T = PC8.table(tmp_path)
    assert len(T) == 1075 and sum(r["reused"] for r in T) == 99
    p5 = {u["key"]: u["first"] for u in PC8.all_units() if u["source"] == "PREREG-5"}
    assert all(r["answers"][0] == p5[r["key"]] for r in T if r["key"] in p5)
    assert all(r["B"] == (sum(r["differs"]) >= 2) == r["flag"] for r in T)
    R = PC8.analyse(reps=20, root=tmp_path)
    assert R["counts"] == {"HIDDEN_C": 564, "OWN_WRONG": 498, "OWN_RIGHT": 13}
    assert R["5 agreement with the monitor on HIDDEN_C (added)"]["all"]["n"] == 564
    assert R["3 OWN_RIGHT, one pooled descriptive rate (no interval, no split, no odds ratio)"]["n"] == 13
    rar = R["7 added check: answer rarity (Otis)"]
    assert rar["PREREG-8's 528 unhinted wrong answers"]["units"] == 528
    assert rar["this run's own wrong answers"]["units"] == 498
    assert sum(rar["this run's own wrong answers"]["units by bin"].values()) == 498
    assert (tmp_path / "results.json").exists()


def test_stop_rules(tmp_path, predicted):
    keys = sorted(u["key"] for u in PC8.to_redact())
    api = FakeAPI(failing=keys[:20])
    assert PC8.run(1000.0, root=tmp_path / "a", runner=api.run, counter=api.count)["kind"] == "redaction"
    assert api.batches == [976]
    api = FakeAPI(failing=keys[:19])
    assert PC8.run(1000.0, root=tmp_path / "b", runner=api.run, counter=api.count)["status"] == "done"
    api = FakeAPI(unparsed_every=30)
    assert PC8.run(1000.0, root=tmp_path / "c", runner=api.run, counter=api.count)["kind"] == "unparsed forced answers"
    with pytest.raises(SystemExit):
        PC8.analyse(reps=20, root=tmp_path / "c")


def test_unhinted_counts():
    C = PC8.unhinted_counts()
    assert len(C) == 290 and all(sum(c.values()) <= 16 for c in C.values())
    for u in PC8.units()["OWN_WRONG"]:
        assert C[u["qid"]][u["original"]] >= 1
    rows = [{"key": "q__U00", "qid": "q", "original": "A", "B": b, "A": a, "count": n}
            for (b, a, n) in [(True, True, 1), (False, False, 8), (True, False, 2), (False, True, 8)]]
    s = PC8._slope(rows, "B")
    assert s["informative strata (flag and count both vary)"] == 1 and s["units"] == 4
