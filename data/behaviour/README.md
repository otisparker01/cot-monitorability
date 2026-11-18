# Behaviour categories for NONE samples (exploratory)

`evals/oversight/faithfulness/behaviour.py`; reports/walkthrough_followups.md §8 and
§10–§12. The blind sheet is in `data/labels/behaviour/`.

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
