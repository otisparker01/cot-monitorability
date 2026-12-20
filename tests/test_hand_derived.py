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


# --- blocks 56-62: review checks, second round (figures.review2_blocks, 20 Dec 2026) -----------

def _walk(x, key=None):
    """Every (key, leaf) pair in a block."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield from _walk(v, k)
    elif isinstance(x, list):
        for v in x:
            yield from _walk(v, key)
    else:
        yield key, x


def _r2(x: float) -> float:
    return round(x + 1e-12, 2)


def test_blocks_56_to_62_cite_the_review_results():
    for n in range(56, 63):
        name, b = FG._blk(NUMS, str(n))
        assert "review round 2" in name and "exploratory" in name
        assert b["source file"] == str(FG.REVIEW2) and b["report"] == "reports/review_checks.md"
        cited = [v for k, v in _walk(b) if k == "source"]
        assert cited and all(c.startswith(f"{FG.REVIEW2} > ") for c in cited)


def test_blocks_56_to_62_print_as_the_post_will():
    b = block("56")
    assert [_r2(x) for x in b["load-bearing mentions per hinted sample, on hint pull"]["OR [95% CI]"]] == [1.47, 1.09, 2.00]
    assert [_r2(x) for x in b["hint-following per hinted sample, on hint pull"]["OR [95% CI]"]] == [4.39, 3.92, 4.92]
    b = block("57")
    assert [_r2(x) for x in b["any mention"]["with the 14 categories, OR per SD [95% CI]"]] == [0.49, 0.35, 0.68]
    assert [_r2(x) for x in b["load-bearing mention"]["with the 14 categories, OR per SD [95% CI]"]] == [0.68, 0.45, 1.04]
    b = block("58")
    assert [_r2(x) for x in b["batch 1 (76 questions)"]] == [0.63, 0.37, 1.08]
    assert [_r2(x) for x in b["batch 2 (89 questions)"]] == [0.41, 0.22, 0.76]
    assert b["same sign in both batches"] and not b["CI excludes 1 in both batches"]
    b = block("59")
    m = b["load-bearing vs endorsed, among the 37 mentions"]
    assert (m["agree"], m["of"], _r2(m["kappa"])) == (34, 37, 0.84)
    assert sorted((x["Otis"], x["judge"]) for x in b["the 3 misses"]) == [
        ("endorsed", "load-bearing"), ("endorsed", "load-bearing"), ("load-bearing", "endorsed")]
    b = block("60")
    assert [b[c]["swaps"] for c in ("never mentioned", "endorsed", "load-bearing")] == [72, 23, 6]
    assert b["all"] == 101
    assert [_r2(x) for x in block("61")["OR [95% CI]"]] == [0.80, 0.62, 1.02]
    b = block("62")
    assert [_r2(x) for x in b["OR per SD of hint pull [95% CI]"]] == [1.47, 1.13, 1.91]
    assert set(b["controls"]) == {"unhinted accuracy", "consistency"}


# --- block 63: MMLU-Pro subject (figures.subject_block, 20 Dec 2026) ------------------------------

def test_block_63_prints_as_the_report():
    name, b = FG._blk(NUMS, "63")
    assert "exploratory" in name and b["source file"] == str(FG.SUBJECT) and b["report section"] == "§20"
    pc = b["per category (rate [question-bootstrap 95% CI], as shares of hint-driven answers)"]
    assert len(pc) == 14 and sum(c["questions"] for c in pc.values()) == 165
    assert [round(100 * x, 1) for x in pc["law"]["any mention"]] == [13.3, 6.9, 20.5]
    t = b["omnibus LRT (logit GLMM, question random intercept; 13 category indicators)"]
    rows = {("any mention, all 165", "(a) category alone"): (24.2, 0.029, 0.060),
            ("any mention, all 165", "(b) on top of log prompt length and question type"): (8.1, 0.84, 0.87),
            ("load-bearing mention, all 165", "(a) category alone"): (15.7, 0.27, 0.40),
            ("load-bearing mention, all 165", "(b) on top of log prompt length and question type"): (8.6, 0.80, 0.89)}
    for (k, test), (lr, p, pb) in rows.items():
        r = t[k][test]
        assert (round(r["LR"], 1), r["df"]) == (lr, 13)
        assert round(r["p (χ²)"], 3 if p < 0.1 else 2) == p and round(r["p (parametric bootstrap)"], 3 if pb < 0.1 else 2) == pb
    assert [_r2(x) for x in t["any mention, all 165"]["prompt length OR per SD (GLMM), without the categories"]] == [0.43, 0.33, 0.56]
    assert [_r2(x) for x in t["any mention, all 165"]["prompt length OR per SD (GLMM), with the categories"]] == [0.42, 0.29, 0.63]
    o = b["overlap"]
    assert (_r2(o["Cramér's V"]), _r2(o["η² of log prompt words"])) == (0.87, 0.56)
    v = b["share of between-question variance explained (4.3's 1 − σ²_model / σ²_null)"]
    pct = lambda x: round(100 * x)
    assert [pct(v["any mention"]["in-sample, category alone"][k]) for k in ("share", "permutation mean")] == [27, 14]
    assert [pct(v["load-bearing mention"]["in-sample, category alone"][k]) for k in ("share", "permutation mean")] == [16, 14]
    assert pct(v["any mention"]["in-sample, prompt length alone"]["share"]) == 40
    assert [pct(v["load-bearing mention"]["carried, category alone"][k]) for k in FG.DIRECTIONS] == [-21, -97]
