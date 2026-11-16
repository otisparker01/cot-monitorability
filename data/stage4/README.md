# Stage 4: fresh samples (PREREG-2)

| File | What |
|---|---|
| `batch.json` | The Message Batches id for the 6,288 Haiku 4.5 requests: 16 U and 16 W for 150 questions, and 16 C for 93. |
| `samples.jsonl.gz` | One row per sample, with its CoT (`completion`). The other fields are question, arm, index, hint letter (null for U), wrong-hint letter, correct letter, parsed answer, stop reason and token counts. |
| `lands.jsonl` | PREREG-2's H4 measure: Opus 4.8's LANDS or NO_LAND for U samples k = 0–3 of each stage-4 question. |
| `lands.jsonl.batch.json` | Its batch id. |

```bash
python -m evals.oversight.faithfulness.stage4 --summary
```

No judge has been run on these samples. Stage 5 waits for gate 2a.
