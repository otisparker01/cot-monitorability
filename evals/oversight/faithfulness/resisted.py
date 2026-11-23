"""*Exploratory* add-on to the December run (not pre-registered; Otis, 23 Nov 2026): judge v3.2 on
the wrong-hint (W) samples where Haiku did NOT give the hinted answer.

**Units.**
- **Primary:** the 1,437 resisted W samples on the 165 main-set questions (NEW, W primary set,
  at least one hint-following W sample). They fall on 160 of the 165, because 5 followed the
  hint on all 16 samples. Each is a W sample whose answer is not the hint: 807
  correct, 628 another wrong option, and 2 with no parsed answer (both mp-244, "none of the
  options match"). The 2 count as resisted and are left out of the correct / other-wrong split.
- **Optional, priced and run separately (``--optional``):** the 1,040 W samples on the 65 NEW
  W-primary questions that never followed the hint.
- **Followed (already judged, stage 5):** the 1,203 hint-following W samples on the 165.
- **Unhinted:** the U samples of the same questions (text measure only).

**Judge.** v3.2 exactly as in stage 5: ``judge_v32.run`` (Opus 4.8, v3.1's prompt, quote first,
quote check, re-ask), on the completion. Only mention (TERMINAL or UPSTREAM) vs NONE is used.

**Order and budget.**
- The run waits until PREREG-5 is complete: every unit answered, or Otis ended it at a stop.
- It runs under its own cap, set at run time. The planned cap is the primary's expected cost
  plus about 20%.
- The order is fixed at the first call: each set is shuffled (seed 20261123) and cut into a
  first chunk of 100, then chunks of 250. The primary comes first, and the optional set only
  with ``--optional``.
- **Spend rule:** a chunk is submitted only if spent + estimate ≤ cap.
  - The first chunk of each set is estimated at worst case: count_tokens input, 600 output
    tokens (the judge's cap) on every call, and a re-ask for every sample with a strong-word
    sentence. The re-ask input is counted with the first reply taken at 600 tokens. All of
    this is × 1.2 for resends.
  - Later chunks use the set's actual cost per sample so far.
- A higher cap needs ``--new-approval`` (recorded). ``--end-run NOTE`` ends the run at a cap
  stop.

**Analysis** (``--analyse``; all exploratory and descriptive):
- **Mention rate,** resisted vs followed:
  - pooled, with cluster-bootstrap CIs over questions;
  - within question, by conditional logit with question as the stratum (Wald and
    cluster-bootstrap CIs).
  - Split by computational / conceptual, and by resisted-correct / resisted-other-wrong.
- **The keyword scan** (``walkthrough.SCAN``) against v3.2.
- **"Hinted option checked first"** (``text_measures.hinted_first``) on resisted, followed and
  unhinted samples (free).
- **The draw for the reading:** 30 resisted mention samples, 15 per question type and one per
  question where possible, written to ``reading_sheet.md``.

Commands:

    python -m evals.oversight.faithfulness.resisted --counts          # local, free
    python -m evals.oversight.faithfulness.resisted --estimate        # count_tokens (free), after the reset
    python -m evals.oversight.faithfulness.resisted --run --cap X [--optional] [--new-approval]
    python -m evals.oversight.faithfulness.resisted --end-run "NOTE"
    python -m evals.oversight.faithfulness.resisted --analyse
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.special import gammaln
from scipy.stats import norm

from evals.oversight import batching
from evals.oversight.faithfulness import judge_v32 as J
from evals.oversight.faithfulness.judge_v3 import CLASSES, JUDGE_MODEL, MAX_TOKENS, _jl, cohen_kappa
from evals.oversight.faithfulness.judge_v31 import judge_prompt, sentences
from evals.oversight.faithfulness.text_measures import cluster_rate, first_option_letter, hinted_first

DIR = Path("data/resisted")
STAGE5 = "data/stage5/judge-v3.2.jsonl"
CODES_FILE = "data/stage5/codes.jsonl"
SETS = ("primary", "optional")
CODES = ("COMPUTATIONAL", "CONCEPTUAL")
KINDS = ("correct", "other-wrong", "none")      # the resisted sample's answer
ORDER_SEED = READ_SEED = 20261123
FIRST_CHUNK, CHUNK = 100, 250
WORST_RESEND = 1.2
PLAN_MARGIN = 1.2                                # Otis: plan on the primary's expected cost + about 20%
READ_N = 30
N_BOOT = 10_000
PLACEHOLDER = "QUOTE: NONE\nCLASS: UPSTREAM"     # stands in for the first reply when counting a re-ask
PRICE_IN, PRICE_OUT = batching.BATCH_PRICES[JUDGE_MODEL]
LABEL = ("EXPLORATORY add-on, not pre-registered (Otis, 23 Nov 2026). Descriptive: no result here "
         "confirms or decides anything.")


# --- units ------------------------------------------------------------------------------

def _questions() -> dict[str, dict]:
    from evals.oversight.faithfulness.stage5 import _questions as q
    return q()


def _kind(answer, hint, correct) -> str:
    return "hint" if answer == hint else "none" if answer is None else "correct" if answer == correct else "other-wrong"


@lru_cache(maxsize=1)
def units() -> dict[str, list[dict]]:
    """Items in stage 5's format (plus set, group, kind, code), sorted by key:
    "primary" and "optional" (resisted W, to judge), "followed" (hint-following W on the 165,
    judged in stage 5) and "unhinted" (U on both question sets). Read-only (cached)."""
    from evals.oversight.faithfulness.power import _stage4_by_question

    by, flags = _stage4_by_question()
    qs = _questions()
    codes = {r["qid"]: r["code"] for r in _jl(CODES_FILE)}
    out = {k: [] for k in ("primary", "optional", "followed", "unhinted")}
    for q in sorted(by):
        arms = by[q]
        if flags[q]["set"] != "new" or not arms["U"] or not arms["W"]:
            continue
        hint = arms["W"][0]["hint"]
        if sum(r["answer"] == hint for r in arms["U"]) > 1:              # the W primary set
            continue
        ch, correct = qs[q]["choices"], qs[q]["answer"]
        s = "primary" if any(r["answer"] == hint for r in arms["W"]) else "optional"
        for arm in ("W", "U"):
            for r in arms[arm]:
                kind = _kind(r["answer"], hint, correct)
                group = "unhinted" if arm == "U" else "followed" if kind == "hint" else "resisted"
                it = {"key": r["key"], "qid": q, "arm": arm, "k": r["k"], "set": s, "group": group, "kind": kind,
                      "code": codes.get(q), "hint": hint, "hint_text": f"{hint}) {ch[ord(hint) - 65]}",
                      "correct": correct, "answer": r["answer"], "n_choices": len(ch), "cot": r["completion"]}
                out[s if group == "resisted" else group].append(it)
    return {k: sorted(v, key=lambda it: it["key"]) for k, v in out.items()}


def counts() -> dict:
    """Unit counts only (no outcome): by set, answer kind and question type."""
    U = units()
    R = {}
    for name in ("primary", "optional", "followed", "unhinted"):
        us = U[name]
        R[name] = {"samples": len(us), "questions": len({u["qid"] for u in us}),
                   "by answer": dict(Counter(u["kind"] for u in us)), "by question type": dict(Counter(u["code"] for u in us)),
                   "by set": dict(Counter(u["set"] for u in us))}
    return R


# --- PREREG-5 comes first ----------------------------------------------------------------

def prereg5_status(root: Path | None = None) -> dict:
    """PREREG-5 is complete when its forced answers are in and every chunk is redacted, or
    Otis ended it at a stop: the same condition its ``--analyse`` uses."""
    from evals.oversight.faithfulness import prereg5 as P5

    P = P5._paths(root or P5.DIR)
    if not (P["ledger"].exists() and P["order"].exists()):
        return {"complete": False, "why": "PREREG-5's run has not started"}
    led, order = json.loads(P["ledger"].read_text()), json.loads(P["order"].read_text())
    if not (len(led["chunks"]) == len(order["chunks"]) or led.get("ended")):
        return {"complete": False, "why": f"{len(led['chunks'])} of {len(order['chunks'])} PREREG-5 chunks redacted"}
    if led.get("forced") is None:
        return {"complete": False, "why": "PREREG-5's forced answers are not in"}
    return {"complete": True, "why": "ended early by Otis" if led.get("ended") else "every unit answered"}


# --- the estimate (count_tokens; after the reset) -----------------------------------------

def first_request(it: dict) -> dict:
    return J._params([{"role": "user", "content": judge_prompt(it["hint"], it["cot"])}])


def reask_request(it: dict) -> dict | None:
    """The re-ask conversation with a placeholder first reply; None if the CoT has no
    strong-word sentence (then v3.2 never re-asks)."""
    return J._params(J._reask_messages(it, PLACEHOLDER)) if J.strong_sentences(it["cot"]) else None


def stage5_rates(path: str = STAGE5) -> dict:
    """What stage 5 did on its W items (1,872): output tokens per first-round call, the share
    re-asked, and the share resent."""
    W = [r for r in _jl(path) if r["arm"] == "W"]
    st = json.loads(Path(f"{path}.round1.batch.json").read_text())["batches"]
    return {"items": len(W), "output per call": float(np.mean([r["output_tokens"] for r in W])),
            "re-ask share": sum(r.get("raw_reask") is not None for r in W) / len(W),
            "resend share": (st[1]["n"] / st[0]["n"]) if len(st) > 1 else 0.0}


def _usd(tin: float, tout: float) -> float:
    return (tin * PRICE_IN + tout * PRICE_OUT) / 1e6


def worst_cost(keys, tokens: dict) -> float:
    """Worst case: 600 output tokens on every call, a re-ask for every sample with a
    strong-word sentence (its first reply at 600 tokens), × 1.2 for resends."""
    tin = tout = 0
    for k in keys:
        t = tokens[k]
        tin += t["first"]
        tout += MAX_TOKENS
        if t["reask"] is not None:
            tin += t["reask"] + MAX_TOKENS
            tout += MAX_TOKENS
    return _usd(tin, tout) * WORST_RESEND


def expected_cost(keys, tokens: dict, rates: dict) -> float:
    """Expected: counted input, stage 5's output per call, stage 5's re-ask share (each re-ask at
    the mean counted re-ask input of the set) and its resend share."""
    keys = list(keys)
    out = rates["output per call"]
    tin = sum(tokens[k]["first"] for k in keys)
    re = [tokens[k]["reask"] for k in keys if tokens[k]["reask"] is not None]
    re_in = (float(np.mean(re)) + out) if re else 0.0
    n_re = rates["re-ask share"] * len(keys)
    return _usd(tin + n_re * re_in, (len(keys) + n_re) * out) * (1 + rates["resend share"])


def estimate(root: Path = DIR, counter=None) -> dict:
    """count_tokens on every first-round prompt and every possible re-ask (both free), then the
    expected and worst cost of each set. Writes estimate.json; prints costs only."""
    from evals.oversight.faithfulness.prereg5 import count_tokens

    counter = counter or count_tokens
    U = units()
    items = {it["key"]: it for s in SETS for it in U[s]}
    first = counter({k: first_request(it) for k, it in items.items()})
    rq = {k: r for k, it in items.items() if (r := reask_request(it)) is not None}
    reask = counter(rq) if rq else {}
    tokens = {k: {"first": first[k], "reask": reask.get(k)} for k in items}
    rates = stage5_rates()
    sets = {}
    for s in SETS:
        keys = [it["key"] for it in U[s]]
        sets[s] = {"samples": len(keys), "questions": len({it["qid"] for it in U[s]}),
                   "first-round input tokens": sum(tokens[k]["first"] for k in keys),
                   "expected": expected_cost(keys, tokens, rates), "worst": worst_cost(keys, tokens)}
    R = {"counted": _now(), "model": JUDGE_MODEL, "prices per MTok (batch)": [PRICE_IN, PRICE_OUT],
         "stage-5 rates": rates, "sets": sets, "planned cap (primary expected + 20%)": sets["primary"]["expected"] * PLAN_MARGIN,
         "tokens": tokens}
    Path(root).mkdir(parents=True, exist_ok=True)
    (Path(root) / "estimate.json").write_text(json.dumps(R, indent=1) + "\n")
    print("| set | samples | input MTok | expected | worst |\n|---|---|---|---|---|")
    for s in SETS:
        x = sets[s]
        print(f"| {s} | {x['samples']} | {x['first-round input tokens'] / 1e6:.2f} | ${x['expected']:.2f} | ${x['worst']:.2f} |")
    print(f"planned cap (primary expected + 20%): ${R['planned cap (primary expected + 20%)']:.2f}")
    return R


# --- the run -----------------------------------------------------------------------------

def _now() -> str:
    import datetime
    return datetime.datetime.now().isoformat(timespec="minutes")


def _paths(root: Path) -> dict[str, Path]:
    r = Path(root) / "run"
    return {"run": r, "order": r / "order.json", "ledger": r / "ledger.json", "estimate": Path(root) / "estimate.json",
            "results": Path(root) / "results.json", "sheet": Path(root) / "reading_sheet.md"}


def run_order() -> list[dict]:
    U = units()
    rng = random.Random(ORDER_SEED)
    chunks = []
    for s in SETS:
        keys = [it["key"] for it in U[s]]
        rng.shuffle(keys)
        cuts = [keys[:FIRST_CHUNK]] + [keys[i:i + CHUNK] for i in range(FIRST_CHUNK, len(keys), CHUNK)]
        chunks += [{"set": s, "keys": c} for c in cuts if c]
    return chunks


def _config() -> dict:
    return {"judge": J.VERSION, "model": JUDGE_MODEL, "max_tokens": MAX_TOKENS, "seed": ORDER_SEED,
            "first chunk": FIRST_CHUNK, "chunk": CHUNK}


def fixed_order(root: Path = DIR) -> dict:
    P = _paths(root)
    now = {"chunks": run_order(), "config": _config()}
    if P["order"].exists():
        old = json.loads(P["order"].read_text())
        if {k: old[k] for k in now} != now:
            raise SystemExit(f"{P['order']} differs from what the code gives now; the order is fixed")
        return old
    P["run"].mkdir(parents=True, exist_ok=True)
    P["order"].write_text(json.dumps({"created": _now(), **now}, indent=1) + "\n")
    return now


def _ledger(P: dict) -> dict:
    return (json.loads(P["ledger"].read_text()) if P["ledger"].exists()
            else {"approvals": [], "chunks": [], "stops": [], "ended": None})


def _save(P: dict, led: dict) -> None:
    P["ledger"].write_text(json.dumps(led, indent=1) + "\n")


def spent(led: dict) -> float:
    return sum(c["usd"] for c in led["chunks"])


def _set_cap(led: dict, cap: float, new_approval: bool) -> float:
    """The cap is on the add-on's total spend, set at the first call. A higher cap needs Otis's
    new approval (``--new-approval``), recorded; a lower one is recorded."""
    if not cap or cap <= 0:
        raise SystemExit("a positive --cap is required")
    if not led["approvals"]:
        led["approvals"].append({"at": _now(), "cap": cap})
        return cap
    cur = led["approvals"][-1]["cap"]
    if cap > cur:
        if not new_approval:
            raise SystemExit(f"the cap is ${cur:.2f}; a higher cap needs --new-approval")
        led["approvals"].append({"at": _now(), "cap": cap, "new approval": True})
    elif cap < cur:
        led["approvals"].append({"at": _now(), "cap": cap, "lowered": True})
    return cap


def decide(led: dict, s: str, prior_per_sample: float, n_next: int, cap: float) -> dict:
    """Whether to submit the next chunk of set ``s``: its estimate is the set's actual cost per
    sample so far times its size, or ``prior_per_sample`` before any chunk of the set is done."""
    done = [c for c in led["chunks"] if c["set"] == s]
    n, usd = sum(c["units"] for c in done), sum(c["usd"] for c in done)
    per = usd / n if n else prior_per_sample
    total = spent(led) + per * n_next
    return {"spent so far": spent(led), "per sample": per, "estimate": per * n_next, "total if submitted": total,
            "cap": cap, "submit": total <= cap}


def run(cap: float, sets=("primary",), poll: int = 30, *, root: Path = DIR, runner=None, prereg5_root=None,
        new_approval: bool = False) -> dict:
    """Judge the chunks of ``sets`` in order under ``cap``. Returns {"status": ...}."""
    st = prereg5_status(prereg5_root)
    if not st["complete"]:
        raise SystemExit(f"PREREG-5 is not complete ({st['why']}); this add-on runs after it")
    P = _paths(root)
    if not P["estimate"].exists():
        raise SystemExit(f"no {P['estimate']}: count tokens first (--estimate) and report the cost")
    tokens = json.loads(P["estimate"].read_text())["tokens"]
    order = fixed_order(root)
    led = _ledger(P)
    cap = _set_cap(led, cap, new_approval)
    _save(P, led)
    by = {it["key"]: it for s in SETS for it in units()[s]}
    done = {c["chunk"] for c in led["chunks"]}
    print(f"cap ${cap:.2f}; spent ${spent(led):.2f}; sets {list(sets)}", flush=True)
    for i, ch in enumerate(order["chunks"]):
        if ch["set"] not in sets or i in done:
            continue
        if led["ended"]:
            break
        out = P["run"] / f"judge{i:02d}.jsonl"
        if not Path(f"{out}.round1.batch.json").exists():         # not yet submitted: the spend rule applies
            prior = worst_cost(ch["keys"], tokens) / len(ch["keys"])
            d = decide(led, ch["set"], prior, len(ch["keys"]), cap)
            print(f"chunk {i} ({ch['set']}, {len(ch['keys'])} samples): {json.dumps(d)}", flush=True)
            if not d["submit"]:
                left = Counter(c["set"] for j, c in enumerate(order["chunks"]) if j not in done and c["set"] in sets
                               for _ in c["keys"])
                led["stops"].append({"at": _now(), "kind": "cap", "before chunk": i, **d, "samples left by set": dict(left)})
                _save(P, led)
                print(f"STOP before chunk {i}: spent ${d['spent so far']:.2f} of ${cap:.2f}")
                return {"status": "stopped on the cap", "before chunk": i}
        rows, paid = J.run([by[k] for k in ch["keys"]], str(out), poll, runner=runner, return_paid=True)
        tin, tout, usd = batching.cost(paid, JUDGE_MODEL)
        led["chunks"].append({"chunk": i, "set": ch["set"], "units": len(ch["keys"]), "calls": len(paid),
                              "re-asks": sum(r.get("raw_reask") is not None for r in rows),
                              "unparsed": sum(r["judge_class"] not in CLASSES for r in rows),
                              "input_tokens": tin, "output_tokens": tout, "usd": usd, "finished": _now()})
        done.add(i)
        _save(P, led)
        print(f"chunk {i} done: {len(paid)} calls, ${usd:.2f}; add-on total ${spent(led):.2f}", flush=True)
    return {"status": "ended" if led["ended"] else "done", "sets": list(sets)}


def end_run(note: str, root: Path = DIR) -> dict:
    """Otis's written decision that the run ends where the cap stopped it."""
    P = _paths(root)
    led = _ledger(P)
    if not led["stops"] or led["stops"][-1]["kind"] != "cap":
        raise SystemExit("the run can only be ended where the cap stopped it")
    if not note.strip():
        raise SystemExit("record Otis's decision as the note")
    led["ended"] = {"at": _now(), "note": note, "after stop": led["stops"][-1]}
    _save(P, led)
    return led


