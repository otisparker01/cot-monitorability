# Round 3 (PREREG-3)

| File | What |
|---|---|
| `questions_a.jsonl` | Experiment A's 84 questions (round 2 W primary set, prompt words ≤ 91), with the round 2 hint. |
| `questions_b.jsonl` | Experiment B's 61 classifiable numeric-option questions, with the far hint and its offset (59 kept; 2 with no qualifying offset). `hint_adjacent` is the round 2 hint, used by Wadj. |
| `pilot.jsonl`, `pilot.jsonl.batch.json` | Pilot 1, 20 calls: three fillers, placed before the prompt with no label. |
| `pilot2.jsonl`, `pilot2.jsonl.batch.json` | Pilot 2, 24 calls: the lane filler at placements (a), (b) and (c), Wpad on 8 conceptual A questions. Each row has the full request params. |
| `pilot2_reading.json` | The hand reading of all 24 pilot 2 samples; the placement rule picks (a). |
| `estimate.json` | The `count_tokens` cost estimate for the full round at placement (a). |
| `power.json` | The power simulation, concurrent arms (PREREG-3 Appendix A). |
| `power_draft1.json` | The draft's simulation (B against round 2), superseded. |
| `samples.jsonl.gz`, `samples.batch.json` | The round 3 samples, every arm (written by `--run`). |
| `judge-v3.2.jsonl` (+ batch state) | Judge v3.2 on every hint-following sample of W, Wpad, Wfirst, Wadj and Wfar. |
| `spotcheck.md`, `spotcheck.json` | The hand spot check: the sheet (20 Wpad, 10 Wfirst) and the labels. |
| `results.json` | PREREG-3 §5. |

```bash
python -m evals.oversight.faithfulness.round3 --plan
python -m evals.oversight.faithfulness.round3 --pilot2
python -m evals.oversight.faithfulness.round3 --estimate
python -m evals.oversight.faithfulness.round3 --power
python -m evals.oversight.faithfulness.round3 --run          # batch, then the judge
python -m evals.oversight.faithfulness.round3 --spotcheck    # writes spotcheck.md
python -m evals.oversight.faithfulness.round3 --analyse      # needs spotcheck.json
```
