# Walkthrough follow-ups, tasks 1–6 (exploratory except task 1)

Written by `python -m evals.oversight.faithfulness.walkthrough --tasks 1,3,4,5,6`. No API
calls. The report is `reports/walkthrough_followups.md`.

| File | Task |
|---|---|
| `predictors.json` | 1–2: H1–H4 on strict with Holm (PREREG-2 addendum 5), lenient, UPSTREAM among named, and the multinomial |
| `h2_split.json` | 3: H2 with pull and outcome on separate halves, the null simulations and the per-question version |
| `faithful_k_heterogeneity.json` | 4: faithful@k on the fixed set, the keyword-scan heterogeneity test, v3.2 on W and C, with the ANOVA ICC |
| `flags.json` | 5: the main results with and without the 36 defect-flagged questions |
| `swap_fix.json` | 6: swap counts before and after the bare-exponent fix |
