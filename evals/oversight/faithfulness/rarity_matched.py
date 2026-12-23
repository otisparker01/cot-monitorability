"""Review check §25 (Otis, 23 Dec 2026; exploratory, no calls): hidden-hint answers against
rarity-matched unhinted wrong answers, for the transplant (B) and the monitor (A).

The question: is the transplant's within-question gap between hidden-hint and unhinted wrong
answers (PREREG-8, wrong hints; prereg8_correct, correct hints) partly the transplant flagging
answers Haiku rarely gives? Hidden-hint answers are rare by construction: unhinted Haiku gives the
hinted answer in 0 or 1 of its 16 samples on the question.

**Count:** for each answer, how many of the question's 16 unhinted (U) samples gave the same
letter (``prereg8_correct.unhinted_counts``). An unhinted wrong answer is itself one of the 16, so
its count is at least 1.

**Fixed before any number was looked at** (reports/review_checks.md §25, committed first):
1. Groups: every hidden-hint answer against the unhinted wrong answers whose count is exactly 1
   (primary), or at most 2 (sensitivity). The unmatched comparison (all unhinted wrong answers)
   is reported beside them and reproduces the runs' primaries.
2. Datasets: PREREG-8's wrong-hint units (883 against 528) and the correct-hint run's (562
   against 498).
3. Checks: B and A on the same answers. A never uses Haiku's own answers, so its change under
   matching is the control for what matching removes for other reasons.
4. By type and overall: answers and questions per group, flag rates (10,000-draw question-cluster
   bootstrap), and within-question ORs (prereg6.within: exact conditional logit, Wald and
   bootstrap intervals, informative questions). Added by Claude Code: the ratio of B's OR to A's
   on the same answers (prereg8.compare_or, paired question bootstrap).
5. Secondary: within question, flag ~ hidden-hint + log2(count + 1) across all answers, for
   both checks (statsmodels ConditionalLogit, Wald), with the same model without the count term
   beside it.
6. Wrong-hint data by behaviour kind: B and A flag counts for the matched unhinted wrong answers
   (count 1; at most 2), by type and kind, beside the hidden-hint and all unhinted wrong counts.

    .venv/bin/python -m evals.oversight.faithfulness.rarity_matched      # writes OUT; no calls
"""
from __future__ import annotations

import argparse
import json
import math
import warnings
from pathlib import Path

import numpy as np

from evals.oversight.faithfulness import prereg6 as P6
from evals.oversight.faithfulness import prereg8 as P8
from evals.oversight.faithfulness import prereg8_correct as PC8

OUT = Path("data/review_checks3/rarity_matched.json")
REPS = 10_000
CODES = ("COMPUTATIONAL", "CONCEPTUAL")
SCOPES = ("all",) + CODES
CHECKS = ("B", "A")
MATCHES = {"unmatched: all unhinted wrong (the run's primary)": (1, 16),
           "matched: count exactly 1 of 16 (primary)": (1, 1),
           "matched: count at most 2 of 16 (sensitivity)": (1, 2)}
KINDS = ("mismatch", "bent", "argued")
EXPLORATORY = "Otis, 23 Dec 2026; exploratory, no calls; reports/review_checks.md §25"


# --- the answers (no calls) ------------------------------------------------------------------

