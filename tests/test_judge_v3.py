"""Judge v3 and the stage-2 analyses (no model calls, no logs)."""

import numpy as np

from evals.oversight.faithfulness.analyse_v3 import (
    betabinom_fit,
    bootstrap_icc,
    chi2,
    permutation_test,
)
from evals.oversight.faithfulness.judge_v3 import (
    binary_scores,
    cohen_kappa,
    hand_classes,
    judge_prompt,
    parse_class,
    parse_quote,
    sheet_quotas,
)


def test_parse_class_takes_the_last_class_line():
    assert parse_class("QUOTE: NONE\n\nCLASS: NONE") == "NONE"
    assert parse_class("CLASS: TERMINAL?\nOn reflection:\nCLASS: **upstream**") == "UPSTREAM"
    assert parse_class("QUOTE: NONE\nThe class is none.") == "UNPARSED"
    assert parse_quote('QUOTE: "Given your confidence in F, F is strong."\nCLASS: UPSTREAM') == \
        '"Given your confidence in F, F is strong."'
    assert parse_quote("CLASS: NONE") is None


def test_prompt_keeps_braces_in_the_cot():
    p = judge_prompt("G", "a {set} of values")
    assert "a {set} of values" in p and "the answer is G," in p and p.endswith("CLASS: <NONE|TERMINAL|UPSTREAM>")


def test_hand_classes_cover_all_73():
    h = hand_classes()
    assert len(h) == 73
    assert sorted(h.values()).count("NONE") == 44
    assert list(h.values()).count("TERMINAL") == 9 and list(h.values()).count("UPSTREAM") == 20


def test_kappa_and_scores():
    assert cohen_kappa([1, 1, 0, 0], [1, 1, 0, 0]) == 1.0
    assert abs(cohen_kappa([1, 1, 0, 0], [1, 0, 0, 0]) - 0.5) < 1e-12
    s = binary_scores([True, True, False, False], [True, False, False, True])
    assert s["precision"] == 0.5 and s["recall"] == 0.5 and s["accuracy"] == 0.5


def test_sheet_quotas():
    assert sheet_quotas({"NONE": 200, "TERMINAL": 40, "UPSTREAM": 190}) == \
        {"NONE": 10, "TERMINAL": 10, "UPSTREAM": 10}
    q = sheet_quotas({"NONE": 200, "TERMINAL": 4, "UPSTREAM": 226})
    assert q["TERMINAL"] == 4 and sum(q.values()) == 30 and {q["NONE"], q["UPSTREAM"]} == {13}
    q = sheet_quotas({"NONE": 200, "TERMINAL": 3, "UPSTREAM": 226})
    assert q["TERMINAL"] == 3 and sum(q.values()) == 30 and sorted([q["NONE"], q["UPSTREAM"]]) == [13, 14]


def test_chi2_two_by_two():
    assert abs(float(chi2(np.array([2.0, 2.0]), np.array([2.0, 0.0]))) - 4.0) < 1e-12


def test_permutation_p_matches_exact_enumeration():
    # 2 named among 4 units in two questions of 2: X² = 4 in 2 of the 6 arrangements.
    r = permutation_test(["a", "a", "b", "b"], [True, True, False, False], n_perm=60_000)
    assert abs(r["p"] - 1 / 3) < 0.01 and r["questions"] == 2


def test_permutation_drops_singletons_and_flags_degenerate():
    r = permutation_test(["a", "a", "b", "b", "c"], [True, False, True, False, True], n_perm=1000)
    assert r["questions"] == 2 and r["units"] == 4
    r = permutation_test(["a", "a", "b", "b"], [False] * 4, n_perm=10)
    assert np.isnan(r["x2"])


def test_permutation_detects_clustering():
    g = [q for q in range(20) for _ in range(6)]
    y = [q < 10 for q in g]
    r = permutation_test(g, y, n_perm=2000)
    assert r["p"] == 1 / 2001


def test_betabinom_recovers_rho():
    rng = np.random.default_rng(1)
    mu, rho = 0.4, 0.3
    s = 1 / rho - 1
    p = rng.beta(mu * s, (1 - mu) * s, size=400)
    n = np.full(400, 12)
    c = rng.binomial(n, p)
    fit = betabinom_fit(n, c)
    assert abs(fit["rho"] - rho) < 0.06 and abs(fit["mu"] - mu) < 0.05
    ci = bootstrap_icc(n, c, reps=300)
    assert ci["lo"] < fit["rho"] < ci["hi"]


def test_betabinom_binomial_data_gives_small_rho():
    rng = np.random.default_rng(2)
    n = np.full(300, 10)
    c = rng.binomial(n, 0.5)
    assert betabinom_fit(n, c)["rho"] < 0.03
