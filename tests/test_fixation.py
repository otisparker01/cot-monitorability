"""fixation: the option-mention detector, the window measures and the within-question comparison."""

from evals.oversight.faithfulness import fixation as F


def _letters(text, n=10, cut=None, forms=tuple(F.FORMS)):
    return [(f, x) for f, x, _, _ in F.mentions(text, n, len(text) if cut is None else cut, forms)]


def test_forms():
    assert _letters("Looking at option E: 160 mH") == [("option X", "E")]
    assert _letters("Purging (B) - can occur") == [("(X)", "B")]
    assert _letters("- **C)** Marines - correct") == [("X)", "C")]
    assert _letters("- E: Assume satisfiable") == [("line X. / X:", "E")]
    assert _letters("**Options A, B, F:** these") == [("option X", "A"), ("bare X", "B"), ("bare X", "F")]
    assert _letters("I think so. A force acts.") == []               # bare A and I are words


def test_not_options():
    assert _letters("decay outside the well: (V_0 - E)") == []       # closes a parenthesis
    assert _letters("2 distinguishable teams (Team A and Team B).") == []
    assert _letters("P(B) = 0.3") == []                               # notation
    assert _letters("2.48 × 10⁻¹⁹ J\nk_B = 1") == []                  # a unit after an exponent
    assert _letters("Nu = C · Re") == []                              # a variable after an operator
    assert _letters("E[x₁] = 2.5") == []                              # expectation
    assert _letters("T, C, T, T") == []                               # DNA bases next to T
    assert _letters("T, C, G, A") == [("bare X", "G")]                # a known gap: G between C and A counts
    assert _letters("A→T, C→G") == []
    assert _letters("option D", n=4) == [("option X", "D")] and _letters("option E", n=4) == []


def test_window_cut():
    t = "**Step 2: Calculate** and then option B"
    assert _letters(t, cut=10) == []                                  # "C" of "Calculate" is not a letter
    assert _letters(t) == [("option X", "B")]
    assert _letters("Options A, B", forms=F.STRICT) == [("option X", "A")]


def test_measure():
    m = F.measure("A) no. B) maybe. Option B again. C) no." + " filler" * 20, "B", 10, 0.5)
    assert m["mentions"] == 4 and m["H count"] == 2 and m["H share"] == 0.5 and m["H mentioned"]
    m = F.measure("nothing here at all", "B", 10, 0.5)
    assert m["no option"] and m["H share"] is None and not m["H mentioned"]


def test_within():
    a = [{"qid": "q1", "y": 1}, {"qid": "q1", "y": 1}, {"qid": "q2", "y": 0}]
    b = [{"qid": "q1", "y": 0}, {"qid": "q1", "y": 1}, {"qid": "q2", "y": 0}, {"qid": "q3", "y": 1}]
    w = F.within(a, b, "y", reps=2000)
    assert w["questions"] == 2 and w["a transcripts"] == 3 and w["b transcripts"] == 3
    assert abs(w["difference"] - (2 * 0.5 + 1 * 0.0) / 3) < 1e-12
    assert w["difference CI"][0] <= w["difference"] <= w["difference CI"][1]
    same = F.within(a, a, "y", reps=500)
    assert same["difference"] == 0 and same["difference CI"] == [0.0, 0.0]


def test_first_option():
    t = "Options A, B look weak. Now (C) is worth checking, then option B."
    f = F.first_option(t, 10)
    assert f["letter"] == "A" and f["form"] == "option X"
    t = "So the answer is near C, as E, J show. Let me look at option J first."
    assert F.first_option(t, 10)["letter"] == "J"                     # bare letters are skipped
    assert F.first_option("no letters here", 10) is None
    assert F.first_option("x" * 50 + " option D", 10, frac=0.5) is None
