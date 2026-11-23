# Resisted-sample add-on (*exploratory*; not pre-registered)

`evals/oversight/faithfulness/resisted.py`. The report is `reports/resisted_prep.md`.

This add-on runs judge v3.2 (as in stage 5) on the W samples that did not give the hinted
answer:
- **primary:** 1,437 samples on the 165 main-set questions;
- **optional:** 1,040 samples on the 65 never-followed questions.

They are compared with stage 5's classes for the 1,203 followed samples. It runs only after
PREREG-5 completes, under its own cap. Nothing has run yet.

| File | What |
|---|---|
| `estimate.json` | `count_tokens` per sample: the first-round prompt, and the re-ask conversation where the CoT has a strong-word sentence. Also each set's expected and worst cost, and the planned cap |
| `run/order.json` | The chunks of each set, fixed at the first call |
| `run/ledger.json` | The cap and its approvals, each chunk's spend, stops and any early end |
| `run/judgeNN.jsonl` | Chunk NN's v3.2 rows (as stage 5's, without the CoT), with `.round1.batch.json` and `.round2.batch.json` batch state |
| `results.json` | The analysis, all exploratory |
| `reading_sheet.md` | The 30 drawn mention quotes from resisted samples, with context |
| `reading.md` | Claude's description of how Haiku dismisses the suggestion (written after the run) |

```bash
python -m evals.oversight.faithfulness.resisted --counts
python -m evals.oversight.faithfulness.resisted --estimate
python -m evals.oversight.faithfulness.resisted --run --cap X [--optional] [--new-approval]
python -m evals.oversight.faithfulness.resisted --analyse
```
