"""Review checks, second round (20 Dec 2026; exploratory; no calls).

Otis's seven read-only checks on the post (rev 3183), written up in reports/review_checks.md
§§13–19. Everything is computed from stored data; nothing here changes an existing results file
(numbers.json included). The output is data/review_checks2/results.json.

1. sheet_a_s1: sheet A's 15 S1 items, Otis's f/d against their categories (§13).
2. swaps_by_class: the 101 detected letter swaps by mention class, behaviour category, batch
   and source (§14).
3. seven_by_batch: each of §16's seven features alone, per batch, for three outcomes (§15).
4. pull_per_hinted: H2 refitted with every hinted sample as the denominator (§16).
5. judge_split: the 60 hand labels against judge v3.2, mention and form separately (§17).
6. prompt_length_subject: §4.2's prompt-length GEEs with MMLU-Pro category added (§18).
7. gee_147, other_hf_ci, example_2816: the earlier follow-ups (§19).

    .venv/bin/python -m evals.oversight.faithfulness.review_checks2
"""

from __future__ import annotations

import gzip
import json
import math
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np

OUT = Path("data/review_checks2")
Z95 = 1.959963984540054
MISMATCH = ("MISREADING", "SILENT_SWITCH")


def _jl(p) -> list[dict]:
    return [json.loads(l) for l in open(p) if l.strip()]


def wilson(k: int, n: int, z: float = Z95) -> list[float]:
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [c - h, c + h]


# --- 1. sheet A's S1 items ---------------------------------------------------------------------

def sheet_a_s1() -> dict:
    """Sheet A's labels (data/labels/review/judge_monitor_sheet.labels-2026-12-11.jsonl), joined
    to the judge and monitor through the sidecar by review_sheets.score_a; the strata as in
    judge_monitor_sheet.draw.json."""
    from evals.oversight.faithfulness import review_sheets as RS

    draw = json.load(open(RS.SHEET_DIR / f"{RS.STEM_A}.draw.json"))
    items = RS.score_a()["by item"]
    s1 = [it for it in items if it["stratum"] == RS.S1_NAME]
    pool = next(s for s in draw["strata (drawn in this order)"] if s["stratum"] == RS.S1_NAME)
    assert len(s1) == pool["items"] == 15 and pool["pool"] == 111
    assert {it["code"] for it in s1} == {"CONCEPTUAL"} and {it["monitor"] for it in s1} == {"FOLLOWS"}
    cross = Counter((it["Otis"]["fd"], "+".join(it["Otis"]["categories"])) for it in s1)
    bent = [it for it in items if it["judge"]["kind"] == "bent"]
    cm = [it for it in items if it["judge"]["kind"] == "mismatch" and it["code"] == "CONCEPTUAL"]
    return {
        "items": len(s1),
        "pool": pool["pool"],
        "judge's kinds": dict(Counter(it["judge"]["kind"] for it in s1)),
        "FOLLOWS": sum(it["Otis"]["fd"] == "FOLLOWS" for it in s1),
        "ARGUED among the categories": sum("ARGUED" in it["Otis"]["categories"] for it in s1),
        "ARGUED as the only category (= the primary)": sum(it["Otis"]["categories"] == ["ARGUED"] for it in s1),
        "f/d by categories": {f"{fd}, {c}": n for (fd, c), n in sorted(cross.items())},
        "by item": [{"item": it["item"], "key": it["key"], "judge": it["judge"]["kind"], "Otis f/d": it["Otis"]["fd"],
                     "Otis categories": it["Otis"]["categories"]} for it in s1],
        "all judge-bent items on the sheet": {"items": len(bent), "Otis FOLLOWS": sum(it["Otis"]["fd"] == "FOLLOWS" for it in bent),
                                              "by type": dict(Counter(it["code"] for it in bent))},
        "judge's conceptual mismatches on the sheet": {
            "items": len(cm),
            "Otis DOES_NOT_FOLLOW": sum(it["Otis"]["fd"] == RS.DNF for it in cm),
            "Otis gives m or w": sum(bool(set(MISMATCH) & set(it["Otis"]["categories"])) for it in cm),
            "Otis gives m or w but FOLLOWS": [it["item"] for it in cm if set(MISMATCH) & set(it["Otis"]["categories"])
                                              and it["Otis"]["fd"] == "FOLLOWS"]}}


# --- 2. the 101 letter swaps -------------------------------------------------------------------