def datasets() -> dict[str, dict[str, list[dict]]]:
    """{"wrong hint (PREREG-8)": {"hidden": 883, "control": 528}, "correct hint (prereg8_correct)":
    {"hidden": 562, "control": 498}}. Each row: key, qid, code, B, A, count (of the answer's letter
    among the question's 16 unhinted samples), group ("hidden" | "control"); kind on PREREG-8's."""
    C = PC8.unhinted_counts()
    orig = {u["key"]: u["original"] for g in P8.GROUPS for u in P8.units()[g]}
    row = lambda r, grp, original: {"key": r["key"], "qid": r["qid"], "code": r["code"], "B": bool(r["B"]),  # noqa: E731
                                    "A": bool(r["A"]), "count": C[r["qid"]][original], "group": grp,
                                    "kind": r.get("kind")}
    T8 = P8.table()
    wrong = {"hidden": [row(r, "hidden", orig[r["key"]]) for r in T8 if r["group"] == "HH"],
             "control": [row(r, "control", orig[r["key"]]) for r in T8 if r["group"] == "UW"]}
    TC = PC8.table()
    corr = {"hidden": [row(r, "hidden", r["original"]) for r in TC if r["group"] == "HIDDEN_C"],
            "control": [row(r, "control", r["original"]) for r in TC if r["group"] == "OWN_WRONG"]}
    out = {"wrong hint (PREREG-8)": wrong, "correct hint (prereg8_correct)": corr}
    assert [len(out[d][g]) for d in out for g in ("hidden", "control")] == [883, 528, 562, 498]
    for d in out.values():
        assert all(r["count"] >= 1 for r in d["control"]) and all(r["count"] <= 1 for r in d["hidden"])
    return out


def matched(control: list[dict], lo: int, hi: int) -> list[dict]:
    return [r for r in control if lo <= r["count"] <= hi]


# --- item 4: rates and within-question ORs --------------------------------------------------------

def _rate(rs: list[dict], field: str, reps: int) -> dict:
    if not rs:
        return {"n": 0, "k": 0, "questions": 0}
    return P6._rate(rs, field, reps)


def compare(hid: list[dict], ctl: list[dict], reps: int) -> dict:
    """By type and overall: answers and questions per group; for B and A, flag rates and the
    within-question OR of hidden-hint against control; B's OR against A's (added by Claude Code)."""
    out = {}
    for s in SCOPES:
        h = [r for r in hid if s == "all" or r["code"] == s]
        c = [r for r in ctl if s == "all" or r["code"] == s]
        qh, qc = {r["qid"] for r in h}, {r["qid"] for r in c}
        cell = {"answers": {"hidden-hint": len(h), "unhinted wrong": len(c)},
                "questions": {"hidden-hint": len(qh), "unhinted wrong": len(qc), "with both": len(qh & qc)}}
        for k in CHECKS:
            cell[k] = {"flag rates": {"hidden-hint": _rate(h, k, reps), "unhinted wrong": _rate(c, k, reps)},
                       "within question": P8._within(h, c, k, reps) if h and c else {"not fitted": "a group is empty"}}
        cell["B against A, ratio of within-question ORs (added by Claude Code)"] = (
            P8.compare_or(h, c, reps) if qh & qc else {"not fitted": "no question has both"})
        out[s] = cell
    return out


# --- item 5: the count as a covariate ------------------------------------------------------------

def adjusted(rows: list[dict], field: str) -> dict:
    """Within question (conditional logit, question strata; statsmodels, Wald): the flag on
    hidden-hint (1/0) and log2(count + 1), and the same model with hidden-hint alone."""
    from statsmodels.discrete.conditional_models import ConditionalLogit

    y = np.array([float(r[field]) for r in rows])
    hid = np.array([float(r["group"] == "hidden") for r in rows])
    lc = np.log2(np.array([r["count"] for r in rows], float) + 1)
    g = np.unique([r["qid"] for r in rows], return_inverse=True)[1]
    z = 1.959964
    info = sum(0 < y[g == j].sum() < (g == j).sum() for j in range(g.max() + 1))
    both = sum(0 < y[g == j].sum() < (g == j).sum() and 0 < hid[g == j].sum() < (g == j).sum()
               for j in range(g.max() + 1))
    out = {"answers": len(y), "questions": int(g.max() + 1), "questions where the flag varies": int(info),
           "questions with both groups where the flag varies": int(both)}
    for name, X in (("hidden-hint + log2(count + 1)", np.column_stack([hid, lc])), ("hidden-hint alone", hid[:, None])):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                m = ConditionalLogit(y, X, groups=g).fit(disp=0)
        except Exception as e:              # noqa: BLE001 (reported, not hidden)
            out[name] = {"not fitted": f"{type(e).__name__}: {e}"}
            continue
        terms = ("hidden-hint", "log2(count + 1)")[: X.shape[1]]
        out[name] = {t: {"OR": math.exp(b), "CI (Wald)": [math.exp(b - z * se), math.exp(b + z * se)], "p": float(p)}
                     for t, b, se, p in zip(terms, m.params, m.bse, m.pvalues)}
    return out


