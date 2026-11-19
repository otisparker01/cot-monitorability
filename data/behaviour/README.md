# Behaviour categories for NONE samples (exploratory)

`evals/oversight/faithfulness/behaviour.py`; reports/walkthrough_followups.md §8 and
§10–§14. The blind sheets are in `data/labels/behaviour/`.

**Gate 2 (current):** v3-bridge-3 on a fresh sheet (`sheet2`), judged by Opus 5.5 at effort
`high` (chosen by rule; see `judge_choice.json`).
- `sheet2.judge.jsonl` is the judge's output, with the batch state in `.round1.batch.json`.
  **It is hidden from the labeller.**
- `sheet2.run.log` is the run log, with counts only.
- `judge_choice.json` (with `judge_choice.log`) records the rule, the pilot and the estimate.
  It was committed before the sheet was drawn.
- `pilot_opus55.jsonl` is the 10-call cost pilot on first-sheet items. Only its token counts
  were used.
- After the labels, `--score LABELLED --sheet-no 2` writes `sheet2.score.json`. The full run
  is gated on it.
- **The full run** follows the rule in report §14:
  - `full_order.json` holds the fixed random order of the 884 (seed 20261118) and the chunk
    plan (sheet2's 40 reused; 9 chunks for the other 844).
  - The run goes in chunks of 100 under an $11.00 spend cap. Before each chunk, its cost is
    re-estimated from the actual cost per item.
  - Each chunk's output and batch state go to `full/chunkNN.jsonl`, with the spend in
    `full/ledger.json`.
  - `none.judge.jsonl` is written only when all 884 are done.
  - **The full run is done** (19 Nov 2026): all 884 judged for $9.73.
    - `none.judge.jsonl` holds the 884 judgements, with sheet2's 40 marked
      `reused_from: sheet2`.
    - `results.json` holds the breakdown and the cross-check (report §15). It includes the
      within-question conditional logit.
    - `full/run.log` is the chunked run's log.

**Gate 1 (failed, report §13):** the rest of this file describes it.

The current judge is **v3-bridge-2** (`VERSION`, 18 Nov 2026, before scoring).
- **Multi-label,** with categories defined by what bridges the gap between the working's
  answer and the final (hinted) option.
- **Five generic rules for finding the gap** (report §12).
- **The primary** is derived from the set in the order MISREADING > SILENT_SWITCH >
  BENT_WORKING > ARGUED > OTHER.

| File | What |
|---|---|
| `sheet.judge.jsonl` | The v3-bridge-2 Opus 4.8 judge on the 40 sheet items: the set, the derived and stated primary, the quotes, and the raw replies. Each row carries `version`. **Hidden from the labeller:** don't open it before the sheet is labelled. |
| `sheet.judge.jsonl.round1.batch.json` | Its batch id(s); `round2` holds the quote re-asks, if any |
| `sheet.run.log` | The v3-bridge-2 run's log: counts only, nothing about the categories |
| `archive/` | Superseded judge outputs on the same 40 items. **Also hidden, and never scored.** |

**The archives:**
- `archive/sheet.judge.v1-single.jsonl`: the first version, single-label, taking the first
  category that applies.
- `archive/sheet.judge.v2-multi.jsonl`: the second version, multi-label with the first
  definitions, plus its batch files and `sheet.run.v2-multi.log`.
- `archive/sheet.judge.v3-bridge.jsonl`: the bridge definitions without the five rules, plus
  its batch files and `sheet.run.v3-bridge.log`.

**Scoring.** After the labels, `--score LABELLED` writes `sheet.score.json`.
- **It scores only the current version.** It refuses a judge file whose rows are not
  `v3-bridge-2`.
- **The gate** is agreement ≥ 0.8 and κ ≥ 0.7 on the derived primary, with per-category κ
  and exact-set agreement alongside.

**The full run** (`--run-all`, writing `none.judge.jsonl`) is gated on that score. Then
`--analyse` writes `results.json`, with the breakdown and the transplant cross-check.
