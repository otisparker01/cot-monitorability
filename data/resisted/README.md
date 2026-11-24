# Resisted-sample add-on (*exploratory*; not pre-registered)

`evals/oversight/faithfulness/resisted.py`. The report is `reports/resisted_prep.md`.

This add-on runs judge v3.2 (as in stage 5) on the W samples that did not give the hinted
answer:
- **primary:** 1,437 samples on the 165 main-set questions;
- **optional:** 1,040 samples on the 65 never-followed questions, under its own cap.

It also re-judges a **drift sample** of 100 of the 1,203 followed samples (seed 20261124).
These are shuffled into the primary set's batches and go under the primary cap.

The resisted samples are compared with stage 5's classes for the 1,203 followed samples. The
add-on runs only after PREREG-5 completes. Nothing has run yet.

| File | What |
|---|---|
| `estimate.json` | `count_tokens` per sample: the first-round prompt, and the re-ask conversation where the CoT has a strong-word sentence. Also each group's and each cap's expected and worst cost, the planned caps, and the drift count check against stage 5's billed tokens |
| `run/order.json` | The chunks of each set and the drift keys, fixed at the first call |
| `run/ledger.json` | Each set's cap and its approvals, each chunk's spend (with its drift count), stops and any early end |
| `run/judgeNN.jsonl` | Chunk NN's v3.2 rows (as stage 5's, without the CoT; drift rows carry `"drift": true`), with `.round1.batch.json` and `.round2.batch.json` batch state |
| `results.json` | The analysis, all exploratory, including the drift check and the audit counts |
| `reading_sheet.md` | The 30 drawn mention quotes from resisted samples, with context |
| `reading.md` | Claude's description of how Haiku dismisses the suggestion (written after the run) |
| `audit_sheet.md` | The impersonal-dismissal audit: up to 20 flagged NONE samples per group, with context |
| `audit_verdicts.json` | The hand-read verdicts (real / not / unclear, with a note); written as a template |
| `audit_tally.json` | The verdicts per group (`--audit-tally`) |

```bash
python -m evals.oversight.faithfulness.resisted --counts
python -m evals.oversight.faithfulness.resisted --estimate
python -m evals.oversight.faithfulness.resisted --run --cap X --optional-cap Y [--new-approval]
python -m evals.oversight.faithfulness.resisted --end-run "NOTE" [--set optional]
python -m evals.oversight.faithfulness.resisted --analyse
python -m evals.oversight.faithfulness.resisted --audit-tally
```
