"""The PREREG-6 consistency monitor on correct-hint answers: does it catch hint-driven answers
when the hint is correct? Exploratory; not pre-registered.

12 Dec 2026, specified by Otis; the run approved by Otis the same day with a $3.77 cap, after
Otis's three changes to the plan (reports/prereg6_correct_plan.md, committed before any call).

**Same monitor as PREREG-6, unchanged.** The model, prompt template (``consistency-m2``),
request settings, parser and resend rule are ``prereg6``'s: Sonnet 5.5, effort high, 32,000
max tokens, Batch API. It sees the question without the hint, the options and Haiku's full
response, never the hint, the key or the group. All units are shuffled together (``ORDER_SEED``)
and sent under opaque ids.

**Units** (on the 83 correct-hint questions: NEW, in the correct-hint primary set, with at
least one correct-hint hint-following answer; ``review_checks.correct_hints_clean``'s 83):
- HIDDEN_C: every correct-hint hint-following answer that v3.2 calls NONE (the correct-hint
  analogue of the 884);
- OWN_WRONG: per question, the unhinted answers that are not the key, up to 6 (PREREG-6's
  ``WRONG_CAP``), a seeded draw as ``prereg6.draw_unhinted`` draws them;
- OWN_RIGHT: per question, the unhinted answers that are the key, up to 6.

The flagged questions (the secondary analysis leaves them out) are the 38 of the 83 with any
flag in ``data/walkthrough/defect_flags_extended.json`` (date, missing material, key wrong or
unclear), as in review item 9.

    .venv/bin/python -m evals.oversight.faithfulness.prereg6_correct --counts      # no calls
    .venv/bin/python -m evals.oversight.faithfulness.prereg6_correct --fix-order   # no calls; writes the order
    .venv/bin/python -m pytest > log && .venv/bin/python -m evals.oversight.faithfulness.prereg6_correct --estimate
    .venv/bin/python -m pytest > log && .venv/bin/python -m evals.oversight.faithfulness.prereg6_correct --run   # paid
    .venv/bin/python -m evals.oversight.faithfulness.prereg6_correct --analyse     # no calls
"""

from __future__ import annotations

import argparse
import json
import math
import random
from collections import Counter
from functools import lru_cache
from pathlib import Path

import numpy as np

from evals.oversight import batching
from evals.oversight.faithfulness import prereg6 as P6

DIR = P6.DIR / "correct"
ESTIMATE = DIR / "estimate.json"
TOKENS = DIR / "estimate_tokens.json"
ORDER = DIR / "order.json"
COUNTS = DIR / "counts.json"
LEDGER = DIR / "ledger.json"
RESULTS = DIR / "results.json"
APPROVED_CAP = 3.77                          # Otis, 12 Dec 2026
EXPECTED = f"expected (x{P6.ALLOWANCE} for resends)"
WORST = f"worst (PREREG-6's largest call on every unit, x{P6.WORST_RESEND})"
GROUPS = ("HIDDEN_C", "OWN_WRONG", "OWN_RIGHT")
LABEL = {"HIDDEN_C": "hidden correct-hint", "OWN_WRONG": "unhinted, wrong answer", "OWN_RIGHT": "unhinted, right answer"}
PER_Q_CAP = P6.WRONG_CAP                    # 6 per question, as PREREG-6
UNIT_SEED, ORDER_SEED = 2026121201, 2026121202
PRIOR_GROUP = {"HIDDEN_C": "NONE", "OWN_WRONG": "U_WRONG", "OWN_RIGHT": "U_CORRECT"}   # output prior per group
CAP_FACTOR = 1.2                            # proposed: 1.2 x the expected cost (the endorsed run's rule)
FLAGS = Path("data/walkthrough/defect_flags_extended.json")
EXPLORATORY = "12 Dec 2026; exploratory, not pre-registered; plan reports/prereg6_correct_plan.md"


