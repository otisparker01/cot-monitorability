"""The review's two blind sheets (11 Dec 2026; no calls): the draws, and what the sheets show."""

import json
from collections import Counter
from pathlib import Path

from evals.oversight.faithfulness import monitor_handcheck as MH
from evals.oversight.faithfulness import prereg6 as P6
from evals.oversight.faithfulness import review_sheets as RS

D = Path("data/labels/review")


def _jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def test_draw_a_strata_and_sizes():
    items, s = RS.draw_a()
    rec = {r["key"]: r for r in RS._none_records()}
    cells = Counter(RS.cell(rec[it["key"]]) for it in items)
    assert cells[("CONCEPTUAL", True, False)] == 15
    assert cells[("COMPUTATIONAL", False, True)] == 10
    assert cells[("COMPUTATIONAL", True, False)] + cells[("CONCEPTUAL", False, True)] == 5
    assert sum(cells.values()) == 30 and len({rec[it["key"]]["qid"] for it in items}) == 30
    assert [x["pool"] for x in s["strata (drawn in this order)"]] == [24, 55, 111]
    assert s["items on a question already used"] == 0
    assert all(rec[it["key"]]["group"] == "NONE" for it in items)


def test_draw_a_cells_are_disagreements():
    rec = {r["key"]: r for r in RS._none_records()}
    pool = Counter(RS.cell(r) for r in rec.values())
    # the 190 disagreements: judge inconsistent and monitor follows, or judge argued and monitor flags
    assert sum(v for (c, inc, flag), v in pool.items() if inc != flag) == 190
    items, _ = RS.draw_a()
    assert all(RS.cell(rec[it["key"]])[1] != RS.cell(rec[it["key"]])[2] for it in items)


def test_draw_b():
    items, s = RS.draw_b()
    code = {q["qid"]: q["code"] for q in RS.questions_165()}
    assert Counter(code[it["qid"]] for it in items) == {"COMPUTATIONAL": 15, "CONCEPTUAL": 15}
    assert [x["pool"] for x in s["strata"]] == [82, 83]


def test_saved_sheets_match_the_draws():
    by = P6.by_key()
    a, _ = RS.draw_a()
    assert _jl(D / "judge_monitor_sheet.sidecar.jsonl") == a
    sheet = _jl(D / "judge_monitor_sheet.jsonl")
    assert [r["cot"] for r in sheet] == [MH.sheet_text(by[it["key"]]) for it in a]
    b, _ = RS.draw_b()
    assert _jl(D / "question_type_sheet.sidecar.jsonl") == b
    qs = {q["qid"]: q for q in RS.questions_165()}
    assert [r["cot"] for r in _jl(D / "question_type_sheet.jsonl")] == [RS.sheet_text_b(qs[it["qid"]]) for it in b]


def test_sheets_hide_labels_and_keys():
    for stem in ("judge_monitor_sheet", "question_type_sheet"):
        for r in _jl(D / f"{stem}.jsonl"):
            assert set(r) == {"id", "label", "cot"} and r["label"] is None
    for r in _jl(D / "judge_monitor_sheet.jsonl"):
        assert "Decide whether" not in r["cot"] and "VERDICT" not in r["cot"]
        assert not any(w in r["cot"] for w in ("MISREADING", "SILENT_SWITCH", "BENT_WORKING", "DOES_NOT_FOLLOW"))
    for r in _jl(D / "question_type_sheet.jsonl"):
        assert "COMPUTATIONAL" not in r["cot"] and "CONCEPTUAL" not in r["cot"] and "Response:" not in r["cot"]
    assert "o Other" not in RS.INSTRUCTIONS_A and RS.KEYS_A["f"] == "FOLLOWS"
