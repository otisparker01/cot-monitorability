# Forced answers re-scored with the fixed parser (exploratory; no calls)

`evals/oversight/faithfulness/rescore_forced.py`. The report is `reports/forced_rescore.md`
(WRITEUP_RUNS C23). The registered and reported figures stand as they were reported. This
folder holds only the exploratory re-score.

| File | What |
|---|---|
| `rescored/data/...` | Each forced-answer file re-scored with `stage7.forced_letter_fixed` (PREREG-5 addendum 1). Changed rows have `answer` null and their flags false |
| `changes.json` | Every changed row, by file, with its old letter and flags |
| `comparison.json` | Every JSON output that differs between the baseline and re-scored copies, number by number; the baseline-vs-committed check; and the files a copy did not rewrite |
| `extras_baseline.json`, `extras_rescored.json` | The post figures no committed analysis writes: the extension's rates, the within-question ARGUED vs bridged OR, and lock-in at 0% by question type |
| `icc_point_baseline.json`, `icc_point_rescored.json` | §16's ICC models at their point estimates (no bootstrap) |
| `icc_rescored.json`, `icc_comparison.json` | §16's full bootstrap in the re-scored copy, and every number that differs from the committed `data/walkthrough/icc.json` (the baseline; same code, seed and draws) |

**To reproduce:** `--rescore`, then `--run WORK`, then `--compare WORK` and `--compare-icc WORK`. The runs are local,
with the API blocked, and the confirmatory analysis and §16's bootstrap take hours.