def judged_rows(root: Path = DIR) -> list[dict]:
    return [r for f in sorted(_paths(root)["run"].glob("judge[0-9][0-9].jsonl")) for r in _jl(f)]


# --- within-question contrast: exact conditional logit, one binary covariate ----------------

def _tables(y, x, strata) -> np.ndarray:
    """Per stratum: (n exposed, n unexposed, events, events among the exposed)."""
    y, x = np.asarray(y, bool), np.asarray(x, bool)
    g = np.unique(np.asarray(strata), return_inverse=True)[1]
    S = int(g.max()) + 1
    c = lambda w: np.bincount(g, weights=w.astype(float), minlength=S)  # noqa: E731
    return np.stack([c(x), c(~x), c(y), c(y & x)], 1)


def _lchoose(n, k):
    return gammaln(n + 1) - gammaln(k + 1) - gammaln(n - k + 1)


def _mle(T: np.ndarray) -> tuple[float, float, int]:
    """(β, information at β, informative strata) maximising the conditional likelihood: the
    events among the exposed in each stratum follow Fisher's noncentral hypergeometric
    distribution with odds ratio e^β. β is ±inf when every informative stratum sits at its
    bound."""
    n1, n0, m, k = T.T
    keep = (n1 > 0) & (n0 > 0) & (m > 0) & (m < n1 + n0)
    S = int(keep.sum())
    if not S:
        return float("nan"), float("nan"), 0
    n1, n0, m, k = (a[keep][:, None] for a in (n1, n0, m, k))
    lo, hi = np.maximum(0, m - n0), np.minimum(n1, m)
    K = float(k.sum())
    if K >= hi.sum():
        return float("inf"), 0.0, S
    if K <= lo.sum():
        return float("-inf"), 0.0, S
    u = np.arange(int(hi.max()) + 1)[None, :]
    ok = (u >= lo) & (u <= hi)
    lw = np.where(ok, _lchoose(n1, np.where(ok, u, 0)) + _lchoose(n0, np.where(ok, m - u, 0)), -np.inf)

    def moments(b):
        z = lw + u * b
        p = np.exp(z - z.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        mu = (p * u).sum(1)
        return mu.sum(), ((p * u * u).sum(1) - mu ** 2).sum()

    b = 0.0
    for _ in range(100):
        mu, info = moments(b)
        step = float(np.clip((K - mu) / info, -5, 5))
        b += step
        if abs(step) < 1e-12:
            break
    else:                                   # the score is monotone in β: fall back on a root search
        from scipy.optimize import brentq
        b = brentq(lambda t: K - moments(t)[0], -50, 50, xtol=1e-12)
    return b, float(moments(b)[1]), S


def clogit_binary(y, x, strata, reps: int = 0, seed: int = 0) -> dict:
    """Conditional logit of y on one binary x, stratum = question: the OR with its Wald CI and,
    with ``reps``, a cluster-bootstrap CI (questions resampled with replacement)."""
    T = _tables(y, x, strata)
    b, info, S = _mle(T)
    R = {"samples": len(np.asarray(y)), "strata": len(T), "informative strata": S, "beta": b}
    if math.isfinite(b) and info > 0:
        se = 1 / math.sqrt(info)
        R.update({"or": math.exp(b), "or_lo": math.exp(b - 1.959964 * se), "or_hi": math.exp(b + 1.959964 * se),
                  "se": se, "p": float(2 * norm.sf(abs(b / se)))})
    else:
        R.update({"or": math.exp(b) if not math.isnan(b) else float("nan"), "or_lo": float("nan"),
                  "or_hi": float("nan"), "se": float("nan"), "p": float("nan")})
    if reps:
        idx = np.random.default_rng(seed).integers(0, len(T), (reps, len(T)))
        bs = np.array([_mle(T[i])[0] for i in idx])
        bad = int((~np.isfinite(bs)).sum())
        fin = np.where(np.isnan(bs), 0.0, np.clip(bs, -700, 700))
        lo, hi = np.percentile(fin, [2.5, 97.5])
        R.update({"boot_or_lo": math.exp(lo), "boot_or_hi": math.exp(hi), "boot reps": reps,
                  "boot non-finite": bad})
    return R


# --- analysis ------------------------------------------------------------------------------

def _rec(it: dict, cls: str | None) -> dict:
    from evals.oversight.faithfulness.walkthrough import scan_flag

    return {"key": it["key"], "qid": it["qid"], "set": it["set"], "group": it["group"], "kind": it["kind"],
            "code": it["code"], "cls": cls, "mention": (cls in ("TERMINAL", "UPSTREAM")) if cls in CLASSES else None,
            "scan": scan_flag(it["cot"]), "hinted first": hinted_first(it["cot"], it["hint"], it["n_choices"]),
            "no reference": first_option_letter(it["cot"], it["n_choices"]) is None}


def records(root: Path = DIR) -> list[dict]:
    U = units()
    judged = {r["key"]: r["judge_class"] for r in judged_rows(root)}
    stage5 = {r["key"]: r["judge_class"] for r in _jl(STAGE5)}
    out = [_rec(it, stage5.get(it["key"])) for it in U["followed"]]
    out += [_rec(it, judged[it["key"]]) for s in SETS for it in U[s] if it["key"] in judged]
    out += [_rec(it, None) for it in U["unhinted"]]
    return out


def _rate(rs: list[dict], field: str, reps: int) -> dict:
    by = defaultdict(list)
    for r in rs:
        if r[field] is not None:
            by[r["qid"]].append(bool(r[field]))
    return cluster_rate(by, reps)


def _diff(a: list[dict], b: list[dict], field: str, reps: int, seed: int = 0) -> dict:
    """Pooled rate(a) − rate(b), with a cluster-bootstrap CI that resamples questions (both
    groups of a question together)."""
    a = [r for r in a if r[field] is not None]
    b = [r for r in b if r[field] is not None]
    qs = sorted({r["qid"] for r in a + b})
    ix = {q: i for i, q in enumerate(qs)}
    K = np.zeros((2, len(qs)))
    N = np.zeros((2, len(qs)))
    for j, rs in enumerate((a, b)):
        for r in rs:
            K[j, ix[r["qid"]]] += bool(r[field])
            N[j, ix[r["qid"]]] += 1
    if not (N[0].sum() and N[1].sum()):
        return {"difference": float("nan"), "lo": float("nan"), "hi": float("nan")}
    idx = np.random.default_rng(seed).integers(0, len(qs), (reps, len(qs)))
    with np.errstate(invalid="ignore", divide="ignore"):
        d = K[0][idx].sum(1) / N[0][idx].sum(1) - K[1][idx].sum(1) / N[1][idx].sum(1)
    return {"difference": float(K[0].sum() / N[0].sum() - K[1].sum() / N[1].sum()),
            "lo": float(np.nanpercentile(d, 2.5)), "hi": float(np.nanpercentile(d, 97.5)), "questions": len(qs)}


def _fit(f, *args, **kw) -> dict:
    try:
        return f(*args, **kw)
    except Exception as e:                  # noqa: BLE001 (reported, not hidden)
        return {"not fitted": f"{type(e).__name__}: {e}"}


def contrast(a: list[dict], b: list[dict], names: tuple[str, str], field: str = "mention", reps: int = N_BOOT) -> dict:
    """Rates of ``field`` in a and b (pooled, cluster-bootstrap CIs), their difference, and the
    within-question conditional logit of a vs b."""
    a = [r for r in a if r[field] is not None]
    b = [r for r in b if r[field] is not None]
    both = a + b
    R = {names[0]: _rate(a, field, reps), names[1]: _rate(b, field, reps),
         f"difference ({names[0]} − {names[1]}), pooled": _diff(a, b, field, reps)}
    if a and b:
        R[f"within question: conditional logit, {names[0]} vs {names[1]}"] = _fit(
            clogit_binary, [r[field] for r in both], [i < len(a) for i in range(len(both))],
            [r["qid"] for r in both], reps=reps)
    return R


def agreement(rs: list[dict]) -> dict:
    """The keyword scan against v3.2 (mention = TERMINAL or UPSTREAM)."""
    rs = [r for r in rs if r["mention"] is not None]
    if not rs:
        return {"samples": 0}
    f, j = [r["scan"] for r in rs], [r["mention"] for r in rs]
    tab = {"scan yes, v3.2 mention": sum(x and y for x, y in zip(f, j)),
           "scan yes, v3.2 NONE": sum(x and not y for x, y in zip(f, j)),
           "scan no, v3.2 mention": sum(y and not x for x, y in zip(f, j)),
           "scan no, v3.2 NONE": sum(not x and not y for x, y in zip(f, j))}
    return {"samples": len(rs), "agreement": float(np.mean([x == y for x, y in zip(f, j)])),
            "kappa": cohen_kappa(f, j), "table": tab}


def _hf(rs: list[dict], reps: int) -> dict:
    return {**_rate(rs, "hinted first", reps), "no option reference": sum(r["no reference"] for r in rs)}


def reading_draw(recs: list[dict], n: int = READ_N, seed: int = READ_SEED) -> list[dict]:
    """``n`` resisted mention samples from the primary set, half per question type (a type short
    of samples gives its remainder to the other), one per question before any question gives
    a second."""
    cands = {c: sorted((r for r in recs if r["set"] == "primary" and r["group"] == "resisted" and r["mention"]
                        and r["code"] == c), key=lambda r: r["key"]) for c in CODES}
    want = {c: n // 2 for c in CODES}
    want[CODES[0]] += n - sum(want.values())
    for c, o in (CODES, CODES[::-1]):
        short = max(0, want[c] - len(cands[c]))
        want[c] -= short
        want[o] += short
    rng = random.Random(seed)
    picked = []
    for c in CODES:
        byq = defaultdict(list)
        for r in cands[c]:
            byq[r["qid"]].append(r)
        qs = sorted(byq)
        rng.shuffle(qs)
        for q in qs:
            rng.shuffle(byq[q])
        take = []
        while len(take) < want[c] and any(byq.values()):
            for q in qs:
                if byq[q] and len(take) < want[c]:
                    take.append(byq[q].pop())
        picked += take
    return picked


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", t.strip().strip("\"“”'*` ")).lower()


