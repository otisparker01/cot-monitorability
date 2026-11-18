# PREREG-4: within-question class comparison at 80%

`evals/oversight/faithfulness/prereg4.py`; the plan is `PREREG-4.md`.

| File | What |
|---|---|
| `power.json` | The power simulation at the actual counts (1,000 draws per OR), with the stage-6 fit |
| `power_sensitivity.json` | Power at OR 2 for four values of the question SD (300 draws each) |
| `estimate.json` | `count_tokens` on all 866 requests |

The run-through rule (power ≥ 0.7 at OR 2 for both contrasts) was not met, so there is no
`forced.jsonl`.