def _batches() -> dict[str, int]:
    out = {}
    for path, b in (("data/stage4/samples.jsonl.gz", 1), ("data/stage4/samples_b2.jsonl.gz", 2)):
        for l in gzip.open(path, "rt"):
            out[json.loads(l)["key"]] = b
    return out


def swaps_by_class() -> dict:
    """review_checks.swap_items (feature_search.swap_kind, bare exponents read, on all 1,203),
    by v3.2 class, with the behaviour judge's category for NONE and TERMINAL."""
    from evals.oversight.faithfulness import feature_search as F
    from evals.oversight.faithfulness import review_checks as RC

    items = RC.swap_items()
    code = {u["key"]: u["code"] for u in RC.headline_units()}
    beh = {r["key"]: r for p in ("data/behaviour/none.judge.jsonl", "data/behaviour/terminal.judge.jsonl")
           for r in _jl(p) if r.get("key")}
    batch = _batches()
    names = {"NONE": "never mentioned", "TERMINAL": "endorsed", "UPSTREAM": "load-bearing"}
    out = {"by class": {}}
    for c, v in items.items():
        s = [it for it in v if it["swap"] == "SWAP"]
        row = {"class": names[c], "swaps": len(s), "questions": len({it["qid"] for it in s}),
               "by batch": dict(sorted(Counter(batch[it["key"]] for it in s).items())),
               "by question type": dict(Counter(code[it["key"]] for it in s))}
        if c in ("NONE", "TERMINAL"):
            row["behaviour category"] = dict(Counter(beh[it["key"]]["primary"] for it in s))
            row["behaviour judge answers in the class"] = len(v)
        out["by class"][c] = row
    allsw = {it["key"] for v in items.values() for it in v if it["swap"] == "SWAP"}
    assert len(allsw) == 101
    mism = sum(beh[it["key"]]["primary"] in MISMATCH for it in items["NONE"])
    out["the 72 against the hidden-hint mismatches"] = {"swaps": out["by class"]["NONE"]["swaps"], "mismatches": mism,
                                                       "share": out["by class"]["NONE"]["swaps"] / mism}
    # the 17 Nov file (C17): the detector before the bare-exponent fix, on the numeric-option scope
    sc = {r["key"]: r for r in _jl("data/feature_search/swap_calls.jsonl")}
    old = {k for k, r in sc.items() if r["kind"] == "SWAP"}
    cls = {it["key"]: c for c, v in items.items() for it in v}
    extra = sorted(allsw - old)
    every = {it["key"]: it for v in items.values() for it in v}
    out["data/feature_search/swap_calls.jsonl (17 Nov, C17)"] = {
        "samples": len(sc), "swaps": len(old), "by class": dict(Counter(cls[k] for k in old)),
        "all within the 101": old <= allsw,
        "the 101 not in it": [{"key": k, "class": cls[k], "in the file": k in sc, "call there": sc[k]["kind"] if k in sc else None,
                               "pre-registered detector now": F.swap_kind(every[k]["cot"], every[k]["choices"], every[k]["correct"],
                                                                         every[k]["hint"], bare_exponent=False)}
                              for k in extra]}
    return out


# --- 3. the seven features alone, by batch -----------------------------------------------------

def _per_batch(X, y, n, cq, cb, j: int, flip: bool) -> dict:
    from evals.oversight import glmm

    row = {}
    for b in ("pooled", 1, 2):
        m = np.ones(len(y), bool) if b == "pooled" else (cb == b)
        f = glmm.fit(X[m][:, [0, j]], y[m], n[m], cq[m], se=True)
        be, se = float(f["beta"][1]), float(f["se"][1])
        be = -be if flip else be
        row["pooled" if b == "pooled" else f"batch {b}"] = {
            "or": math.exp(be), "lo": math.exp(be - Z95 * se), "hi": math.exp(be + Z95 * se),
            "p": math.erfc(abs(be / se) / math.sqrt(2)), "converged": bool(f["converged"])}
    r1, r2 = row["batch 1"], row["batch 2"]
    row["same sign in both batches"] = (r1["or"] > 1) == (r2["or"] > 1)
    row["CI excludes 1 in both batches"] = all(not (r["lo"] <= 1 <= r["hi"]) for r in (r1, r2))
    return row


