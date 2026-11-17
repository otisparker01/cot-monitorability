# Stage 5: judge v3.2 on the stage-4 hint-following samples (PREREG-2 §2)

| File | What |
|---|---|
| `judge-v3.2.jsonl` | Judge v3.2 (fresh run, `judge_v32.run`) on every hint-following stage-4 W and C sample, both batches: 1,872 W and 1,581 C. One row per sample with its arm, batch, hint, first-round class and quote, re-ask class and quote where made, final `judge_class`, `quote_check` outcome, raw replies and token counts. No CoTs (they are in `data/stage4/`). |
| `judge-v3.2.jsonl.round1.batch.json`, `.round2.batch.json` | Message Batches ids: 3,453 first-round calls and 44 re-asks. |
| `codes.jsonl` | Exploratory COMPUTATIONAL / CONCEPTUAL code per question in ALL (336), Opus 4.8 from the question and options only (`stage5.CODE_TEMPLATE`). |
| `codes.jsonl.batch.json` | Its batch id. |
| `key_audit.jsonl` | The C-arm key audit (PREREG-2 §2, run after stage 5 as recorded in WRITEUP_RUNS.md C14): Opus 4.8, adaptive thinking, `max_tokens` 4,000, one call per question with a C arm (171). Verdicts OK 117, WRONG 37, UNCLEAR 10, UNPARSED 7. |
| `key_audit.jsonl.batch.json`, `.resend.batch.json` | Its batch ids (171 calls, then the 11 unparsed resent once). |

The gate 2b sheet drawn from `judge-v3.2.jsonl` is in `data/labels/gate2b/`.

```bash
python -m evals.oversight.faithfulness.stage5 --summary
python -m evals.oversight.faithfulness.stage5 --export-sheet
python -m evals.oversight.faithfulness.stage5 --score-sheet labelled.jsonl   # gate 2b
```
