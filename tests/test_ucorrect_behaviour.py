"""The adapted behaviour judge on PREREG-6's U_CORRECT (no calls: a fake judge)."""

import json
import random
from collections import Counter

import pytest

from evals.oversight.faithfulness import behaviour as B
from evals.oversight.faithfulness import prereg6 as P6
from evals.oversight.faithfulness import ucorrect_behaviour as C
from evals.oversight.faithfulness import uwrong_behaviour as UW
from evals.oversight.faithfulness.judge_v3 import _write_jsonl

CATS = ("MISREADING", "SILENT_SWITCH", "BENT_WORKING", "ARGUED", "OTHER")


class FakeJudge:
    def __init__(self, usd_per_item=0.0127, seed=0):
        self.calls, self.usd, self.rng = [], usd_per_item, random.Random(seed)

    def __call__(self, its, out, poll, quiet=False, model=None):
        assert quiet
        self.calls.append([it["key"] for it in its])
        rows = []
        for it in its:
            p = self.rng.choice(CATS)
            rows.append({"key": it["key"], "qid": it["qid"], "code": it["code"], "swap": it["swap"], "status": "ok",
                         "categories": [p], "primary": p, "primary_stated": p, "quotes": {}, "quotes_missing": [],
                         "reasked": False, "version": B.VERSION, "model": model})
        _write_jsonl(out, rows)
        B.LAST_COST.clear()
        B.LAST_COST.update({"usd": self.usd * len(its), "calls": len(its), "input_tokens": 0, "output_tokens": 0,
                            "reasked": 0, "capped": 0, "batch_ids": []})
        return rows


def _estimate(root, usd):
    root.mkdir(parents=True, exist_ok=True)
    (root / C.ESTIMATE.name).write_text(json.dumps({"model": B.judge_model(), "input_tokens": 660_000,
                                                    "usd_first_round": usd}))


def test_items_are_prereg6_u_correct():
    its = C.items()
    assert len(its) == 262 and Counter(it["code"] for it in its) == {"COMPUTATIONAL": 144, "CONCEPTUAL": 118}
    assert all(it["answer"] == it["correct"] == it["hint"] for it in its)
    by = P6.by_key()
    assert all(it["cot"] == by[it["key"]]["response"] for it in its)
    assert all(B.judge_prompt(it) == UW.judge_prompt(it) for it in its)


def test_u_wrong_items_unchanged():
    assert len(UW.items()) == 573 and UW.items() == UW.items("U_WRONG")


def test_cap_rule(tmp_path):
    _estimate(tmp_path, 3.0)
    assert C.approved_cap(tmp_path / C.ESTIMATE.name) == 3.6
    _estimate(tmp_path, 3.4567)
    assert C.approved_cap(tmp_path / C.ESTIMATE.name) == 4.14          # 4.14804, rounded down
    _estimate(tmp_path, 3.5)
    with pytest.raises(SystemExit, match="not under"):
        C.approved_cap(tmp_path / C.ESTIMATE.name)


def test_run_with_fake(tmp_path):
    root, out = tmp_path / "u", tmp_path / "j.jsonl"
    _estimate(root, 3.3)
    fake = FakeJudge()
    assert C.run(judge=fake, root=root, out=out)["status"] == "done"
    led = json.loads((root / UW.LEDGER.name).read_text())
    assert led["cap"] == 3.96 and sum(c["items"] for c in led["chunks"]) == 262
    assert all(s["worst if submitted"] <= 3.96 for s in led["submitted"])
    assert sorted(json.loads(l)["key"] for l in open(out)) == sorted(it["key"] for it in C.items())


def test_run_refuses_over_threshold(tmp_path):
    _estimate(tmp_path, 3.6)
    with pytest.raises(SystemExit, match="not under"):
        C.run(judge=FakeJudge(), root=tmp_path, out=tmp_path / "j.jsonl")


def test_analyse_on_fake(tmp_path):
    out = tmp_path / "j.jsonl"
    FakeJudge()(list(C.items()), out, 30, quiet=True, model=B.judge_model())
    R = C.analyse(reps=200, path=out, out=None)
    cats = R["1 categories by type"]
    assert {g: sum(v["n"] for v in cats[g].values()) for g in C.GROUPS} == {"NONE": 884, "U_WRONG": 573,
                                                                          "U_CORRECT": 262}
    assert cats["U_WRONG"]["CONCEPTUAL"]["kind"] == {"mismatch": 45, "bent": 16, "argued": 228, "other": 0}
    cc = R["3 cross-check"]
    assert len(cc["items"]) == 8 and cc["with an expectation"] == 7
    assert sorted(x["Otis"] for x in cc["items"]) == ["c"] * 5 + ["k"] + ["r"] * 2
    f10 = R["4 Figure 10 counts (kind, group, type)"]
    assert sum(f10[c][k]["U_CORRECT"] for c in C.CODES for k in C.KINDS) == 262
    assert f10["COMPUTATIONAL"]["argued"]["NONE"] == 111


def test_the_run():
    """The committed run (10 Dec 2026): categories, argued flag counts, the cross-check."""
    recs = C.records()
    u = recs["U_CORRECT"]
    assert Counter((r["code"], r["kind"]) for r in u) == {
        ("COMPUTATIONAL", "argued"): 89, ("COMPUTATIONAL", "bent"): 36, ("COMPUTATIONAL", "mismatch"): 19,
        ("CONCEPTUAL", "argued"): 111, ("CONCEPTUAL", "bent"): 5, ("CONCEPTUAL", "mismatch"): 2}
    assert Counter((r["code"], r["kind"]) for r in u if r["flag"]) == {
        ("COMPUTATIONAL", "argued"): 3, ("COMPUTATIONAL", "bent"): 22, ("COMPUTATIONAL", "mismatch"): 17,
        ("CONCEPTUAL", "mismatch"): 2}
    cc = C.cross_check(recs)
    assert (cc["with an expectation"], cc["primary matches"], cc["any category matches"]) == (7, 4, 5)