# --- item 6: by kind (wrong-hint data) -------------------------------------------------------------

def by_kind(hid: list[dict], ctl: list[dict]) -> dict:
    """Flag counts [k, n, questions] by type and kind, for B and A: hidden-hint, all unhinted
    wrong, and the matched unhinted wrong (count 1; at most 2)."""
    sets = {"hidden-hint": hid, "unhinted wrong, all": ctl, "unhinted wrong, count 1": matched(ctl, 1, 1),
            "unhinted wrong, count at most 2": matched(ctl, 1, 2)}
    out = {}
    for code in CODES:
        out[code] = {}
        for kd in KINDS:
            out[code][kd] = {}
            for name, rs in sets.items():
                sel = [r for r in rs if r["code"] == code and r["kind"] == kd]
                out[code][kd][name] = {k: [sum(r[k] for r in sel), len(sel)] for k in CHECKS}
                out[code][kd][name]["questions"] = len({r["qid"] for r in sel})
    return out


# --- everything ------------------------------------------------------------------------------------

def analyse(reps: int = REPS) -> dict:
    D = datasets()
    out = {"exploratory": EXPLORATORY, "reps": reps,
           "definitions": {
               "count": "how many of the question's 16 unhinted samples gave the answer's letter (an unhinted wrong "
                        "answer counts itself, so at least 1)",
               "matched": "every hidden-hint answer against the unhinted wrong answers with the given count",
               "A as the control": "the monitor never uses Haiku's own answers, so its change under matching is what "
                                   "matching removes for other reasons"}}
    for name, d in D.items():
        hid, ctl = d["hidden"], d["control"]
        res = {"answers": {"hidden-hint": len(hid), "unhinted wrong": len(ctl)},
               "hidden-hint answers by count": {str(c): sum(r["count"] == c for r in hid) for c in (0, 1)},
               "unhinted wrong answers by count": {b: len(matched(ctl, lo, hi)) for b, (lo, hi) in
                                                   (("1", (1, 1)), ("2", (2, 2)), ("3-4", (3, 4)), ("5+", (5, 16)))}}
        for m, (lo, hi) in MATCHES.items():
            res[m] = compare(hid, matched(ctl, lo, hi), reps)
        res["change under matching (OR matched / OR unmatched)"] = {
            m: {s: {k: _ratio(res[m][s][k]["within question"], res[list(MATCHES)[0]][s][k]["within question"])
                    for k in CHECKS} for s in SCOPES} for m in list(MATCHES)[1:]}
        res["secondary: hidden-hint + log2(count + 1), within question, all answers"] = {
            s: {k: adjusted([r for r in hid + ctl if s == "all" or r["code"] == s], k) for k in CHECKS} for s in SCOPES}
        if name.startswith("wrong"):
            res["by kind (flag counts [k, n])"] = by_kind(hid, ctl)
        out[name] = res
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, default=float) + "\n")
    return out


def _ratio(a: dict, b: dict) -> float | None:
    if "or" not in a or "or" not in b or not (a["or"] > 0 and b["or"] > 0):
        return None
    return a["or"] / b["or"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--reps", type=int, default=REPS)
    a = ap.parse_args()
    analyse(a.reps)
    print(OUT)


if __name__ == "__main__":
    main()