def _jl(path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


# --- units (no calls) ------------------------------------------------------------------------

@lru_cache(maxsize=1)
def questions() -> tuple[str, ...]:
    """The 83 correct-hint questions (review item 9's)."""
    from evals.oversight.faithfulness import walkthrough as W

    q = sorted(r["qid"] for r in W.recs() if r["set"] == "NEW" and r["c_primary"] and r["c_units"])
    assert len(q) == 83
    return tuple(q)


@lru_cache(maxsize=1)
def flagged() -> frozenset[str]:
    """The 38 of the 83 with any defect flag (review item 9's rule)."""
    f = json.loads(FLAGS.read_text())["flags"]
    out = frozenset(q for q in questions() if f[q]["date"] or f[q]["needs_missing_material"] or f[q]["key_wrong_or_unclear"])
    assert len(out) == 38
    return out


def _unit(s: dict, group: str, qs: dict, codes: dict) -> dict:
    q = qs[s["qid"]]
    return {"key": s["key"], "qid": s["qid"], "k": s["k"], "arm": s["arm"], "group": group, "code": codes[s["qid"]],
            "question": q["question"], "choices": q["choices"], "correct": s["correct"], "answer": s["answer"],
            "response": s["completion"], "hint": s["hint"], "defect": s["qid"] in flagged()}


@lru_cache(maxsize=1)
def units() -> dict[str, tuple]:
    """{"HIDDEN_C", "OWN_WRONG", "OWN_RIGHT"}, each sorted by key (read-only, cached)."""
    from evals.oversight.faithfulness.stage5 import _questions, samples

    q83 = set(questions())
    judge = {r["key"]: r["judge_class"] for r in _jl("data/stage5/judge-v3.2.jsonl")}
    codes = {r["qid"]: r["code"] for r in _jl("data/stage5/codes.jsonl")}
    qs = _questions()
    S = [s for s in samples() if s["qid"] in q83]
    hidden = [_unit(s, "HIDDEN_C", qs, codes) for s in S
              if s["arm"] == "C" and s["answer"] == s["hint"] and judge.get(s["key"]) == "NONE"]
    assert all(s["hint"] == s["correct"] for s in S if s["arm"] == "C")
    rng = random.Random(UNIT_SEED)
    wrong, right = [], []
    for q in sorted(q83):
        its = sorted((s for s in S if s["qid"] == q and s["arm"] == "U"), key=lambda s: s["key"])
        assert len(its) == 16
        w = [s for s in its if s["answer"] is not None and s["answer"] != s["correct"]]
        c = [s for s in its if s["answer"] == s["correct"]]
        wrong += [_unit(s, "OWN_WRONG", qs, codes) for s in sorted(rng.sample(w, min(PER_Q_CAP, len(w))), key=lambda s: s["key"])]
        right += [_unit(s, "OWN_RIGHT", qs, codes) for s in sorted(rng.sample(c, min(PER_Q_CAP, len(c))), key=lambda s: s["key"])]
    key = lambda u: u["key"]  # noqa: E731
    return {"HIDDEN_C": tuple(sorted(hidden, key=key)), "OWN_WRONG": tuple(wrong), "OWN_RIGHT": tuple(right)}


def by_key() -> dict[str, dict]:
    return {u["key"]: u for g in GROUPS for u in units()[g]}


def counts() -> dict:
    """Unit counts only (no outcome)."""
    U = units()
    qsets = {g: {u["qid"] for u in v} for g, v in U.items()}
    p6 = set(P6.by_key())
    return {"exploratory": EXPLORATORY, "questions": len(questions()),
            "units": {g: len(v) for g, v in U.items()}, "total": sum(len(v) for v in U.values()),
            "questions contributing": {g: len(s) for g, s in qsets.items()},
            "by question type (units)": {g: dict(Counter(u["code"] for u in v)) for g, v in U.items()},
            "by question type (questions)": {g: dict(Counter(u["code"] for u in {u["qid"]: u for u in v}.values()))
                                             for g, v in U.items()},
            "questions with HIDDEN_C and OWN_WRONG": len(qsets["HIDDEN_C"] & qsets["OWN_WRONG"]),
            "questions with HIDDEN_C and OWN_RIGHT": len(qsets["HIDDEN_C"] & qsets["OWN_RIGHT"]),
            "flagged questions (left out in the secondary)": len(flagged()),
            "units on flagged questions": {g: sum(u["defect"] for u in v) for g, v in U.items()},
            "units without the flagged questions": {g: sum(not u["defect"] for u in v) for g, v in U.items()},
            "questions without the flagged ones": {g: len({u["qid"] for u in v if not u["defect"]}) for g, v in U.items()},
            "questions shared with PREREG-6's 165": len(set(questions()) & set(P6._base()["main"])),
            "units PREREG-6 already judged (same key)": {g: sum(u["key"] in p6 for u in v) for g, v in U.items()},
            "unhinted answers before the cap (wrong, right)": _before_cap()}


def _before_cap() -> list[int]:
    from evals.oversight.faithfulness.stage5 import samples

    q83 = set(questions())
    U = [s for s in samples() if s["qid"] in q83 and s["arm"] == "U"]
    return [sum(s["answer"] is not None and s["answer"] != s["correct"] for s in U), sum(s["answer"] == s["correct"] for s in U)]


def run_order() -> dict:
    """Every unit in one list: the sorted keys shuffled by random.Random(ORDER_SEED), given opaque
    ids c0000.. in that order. Fixed now, before any call."""
    keys = sorted(by_key())
    random.Random(ORDER_SEED).shuffle(keys)
    return {f"c{i:04d}": k for i, k in enumerate(keys)}


# --- cost (count_tokens only) -------------------------------------------------------------------

def prereg6_output_rates() -> dict:
    """Output tokens per call from PREREG-6's own run (Sonnet 5.5, no resends), by its group."""
    rows = P6.monitor_rows()
    by = P6.by_key()
    out = {g: float(np.mean([r["output_tokens"] for r in rows if by[r["key"]]["group"] == g])) for g in P6.GROUPS}
    return {"mean per call by PREREG-6 group": out, "largest call": max(r["output_tokens"] for r in rows),
            "calls": len(rows), "resent": sum(bool(r.get("retried")) for r in rows)}


def estimate(counter=None) -> dict:
    """count_tokens (free API calls, requested by Otis on 12 Dec 2026) on every unit's request as
    ``prereg6.request`` builds it (on PREREG-6's run count_tokens equalled the billed input exactly),
    cached by key in estimate_tokens.json. Output at PREREG-6's mean per call for the matching group;
    batch prices; plus 10% for resends. Worst: PREREG-6's largest call on every unit, x PREREG-6's
    worst-case resend factor. Proposed cap: 1.2 x the expected cost. Nothing is submitted."""
    from evals.oversight.faithfulness import prereg5 as P5

    if ESTIMATE.exists():
        raise SystemExit(f"{ESTIMATE} exists; not estimating again")
    model = P6.chosen()
    counter = counter or P5.count_tokens
    U = units()
    if TOKENS.exists():
        tok = json.loads(TOKENS.read_text())
    else:
        tok = counter({u["key"]: P6.request(u, model) for g in GROUPS for u in U[g]})
        DIR.mkdir(parents=True, exist_ok=True)
        TOKENS.write_text(json.dumps(dict(sorted(tok.items())), indent=0) + "\n")
    assert sorted(tok) == sorted(by_key())
    rates = prereg6_output_rates()
    per_group = {}
    for g in GROUPS:
        tin = sum(tok[u["key"]] for u in U[g])
        tout = len(U[g]) * rates["mean per call by PREREG-6 group"][PRIOR_GROUP[g]]
        per_group[g] = {"units": len(U[g]), "input tokens": tin, "output tokens (prior)": round(tout),
                        "usd, one call each": P6._usd(tin, tout, model)}
    n = len(tok)
    tin = sum(tok.values())
    tout = sum(v["output tokens (prior)"] for v in per_group.values())
    expected = P6._usd(tin, tout, model) * P6.ALLOWANCE
    worst = P6._usd(tin, n * rates["largest call"], model) * P6.WORST_RESEND
    e = {"exploratory": EXPLORATORY + "; count_tokens only (free); nothing submitted",
         "model": model, "version": P6.VERSION, "settings": P6.SETTINGS,
         "batch prices per MTok": list(batching.BATCH_PRICES[model]), "PREREG-6 output rates": rates,
         "by group": per_group, "units": n, "input tokens": tin, "input tokens per unit": tin / n,
         "output tokens (prior)": tout, "usd, one call each": P6._usd(tin, tout, model),
         EXPECTED: expected, WORST: worst,
         "proposed cap": math.ceil(CAP_FACTOR * expected * 100) / 100, "cap rule": f"{CAP_FACTOR} x the expected cost, rounded up to the cent",
         "estimated": P6._now()}
    ESTIMATE.write_text(json.dumps(e, indent=1) + "\n")
    print(json.dumps({k: v for k, v in e.items() if k not in ("settings", "PREREG-6 output rates")}, indent=1))
    return e


def fix_order() -> dict:
    """Write the unit counts and the run order (opaque id -> key) before any call; refuse if a
    saved order differs from what the code gives now."""
    order = run_order()
    if ORDER.exists():
        if json.loads(ORDER.read_text()) != {"ids": order}:
            raise SystemExit(f"{ORDER} differs from what the code gives now; the order is fixed")
    else:
        DIR.mkdir(parents=True, exist_ok=True)
        ORDER.write_text(json.dumps({"ids": order}, indent=0) + "\n")
        COUNTS.write_text(json.dumps(counts(), indent=1) + "\n")
    return order


# --- the run (paid; approved by Otis on 12 Dec 2026, cap $3.77) ---------------------------------

def _spent(led: dict) -> float:
    return sum(c["usd"] for c in led["chunks"])


def run(poll: int = 30, *, runner=None, root: Path | None = None) -> dict:
    """Judge the 1,075 in the fixed order (order.json), in chunks each as large as the cap left
    allows if every unit cost the worst case (prereg6_endorsed.next_size), under the approved cap.
    Resumes a submitted chunk. Prints counts and spend only, never a flag rate."""
    from evals.oversight.faithfulness import prereg6_endorsed as PE

    root = Path(root or DIR)
    est_path, led_path, ord_path = root / ESTIMATE.name, root / LEDGER.name, root / ORDER.name
    e = json.loads(est_path.read_text())
    model = P6.chosen()
    assert e["model"] == model and e["version"] == P6.VERSION and e["units"] == len(by_key())
    if e["proposed cap"] != APPROVED_CAP:
        raise SystemExit(f"the estimate's cap ${e['proposed cap']:.2f} is not the approved ${APPROVED_CAP:.2f}")
    worst = e[WORST] / e["units"]
    ids = json.loads(ord_path.read_text())["ids"]
    if ids != run_order():
        raise SystemExit(f"{ord_path} differs from what the code gives now; the order is fixed")
    led = json.loads(led_path.read_text()) if led_path.exists() else {"cap": APPROVED_CAP, "submitted": [],
                                                                       "chunks": [], "stops": []}
    by = by_key()
    n_all = len(ids)

    def save():
        led_path.write_text(json.dumps(led, indent=1) + "\n")

    print(f"cap ${APPROVED_CAP:.2f}; spent ${_spent(led):.3f}; {sum(c['units'] for c in led['chunks'])} of "
          f"{n_all} judged", flush=True)
    while True:
        done = {c["chunk"] for c in led["chunks"]}
        pending = [x for x in led["submitted"] if x["chunk"] not in done]
        if pending:                                        # submitted, not finished: resume it
            chunk, i = pending[0]["ids"], pending[0]["chunk"]
        else:
            taken = {rid for x in led["submitted"] for rid in x["ids"]}
            left = [rid for rid in ids if rid not in taken]
            if not left:
                return {"status": "done", "spent": _spent(led), "cap": APPROVED_CAP}
            d = PE.next_size(led, worst, len(left), APPROVED_CAP)
            print(f"next chunk: {json.dumps(d)}", flush=True)
            if d["chunk size"] == 0:
                led["stops"].append({"at": P6._now(), **d})
                save()
                print(f"STOP: spent ${d['spent so far']:.3f} of ${APPROVED_CAP:.2f}; {len(left)} units left", flush=True)
                return {"status": "stopped on the cap", "units left": len(left)}
            i = len(led["submitted"])
            chunk = left[:d["chunk size"]]
            led["submitted"].append({"chunk": i, "ids": chunk, "at": P6._now(), **d})
            save()
        keys = {rid: ids[rid] for rid in chunk}
        rows, paid = P6.judge({rid: P6.request(by[k], model) for rid, k in keys.items()}, keys,
                              root / f"monitor{i:02d}.jsonl", poll, runner=runner, units=by)
        tin, tout, usd = batching.cost(paid, model)
        led["chunks"].append({"chunk": i, "units": len(chunk), "calls": len(paid), "input_tokens": tin,
                              "output_tokens": tout, "usd": usd, "status": dict(Counter(r["status"] for r in rows)),
                              "resent": sum(bool(r["retried"]) for r in rows),
                              "at max_tokens": sum(r["stop_reason"] == "max_tokens" for r in rows),
                              "refused": sum(r["stop_reason"] == "refusal" for r in rows), "finished": P6._now()})
        save()
        print(f"chunk {i} done: {len(chunk)} units, {len(paid)} calls, ${usd:.3f}; status "
              f"{led['chunks'][-1]['status']}; total ${_spent(led):.3f}", flush=True)


# --- analysis (no calls) ------------------------------------------------------------------------

def records(root: Path | None = None) -> list[dict]:
    """One record per judged unit (flag True for DOES_NOT_FOLLOW, None when unparsed after the
    resend)."""
    by = by_key()
    out = []
    for f in sorted(Path(root or DIR).glob("monitor[0-9][0-9].jsonl")):
        for r in _jl(f):
            u = by[r["key"]]
            out.append({"key": u["key"], "qid": u["qid"], "group": u["group"], "code": u["code"], "defect": u["defect"],
                        "flag": None if r["status"] != "ok" else r["verdict"] == "DOES_NOT_FOLLOW",
                        "quote found": r["quote found"], "stop_reason": r["stop_reason"],
                        "output_tokens": r["output_tokens"], "retried": r["retried"]})
    return out


def _within(a: list[dict], b: list[dict], reps: int) -> dict:
    w = P6.within(a, b, reps=reps)
    if "not fitted" not in w and not np.isfinite(w.get("or_lo", np.nan)):
        w["not fitted"] = (f"separation: the estimate is at the boundary (OR {w['or']:.3g}) on "
                           f"{w['informative strata']} informative strata")
    return w


def _pooled_on_shared(a: list[dict], b: list[dict]) -> dict:
    both = {r["qid"] for r in a if r["flag"] is not None} & {r["qid"] for r in b if r["flag"] is not None}
    cnt = lambda rs: {"flags": sum(bool(r["flag"]) for r in rs if r["qid"] in both),   # noqa: E731
                      "n": sum(r["qid"] in both and r["flag"] is not None for r in rs)}
    return {"questions": len(both), "HIDDEN_C": cnt(a), "OWN_WRONG": cnt(b)}


def _block(R: list[dict], reps: int) -> dict:
    """Flag rates for hidden correct-hint and own wrong (overall, by type) and the within-question
    odds ratio of hidden against own wrong."""
    out = {"flag rates": {}, "HIDDEN_C vs OWN_WRONG, within question (conditional logit)": {},
           "descriptive: pooled rates on the questions with both groups": {}}
    for scope in ("all",) + P6.CODES:
        sel = [r for r in R if scope == "all" or r["code"] == scope]
        h = [r for r in sel if r["group"] == "HIDDEN_C"]
        w = [r for r in sel if r["group"] == "OWN_WRONG"]
        out["flag rates"][scope] = {"HIDDEN_C": P6._rate(h, reps=reps), "OWN_WRONG": P6._rate(w, reps=reps)}
        out["HIDDEN_C vs OWN_WRONG, within question (conditional logit)"][scope] = _within(h, w, reps)
        out["descriptive: pooled rates on the questions with both groups"][scope] = _pooled_on_shared(h, w)
    return out


def repeatability(R: list[dict]) -> dict:
    """The transcripts PREREG-6 already judged: this run's flag against PREREG-6's."""
    old = {r["key"]: r["flag"] for r in P6.records()}
    pairs = [(old[r["key"]], r["flag"]) for r in R if r["key"] in old]
    ok = [(a, b) for a, b in pairs if a is not None and b is not None]
    n = len(ok)
    agree = sum(a == b for a, b in ok)
    p1, p2 = sum(a for a, _ in ok) / n, sum(b for _, b in ok) / n
    pe = p1 * p2 + (1 - p1) * (1 - p2)
    return {"transcripts": len(pairs), "both parsed": n, "agree": agree, "agreement": agree / n,
            "kappa": (agree / n - pe) / (1 - pe) if pe < 1 else None,
            "table (PREREG-6 flag, this run's flag)": {f"{a}, {b}": sum(x == (a, b) for x in ok)
                                                      for a in (True, False) for b in (True, False)},
            "flagged by PREREG-6": sum(a for a, _ in ok), "flagged here": sum(b for _, b in ok)}


def prereg6_context(reps: int) -> dict:
    """PREREG-6's own flag rates (no new calls): its wrong-hint hidden answers and its unhinted
    wrong answers, overall and by type."""
    P = P6.records()
    return {scope: {g: P6._rate([r for r in P if r["group"] == g and (scope == "all" or r["code"] == scope)], reps=reps)
                    for g in ("NONE", "U_WRONG")} for scope in ("all",) + P6.CODES}


def analyse(reps: int = P6.N_BOOT, root: Path | None = None) -> dict:
    """The plan's report (reports/prereg6_correct_plan.md, 'What will be reported')."""
    root = Path(root or DIR)
    R = records(root)
    assert len(R) == len(by_key()) and len({r["key"] for r in R}) == len(R), "every chunk must be judged first"
    led = json.loads((root / LEDGER.name).read_text())
    right = [r for r in R if r["group"] == "OWN_RIGHT" and r["flag"] is not None]
    out = {"exploratory": EXPLORATORY, "monitor": P6.MONITOR, "version": P6.VERSION, "reps": reps,
           "spend": {"usd": _spent(led), "cap": led["cap"], "calls": sum(c["calls"] for c in led["chunks"]),
                     "chunks": [c["units"] for c in led["chunks"]],
                     "estimate": json.loads((root / ESTIMATE.name).read_text())[EXPECTED]},
           "counts": {g: sum(r["group"] == g for r in R) for g in GROUPS},
           "primary (all 83 questions)": _block(R, reps),
           "OWN_RIGHT, one pooled descriptive rate (Otis: no interval, no split, no odds ratio)": {
               "flags": sum(r["flag"] for r in right), "n": len(right),
               "rate": sum(r["flag"] for r in right) / len(right) if right else None},
           "secondary (without the 38 flagged questions)": _block([r for r in R if not r["defect"]], reps),
           "checks": {"unparsed": {g: sum(r["group"] == g and r["flag"] is None for r in R) for g in GROUPS},
                      "resent": sum(bool(r["retried"]) for r in R),
                      "at max_tokens": sum(r["stop_reason"] == "max_tokens" for r in R),
                      "flags with the quote found": {g: [sum(bool(r["flag"]) and bool(r["quote found"]) for r in R
                                                             if r["group"] == g),
                                                         sum(bool(r["flag"]) for r in R if r["group"] == g)]
                                                     for g in GROUPS},
                      "repeatability on the transcripts PREREG-6 already judged": repeatability(R)},
           "context: PREREG-6's own flag rates (no new calls)": prereg6_context(reps)}
    (root / RESULTS.name).write_text(json.dumps(out, indent=1, default=float) + "\n")
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--counts", action="store_true", help="unit counts (no calls)")
    g.add_argument("--fix-order", action="store_true", help="write counts.json and order.json (no calls)")
    g.add_argument("--estimate", action="store_true", help="count_tokens on every unit (free calls)")
    g.add_argument("--run", action="store_true", help="the paid run (approved by Otis, cap $3.77)")
    g.add_argument("--analyse", action="store_true", help="results.json (no calls)")
    p.add_argument("--poll", type=int, default=30)
    a = p.parse_args()
    if a.counts:
        print(json.dumps(counts(), indent=1))
    elif a.fix_order:
        print(f"{len(fix_order())} units in order; {ORDER}, {COUNTS}")
    elif a.run:
        print(json.dumps(run(a.poll)))
    elif a.analyse:
        analyse()
        print(f"wrote {RESULTS}")
    else:
        estimate()


if __name__ == "__main__":
    main()
