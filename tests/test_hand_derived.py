"""The numbers audit's hand-derived blocks (figures.hand_derived_blocks, 15 Dec 2026).

These read the committed figures/post/numbers.json, so they check what the post's numbers are
traced to, not the computation (figures.main asserts that when it rebuilds the file)."""
import json
from pathlib import Path

import pytest

from evals.oversight.faithfulness import figures as FG

NUMS = json.loads(Path("figures/post/numbers.json").read_text())


def block(num: str) -> dict:
    return FG._blk(NUMS, num)[1]


def test_blocks_35_to_55_exist_and_point_to_the_audit():
    for n in range(35, 56):
        b = block(str(n))
        assert b["post"] == FG.POST_REV and b["audit"] == FG.AUDIT
        assert "hand-derived" in FG._blk(NUMS, str(n))[0]


def test_the_figures_the_post_prints():
    assert round(100 * block("36")["any mention"]["value"], 1) == 26.5
    assert block("37")["by question"]["mp-11991"]["load-bearing"] == 0
    assert block("37")["by question"]["mp-5336"]["load-bearing"] == 7
    assert block("38")["never load-bearing"]["value"][:2] == [48, 84]
    assert block("38")["answers on them"]["value"] == [8, 16]
    assert round(block("41")["rho"]["value"]["all 165"], 2) == 0.16
    assert round(block("41")["rho"]["value"]["conceptual (83)"], 2) == 0.74
    assert block("47")["none to the hint"]["value"]["hinted"] == 0
    b49 = block("49")
    assert (b49["honest"], b49["open deference"], b49["argued"], b49["false claim or bent"]) == (22, 17, 5, 8)
    assert b49["deferrals misstating the working"] == {"total": 7, "MISREADING": 6, "BENT_WORKING": 1}
    assert block("50")["never audited"]["value"] == 98
    assert block("55")["three"]["value"].__len__() == 3


def test_table_3_records_the_correct_with_row():
    v = block("44")["values"]
    assert [round(100 * v[k]["with working (unhinted accuracy)"], 1) for k in ("all", "conceptual", "computational")] \
        == [55.8, 54.1, 57.5]
    assert block("44")["post says"]["With"] == [56.3, 54.2, 58.5]


@pytest.mark.parametrize("value,printed,places,ok", [(0.2652, 26.5, 1, False), (26.517, 26.5, 1, True),
                                                     (12.5, 13, 0, True), (12.5, 12, 0, False)])
def test_shown_rounds_half_up(value, printed, places, ok):
    assert FG._shown(value, printed, places) is ok
