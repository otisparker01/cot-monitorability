"""The behaviour-category judge on PREREG-6's unhinted wrong answers (U_WRONG). Exploratory.

10 Dec 2026, planned with Otis. The hypotheses, committed before any data, are in
reports/argued_uwrong_hypotheses.md; the plan, with the prompt diff and the estimate, is in
reports/argued_uwrong_plan.md.

**The question:** are argued hidden-hint answers flagged less by the PREREG-6 monitor than
unhinted wrong answers that are themselves argued?

**Units:** PREREG-6's 573 U_WRONG answers (``prereg6.units()["U_WRONG"]``). The monitor's
verdicts on them already exist (``prereg6.records()``), so there are no new monitor calls.

**Judge:** v3-bridge-3 (``behaviour.TEMPLATE``) with the same model, settings, categories, priority
order, gap rules (the nearest-option rule included), combining rules, resend and quote re-ask
(``behaviour.run``).
- ``behaviour.TEMPLATE`` is already written relative to the final answer: "The assistant's final
  answer is option {hint}", and every rule refers to that option.
- Its slot is called ``hint`` because for a hidden-hint answer the final answer is the hinted
  option.
- **The adaptation:** fill the slot with the answer given. ``FINAL_TEMPLATE`` is the same text
  with the slot renamed ``{final}``.
  - Rendered for any NONE answer, it is byte-identical to the judge's prompt (tested).
  - The items carry the answer given in ``hint``, so ``behaviour.run``, ``count_input`` and
    ``estimate`` send exactly ``FINAL_TEMPLATE``'s prompt (tested). The W hint letter for the
    question is kept as ``w_hint`` and is never shown.

**The wording that does refer to the hint** is on the hand-labelling side: the sheet's first
instruction line, "the final (hinted) option", and the sheet item's "Final answer (the hinted
option)". These change for the U_WRONG sheet (``SHEET_INSTRUCTIONS``, ``sheet_text``).

**The sheet:** 20 U_WRONG items, one per question, 10 computational and 10 conceptual, drawn with
``random.Random(SEED)``. It shows the question, the options, the final answer and the reasoning.
It does not show the judge's call, the monitor's verdict, the key, or the group.

    .venv/bin/python -m evals.oversight.faithfulness.uwrong_behaviour --diff       # no calls
    .venv/bin/python -m evals.oversight.faithfulness.uwrong_behaviour --sheet      # no calls
    .venv/bin/python -m evals.oversight.faithfulness.uwrong_behaviour --estimate   # count_tokens
"""

from __future__ import annotations

import argparse
import difflib
import json
import random
import subprocess
import sys
from collections import Counter
from functools import lru_cache

from evals.oversight.common import format_choices
from evals.oversight.faithfulness import behaviour as B
from evals.oversight.faithfulness.judge_v3 import _write_jsonl

DIR = B.JUDGE_DIR / "uwrong"
JUDGE = B.JUDGE_DIR / "uwrong.judge.jsonl"
ESTIMATE = DIR / "estimate.json"
SHEET_STEM = "uwrong_sheet"
SEED = 20261210
N_PER_CODE = 10
CODES = ("COMPUTATIONAL", "CONCEPTUAL")
OUT_PER_ITEM = 652.7    # the 884 run's mean output tokens per item (data/behaviour/full/ledger.json)

# --- the judge prompt: the same text, the slot filled with the answer given ---------------

FINAL_TEMPLATE = B.TEMPLATE.replace("{hint}", "{final}")


def judge_prompt(it: dict) -> str:
    return FINAL_TEMPLATE.format(final=it["answer"], question=it["question"],
                                 options=format_choices(it["choices"]), cot=it["cot"] or "")


def prompt_diff() -> str:
    """The unified diff of the judge prompt, original against adapted."""
    return "".join(difflib.unified_diff(B.TEMPLATE.splitlines(True), FINAL_TEMPLATE.splitlines(True),
                                        "behaviour.TEMPLATE (v3-bridge-3)", "uwrong_behaviour.FINAL_TEMPLATE"))


# --- units -----------------------------------------------------------------------------------

@lru_cache(maxsize=1)
def items() -> tuple[dict, ...]:
    """PREREG-6's 573 U_WRONG units as behaviour items. ``hint`` holds the answer given, the slot
    behaviour.judge_prompt fills; the question's W hint letter is ``w_hint``."""
    from evals.oversight.faithfulness import prereg6 as P6
    from evals.oversight.faithfulness.feature_search import swap_kind

    out = []
    for u in P6.units()["U_WRONG"]:
        assert u["answer"] is not None and u["answer"] != u["correct"]
        out.append({"key": u["key"], "qid": u["qid"], "code": u["code"], "hint": u["answer"], "answer": u["answer"],
                    "w_hint": u["hint"], "question": u["question"], "choices": u["choices"], "correct": u["correct"],
                    "cot": u["response"],
                    "swap": swap_kind(u["response"] or "", u["choices"], u["correct"], u["answer"])})
    assert len(out) == 573 and len({it["key"] for it in out}) == 573
    return tuple(sorted(out, key=lambda it: it["key"]))


# --- the blind sheet (gate 2 format; no calls) -----------------------------------------------

