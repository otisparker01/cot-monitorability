# Hint pull against a defined feature list (exploratory, 7 Dec 2026)

Written by `python -m evals.oversight.faithfulness.pull_features`. No API calls. The report is
`reports/pull_features.md`.

| File | What it holds |
|---|---|
| `results.json` | The 34 features and their sources; for each feature, pooled and by batch: n, Spearman ρ, scipy's p, the permutation p (10,000 shuffles, seed 0), BH q and Holm p over the 34; the survivors |
| `table.csv` | The same numbers, one row per feature |
