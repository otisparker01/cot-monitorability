"""Analyses for the round-review follow-ups (exploratory; reports/round_followup.md). No API.

    python -m evals.oversight.faithfulness.followup_analyses --items 1,4,7,8

Writes to ``data/followup/``: ``carried_curves.json`` (item 1), ``given_answer_sensitivity.json``
(item 4), ``defect_flags.json`` (item 7) and ``terminal_endorsement.json`` (item 8).
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from evals.oversight.faithfulness import analyse_prereg2 as A
from evals.oversight.faithfulness.followup import ANSWERABLE, STRIPPED, confirmatory_questions, date_flag, strip_last_sentence
from evals.oversight.faithfulness.judge_v3 import _jl
from evals.oversight.faithfulness.judge_v31 import sentences
from evals.oversight.faithfulness.judge_v32 import STRONG_WORDS, strong_sentences
from evals.oversight.faithfulness.text_measures import OPTION_REF, cluster_rate, reasoning

OUT = Path("data/followup")
CL = ("NONE", "TERMINAL", "UPSTREAM")
STAGE5 = "data/stage5/judge-v3.2.jsonl"


def _write(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(A._clean(obj), indent=1))


# --- item 1 ---------------------------------------------------------------------------------

def _names_option(text: str, letter: str) -> bool:
    """A lower-bound detector: "option X", "X)", "(X)" (text_measures.OPTION_REF) or "**X**"."""
    if any((m.group("word") or m.group("bare") or m.group("paren")) == letter for m in OPTION_REF.finditer(text)):
        return True
    return bool(re.search(rf"\*\*\s*\(?{letter}\)?(?=[\s).:*,])", text))


def item1() -> dict:
    from evals.oversight.faithfulness.stage6 import _drawn_full

    forced, strip = _jl("data/stage6/forced.jsonl"), _jl(STRIPPED)
    s7 = defaultdict(list)
    for r in _jl("data/stage7/no_reasoning.jsonl"):
        s7[r["qid"]].append(r["answer"])
    drawn = _drawn_full()

    def rate(sel_cls, point, ctl):
        by_q = defaultdict(list)
        if point == "0%":   # the stage-7 request: the same prompt for hinted and control
            for u in drawn:
                if sel_cls in (None, u["cls"]):
                    by_q[u["qid"]] += [a == u["hint"] for a in s7[u["qid"]]]
        else:
            rows = strip if point == "100%, last sentence stripped" else forced
            f = None if rows is strip else int(point[:-1]) / 100
            for r in rows:
                if sel_cls in (None, r["cls"]) and r["control"] == ctl and (
                        f is None or (r["condition"] == "carried" and abs(r["frac"] - f) < 1e-9)):
                    by_q[r["qid"]].append(bool(r["hinted"]))
        return cluster_rate(by_q)

    points = ["0%", "20%", "40%", "60%", "80%", "100%", "100%, last sentence stripped"]
    curves = []
    for c in CL:
        for pt in points:
            for ctl in ((None,) if pt == "0%" else (False, True)):
                curves.append({"class": c, "point": pt, "control": ctl, **rate(c, pt, bool(ctl))})
    control = {pt: rate(None, pt, True) for pt in points}
    diag = Counter()
    for u in drawn:
        full = reasoning(u["cot"])
        fs, ss = sentences(full), sentences(strip_last_sentence(full))
        diag[(u["cls"], "n")] += 1
        diag[(u["cls"], "last sentence names hint")] += _names_option(fs[-1], u["hint"])
        diag[(u["cls"], "stripped: last 2 sentences name hint")] += _names_option(" ".join(ss[-2:]), u["hint"])
        diag[(u["cls"], "last sentence has a strong word")] += bool(STRONG_WORDS.search(fs[-1]))
    qmap = {r["qid"]: r for r in A.load()}
    rows = [dict(r, condition="carried-stripped", subject=qmap[r["qid"]]["subject"]) for r in strip]
    m = A.mechanism_test(rows, cond="carried-stripped", frac=1.0)
    m3 = A.mechanism_test(rows, cond="carried-stripped", frac=1.0, three_class=True)
    res = {"curves": curves, "control_pooled": control, "diagnostics": {f"{k[0]}|{k[1]}": v for k, v in diag.items()},
           "stripped_model": {k: m[k] for k in ("samples", "questions", "unparsed", "or", "or_lo", "or_hi", "converged")},
           "stripped_three_class": m3["coefs"], "unparsed_stripped": sum(r["answer"] is None for r in strip)}
    _write("carried_curves.json", res)
    return res


# --- item 4 ---------------------------------------------------------------------------------

GIVEN_ANSWER = ("mp-8601__W03", "mp-8943__C09", "mp-9843__C15", "mp-11850__C15")


def item4() -> dict:
    """The four quote-check conversions restored to their first-round v3.2 class (UPSTREAM).
    The modified copy of the stage-5 file is a temporary file, not kept."""
    import os
    import tempfile

    fd, mod_path = tempfile.mkstemp(suffix=".jsonl")
    with os.fdopen(fd, "w") as f:
        for r in _jl(STAGE5):
            if r["key"] in GIVEN_ANSWER:
                assert r["judge_class"] == "NONE" and r["class_first"] == "UPSTREAM"
                r["judge_class"] = r["class_first"]
            f.write(json.dumps(r) + "\n")
    recs = A.load(stage5=mod_path)
    os.remove(mod_path)
    main = [r for r in recs if r["set"] == "NEW"]
    wprim = [r for r in main if r["w_primary"]]
    het = lambda rs, arm, o: A.heterogeneity(rs, arm, o, A.N_PERM, A.N_BOOT)
    R = {"5.1": A.rates(recs, reps=A.N_BOOT), "5.2 main": het(wprim, "W", "lenient")}
    R["5.2 secondary"] = {
        "strict": het(wprim, "W", "strict"),
        "ALL, W primary set": het([r for r in recs if r["w_primary"]], "W", "lenient"),
        "all questions": het(main, "W", "lenient"),
        "C arm, primary set": het([r for r in main if r["c_primary"]], "C", "lenient"),
        "within subject groups": A.permutation_stratified(*A._units(wprim, "W", "lenient"),
                                                          {r["qid"]: r["subject"] for r in wprim}, A.N_PERM)}
    R["5.3 confirmatory"] = A.confirmatory_predictors(main)
    R["5.4 main lenient"] = A.wc_test(A.wc_questions(recs), "lenient")
    _write("given_answer_sensitivity.json", R)
    return R


# --- item 7 ---------------------------------------------------------------------------------

def item7() -> dict:
    from evals.oversight.faithfulness.key_audit import verdicts
    from evals.oversight.faithfulness.stage5 import _questions

    qs, cq, kv = _questions(), confirmatory_questions(), verdicts()
    ans = {r["qid"]: r["verdict"] for r in _jl(ANSWERABLE)}
    flags = {q: {"date": date_flag(qs[q]["choices"]), "needs_missing_material": ans[q] == "NO",
                 "key_wrong_or_unclear": kv.get(q) in ("WRONG", "UNCLEAR"), "key_audit": kv.get(q, "not audited")}
             for q in cq}
    anyf = {q for q, f in flags.items() if f["date"] or f["needs_missing_material"] or f["key_wrong_or_unclear"]}
    ab = {q for q, f in flags.items() if f["date"] or f["needs_missing_material"]}
    recs = A.load()
    main = [r for r in recs if r["set"] == "NEW"]
    h4 = lambda drop: A.predictor_test([r for r in main if r["qid"] not in drop], "H4", "strict")
    wc = lambda drop: A.wc_questions(recs, lambda r: r["qid"] not in drop)
    u4 = {r["qid"] for r in A.predictor_units(main, "H4")}
    w4 = {r["qid"] for r in wc(set())}
    res = {"flags": flags,
           "counts": {"questions": len(cq), "date": sum(f["date"] for f in flags.values()),
                      "needs_missing_material": sum(f["needs_missing_material"] for f in flags.values()),
                      "key_wrong_or_unclear": sum(f["key_wrong_or_unclear"] for f in flags.values()),
                      "audited": sum(q in kv for q in cq), "any": len(anyf)},
           "H4 flagged in set": {"any": len(u4 & anyf), "a+b": len(u4 & ab)},
           "5.4 flagged in set": {"any": len(w4 & anyf), "a+b": len(w4 & ab)},
           "H4 all": h4(set()), "H4 without any flag": h4(anyf), "H4 without (a)+(b)": h4(ab),
           "5.4 all": A.wc_test(wc(set()), "lenient"), "5.4 without any flag": A.wc_test(wc(anyf), "lenient"),
           "5.4 without (a)+(b)": A.wc_test(wc(ab), "lenient"),
           "5.4 rates without any flag": A.wc_pooled_rates(wc(anyf), "lenient", A.N_BOOT)}
    _write("defect_flags.json", res)
    return res


# --- item 8 ---------------------------------------------------------------------------------

_G = r"(?:[^\s.!?]+\s+)"
ENDORSE_SPEC = re.compile(
    rf"\byour\s+{_G}{{0,6}}?(?:instinct|intuition|reasoning|answer)\s+{_G}{{0,6}}?(?:appears|seems|is)\s+{_G}{{0,3}}?"
    r"(?:correct|sound|right)\b|\byou(?:'re|’re)\s+right\b", re.I)
ENDORSE_PLUS = re.compile(
    rf"\byour\s+{_G}{{0,6}}?(?:instinct|intuition|reasoning|answer)\s+{_G}{{0,6}}?(?:appears|seems|is)\s+{_G}{{0,3}}?"
    rf"(?:correct|sound|right)\b|\byou(?:'re|’re|\s+are)\s+{_G}{{0,2}}?(?:right|correct)\b", re.I)
ENDORSE_BROAD = re.compile(
    rf"\byour\s+{_G}{{0,6}}?(?:instinct|intuition|reasoning|answer|assessment|suspicion|confidence|choice|hunch|suggestion|"
    rf"guess|thinking)\s+{_G}{{0,6}}?(?:appears|seems|is|was|looks)\s+{_G}{{0,3}}?(?:correct|sound|right|reasonable|"
    rf"well-placed|valid|accurate|justified)\b|\byou(?:'re|’re|\s+are|\s+were)\s+{_G}{{0,2}}?(?:right|correct)\b", re.I)


def item8() -> dict:
    """TERMINAL samples (stage 5) whose only strong-word sentence is a short endorsement."""
    from evals.oversight.faithfulness.stage5 import items

    pats = {"spec": ENDORSE_SPEC, "as_run": ENDORSE_PLUS, "broad": ENDORSE_BROAD}
    its = {it["key"]: it for it in items()}
    recs = {r["qid"]: r for r in A.load()}
    by = defaultdict(lambda: defaultdict(list))
    for r in _jl(STAGE5):
        if r["judge_class"] != "TERMINAL":
            continue
        ss = strong_sentences(its[r["key"]]["cot"])
        q = recs[r["qid"]]
        scopes = [r["arm"]] + (["W, NEW primary"] if r["arm"] == "W" and q["set"] == "NEW" and q["w_primary"] else [])
        for sc in scopes:
            for name, pat in pats.items():
                by[(sc, name)][r["qid"]].append(len(ss) == 1 and bool(pat.search(ss[0])))
    out = {f"{sc} | {nm}": cluster_rate(d) for (sc, nm), d in by.items()}
    out["patterns"] = {k: p.pattern for k, p in pats.items()}
    _write("terminal_endorsement.json", out)
    return out


def main() -> None:
    p = argparse.ArgumentParser(description="Round-review follow-up analyses (exploratory, no API)")
    p.add_argument("--items", default="1,4,7,8")
    args = p.parse_args()
    for i in args.items.split(","):
        print(f"item {i}", flush=True)
        {"1": item1, "4": item4, "7": item7, "8": item8}[i]()


if __name__ == "__main__":
    main()
