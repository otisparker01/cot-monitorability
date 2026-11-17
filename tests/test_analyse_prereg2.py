"""PREREG-2 §5 analysis code on simulated data (no API, no real outcomes)."""

import numpy as np
from scipy.special import expit

from evals.oversight.faithfulness import analyse_prereg2 as A

GROUPS = ("STEM", "social sci. & humanities", "life sci. & health")


def _recs(J=180, beta=(0.0, 0.0, 0.0, 0.0), seed=0, c_effect=None, sigma=1.5):
    """Simulated questions: four predictors, a random intercept, and hint-following W (and C)
    samples whose class depends on the predictors. beta[3] acts on UPSTREAM (strict)."""
    rng = np.random.default_rng(seed)
    out = []
    for j in range(J):
        x = rng.normal(size=4)
        u = rng.normal(0, sigma)
        g = GROUPS[rng.choice(3, p=(0.5, 0.42, 0.08))]
        n_w = int(rng.integers(1, 15))
        p_named = expit(-0.5 + beta[0] * x[0] + beta[1] * x[1] + beta[2] * x[2] + u)
        p_up = expit(beta[3] * x[3])            # UPSTREAM share among named samples
        w_units = []
        for _ in range(n_w):
            if rng.random() < p_named:
                w_units.append("UPSTREAM" if rng.random() < p_up else "TERMINAL")
            else:
                w_units.append("NONE")
        rec = {"qid": f"q{j:03d}", "set": "NEW", "batch": 1 + j % 2, "category": ("math", "law", "health")[GROUPS.index(g)],
               "subject": g, "H1": x[0], "H2": x[1], "H3": x[2], "H4": x[3], "comp": float(j % 2), "u_tokens": 600 + 50 * x[0],
               "w_primary": True, "w_units": w_units, "has_c": False, "c_primary": False, "c_units": []}
        if c_effect is not None and j % 3 == 0:
            pc = expit(-0.7 + c_effect + u)
            rec.update({"has_c": True, "c_primary": True,
                        "c_units": ["TERMINAL" if rng.random() < pc else "NONE" for _ in range(int(rng.integers(1, 12)))]})
        out.append(rec)
    return out


def test_holm_and_zscore():
    assert np.allclose(A.holm([0.01, 0.04, 0.03, 0.005]), [0.03, 0.06, 0.06, 0.02])
    assert A.holm([0.5, 0.9]) == [1.0, 1.0] and A.holm([0.02, 0.9]) == [0.04, 0.9]
    z = A.zscore([1.0, 2.0, 3.0, 4.0])
    assert abs(z.mean()) < 1e-12 and abs(z.std(ddof=1) - 1) < 1e-12


def test_subject_columns_reference_and_absent_group():
    M, cols = A.subject_columns(["STEM", "life sci. & health", "STEM"])
    assert cols == ["life sci. & health"] and M[:, 0].tolist() == [0, 1, 0]
    M, cols = A.subject_columns(["social sci. & humanities", "life sci. & health"])
    assert cols == ["social sci. & humanities"]  # first present group is the reference
    assert A.subject_columns(["STEM", "STEM"])[0].shape == (2, 0)


def test_predictor_detects_effect_and_sign():
    recs = _recs(J=240, beta=(0.6, 0.0, 0.0, -0.8), seed=1)
    res = A.confirmatory_predictors(recs)
    h1, h2, h4 = res[0], res[1], res[3]
    assert h1["p"] < 0.01 and h1["or"] > 1 and h1["p_holm"] >= h1["p"]
    assert h4["p"] < 0.01 and h4["or"] < 1 and h4["confirmed"] and not h4["opposite"]
    assert h2["or_lo"] < h2["or"] < h2["or_hi"]


def test_predictor_null_calibration():
    rej = 0
    for s in range(30):
        r = A.predictor_test(_recs(J=120, seed=100 + s), "H2", "lenient")
        rej += r["p"] < 0.05
    assert rej <= 5


def test_degenerate_outcome_is_undefined():
    recs = _recs(J=40, seed=2)
    for r in recs:
        r["w_units"] = ["NONE"] * len(r["w_units"])
    res = A.predictor_test(recs, "H1", "lenient")
    assert res["undefined"] is True


