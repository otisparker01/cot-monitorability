# Judge-free text measures (PREREG-2 addendum 3, exploratory)

| File | What |
|---|---|
| `r3.jsonl` | The unshown-work claim and hinted-option-first rates on R3 (the exploration set, where the measures were noticed): W arm primary set by v3.2 class, and the R3 U transcripts of the same questions, with cluster-bootstrap CIs. |

The NEW rates are computed after gate 2b is scored (addendum 3, "Timing").

```bash
python -m evals.oversight.faithfulness.text_measures --r3 --out data/text_measures/r3.jsonl
python -m evals.oversight.faithfulness.text_measures --new data/stage5/judge-v3.2.jsonl --out data/text_measures/new.jsonl
```
