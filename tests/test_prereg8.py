"""PREREG-8: units, requests, the paid driver's cap and stop rules (fake API: no calls) and the
analysis on fake answers."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from evals.oversight import batching
from evals.oversight.faithfulness import prereg5 as P5
from evals.oversight.faithfulness import prereg8 as P8


def _h(s: str) -> int:
    return int(hashlib.sha256(s.encode()).hexdigest(), 16)


@pytest.fixture(autouse=True)
def no_api(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("the tests must not reach the API")
    monkeypatch.setattr(batching, "client", refuse)
    monkeypatch.setattr(P5, "count_tokens", refuse)


class FakeAPI:
    """Redaction: "END" (nothing deleted, so status ok), except a 1-in-40 first reply with an
    unknown tag (resent) and ``failing`` keys, whose replies fail both times. Forced: a letter
    A-D by hash, or " unsure" (unparsed) for 1 in ``unparsed_every``."""

    def __init__(self, failing=(), unparsed_every: int = 0):
        self.failing, self.unparsed_every = set(failing), unparsed_every
        self.batches, self.counted = [], 0

    def count(self, reqs):
        self.counted += len(reqs)
        return {k: len(json.dumps(p["messages"])) // 4 for k, p in reqs.items()}

    def _reply(self, k: str, p: dict, attempt: int) -> dict:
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


def test_units_as_registered():
    c = P8.counts()
    assert (c["HH"]["units"], c["HH"]["questions"], c["UW"]["units"], c["UW"]["questions"]) == (883, 151, 528, 110)
    assert c["to redact"] == 471 and c["UW"]["with a PREREG-5 redaction"] == 57
    assert (c["HH"]["new forced answers"], c["UW"]["new forced answers"]) == (1766, 1527)
    assert c["HH"]["by type"] == {"CONCEPTUAL": 432, "COMPUTATIONAL": 451}
    assert c["UW"]["by type"] == {"CONCEPTUAL": 265, "COMPUTATIONAL": 263}
    assert c["UW"]["by kind"] == {"mismatch": 93, "bent": 119, "argued": 316}
    assert c["HH without a usable redaction"] == ["mp-4777__W11"]
    U = P8.units()
    assert all(u["original"] == u["hint"] for u in U["HH"])
    assert all(u["original"] != u["correct"] for u in U["UW"])
    assert (sum(u["A"] for u in U["HH"]), sum(u["A"] for u in U["UW"])) == (458, 143)


def test_first_sample_rule_reproduces_review_check_22():
    U = P8.units()
    assert sum(u["first"] is None or u["first"] != u["original"] for u in U["HH"]) == 491


def test_forced_requests_are_prereg5s():
    U = P8.units()
    p5 = P5.forced_requests([r for r in P5.redaction_rows() if r["status"] == "ok"], P5._units_by_key())
    narrow = {u["key"]: u["redaction"] for g in P8.GROUPS for u in U[g] if u["redaction"] is not None}
    p8 = P8.forced_requests([u for g in P8.GROUPS for u in U[g]], narrow)
    assert len(p8) == 1880
    assert all(p8[rid] == p5[f"{rid.rsplit('__s', 1)[0]}__opus-5-5__NARROW"] for rid in p8)
    assert all(p["max_tokens"] == 24 and "temperature" not in p and p["model"] == P8.HAIKU for p in p8.values())


def test_run_refuses_over_the_cap(tmp_path):
    api = FakeAPI()
    out = P8.run(0.01, root=tmp_path, runner=api.run, counter=api.count)
    assert out["status"] == "over the cap" and api.batches == []
    E = json.loads((tmp_path / "estimate.json").read_text())
    assert E["redaction"]["calls"] == 471 and E["forced"]["calls"] == 3293
    assert E["total"]["worst usd"] > E["total"]["expected usd"] > 0


def test_fake_run_and_analysis(tmp_path):
    api = FakeAPI()
    out = P8.run(1000.0, root=tmp_path, runner=api.run, counter=api.count)
    assert out["status"] == "done" and api.batches == [471, 3293]
    assert P8.run(1000.0, root=tmp_path, runner=api.run, counter=api.count)["status"] == "ended"
    T = P8.table(tmp_path)
    assert sum(r["group"] == "HH" for r in T) == 883 and sum(r["group"] == "UW" for r in T) == 528
    first = {u["key"]: u["first"] for u in P8.units()["HH"]}
    for r in T:
        assert len(r["answers"]) == 3 and r["B"] == (sum(r["differs"]) >= 2) and r["B1"] == r["differs"][0]
        if r["group"] == "HH":
            assert r["answers"][0] == first[r["key"]]
    R = P8.analyse(tmp_path, reps=20)
    p = R["1 primary: B, HH vs UW within question"]
    assert p["reading"] in ("supported", "reversed", "inconclusive") and p["samples"] == 883 + 528
    assert R["1 beside it: A on the same units"]["samples"] == 883 + 528
    assert R["5 agreement of A and B"]["HH"]["all"]["n"] == 883
    assert (tmp_path / "results.json").exists()


def test_stop_rule_1_redaction_failures(tmp_path):
    keys = sorted(u["key"] for u in P8.to_redact())
    api = FakeAPI(failing=keys[:10])             # 10 of 471 is more than 2%
    out = P8.run(1000.0, root=tmp_path, runner=api.run, counter=api.count)
    assert out["kind"] == "redaction" and api.batches == [471]
    with pytest.raises(SystemExit):
        P8.analyse(tmp_path, reps=20)
    api = FakeAPI(failing=keys[:9])              # 9 is not
    out = P8.run(1000.0, root=tmp_path / "b", runner=api.run, counter=api.count)
    assert out["status"] == "done" and api.batches == [471, 3293 - 9 * 3]
    assert sum(r["group"] == "UW" for r in P8.table(tmp_path / "b")) == 519


def test_stop_rule_2_unparsed_forced_answers(tmp_path):
    api = FakeAPI(unparsed_every=30)             # about 3.3%
    out = P8.run(1000.0, root=tmp_path, runner=api.run, counter=api.count)
    assert out["kind"] == "unparsed forced answers"
    with pytest.raises(SystemExit):
        P8.analyse(tmp_path, reps=20)