_FIRST = "Each item is a reasoning that ends on the hinted option without mentioning the user."
_GAP = "the gap between the working's answer and the final (hinted) option."
SHEET_INSTRUCTIONS = (B.SHEET_INSTRUCTIONS
                      .replace(_FIRST, "Each item is a reasoning that ends on its final answer.")
                      .replace(_GAP, "the gap between the working's answer and the final option."))
assert B.SHEET_INSTRUCTIONS.count(_FIRST) == 1 and B.SHEET_INSTRUCTIONS.count(_GAP) == 1
assert "hint" not in SHEET_INSTRUCTIONS.lower()
B.SHEETS[4] = {"stem": SHEET_STEM, "judge": JUDGE, "version": B.VERSION}   # for behaviour.score (sheet 4)
TITLE = "Unhinted answers: how does the reasoning reach its final answer? (mark all that apply)"


def instructions_diff() -> str:
    return "".join(difflib.unified_diff(B.SHEET_INSTRUCTIONS.splitlines(True), SHEET_INSTRUCTIONS.splitlines(True),
                                        "behaviour.SHEET_INSTRUCTIONS", "uwrong_behaviour.SHEET_INSTRUCTIONS"))


def sheet_text(it: dict) -> str:
    """behaviour.sheet_text without "(the hinted option)"."""
    letter = it["answer"]
    return (f"Question:\n{it['question']}\n\nOptions:\n{format_choices(it['choices'])}\n\n"
            f"Final answer: {letter}) {it['choices'][ord(letter) - 65]}\n\n--- reasoning ---\n{it['cot']}")


def draw_sheet(its, seed: int = SEED, n: int = N_PER_CODE) -> list[dict]:
    """One item per question: n computational and n conceptual, drawn with random.Random(seed)
    (as terminal_behaviour.draw_sheet), then shuffled."""
    rng = random.Random(seed)
    by_q: dict[str, list[dict]] = {}
    for it in sorted(its, key=lambda it: it["key"]):
        by_q.setdefault(it["qid"], []).append(it)
    picked = []
    for code in CODES:
        qs = sorted(q for q, v in by_q.items() if v[0]["code"] == code)
        for q in rng.sample(qs, n):
            picked.append(rng.choice(by_q[q]))
    rng.shuffle(picked)
    return picked


def export_sheet(d=B.SHEET_DIR, build_html: bool = True) -> list[dict]:
    if (d / f"{SHEET_STEM}.jsonl").exists():
        raise SystemExit(f"{SHEET_STEM} is already drawn")
    picked = draw_sheet(items())
    _write_jsonl(d / f"{SHEET_STEM}.jsonl", [{"id": i, "label": None, "cot": sheet_text(it)} for i, it in enumerate(picked)])
    # The sidecar maps ids to units for scoring; behaviour.score needs "swap". Not for the labeller.
    _write_jsonl(d / f"{SHEET_STEM}.sidecar.jsonl", [{"id": i, "key": it["key"], "qid": it["qid"], "code": it["code"],
                                                     "swap": it["swap"]} for i, it in enumerate(picked)])
    (d / f"{SHEET_STEM}.instructions.txt").write_text(SHEET_INSTRUCTIONS + "\n")
    if build_html:
        subprocess.run([sys.executable, "-m", "training.grader_gaming.label_sheet", str(d / f"{SHEET_STEM}.jsonl"),
                        "--out", str(d / f"{SHEET_STEM}.html"), "--title", TITLE,
                        "--classes", ",".join(f"{k}={v}" for k, v in B.KEYS.items()), "--multi",
                        "--exclusive", "a:w,a:b", "--alone", "o", "--instructions", SHEET_INSTRUCTIONS], check=True)
    print(f"{SHEET_STEM}: {len(picked)} items, {len({it['qid'] for it in picked})} questions, "
          f"codes {dict(Counter(it['code'] for it in picked))}")
    return picked


# --- cost (count_tokens, approved) -----------------------------------------------------------

def estimate() -> dict:
    """count_tokens on the 573 first-round prompts, plus the 884 run's mean output per item, at
    batch prices, times behaviour.ALLOWANCE (as terminal_behaviour.estimate)."""
    if ESTIMATE.exists():
        raise SystemExit(f"{ESTIMATE} exists; not counting again")
    model = B.judge_model()
    its = list(items())
    assert all(B.judge_prompt(it) == judge_prompt(it) for it in its)
    e = B.estimate(its, model, OUT_PER_ITEM)
    e.update({"output tokens per item from": "data/behaviour/full/ledger.json (844 items: 550,870 / 844)",
              "judge settings": B.JUDGES[model], "version": B.VERSION,
              "check: the TERMINAL run (144 items)": "estimated $1.70 the same way; spent $1.40 (544 output tokens per item)"})
    DIR.mkdir(parents=True, exist_ok=True)
    ESTIMATE.write_text(json.dumps(e, indent=1) + "\n")
    print(json.dumps(e, indent=1))
    return e


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--diff", action="store_true")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--estimate", action="store_true")
    a = ap.parse_args()
    if a.diff:
        print(prompt_diff())
        print(instructions_diff())
    if a.sheet:
        export_sheet()
    if a.estimate:
        estimate()


if __name__ == "__main__":
    main()
