# §16 with hint pull on all 16 W samples (exploratory, 6–7 Dec 2026)

Written by `python -m evals.oversight.faithfulness.full_pull`. No API calls. The report is
`reports/full_pull.md`.

| File | What it holds |
|---|---|
| `prompt_check.json` | The check that prompt length alone is unchanged: the design is identical, and the carried figures match `data/walkthrough/icc_single.json` and `icc_single_other.json` exactly |
| `null.json` | Task 3's null draws (same seeds) refitted with the all-16 pull: the GEE and §16's cell GLMM |
| `icc.json` | `walkthrough.icc_one` with the all-16 pull, all 165 questions, strict and lenient. Same models, reps, permutation and noise baselines, out-of-sample check and seed as `data/walkthrough/icc.json` |
| `icc_single.json` | Hint pull alone (all 16), strict and lenient: by batch, and carried to the other batch (`walkthrough.single_one`, 10,000 reps, seed 1) |
| `ridge.json` | The ridge check (`reports/ridge_oos_plan.md`, the same grid, folds and seed) with the all-16 pull |
| `lockin.json` | The gain from adding lock-in and no-reasoning pull to the all-seven model (`lockin.icc_step`), both readings, old and new (7 Dec) |
| `chance.json` | Chance for each of Figure 5's carried bars: §16's 500 shuffles (seeds 20,000 + r) within the training batch, fitted, carried to the real other batch, the mean of the two directions; with timings (7 Dec) |
| `comparison.json` | Old (split pull) and new (all 16) side by side |
