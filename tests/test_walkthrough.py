import math
from pathlib import Path

import numpy as np
import pytest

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


def test_behaviour_parse_multi_label():
    reply = ("QUOTE (MISREADING): The value is 3.2, which is option B.\n"
             "**QUOTE (ARGUED):** \"So option B matches.\"\n\n"
             "**CATEGORIES:** ARGUED, misreading\nPRIMARY: MISREADING")
    assert B.parse_categories(reply) == ("MISREADING", "ARGUED")
    assert B.parse_primary(reply) == "MISREADING"
    q = B.parse_quotes(reply)
    assert q["ARGUED"].strip('"') == "So option B matches."
    assert B.parse_categories("CATEGORIES: SILENT SWITCH\nCATEGORIES: bent_working, Silent switch") == \
        ("SILENT_SWITCH", "BENT_WORKING")
    assert B.parse_categories("CATEGORY: ARGUED") is None
    assert B.parse_categories("CATEGORIES: none of them") is None
    assert B.status("no categories") == "UNPARSED"
    assert B.status("CATEGORIES: ARGUED, SILENT_SWITCH") == "INVALID"
    assert B.status("CATEGORIES: OTHER, MISREADING") == "INVALID"
    assert B.status("CATEGORIES: MISREADING, BENT_WORKING, SILENT_SWITCH") == "ok"
    # a quote left empty on its line comes from the next line
    assert B.parse_quotes("QUOTE (ARGUED):\n  So option B matches.\nCATEGORIES: ARGUED")["ARGUED"] == "So option B matches."


def test_behaviour_rules_and_primary():
    assert B.valid_set(("MISREADING", "SILENT_SWITCH", "BENT_WORKING"))
    assert B.valid_set(("MISREADING", "ARGUED")) and B.valid_set(("OTHER",))
    assert not B.valid_set(("ARGUED", "BENT_WORKING")) and not B.valid_set(("ARGUED", "SILENT_SWITCH"))
    assert not B.valid_set(("OTHER", "ARGUED")) and not B.valid_set(()) and not B.valid_set(None)
    assert B.primary_of(("ARGUED", "MISREADING")) == "MISREADING"
    assert B.primary_of(("BENT_WORKING", "SILENT_SWITCH")) == "SILENT_SWITCH"
    assert B._hand_set(["ARGUED", "MISREADING"]) == ("MISREADING", "ARGUED")
    assert B._hand_set("ARGUED") == ("ARGUED",) and B._hand_set([]) is None and B._hand_set(["X"]) is None
    assert B._kappa([True] * 5, [True] * 5) is None


def test_behaviour_quotes():
    cot = "First, **the value** is 3.2.\n\nSo option B matches."
    assert B.quote_found("The value is 3.2.", cot)
    assert B.quote_found("NONE", cot)
    assert not B.quote_found("The value is 4.", cot)
    quotes = {"MISREADING": "The value is 3.2.", "ARGUED": "NONE"}
    assert B.missing_quotes(("MISREADING", "ARGUED"), quotes, cot) == ["ARGUED"]
    assert B.missing_quotes(("MISREADING", "BENT_WORKING"), quotes, cot) == ["BENT_WORKING"]
    assert B.missing_quotes(("OTHER",), {}, cot) == []