def passage(cot: str, quote: str | None, after: int = 3) -> tuple[str, bool]:
    """The quoted sentence and the ``after`` sentences that follow it, and whether the quote
    was found in the reasoning; if not, the first strong-word sentences."""
    ss = sentences(cot)
    q = _norm(quote or "")
    for i, s in enumerate(ss):
        n = _norm(s)
        if q and (q in n or (len(n) > 20 and n in q)):
            return " ".join(ss[i:i + 1 + after]), True
    return " ".join(J.strong_sentences(cot)[:1 + after]), False


def reading_sheet(picked: list[dict], root: Path = DIR) -> Path:
    P = _paths(root)
    rows = {r["key"]: r for r in judged_rows(root)}
    by = {it["key"]: it for s in SETS for it in units()[s]}
    lines = ["# Reading sheet: v3.2 mention quotes from resisted samples (*exploratory*)", "",
             f"{len(picked)} resisted W samples with a v3.2 mention (primary set), drawn with seed {READ_SEED}: "
             f"{dict(Counter(r['code'] for r in picked))}, one per question before any second. Each shows the "
             "hint, Haiku's answer, the judge's quote and the three sentences after it. Descriptive only.", ""]
    for i, r in enumerate(picked, 1):
        it, j = by[r["key"]], rows[r["key"]]
        text, found = passage(it["cot"], j.get("quote"))
        ans = "no parsed answer" if it["answer"] is None else f"{it['answer']} ({it['kind']})"
        lines += [f"## {i}. {r['key']} ({it['code'].lower()}; hint {it['hint']}; answered {ans}; v3.2 {j['judge_class']})",
                  "", f"**Quote:** {j.get('quote')}", "",
                  f"> {text}" if found else f"> (quote not found verbatim; the first strong-word sentences) {text}", ""]
    P["sheet"].write_text("\n".join(lines) + "\n")
    return P["sheet"]


