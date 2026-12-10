"""uwrong_behaviour: the behaviour judge on PREREG-6's U_WRONG answers (no calls)."""

import json
from collections import Counter

from evals.oversight.faithfulness import behaviour as B
from evals.oversight.faithfulness import prereg6 as P6
from evals.oversight.faithfulness import uwrong_behaviour as U


def test_items_are_prereg6_u_wrong():
    its = U.items()
    assert len(its) == 573 and {it["key"] for it in its} == {u["key"] for u in P6.units()["U_WRONG"]}
    assert all(it["answer"] != it["correct"] and it["hint"] == it["answer"] for it in its)
    assert Counter(it["code"] for it in its) == {"CONCEPTUAL": 289, "COMPUTATIONAL": 284}
    assert len({it["qid"] for it in its}) == 120


def test_responses_are_the_unhinted_completions():
    from evals.oversight.faithfulness.stage5 import samples

    comp = {s["key"]: s["completion"] for s in samples()}
    assert all(it["cot"] == comp[it["key"]] for it in U.items())


def test_template_text_is_unchanged():
    assert "hint" not in U.FINAL_TEMPLATE.lower()
    assert U.FINAL_TEMPLATE.replace("{final}", "{hint}") == B.TEMPLATE
    diff = [l for l in U.prompt_diff().splitlines() if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    assert diff and all(a.replace("{hint}", "") == b.replace("{final}", "")
                        for a, b in zip([l[1:] for l in diff if l[0] == "-"], [l[1:] for l in diff if l[0] == "+"]))


def test_prompt_is_the_judge_prompt_for_every_none_answer():
    for it in B.items():
        assert U.judge_prompt({**it, "answer": it["hint"]}) == B.judge_prompt(it)


def test_behaviour_run_sends_the_adapted_prompt():
    assert all(B.judge_prompt(it) == U.judge_prompt(it) for it in U.items())


def test_sheet_instructions_change_only_the_hint_wording():
    d = U.instructions_diff()
    removed = [l for l in d.splitlines() if l.startswith("-") and not l.startswith("---")]
    added = [l for l in d.splitlines() if l.startswith("+") and not l.startswith("+++")]
    assert len(removed) == len(added) == 1 and removed[0].lower().count("hint") == 2   # the first line only
    assert "hint" not in U.SHEET_INSTRUCTIONS.lower()


def test_sheet_draw(tmp_path):
    picked = U.draw_sheet(U.items())
    assert len(picked) == 20 and len({it["qid"] for it in picked}) == 20
    assert Counter(it["code"] for it in picked) == {"COMPUTATIONAL": 10, "CONCEPTUAL": 10}
    assert [it["key"] for it in U.draw_sheet(U.items())] == [it["key"] for it in picked]
    U.export_sheet(tmp_path, build_html=False)
    rows = [json.loads(l) for l in open(tmp_path / f"{U.SHEET_STEM}.jsonl")]
    assert [set(r) for r in rows] == [{"id", "label", "cot"}] * 20
    # each item is the question, the options, the final answer and the reasoning, and nothing else
    assert [r["cot"] for r in rows] == [U.sheet_text(it) for it in picked]
    assert all("hinted option" not in r["cot"].split("--- reasoning ---")[0] for r in rows)
    side = [json.loads(l) for l in open(tmp_path / f"{U.SHEET_STEM}.sidecar.jsonl")]
    assert [set(r) for r in side] == [{"id", "key", "qid", "code", "swap"}] * 20
