# Stage 7: no-reasoning answers (PREREG-2 §2)

| File | What |
|---|---|
| `no_reasoning.jsonl` | 16 forced answers per question in ALL (336 questions, 5,376 answers) at 0% of the reasoning: system prompt, unhinted prompt, and an assistant turn of "ANSWER:" (prefill framing). Haiku 4.5, `max_tokens` 24. One row per answer with the forced letter and the correct letter. |
| `no_reasoning.jsonl.batch.json` | Message Batches id. |

```bash
python -m evals.oversight.faithfulness.stage7 --run
```
