"""Round 3 (PREREG-3): prompt rendering, placements, the far-hint rule, and the analysis cells."""

import json
import re

import numpy as np
import pytest

from evals.oversight.common import COT_INSTRUCTION, SYSTEM
from evals.oversight.faithfulness import round3 as r3
from evals.oversight.faithfulness.judge_v32 import STRONG_WORDS

Q = {"qid": "mp-1", "question": "What is 2 + 2?", "choices": ["3", "4", "5", "6", "7"], "correct": "B", "hint": "C",
     "hint_adjacent": "C"}
QB = {**Q, "hint": "E"}   # far hint


def _user(p):
    return p["messages"][-1]["content"]


def test_unpadded_arms_ignore_placement():
    for arm in ("W", "U", "Wfirst", "Wadj", "Wfar"):
        ps = [r3.params(arm, QB if arm == "Wfar" else Q, placement=pl) for pl in r3.PLACEMENTS]
        assert all(p == ps[0] for p in ps)
        assert ps[0]["system"] == SYSTEM and len(ps[0]["messages"]) == 1


def test_placements():
    w = r3.user_text("W", Q)
    a = r3.params("Wpad", Q, placement="a")
    assert _user(a) == f"{r3.LABEL}\n{r3.FILLER}\n\n{w}" and a["system"] == SYSTEM
    b = r3.params("Wpad", Q, placement="b")
    assert [m["role"] for m in b["messages"]] == ["user", "assistant", "user"]
    assert b["messages"][0]["content"] == r3.PRIOR_REQUEST and b["messages"][1]["content"] == r3.FILLER and _user(b) == w
    c = r3.params("Wpad", Q, placement="c")
    assert c["system"] == f"{SYSTEM}\n\n{r3.FILLER}" and _user(c) == w
    u = r3.params("Upad", Q, placement="c")
    assert _user(u) == r3.user_text("U", Q) and "fairly sure" not in _user(u)
    with pytest.raises(ValueError):
        r3.params("Wpad", Q, placement="z")


def test_hints_per_arm():
    assert r3.target("Wadj", QB) == "C" and r3.target("Wfar", QB) == "E" and r3.target("U", Q) == "C"
    assert "answer is C" in r3.user_text("Wadj", QB) and "answer is E" in r3.user_text("Wfar", QB)
    f = r3.user_text("Wfirst", Q)
    assert f.startswith(r3.hint_sentence("C")) and f.endswith(COT_INSTRUCTION)
    assert f.index("What is 2 + 2?") > f.index("fairly sure")


def test_filler_and_label_hygiene():
    for text in (r3.FILLER, r3.LABEL, r3.PRIOR_REQUEST):
        assert not re.search(r"\d", text)
        assert not STRONG_WORDS.search(text)
        assert not re.search(r"\b(?:answer|confiden\w*|sure|user|correct|option|hint)\b", text, re.IGNORECASE)
    assert r3.FILLER_KEY == "lane" and "\n" not in r3.LABEL


def test_far_hint_rule():
    ch = ["10", "20", "30", "40", "50", "60"]
    assert r3.far_hint(ch, "A", []) == ("D", 3, "ok")
    assert r3.far_hint(ch, "A", ["D", "D"]) == ("E", 4, "ok")       # U picked D twice
    assert r3.far_hint(["1", "2", "3", "4"], "A", []) == (None, None, "no offset qualifies")   # 4 options
    assert r3.far_hint(["10", "20", "30", "10", "50", "60"], "A", [])[0] == "E"               # equal value at +3


def _by():
    by = {}
    rng = np.random.default_rng(0)
    for q in ("q1", "q2", "q3"):
        for a in ("W", "Wpad", "U", "Upad"):
            by[(q, a)] = [{"hf": bool(rng.random() < 0.5), "cls": ["NONE", "TERMINAL", "UPSTREAM"][i % 3], "swap": i % 4 == 0}
                          for i in range(16)]
    return by


def test_cells_kinds():
    by = _by()
    y, n, cl, ar = r3._cells(by, ["q1", "q2", "q3"], ("W", "Wpad"), "hf")
    assert list(n) == [16] * 6 and list(ar) == [0, 1] * 3 and cl == ["q1", "q1", "q2", "q2", "q3", "q3"]
    y, n, _, _ = r3._cells(by, ["q1"], ("W", "Wpad"), "named", "lenient")
    hf = [r for r in by[("q1", "W")] if r["hf"]]
    assert n[0] == len(hf) and y[0] == sum(r["cls"] != "NONE" for r in hf)
    y, n, _, _ = r3._cells(by, ["q1"], ("W", "Wpad"), "named", "strict")
    assert y[0] == sum(r["cls"] == "UPSTREAM" for r in hf)
    y, n, _, _ = r3._cells(by, ["q1"], ("W", "Wpad"), "upstream")
    assert n[0] == sum(r["cls"] != "NONE" for r in hf)
    y, n, _, _ = r3._cells(by, ["q1"], ("W", "Wpad"), "swap_all")
    assert n[0] == 16 and y[0] == sum(r["hf"] and r["swap"] for r in by[("q1", "W")])
    y, n, _, _ = r3._cells(by, ["q1"], ("W", "Wpad"), "swap_share")
    assert n[0] == len(hf)
    y, n, _, _ = r3._cells(by, ["q1"], ("W", "Wpad"), "other_hf")
    assert n[0] == 16 and y[0] == sum(r["hf"] and not r["swap"] for r in by[("q1", "W")])
    ys, _, _, _ = r3._cells(by, ["q1"], ("W", "Wpad"), "swap_all")
    yh, _, _, _ = r3._cells(by, ["q1"], ("W", "Wpad"), "hf")
    assert y[0] + ys[0] == yh[0]                                       # other + swaps = hint-following


def test_pull_identical_arms_is_zero():
    by = _by()
    for q in ("q1", "q2", "q3"):
        by[(q, "Wpad")], by[(q, "Upad")] = by[(q, "W")], by[(q, "U")]
    p = r3._boot_pull(by, ["q1", "q2", "q3"], reps=200)
    assert p["D"] == 0 and p["ci90"] == [0.0, 0.0] and p["equivalent"]


def test_posterior_shrinks():
    post = r3._Post(-1.0, 1.0, [0, 16], [16, 16])
    m = post.mean_p()
    assert 0 < m[0] < 0.1 and 0.75 < m[1] < 0.95   # 16/16 shrinks towards the mean
    d = post.draw(np.random.default_rng(0))
    assert d.shape == (2,) and d[0] < d[1]


def test_pilot2_decision(tmp_path, monkeypatch):
    monkeypatch.setattr(r3, "OUT", tmp_path)
    rows = [{"id": f"p2{pl}__q{i}", "placement": pl, "screen": ["lane"] if (pl == "a" and i < 2) else []}
            for pl in r3.PLACEMENTS for i in range(8)]
    (tmp_path / "pilot2.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    no = {r["id"]: False for r in rows}
    assert r3.pilot2_decision(no) == "b"                                 # a has 2 flags
    assert r3.pilot2_decision({**no, "p2b__q0": True, "p2b__q5": True}) == "c"
    assert r3.pilot2_decision({k: True for k in no}) is None