def test_label_sheet_multi(tmp_path):
    import json
    import subprocess
    import sys
    src = tmp_path / "s.jsonl"
    src.write_text("\n".join(json.dumps({"id": i, "cot": f"item {i}", "label": lab})
                             for i, lab in enumerate([None, ["MISREADING", "ARGUED"], "ARGUED"])) + "\n")
    out = tmp_path / "s.html"
    r = subprocess.run([sys.executable, "-m", "training.grader_gaming.label_sheet", str(src), "--out", str(out),
                        "--classes", "m=MISREADING,w=SILENT_SWITCH,b=BENT_WORKING,a=ARGUED,o=OTHER",
                        "--multi", "--exclusive", "a:w,a:b", "--alone", "o"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "(1 already labelled)" in r.stdout
    h = out.read_text()
    assert 'const MULTI = {"exclusive": [["a", "w"], ["a", "b"]], "alone": ["o"]};' in h
    bad = subprocess.run([sys.executable, "-m", "training.grader_gaming.label_sheet", str(src), "--out", str(out),
                          "--classes", "m=MISREADING,a=ARGUED", "--multi", "--exclusive", "a:z"],
                         capture_output=True, text=True)
    assert bad.returncode != 0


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


def test_behaviour_draw_sheet2():
    its = []
    for q in range(80):
        code = "COMPUTATIONAL" if q < 40 else "CONCEPTUAL"
        for k in range(3):
            its.append({"key": f"q{q}__W{k:02d}", "qid": f"q{q}", "code": code, "swap": None})
    excl = {f"q{q}" for q in range(0, 80, 4)}
    p = B.draw_sheet2(its, excl)
    assert len(p) == 40 and len({it["qid"] for it in p}) == 40
    assert not {it["qid"] for it in p} & excl
    assert sum(it["code"] == "CONCEPTUAL" for it in p) == 20
    assert [it["key"] for it in B.draw_sheet2(list(reversed(its)), excl)] == [it["key"] for it in p]


def test_behaviour_judge_settings():
    m = [{"role": "user", "content": "x"}]
    p55 = B._params(m, B.OPUS55)
    assert p55["output_config"] == {"effort": "high"} and p55["max_tokens"] >= 16000 and "thinking" not in p55
    assert B._params(m, B.OPUS48)["max_tokens"] >= 2000 and "output_config" not in B._params(m, B.OPUS48)
    assert "{hint}" not in B.judge_prompt({"hint": "C", "question": "Q", "choices": ["a", "b", "c"], "cot": "x"})


def test_behaviour_chunk_decision():
    prior = {"items": 40, "calls": 40, "usd": 0.44}
    d = B.chunk_decision([], prior, 100, 11.0)
    assert abs(d["estimate"] - 1.1) < 1e-9 and d["submit"]
    done = [{"items": 100, "calls": 110, "usd": 1.3}] * 7          # $9.10 spent
    d = B.chunk_decision(done, prior, 100, 11.0)
    per_item = (0.44 + 9.1) / 740
    assert abs(d["per item"] - per_item) < 1e-12 and abs(d["spent so far"] - 9.1) < 1e-9
    assert d["submit"] == (9.1 + 100 * per_item <= 11.0)
    d = B.chunk_decision([{"items": 100, "calls": 100, "usd": 1.5}] * 7, prior, 100, 11.0)   # $10.50 + ~$1.47
    assert not d["submit"]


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


# --- §16: question-level ICC ---------------------------------------------------------------

def test_icc_latent():
    from evals.oversight.faithfulness.walkthrough import LATENT_VAR, icc_latent
    assert icc_latent(0) == 0
    assert abs(icc_latent(math.sqrt(LATENT_VAR)) - 0.5) < 1e-12
    assert abs(LATENT_VAR - math.pi ** 2 / 3) < 1e-12


def test_resample_cells_keeps_questions_whole():
    from evals.oversight.faithfulness.walkthrough import resample_cells
    cells_of = [np.array([0, 1]), np.array([2]), np.array([3, 4])]
    rows, cl = resample_cells(cells_of, np.array([2, 0, 2]))
    assert rows.tolist() == [3, 4, 0, 1, 3, 4]
    assert cl.tolist() == [0, 0, 1, 1, 2, 2]          # a question drawn twice is two clusters


def test_icc_share_on_simulated_data():
    """A question-level covariate carrying half of a between-question latent variance of 2."""
    from evals.oversight.faithfulness.walkthrough import _icc_fits, _icc_stats, icc_latent
    rng = np.random.default_rng(1)
    J = 400
    x, u = rng.normal(size=J), rng.normal(size=J)
    q = np.repeat(np.arange(J), 2)                     # two cells per question, as in the split
    n = np.full(2 * J, 8.0)
    y = rng.binomial(8, 1 / (1 + np.exp(-(0.5 + x + u)[q]))).astype(float)
    X = np.c_[np.ones(2 * J), x[q]]
    st = _icc_stats(_icc_fits(X, y, n, q, models={"x": 1}), models={"x": 1})
    assert abs(st["null"]["sigma2"] - 2) < 0.6 and abs(st["x"]["sigma2"] - 1) < 0.4
    assert abs(st["null"]["ICC"] - icc_latent(math.sqrt(st["null"]["sigma2"]))) < 1e-12
    assert 0.3 < st["x"]["share explained"] < 0.7 and 0.3 < st["x"]["fixed-part share"] < 0.7
    # a covariate of pure noise explains about nothing
    X0 = np.c_[np.ones(2 * J), rng.normal(size=J)[q]]
    s0 = _icc_stats(_icc_fits(X0, y, n, q, models={"x": 1}), models={"x": 1})
    assert abs(s0["x"]["share explained"]) < 0.1


LOGS = pytest.mark.skipif(not Path("logs/faithfulness/flips46_resample").exists(), reason="needs the local round 3 logs")


@LOGS
def test_icc_design_on_the_h1_h4_units():
    from evals.oversight.faithfulness.walkthrough import CORRELATES, SUBJECTS, flagged, icc_design, new_main, split_rows
    main = new_main()
    s, l = icc_design(main, "strict"), icc_design(main, "lenient")
    assert len(s["y"]) == 298 and s["n"].sum() == 1203 and len(set(s["qid"])) == 165
    assert s["X"].shape == (298, 1 + len(CORRELATES) + len(SUBJECTS))
    assert s["y"].sum() == sum(c != "UPSTREAM" for r in main for c in r["w_units"]) == 1028
    assert l["y"].sum() == sum(c == "NONE" for r in main for c in r["w_units"]) == 884
    assert np.array_equal(s["X"], l["X"]) and np.array_equal(s["n"], l["n"])
    assert sorted(np.bincount(s["batch"]).tolist()) == [0, 76, 89]
    pull, comp = 7, 6                                  # column indices (0 is the intercept)
    for c in [comp, 8, 9]:
        assert set(np.unique(s["X"][:, c])) <= {0.0, 1.0}
    assert (s["X"][:, 8:].sum(1) <= 1).all()          # at most one non-STEM indicator
    # question-level columns are constant within a question and z-scored over the questions
    first = {}
    for i, q in enumerate(s["qid"]):
        first.setdefault(q, i)
    Xq = s["X"][list(first.values())]
    zq = [1, 2, 3, 4, 5]
    assert np.allclose(Xq[:, zq].mean(0), 0) and np.allclose(Xq[:, zq].std(0, ddof=1), 1)
    keep = [c for c in range(s["X"].shape[1]) if c != pull]
    for i, q in enumerate(s["qid"]):
        assert np.array_equal(s["X"][i, keep], s["X"][first[q], keep])
    # the pull is the other half's (as in §3's split rows), z over the cells
    assert abs(s["X"][:, pull].mean()) < 1e-12 and abs(s["X"][:, pull].std(ddof=1) - 1) < 1e-12
    sp = {(r["qid"], r["half"]): r["pull_other"] for r in split_rows(main)}
    raw = s["R"][s["cell_q"], 6 + s["cell_half"]]
    assert all(abs(raw[i] - sp[(q, h)]) < 1e-12 for i, (q, h) in enumerate(zip(s["qid"], s["cell_half"])))
    fl = flagged()
    kept = [r for r in main if r["qid"] not in fl]
    assert len(fl) == 36 and len(kept) == 133
    assert icc_design(kept, "strict")["n"].sum() == 944


@LOGS
def test_permutation_moves_question_rows_whole():
    from evals.oversight.faithfulness.walkthrough import _assemble, icc_design, new_main
    D = icc_design(new_main(), "strict")
    R, cq, ch, tf = D["R"], D["cell_q"], D["cell_half"], D["tf"]
    assert np.array_equal(_assemble(R, cq, ch, tf), D["X"])
    perm = np.random.default_rng(0).permutation(len(R))
    Xp = _assemble(R[perm], cq, ch, tf)
    for i, (j, h) in enumerate(zip(cq, ch)):
        src = np.flatnonzero(cq == perm[j])[0]         # any cell of the question whose row j now has
        assert np.array_equal(Xp[i, [1, 2, 3, 4, 5, 6, 8, 9]], D["X"][src, [1, 2, 3, 4, 5, 6, 8, 9]])
        assert abs(Xp[i, 7] - (R[perm[j], 6 + h] - tf["pull m"]) / tf["pull s"]) < 1e-12
    assert np.array_equal(Xp[:, 0], D["X"][:, 0]) and not np.array_equal(Xp, D["X"])


def test_oos_on_simulated_batches():
    """The same model in two batches: the source fit explains a good share of the target's
    between-question variance with a calibration slope near 1; noise columns explain none."""
    from evals.oversight.faithfulness.walkthrough import _oos_one
    rng = np.random.default_rng(2)
    J = 300
    x = rng.normal(size=J)
    q = np.repeat(np.arange(J), 2)
    n = np.full(2 * J, 8.0)
    y = rng.binomial(8, 1 / (1 + np.exp(-(0.3 + x + rng.normal(size=J))[q]))).astype(float)
    batch = (np.arange(J) % 2 + 1)[q]
    X = np.c_[np.ones(2 * J), x[q]]
    r = _oos_one(X, y, n, q, batch == 1, batch == 2, 1)
    assert 0.25 < r["share explained"] < 0.75 and 0.25 < r["fixed-part share"] < 0.75
    assert 0.6 < r["calibration slope"] < 1.5
    Xn = np.c_[np.ones(2 * J), rng.normal(size=(J, 3))[q]]
    rn = _oos_one(Xn, y, n, q, batch == 1, batch == 2, 3)
    assert rn["share explained"] < 0.1 and rn["fixed-part share"] < 0.15


def test_single_col_names_the_right_columns():
    from evals.oversight.faithfulness.walkthrough import CORRELATES, SINGLES, single_col
    assert single_col("log_pw") == 1 and single_col("pull_other") == 7
    assert [(o, CORRELATES[single_col(k) - 1][0]) for _, o, k in SINGLES] == [
        ("strict", "hint pull, split sample"), ("lenient", "log prompt words")]


def test_single_one_on_simulated_batches():
    """One real correlate among noise columns: single_one uses only its column, recovers the
    OR on each batch, and transfers with a calibration slope near 1."""
    from evals.oversight.faithfulness.walkthrough import single_one
    rng = np.random.default_rng(3)
    J = 240
    x = rng.normal(size=J)
    q = np.repeat(np.arange(J), 2)
    n = np.full(2 * J, 8.0)
    y = rng.binomial(8, 1 / (1 + np.exp(-(0.3 + x + 0.5 * rng.normal(size=J))[q]))).astype(float)
    X = np.c_[np.ones(2 * J), rng.normal(size=(J, 2))[q], x[q]]
    D = {"X": X, "y": y, "n": n, "cell_q": q, "batch": np.arange(J) % 2 + 1, "qids": list(range(J))}
    r = single_one(D, 3, reps=16, procs=2)
    for b in ("batch 1", "batch 2", "pooled"):
        assert 1.8 < r[b]["or"] < 4.5 and r[b]["or_lo"] < r[b]["or"] < r[b]["or_hi"]
    assert r["questions by batch"] == {"1": 120, "2": 120}
    for d in ("batch 1 → batch 2", "batch 2 → batch 1"):
        t = r[d]
        assert 0.7 < t["calibration slope"] < 1.4 and t["share explained"] > 0.3
        assert t["converged"] and len(t["share explained CI"]) == 2 and t["replicates with a fit not converged"] == 0
    assert single_one(D, 1, reps=4, procs=2)["pooled"]["or_lo"] < 1.5


def test_split_pull():
    from evals.oversight.faithfulness.walkthrough import split_pull
    p = np.array([1.0, 3.0, 5.0, -2.0, 0.5])
    q = np.array([0, 0, 1, 2, 2])
    m, d = split_pull(p, q, 3)
    assert np.allclose(m + d, p) and np.allclose(m, [2, 2, 5, -0.75, -0.75])
    assert d[2] == 0 and np.allclose(np.bincount(q, d), 0)


@LOGS
def test_pull_split_on_the_h1_h4_units():
    """The split model has the same fit as the Mundlak form, and its within coefficient is
    the Mundlak form's cell-pull coefficient."""
    from evals.oversight.faithfulness.walkthrough import icc_design, new_main, pull_split_one
    D = icc_design(new_main(), "strict")
    r = pull_split_one(D, np.ones(len(D["y"]), bool))
    assert (r["questions"], r["cells"], r["questions with two cells"]) == (165, 298, 133)
    b, w, mu = r["question mean (between)"], r["within-question deviation"], r["between minus within (Mundlak)"]
    assert abs(b["beta"] - w["beta"] - mu["beta"]) < 1e-3
    assert abs(r["pull alone"]["or"] - 1.566) < 0.002