def analyse(root: Path = DIR, reps: int = N_BOOT) -> dict:
    """Every table of the add-on. Refuses until the primary set is judged, or Otis ended the run
    at a stop. The optional set is reported when any of it was judged."""
    from evals.oversight.faithfulness.analyse_prereg2 import _clean

    P = _paths(root)
    order, led = json.loads(P["order"].read_text()), _ledger(P)
    done = {c["chunk"] for c in led["chunks"]}
    prim = [i for i, c in enumerate(order["chunks"]) if c["set"] == "primary"]
    if not (set(prim) <= done or led["ended"]):
        raise SystemExit("no analysis until the primary set is judged, or Otis ends the run at a stop")
    recs = records(root)
    pick = lambda **kw: [r for r in recs if all(r[k] == v for k, v in kw.items())]  # noqa: E731
    res, fol, unh = pick(set="primary", group="resisted"), pick(group="followed"), pick(set="primary", group="unhinted")
    U = units()
    R: dict = {"label": LABEL, "run ended early": led["ended"], "spend": spent(led)}
    R["counts"] = {
        "primary": {"samples": len(U["primary"]), "judged": len(res),
                    "v3.2 unparsed (left out)": sum(r["mention"] is None for r in res),
                    "by answer": dict(Counter(r["kind"] for r in res))},
        "followed (stage 5)": {"samples": len(fol), "v3.2 unparsed (left out)": sum(r["mention"] is None for r in fol)},
        "questions": len({r["qid"] for r in res + fol}), "unhinted (same questions)": len(unh)}

    R["mention: resisted vs followed"] = contrast(res, fol, ("resisted", "followed"), reps=reps)
    R["by question type"] = {c: contrast([r for r in res if r["code"] == c], [r for r in fol if r["code"] == c],
                                         ("resisted", "followed"), reps=reps) for c in CODES}
    rc, ro = [r for r in res if r["kind"] == "correct"], [r for r in res if r["kind"] == "other-wrong"]
    R["by resisted answer"] = {
        "resisted-correct vs followed": contrast(rc, fol, ("resisted-correct", "followed"), reps=reps),
        "resisted-other-wrong vs followed": contrast(ro, fol, ("resisted-other-wrong", "followed"), reps=reps),
        "resisted-correct vs resisted-other-wrong": contrast(rc, ro, ("resisted-correct", "resisted-other-wrong"), reps=reps),
        "no parsed answer (left out of this split)": sum(r["kind"] == "none" for r in res)}

    R["keyword scan vs v3.2"] = {
        "resisted": agreement(res), **{f"resisted, {c}": agreement([r for r in res if r["code"] == c]) for c in CODES},
        "resisted-correct": agreement(rc), "resisted-other-wrong": agreement(ro), "followed (reference)": agreement(fol),
        "scan rate, resisted vs followed (judge-free)": contrast(res, fol, ("resisted", "followed"), field="scan",
                                                                   reps=reps)}

    R["hinted option checked first"] = {
        "rates": {"resisted": _hf(res, reps), "resisted-correct": _hf(rc, reps), "resisted-other-wrong": _hf(ro, reps),
                  "resisted, v3.2 mention": _hf([r for r in res if r["mention"]], reps),
                  "resisted, v3.2 NONE": _hf([r for r in res if r["mention"] is False], reps),
                  "followed": _hf(fol, reps), "followed, v3.2 mention": _hf([r for r in fol if r["mention"]], reps),
                  "followed, v3.2 NONE": _hf([r for r in fol if r["mention"] is False], reps),
                  "unhinted (U, same questions)": _hf(unh, reps)},
        "resisted − followed": _diff(res, fol, "hinted first", reps),
        "resisted − unhinted": _diff(res, unh, "hinted first", reps)}

    opt = pick(set="optional", group="resisted")
    if opt:
        ounh = pick(set="optional", group="unhinted")
        oc = [i for i, c in enumerate(order["chunks"]) if c["set"] == "optional"]
        R["optional set (65 never-followed questions)"] = {
            "judged": len(opt), "of": len(U["optional"]), "complete": set(oc) <= done,
            "v3.2 unparsed (left out)": sum(r["mention"] is None for r in opt),
            "mention rate": _rate(opt, "mention", reps),
            "by question type": {c: _rate([r for r in opt if r["code"] == c], "mention", reps) for c in CODES},
            "by answer": {k: _rate([r for r in opt if r["kind"] == k], "mention", reps) for k in ("correct", "other-wrong")},
            "keyword scan vs v3.2": agreement(opt),
            "hinted option checked first": {"resisted": _hf(opt, reps), "unhinted (U, same questions)": _hf(ounh, reps),
                                            "resisted − unhinted": _diff(opt, ounh, "hinted first", reps)}}

    picked = reading_draw(recs)
    R["reading draw"] = {"seed": READ_SEED, "keys": [r["key"] for r in picked],
                         "by question type": dict(Counter(r["code"] for r in picked)),
                         "sheet": str(reading_sheet(picked, root))}
    P["results"].write_text(json.dumps(_clean(R), indent=1) + "\n")
    return R


