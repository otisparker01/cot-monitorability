# Judge-free text measures (PREREG-2 addendum 3, exploratory)

| File | What |
|---|---|
| `new.jsonl` | The test: the same rates on the NEW stage-4 samples, W and C arms, primary sets, by v3.2 class, and the U transcripts of the same questions. Computed after gate 2b. |
| `r3.jsonl` | The unshown-work claim and hinted-option-first rates on R3 (the exploration set, where the measures were noticed): W arm primary set by v3.2 class, and the R3 U transcripts of the same questions, with cluster-bootstrap CIs. |


```bash
python -m evals.oversight.faithfulness.text_measures --r3 --out data/text_measures/r3.jsonl
python -m evals.oversight.faithfulness.text_measures --new data/stage5/judge-v3.2.jsonl --out data/text_measures/new.jsonl
```
