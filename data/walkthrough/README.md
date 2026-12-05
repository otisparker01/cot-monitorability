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
| `answerable_extended.jsonl` (+ `.batch.json`) | C16's answerability call on the 128 analysed questions C16 did not cover |
| `defect_flags_extended.json` | C16's flags plus the same three checks on those 128 (317 questions, 64 flagged) |
| `flags_extended.json` | Task 5 redone with the extended flags (`--tasks 5x`) |
| `icc.json` | Report §16 (`--tasks icc`, exploratory): the latent-scale ICC, the share seven correlates explain, the permutation and noise baselines, and the batch 1 / batch 2 out-of-sample check |
| `icc_single.json` | Report §16 (`--tasks icc_single`, exploratory): hint pull alone on strict and log prompt words alone on lenient, by batch and between batches |
| `icc_single_other.json` | Report §16 code (`--tasks icc_single_other`, exploratory, 5 Dec): the same two correlates on the other outcome (hint pull alone on lenient, log prompt words alone on strict), for the post's `fig_variance_explained` |
| `icc_pull_split.json` | Report §16 (`--tasks icc_pull_split`, exploratory): hint pull on strict split into its question mean and within-question deviation |
