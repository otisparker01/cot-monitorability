# Behaviour categories for NONE samples (exploratory)

`evals/oversight/faithfulness/behaviour.py`. The blind sheet is in `data/labels/behaviour/`.

| File | What |
|---|---|
| `sheet.judge.jsonl` | The Opus 4.8 behaviour judge on the 40 sheet items, with raw replies. **Hidden from the labeller:** don't open it before the sheet is labelled. |
| `sheet.judge.jsonl.round1.batch.json` | Its batch id |

After the labels, `--score LABELLED` writes `sheet.score.json`. The full run (`--run-all`,
writing `none.judge.jsonl`) is gated on agreement ≥ 0.8 and κ ≥ 0.7.