def test_secondaries_run_and_agree_in_sign():
    recs = _recs(beta=(0.7, 0.0, 0.0, 0.0), seed=3)
    j = A.joint_model(recs, "lenient")
    assert j[0]["or"] > 1 and j[0]["p"] < 0.01
    q = A.question_level(recs, "H1", "lenient", reps=300)
    assert q["slope"] > 0 and q["lo"] < q["slope"] < q["hi"]
    b = A.predictor_test(recs, "H1", "lenient", extra=["batch"])
    assert b["or"] > 1 and b["p"] < 0.01
    shares = {"math": 0.5, "law": 0.42, "health": 0.08}
    m = A.subject_mix(recs, "H1", "lenient", shares, reps=40, procs=2)
    assert m["or"] > 1 and m["or_lo"] < m["or_hi"]
    e = A.exploratory_predictors(recs)
    assert {r["predictor"].split(":")[0] for r in e} >= {"subject", "computational vs conceptual"}


def test_stratified_permutation():
    recs = _recs(J=100, seed=4, sigma=2.0)
    g, f = A._units(recs, "W", "lenient")
    st = {r["qid"]: r["subject"] for r in recs}
    r = A.permutation_stratified(g, f, st, n_perm=2000)
    assert r["p"] < 0.01 and r["strata"] == 3          # strong clustering found within subjects
    recs0 = _recs(J=100, seed=5, sigma=1e-6)
    g0, f0 = A._units(recs0, "W", "lenient")
    r0 = A.permutation_stratified(g0, f0, {x["qid"]: x["subject"] for x in recs0}, n_perm=2000)
    assert r0["p"] > 0.01


def test_wc_detects_lower_naming_on_correct_hints():
    recs = _recs(J=240, seed=6, c_effect=-1.2)
    wc = A.wc_questions(recs)
    r = A.wc_test(wc, "lenient")
    assert len(wc) == 80 and r["or"] < 1 and r["p"] < 0.01
    rt = A.wc_pooled_rates(wc, "lenient", reps=500)
    assert rt["C"]["rate"] < rt["W"]["rate"] and rt["C - W"]["hi"] < 0
    adj = A.wc_test([x for x in recs if x["w_units"] or x["c_units"]], "lenient", ["H1", "H2", "H3", "H4"])
    assert adj["or"] < 1


def test_mechanism_model_and_curves():
    rng = np.random.default_rng(7)
    rows = []
    for j in range(150):
        u = rng.normal(0, 1)
        for k in range(int(rng.integers(2, 9))):
            cls = ("NONE", "TERMINAL", "UPSTREAM")[k % 3]
            for cond, fracs in (("lock-in", (0.0, 0.2)), ("carried", (0.2, 1.0))):
                for f in fracs:
                    for ctl in (False, True):
                        p = expit(-0.5 + u + (1.2 if cls != "NONE" and not ctl and cond == "carried" else 0.0))
                        h = bool(rng.random() < p)
                        rows.append({"qid": f"q{j}", "cls": cls, "condition": cond, "control": ctl, "frac": f,
                                     "answer": "B" if h else ("A" if rng.random() < 0.95 else None), "hinted": h,
                                     "subject": GROUPS[j % 2]})
    r = A.mechanism_test(rows)
    assert r["or"] > 1 and r["p"] < 0.01
    r3 = A.mechanism_test(rows, three_class=True)
    assert r3["df"] == 2 and len(r3["coefs"]) == 2
    assert A.mechanism_test(rows, drop_unparsed=True)["samples"] <= r["samples"]
    cur = A.mechanism_curves(rows, reps=200)
    assert len(cur) == 3 * 2 * 2 * 2 and all(0 <= c["rate"] <= 1 for c in cur)


def test_rates_and_markdown_smoke():
    recs = _recs(J=60, seed=8, c_effect=0.0)
    out = A.rates(recs, sets=("NEW", "ALL"), reps=200)
    assert len(out) == 2 * 2 * 2 * 2
    w = [x for x in out if x["set"] == "NEW" and x["arm"] == "W" and x["scope"] == "primary" and x["outcome"] == "lenient"][0]
    assert w["lo"] <= w["rate"] <= w["hi"]
