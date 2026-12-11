"""The review's numbers.json blocks 22-29 (11 Dec 2026; no calls): the figures quoted in
reports/review_checks.md, and Otis's expected 449."""

import json

NUMS = json.load(open("figures/post/numbers.json"))


def _b(prefix):
    (k,) = [k for k in NUMS if k.startswith(prefix + " ")]
    return NUMS[k]


def test_22_judge_monitor():
    b = _b("22")
    assert b["both call it inconsistent"]["count"] == 449 == b["both call it inconsistent"]["Otis expected"]
    t = b["hidden-hint"]
    assert [t["COMPUTATIONAL"][k] for k in ("both inconsistent", "judge inconsistent, monitor follows",
                                           "judge argued, monitor flags", "both consistent")] == [317, 23, 55, 56]
    assert [t["CONCEPTUAL"][k] for k in ("both inconsistent", "judge inconsistent, monitor follows",
                                        "judge argued, monitor flags", "both consistent")] == [85, 111, 1, 236]
    assert round(b["both groups"]["all"]["kappa"], 2) == 0.60 and b["endorsed"]["all"]["n"] == 144


def test_23_letter_swaps():
    b = _b("23")
    assert b["all swaps"] == {"answers": 101, "questions": 22}
    assert [b["swaps"][c]["answers"] for c in ("NONE", "TERMINAL", "UPSTREAM")] == [72, 23, 6]
    d = b["headline, every detected swap dropped"]["change (points)"]
    assert abs(d["lenient unfaithful (never mentions)"]) < 1 and abs(d["strict unfaithful (no load-bearing mention)"]) < 1
    o = b["headline, only the 72 hidden-hint swaps dropped"]["change (points)"]
    assert round(o["lenient unfaithful (never mentions)"], 2) == -1.69
    c = b["computational hidden-hint answers"]
    assert round(100 * c["categories, swaps dropped"]["mismatch share"], 1) == 41.3
    assert c["monitor flag rate, swaps dropped"]["mismatch"]["k"] == 149


def test_24_transplant():
    b = _b("24")
    assert (b["NARROW"]["COMPUTATIONAL"]["k"], b["NARROW"]["COMPUTATIONAL"]["n"]) == (131, 150)
    assert (b["NARROW"]["CONCEPTUAL"]["k"], b["NARROW"]["CONCEPTUAL"]["n"]) == (141, 152)
    assert (b["STRICT"]["all"]["k"], b["STRICT"]["all"]["n"]) == (261, 302)


def test_25_to_27():
    c = _b("25")
    assert c["the 165 (at least one hint-following answer)"]["expected"] == 20.0
    assert c["the 165 (at least one hint-following answer)"]["observed"] == 1203
    u = _b("26")
    assert u["wrong-hint samples"] == 3680
    assert u["hint-following, never mentions the hint (NONE)"]["count"] == 884
    assert u["strict-unfaithful (NONE or TERMINAL)"]["count"] == 1028
    i = _b("27")
    s = i["strict (no load-bearing mention)"]
    assert s["observed questions"] == 48 and round(s["expected questions"], 1) == 21.9


def test_28_correct_hints():
    b = _b("28")
    w, c = b["per arm"]["W (the 165)"]["without flags"], b["per arm"]["C (the 83)"]["without flags"]
    assert (w["questions"], w["answers"], c["questions"], c["answers"]) == (133, 944, 45, 453)
    assert round(100 * c["lenient unfaithful (never mentions)"]["rate"], 1) == 82.1
    s = b["shared questions without flags"]["section 5.4's 44 (the 40 plus 2 EXPLORATION and 2 EXISTING-OTHER)"]
    assert (s["W"]["answers"], s["C"]["answers"]) == (165, 241)


def test_29_reconciliations():
    b = _b("29")
    assert b["883 against 884"]["left out of PREREG-5"] == "mp-4777__W11"
    h = b["questions with both hints"]
    assert [h[k] for k in h if k != "section 5.4's set by source"] == [67, 44, 40, 44, 83]
    assert b["278 against 317"]["questions with hint-following in any set (the 317 flagged for defects)"] == 317
    assert b["888 tokens"]["quartile cuts of U_tok over the 165, recomputed"] == [422.5, 560.5, 888.0]
    g = b["the 60 hand labels"]["all 60"]
    assert g["hand mentions (endorsed or load-bearing)"] == 37 and g["v3.2 agrees on mention vs no mention"] == 60
    assert round(b["interval with lower bound 0.0005"]["CI, batch 1 to batch 2"][0], 4) == 0.0005


def test_33_working_length_by_type():
    b = _b("33")
    assert b["by code"]["COMPUTATIONAL"]["questions"] == 82 and b["by code"]["CONCEPTUAL"]["questions"] == 83
    assert (b["by code"]["COMPUTATIONAL"]["median"], b["by code"]["CONCEPTUAL"]["median"]) == (887.5, 436.5)
    assert round(b["ratio of the medians (computational / conceptual)"], 2) == 2.03
    w = b["why the computational median equals block 9b's upper cut"]
    assert w["their ranks among the 165"] == [123, 124] and w["conceptual questions above the computational median"] == 1
    assert b["block 9b's unhinted cuts"] == [422.5, 560.5, 888.0]
    assert "computational questions' median" in _b("29")["888 tokens"]["what it is"]
