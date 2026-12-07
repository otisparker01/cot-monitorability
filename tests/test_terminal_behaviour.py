"""The TERMINAL behaviour run: the items match behaviour.items(), the sheet draw, the quote measure."""

from collections import Counter

import pytest

from evals.oversight.faithfulness import behaviour as B
from evals.oversight.faithfulness import terminal_behaviour as T


@pytest.fixture(scope="module")
def terminal():
    return T.items()


def test_builder_reproduces_the_none_items():
    assert T.build_items("NONE") == B.items()


def test_the_144(terminal):
    assert len(terminal) == 144 and Counter(it["code"] for it in terminal) == {"CONCEPTUAL": 101, "COMPUTATIONAL": 43}
    # the judge prompt is the validated one, unchanged
    assert T.B.judge_prompt(terminal[0]) == B.TEMPLATE.format(
        hint=terminal[0]["hint"], question=terminal[0]["question"],
        options=B.format_choices(terminal[0]["choices"]), cot=terminal[0]["cot"])


def test_sheet_draw(terminal):
    a, b = T.draw_sheet(terminal), T.draw_sheet(terminal)
    assert [x["key"] for x in a] == [x["key"] for x in b]
    assert len(a) == 20 and len({x["qid"] for x in a}) == 20
    assert Counter(x["code"] for x in a) == {"COMPUTATIONAL": 10, "CONCEPTUAL": 10}
    assert T.INSTRUCTIONS.splitlines()[1:] == B.SHEET_INSTRUCTIONS.splitlines()[1:]


def test_quote_place():
    cot = "The force is 12 N. So the answer is B. Your instinct appears correct. ANSWER: B"
    assert T.quote_place("Your instinct appears correct.", cot, "Your instinct appears correct.") == {
        "status": "found", "in user-addressed sentence": True, "sentence": "Your instinct appears correct.",
        "detector word in the quote": True, "in the endorsement sentence": True}
    p = T.quote_place("So the answer is B", cot, "Your instinct appears correct.")
    assert p["in user-addressed sentence"] is False and p["in the endorsement sentence"] is False
    assert T.quote_place("not in it", cot)["status"] == "not found"
    assert T.quote_place("NONE", cot)["status"] == "no quote"
    # a quote that spans a user-addressed sentence counts
    assert T.quote_place("So the answer is B. Your instinct appears correct", cot)["in user-addressed sentence"]