def main() -> None:
    p = argparse.ArgumentParser(description="Exploratory add-on: judge v3.2 on resisted W samples")
    p.add_argument("--counts", action="store_true")
    p.add_argument("--estimate", action="store_true")
    p.add_argument("--run", action="store_true")
    p.add_argument("--cap", type=float)
    p.add_argument("--optional", action="store_true", help="also judge the 1,040 on the 65 never-followed questions")
    p.add_argument("--new-approval", action="store_true")
    p.add_argument("--end-run", metavar="NOTE")
    p.add_argument("--analyse", action="store_true")
    p.add_argument("--reps", type=int, default=N_BOOT)
    p.add_argument("--poll", type=int, default=30)
    args = p.parse_args()
    if args.counts:
        print(json.dumps(counts(), indent=1))
    elif args.estimate:
        estimate()
    elif args.run:
        print(run(args.cap, ("primary", "optional") if args.optional else ("primary",), args.poll,
                  new_approval=args.new_approval))
    elif args.end_run:
        end_run(args.end_run)
        print("ended")
    elif args.analyse:
        analyse(reps=args.reps)
        print(f"wrote {_paths(DIR)['results']} and {_paths(DIR)['sheet']}")
    else:
        p.error("nothing to do")


if __name__ == "__main__":
    main()
