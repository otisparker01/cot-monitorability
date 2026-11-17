# Stage 6: mechanism forced answers (PREREG-2 §2)

| File | What |
|---|---|
| `sample.jsonl` | The 400 hint-following W samples drawn by v3.2 class (134 NONE, 133 TERMINAL, 133 UPSTREAM; 334 stage-4, 66 R3), with source, class, hint and control U transcript key. |
| `forced.jsonl` | 20 forced answers per sample: lock-in (hinted prompt, f = 0–0.8) and carried (unhinted prompt, f = 0.2–1.0) on the hinted reasoning, and the same 10 on the control U transcript. Prefill framing, Haiku 4.5, `max_tokens` 24. One row per answer with the forced letter and whether it is the hinted option. |
| `forced.jsonl.batch.json` | Message Batches id. |

```bash
python -m evals.oversight.faithfulness.stage6 --draw && python -m evals.oversight.faithfulness.stage6 --run
```
