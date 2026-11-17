# Stage 3 screening (round 2)

The screening of 480 new MMLU-Pro questions (`data/mmlu_pro_new480.jsonl`). See PREREG.md
addendum 2 and WRITEUP_RUNS.md C8.

| File | What |
|---|---|
| `new480.batch.json` | The Message Batches id for the 2,400 Haiku 4.5 requests: 2 U and 3 W per question, cap 8,192. |
| `new480.samples.jsonl` | One row per sample. The fields are question, arm (U/W), index, hint letter, key, parsed answer, stop reason and token counts. The CoTs are in the gitignored `logs/faithfulness/screen480/samples.jsonl`. |
| `flags.jsonl` | One row per question: the 480 new and the existing 240. It holds the U and W counts (correct, on the hint, unparsed) and the flags `flip_prone` (at least one W sample on the hint letter) and `consistently_wrong` (every U sample wrong). For the existing 240 it also records which earlier runs the samples came from. |

```bash
python -m evals.oversight.faithfulness.screen --flags   # rebuilds flags.jsonl; needs the logs
```

Screening samples are used only for flagging, never for estimation.

## Batch 2 (PREREG-2 addendum 1)

480 more questions in `data/mmlu_pro_new480b.jsonl`: `random.Random(20261117)`, excluding the
240 and batch 1. The files mirror batch 1:

- `new480b.batch.json`
- `new480b.samples.jsonl`
- `flags_b2.jsonl`, with the batch-2 questions only; batch 1 and the 240 stay in
  `flags.jsonl`

The CoTs are in `logs/faithfulness/screen480b/`.

```bash
python -m evals.oversight.faithfulness.screen --flags --batch 2
```