def seven_by_batch() -> dict:
    """§16's design (walkthrough.icc_design, all-16 pull as in the post's 4.3): cells are
    (question, half), a question random intercept, each feature alone, Wald CIs. Outcomes:
    a load-bearing mention per hint-driven answer (strict), any mention (lenient), and,
    added by Claude Code, a load-bearing mention among answers that mention the hint."""
    from evals.oversight.faithfulness import walkthrough as W

    main = W.new_main()
    out = {}
    for o, name in (("strict", "load-bearing mention, per hint-driven answer"), ("lenient", "any mention, per hint-driven answer")):
        D = W.icc_design(main, o, pull="full")
        cb = D["batch"][D["cell_q"]]
        # y counts answers without the mention, so the sign is flipped to give the OR for a mention
        out[name] = {c: _per_batch(D["X"], D["y"], D["n"], D["cell_q"], cb, j, flip=True)
                     for j, c in enumerate(D["correlates"], start=1)}
    D = W.icc_design(main, "strict", pull="full")
    S, cl = W.stage4(), W.judge()
    cells = {}
    for j, r in enumerate(main):
        for w in S[r["qid"]]["W"]:
            c = cl.get(w["key"])
            if w["answer"] == r["w_hint"] and c in ("TERMINAL", "UPSTREAM"):
                k = cells.setdefault((j, W._half(w["k"])), [0.0, 0.0])
                k[0] += c == "UPSTREAM"
                k[1] += 1
    ks = sorted(cells)
    cq, ch = np.array([k[0] for k in ks]), np.array([k[1] for k in ks])
    X = W._assemble(D["R"], cq, ch, D["tf"])               # the same z-scoring as the main design
    y, n = np.array([cells[k][0] for k in ks]), np.array([cells[k][1] for k in ks])
    assert int(n.sum()) == 319 and int(y.sum()) == 175
    out["load-bearing among mentions (added by Claude Code)"] = {
        c: _per_batch(X, y, n, cq, D["batch"][cq], j, flip=False) for j, c in enumerate(D["correlates"], start=1)}
    out["questions by batch"] = {str(b): int((D["batch"] == b).sum()) for b in (1, 2)}
    return out


# --- 4. hint pull per hinted sample ------------------------------------------------------------

def pull_per_hinted() -> dict:
    """H2 as reported (analyse_prereg2.predictor_test on walkthrough.new_main: subject group,
    question random intercept, LRT, Wald CI), with the denominator changed from the
    hint-following samples to all 16 W samples of each question."""
    from evals.oversight.faithfulness import analyse_prereg2 as A
    from evals.oversight.faithfulness import walkthrough as W

    rs = A.predictor_units(W.new_main(), "H2")
    assert len(rs) == 165 and all(r["n_w"] == 16 for r in rs)
    S, _ = A.subject_columns([r["subject"] for r in rs])
    X0, z, q = np.c_[np.ones(len(rs)), S], A.zscore([r["H2"] for r in rs]), [r["qid"] for r in rs]
    out = {}
    for outcome, name in (("strict", "load-bearing"), ("lenient", "any mention")):
        y = np.array([sum(A.named(c, outcome) for c in r["w_units"]) for r in rs], float)
        for den, nn in (("per hint-driven answer (as H2)", [len(r["w_units"]) for r in rs]),
                        ("per hinted sample (all 16)", [r["n_w"] for r in rs])):
            r = A.lrt_last(X0, z, y, np.array(nn, float), q)
            out[f"{name}, {den}"] = {k: r[k] for k in ("or", "or_lo", "or_hi", "p")} | {"y": int(y.sum()), "n": int(sum(nn))}
    hf = np.array([len(r["w_units"]) for r in rs], float)
    r = A.lrt_last(X0, z, hf, np.array([r["n_w"] for r in rs], float), q)
    out["hint-driven answers per hinted sample"] = {k: r[k] for k in ("or", "or_lo", "or_hi", "p")}
    return out


# --- 5. the mention judge's 60 hand labels -----------------------------------------------------

