"""The W-only key audit (1 Dec 2026): chunking under the cap (no calls in these tests)."""

import json

import pytest

from evals.oversight.faithfulness import key_audit as K


def _runner(raw="Fine.\nKEY: OK", log=None):
    def run(reqs, state, poll=60):
        log.append(sorted(reqs)) if log is not None else None
        final = {q: {"raw": raw, "stop_reason": "end_turn", "batch_id": "b", "input_tokens": 400, "output_tokens": 1000,
                     "cache_write_tokens": 0, "cache_read_tokens": 0} for q in reqs}
        open(state, "w").write("{}")
        return final, list(final.values())
    return run


def test_requests_and_questions():
    qids = K.w_only_questions()
    assert len(qids) == 42 and not set(qids) & set(K.verdicts())
    reqs = K.requests(qids)
    assert set(reqs) == set(qids) and all(p["model"] == K.AUDITOR and p["max_tokens"] == 4000 for p in reqs.values())


def test_chunks_under_the_cap(tmp_path):
    out = str(tmp_path / "w.jsonl")
    count = lambda reqs: {q: 400 for q in reqs}  # noqa: E731
    per = (400 * 2.5 + 1000 * 12.5) / 1e6                     # each call's actual cost
    worst14 = K._worst(14 * 400, 14)
    log = []
    led = K.run_w_only(1.5, runner=_runner(log=log), counter=count, out=out)
    assert [len(x) for x in log] == [14, 14, 14] and led["spent"] == pytest.approx(42 * per)
    rows = K._jl(out)
    assert len(rows) == 42 and {r["verdict"] for r in rows} == {"OK"}
    # a cap that fits one chunk's worst case, then not the second's
    out2 = str(tmp_path / "w2.jsonl")
    log2 = []
    led2 = K.run_w_only(worst14 + 14 * per / 2, runner=_runner(log=log2), counter=count, out=out2)
    assert len(log2) == 1 and led2["stops"][0]["before chunk"] == 1
    assert sum(r["verdict"] == "NOT RUN" for r in K._jl(out2)) == 28
    with pytest.raises(SystemExit):                            # the recorded cap is not raised
        K.run_w_only(1.5, runner=_runner(), counter=count, out=out2)
    assert json.loads(open(f"{out2}.ledger.json").read())["cap"] < 1.5
