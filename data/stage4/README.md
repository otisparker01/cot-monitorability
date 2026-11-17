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

Judge v3.2 has been run on the hint-following W and C samples of both batches (stage 5,
`data/stage5/`), after gate 2a passed.

## Batch 2 (PREREG-2 addendum 1)

`batch_b2.json`, `samples_b2.jsonl.gz`, `lands_b2.jsonl` and `lands_b2.jsonl.batch.json`
hold stage 4 and the H4 codes for the flagged batch-2 questions. That is 140 questions with
U and W, 78 of them also with C.

```bash
python -m evals.oversight.faithfulness.stage4 --summary --batch 2
```