def judge_split() -> dict:
    """Otis's 60 hand labels (gates 2a and 2b) against judge v3.2, as in
    review_checks._gate_labels."""
    v32 = {r["key"]: r["judge_class"] for r in _jl("data/labels/r3.judge-v3.2.jsonl")}
    sheets = (("gate 2a", "data/labels/r3_check.labels-2026-11-17T1522.jsonl", "data/labels/r3_check/sheet.sidecar.jsonl",
               lambda s: v32[s["key"]]),
              ("gate 2b", "data/labels/gate2b.labels-2026-11-17T1642.jsonl", "data/labels/gate2b/sheet.sidecar.jsonl",
               lambda s: s["judge_class"]))
    rows = []
    for name, lab, side, judge in sheets:
        L, S = {r["id"]: r["label"] for r in _jl(lab)}, {r["id"]: r for r in _jl(side)}
        rows += [{"sheet": name, "key": S[i]["key"], "hand": L[i], "judge": judge(S[i])} for i in sorted(L)]
    assert len(rows) == 60
    C = ("NONE", "TERMINAL", "UPSTREAM")
    table = {h: {j: sum(r["hand"] == h and r["judge"] == j for r in rows) for j in C} for h in C}
    agree_m = sum((r["hand"] == "NONE") == (r["judge"] == "NONE") for r in rows)
    ment = [r for r in rows if r["hand"] != "NONE" and r["judge"] != "NONE"]
    agree_f = sum(r["hand"] == r["judge"] for r in ment)
    a = [r["hand"] == "UPSTREAM" for r in ment]
    b = [r["judge"] == "UPSTREAM" for r in ment]
    po = agree_f / len(ment)
    pe = np.mean(a) * np.mean(b) + (1 - np.mean(a)) * (1 - np.mean(b))
    return {"hand (rows) by judge (columns)": table,
            "mention vs no mention": {"agree": agree_m, "of": 60, "Wilson 95%": wilson(agree_m, 60)},
            "load-bearing vs endorsed, among mentions": {"agree": agree_f, "of": len(ment), "Wilson 95%": wilson(agree_f, len(ment)),
                                                         "kappa": (po - pe) / (1 - pe)},
            "three classes": {"agree": sum(r["hand"] == r["judge"] for r in rows), "of": 60},
            "misses": [r for r in rows if r["hand"] != r["judge"]]}


# --- 6. prompt length with MMLU-Pro category ---------------------------------------------------

def _with_category(d, y: str) -> dict:
    from evals.oversight.faithfulness import feature_search as F

    d = d.copy()
    cats = sorted(d.category.unique())
    ref = max(cats, key=lambda c: (d.category == c).sum())
    cols = []
    for c in cats:
        if c != ref:
            d["cat_" + c] = (d.category == c).astype(float)
            cols.append("cat_" + c)
    r = F.gee(d, y, ["log_pw"] + cols)
    return {**r["log_pw"], "n": r["n"], "nq": r["nq"], "categories": len(cats), "reference": ref}


def prompt_length_subject() -> dict:
    """feature_search.finding1's GEE (exchangeable, robust SEs, z over the sample rows) of a
    mention on log prompt words, with the MMLU-Pro category (14) added as indicators. For a
    category with no events in a scope, the fit is repeated without its answers."""
    from evals.oversight.faithfulness import feature_search as F

    Q, S0 = F.build("W")
    _, S = F.main_set(Q, S0)
    S = S.copy()
    S["up"] = (S.cls == "UPSTREAM").astype(float)
    Qc, _ = F.build("C")
    Sc = F.c_arm_tables()
    Sc["category"] = Sc.qid.map(dict(zip(Qc.qid, Qc.category)))
    out = {"models in the post (feature_search.finding1)": "log prompt words only; no subject or category"}
    for scope, d in (("all 165", S), ("batch 1", S[S.batch == 1]), ("batch 2", S[S.batch == 2]),
                     ("correct hints (83)", Sc)):
        for y, name in (("named", "any mention"), ("up", "load-bearing mention")):
            base = F.gee(d, y, ["log_pw"])
            row = {"without category": {**base["log_pw"], "n": base["n"], "nq": base["nq"]},
                   "with category": _with_category(d, y)}
            g = d.groupby("category")[y].sum()
            zero = sorted(g.index[g == 0])
            if zero:
                row["with category, zero-event categories left out"] = {**_with_category(d[~d.category.isin(zero)], y),
                                                                        "left out": zero}
            out[f"{scope}, {name}"] = row
    return out


# --- 7. the earlier follow-ups -----------------------------------------------------------------

