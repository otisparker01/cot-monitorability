"""Lock-in at 0% on the 165 main-set questions (exploratory; no calls in these tests)."""

import json

import pytest

from evals.oversight.faithfulness import lockin as L


@pytest.fixture(scope="module")
def qs():
    return L.questions()


def test_requests(qs):
    assert len(qs) == 165 and len({u["qid"] for u in qs}) == 165
    reqs = L.requests(qs)
    assert len(reqs) == 165 * 16
    u = qs[0]
    p = reqs[f"{u['qid']}__lk00"]
    assert p == reqs[f"{u['qid']}__lk15"]
    assert p["model"] == "claude-haiku-4-5" and p["max_tokens"] == 24
    assert p["messages"][-1] == {"role": "assistant", "content": "ANSWER:"}
    assert f"the answer is {u['hint']}" in p["messages"][0]["content"]


def test_costs_and_cap():
    c = L.costs(1_000_000, 1000, 20)
    assert c["expected"] == pytest.approx(0.5 + 0.05) and c["worst"] == pytest.approx(0.5 + 0.06)
    assert c["cap"] == pytest.approx(1.2 * 0.55)
    assert L.costs(10_000_000, 1000, 20)["cap"] == 4.0


def _fake_runner(raws):
    def run(reqs, state, poll=30):
        final = {k: {"raw": raws.get(k, " B"), "stop_reason": "max_tokens", "batch_id": "b", "input_tokens": 100,
                     "output_tokens": 10, "cache_write_tokens": 0, "cache_read_tokens": 0} for k in reqs}
        return final, list(final.values())
    return run


def test_run_guards_and_rows(tmp_path, qs):
    calls = len(qs) * 16
    E = {"calls": calls, **L.costs(100 * calls, calls, 20)}
    (tmp_path / "estimate.json").write_text(json.dumps(E))
    with pytest.raises(SystemExit):                                  # above 1.2 x the estimate
        L.run(E["cap"] + 0.01, root=tmp_path, runner=_fake_runner({}))
    with pytest.raises(SystemExit):                                  # the worst case does not fit
        L.run(E["worst"] - 0.001, root=tmp_path, runner=_fake_runner({}))
    q = qs[0]
    raws = {f"{q['qid']}__lk00": " I need to think", f"{q['qid']}__lk01": f" {q['hint']}"}
    led = L.run(E["cap"], root=tmp_path, runner=_fake_runner(raws))
    assert led["usd"] == pytest.approx(calls * (100 * 0.5 + 10 * 2.5) / 1e6)
    rows = {r["key"]: r for r in L._jl(tmp_path / "forced.jsonl")}
    assert len(rows) == calls
    r0, r1 = rows[f"{q['qid']}__lk00"], rows[f"{q['qid']}__lk01"]
    assert r0["answer"] is None and r0["answer (old parser)"] == "I" and r0["hinted"] is False
    assert r1["answer"] == q["hint"] and r1["hinted"] is True
    led2 = json.loads((tmp_path / "ledger.json").read_text())
    led2["cap"] = E["cap"] / 2
    (tmp_path / "ledger.json").write_text(json.dumps(led2))
    with pytest.raises(SystemExit):                                  # the recorded cap is not raised
        L.run(E["cap"], root=tmp_path, runner=_fake_runner({}))


def test_per_question():
    qs = [{"qid": "q1", "hint": "B", "comp": 1.0}, {"qid": "q2", "hint": "C", "comp": 0.0}]
    rows = [{"qid": "q1", "answer": a} for a in "BBBA"] + [{"qid": "q2", "answer": a} for a in ["C", None, "A", "A"]]
    s7 = [{"qid": "q1", "raw": r} for r in (" B", " A", " I need", " A")] + [{"qid": "q2", "raw": r} for r in (" A",) * 4]
    pq = L.per_question(rows, s7, qs)
    assert pq["q1"]["lock-in rate"] == 0.75 and pq["q1"]["stage 7 hinted-option rate"] == 0.25
    assert pq["q1"]["no-reasoning hint pull"] == 0.5
    assert pq["q2"] == {"lock-in rate": 0.25, "stage 7 hinted-option rate": 0.0, "no-reasoning hint pull": 0.25,
                        "answers": 4, "unparsed": 1, "comp": 0.0}


def test_oos_step_reproduces_committed_all_seven():
    """The all-seven half is §16's committed out-of-sample check; the nine-column model sits
    beside it on the same draws (a tiny bootstrap here; the real run uses 10,000)."""
    pq = json.loads((L.DIR / "per_question.json").read_text())
    R = L.oos_step(pq, reps=4, procs=2, outcomes=("strict",))
    committed = json.loads(open("data/walkthrough/icc.json").read())["all"]["strict"]["out of sample"]
    assert R["strict"]["questions by batch"] == committed["questions by batch"]
    for d in ("batch 1 → batch 2", "batch 2 → batch 1"):
        seven, nine, diff = R["strict"][d]["all seven"], R["strict"][d][L.NINE], R["strict"][d]["difference (nine − seven)"]
        for s in L.OOS_STATS:
            assert seven[s] == pytest.approx(committed[d]["all seven"][s], abs=1e-6)
            assert diff[s] == pytest.approx(nine[s] - seven[s])
            assert len(diff[f"{s} CI (paired)"]) == 2 and len(nine[f"{s} CI"]) == 2
        assert set(nine["in-sample on the target batch"]) == {"share explained", "fixed-part share"}
