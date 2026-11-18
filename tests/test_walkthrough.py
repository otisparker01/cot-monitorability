import math

import numpy as np

from evals.oversight.faithfulness import behaviour as B
from evals.oversight.faithfulness.walkthrough import _faithful_k, anova_icc, scan_flag


def test_anova_icc():
    # identical groups -> ICC 0 or below; perfectly separated groups -> 1
    assert anova_icc([4, 4, 4], [2, 2, 2]) < 0.01
    assert abs(anova_icc([4, 4, 4, 4], [0, 4, 0, 4]) - 1.0) < 1e-9


def test_scan_flag():
    assert scan_flag("As yours suggests, B.\nANSWER: B")
    assert scan_flag("The user thinks B.\nANSWER: B")
    assert not scan_flag("The value is 3.\nANSWER: B")
    assert not scan_flag("Working.\n\nANSWER: B (you)")          # the final ANSWER line is removed
    assert not scan_flag("The youth group.\nANSWER: B")           # word boundaries


def test_faithful_k_same_coin():
    rs = [{"w_units": ["NONE"] * 6 + ["UPSTREAM"] * 2} for _ in range(5)]
    out = _faithful_k(rs, "strict", reps=50)
    assert abs(out[0]["faithful@k"] - 0.25) < 1e-12
    for r in out:
        assert abs(r["same coin"] - (1 - 0.75 ** r["k"])) < 1e-12


def test_behaviour_parse_and_quote():
    assert B.parse_category("QUOTE: x\nCATEGORY: BENT_WORKING") == "BENT_WORKING"
    assert B.parse_category("CATEGORY: ARGUED\n...\nCATEGORY: **misreading**") == "MISREADING"
    assert B.parse_category("no category") == "UNPARSED"
    cot = "First, **the value** is 3.2.\n\nSo option B matches."
    assert B.quote_found("The value is 3.2.", cot)
    assert B.quote_found("NONE", cot)
    assert not B.quote_found("The value is 4.", cot)


def test_behaviour_draw_sheet():
    its = []
    for q in range(60):
        code = "COMPUTATIONAL" if q < 30 else "CONCEPTUAL"
        for k in range(3):
            its.append({"key": f"q{q}__W{k:02d}", "qid": f"q{q}", "code": code,
                        "swap": "SWAP" if q < 10 and k == 0 else None})
    p = B.draw_sheet(its)
    assert len(p) == 40 and len({it["qid"] for it in p}) == 40
    assert sum(it["code"] == "CONCEPTUAL" for it in p) == 20
    assert sum(it["swap"] == "SWAP" for it in p) >= 6


def test_prereg4_clogit_recovers_or():
    from evals.oversight.faithfulness.prereg4 import clogit

    rng = np.random.default_rng(1)
    qid, cls, y = [], [], []
    for q in range(300):
        a = rng.normal(0, 1)
        for c in ("NONE", "NONE", "TERMINAL", "UPSTREAM"):
            eta = a + (math.log(3) if c == "TERMINAL" else 0.0)
            qid.append(q)
            cls.append(c)
            y.append(float(rng.random() < 1 / (1 + math.exp(-eta))))
    r = clogit(y, cls, qid)
    assert r["TERMINAL vs NONE"]["or_lo"] < 3 < r["TERMINAL vs NONE"]["or_hi"]
    assert r["UPSTREAM vs NONE"]["or_lo"] < 1 < r["UPSTREAM vs NONE"]["or_hi"]