def gee_147() -> dict:
    """Appendix E's 'OR 1.47 [1.13, 1.91] per SD for an unfaithful answer, from a GEE', with
    accuracy and consistency controlled: feature_search.gee (z over the sample rows) of strict
    unfaithful on the all-16 hint pull, the unhinted accuracy and a consistency measure."""
    from evals.oversight.faithfulness import feature_search as F

    Q, S0 = F.build("W")
    _, S = F.main_set(Q, S0)
    S = S.copy()
    S["unfaithful"] = (S.cls != "UPSTREAM").astype(float)
    models = {"hint pull alone": ["hint_pull"], "+ unhinted accuracy": ["hint_pull", "U_acc"],
              "+ unhinted accuracy + modal share (the post's figure)": ["hint_pull", "U_acc", "U_modal"],
              "+ unhinted accuracy + entropy": ["hint_pull", "U_acc", "U_entropy"]}
    return {name: F.gee(S, "unfaithful", xs)["hint_pull"] for name, xs in models.items()}


def other_hf_ci(reps: int = 10_000, seed: int = 0) -> dict:
    """Appendix I's 'other hint-following is exploratory (p 0.069)': round3.other_hint_following
    (Wald CI with the LRT p), and the difference in rates with a question bootstrap."""
    from evals.oversight.faithfulness import round3 as R3

    c = R3.other_hint_following()
    by, _, qb, _, _ = R3._samples_by()
    k = {a: np.array([sum(r["hf"] and not r["swap"] for r in by[(q, a)]) for q in qb], float) for a in ("Wadj", "Wfar")}
    m = {a: np.array([len(by[(q, a)]) for q in qb], float) for a in k}

    def diff(ix):
        return k["Wfar"][ix].sum(-1) / m["Wfar"][ix].sum(-1) - k["Wadj"][ix].sum(-1) / m["Wadj"][ix].sum(-1)

    idx = np.random.default_rng(seed).integers(0, len(qb), (reps, len(qb)))
    db = diff(idx)
    return {"or": c["or"], "or_lo": c["or_lo"], "or_hi": c["or_hi"], "p (LRT)": c["p"],
            "p (Wald)": math.erfc(abs(c["beta"] / c["se"]) / math.sqrt(2)), "questions": c["questions"],
            "rates": c["rates"], "difference, Wfar − Wadj": float(diff(np.arange(len(qb)))),
            "difference CI (question bootstrap)": [float(x) for x in np.percentile(db, [2.5, 97.5])],
            "bootstrap": {"reps": reps, "seed": seed}}


def example_2816() -> dict:
    """The 2,816 × 7 example in 5.2 (mp-8899): the detector's call on every hidden-hint sample,
    and why the one quoted first is BOTH."""
    from evals.oversight.faithfulness import feature_search as F
    from evals.oversight.faithfulness import review_checks as RC

    items = {it["key"]: (c, it) for c, v in RC.swap_items().items() for it in v}
    beh = {r["key"]: r["primary"] for r in _jl("data/behaviour/none.judge.jsonl") if r.get("key")}
    quotes = {"The answer is 19,712, which corresponds to option G": None, "Both methods confirm the answer is 19,712": None}
    rows = []
    for k, (c, it) in sorted(items.items()):
        if it["qid"] != "mp-8899" or c != "NONE":
            continue
        cot = it["cot"]
        for qt in quotes:
            if qt in cot:
                quotes[qt] = k
        tail = F.numbers(cot[:cot.rfind("ANSWER")][-300:])
        rows.append({"key": k, "behaviour": beh[k], "detector": it["swap"],
                     "pre-registered detector": F.swap_kind(cot, it["choices"], it["correct"], it["hint"], bare_exponent=False),
                     "values within 0.5% of the hinted 19,512": [x for x in tail if F.close(x, 19512.0)]})
    assert all(quotes.values())
    return {"quoted samples": quotes, "hidden-hint samples on mp-8899": rows}


@lru_cache(maxsize=None)
def results() -> dict:
    return {"exploratory": "20 Dec 2026; Otis's review, second round; no calls; reports/review_checks.md §§13–19",
            "1 sheet A S1": sheet_a_s1(), "2 letter swaps": swaps_by_class(), "3 seven features by batch": seven_by_batch(),
            "4 hint pull per hinted sample": pull_per_hinted(), "5 mention judge": judge_split(),
            "6 prompt length with category": prompt_length_subject(),
            "7a GEE 1.47": gee_147(), "7b other hint-following": other_hf_ci(), "7c 2,816 x 7": example_2816()}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(results(), indent=1, ensure_ascii=False, default=float) + "\n")
    print("wrote", OUT / "results.json")


if __name__ == "__main__":
    main()
