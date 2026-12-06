# Ridge check of §16's out-of-sample share (exploratory, 6 Dec 2026)

**Exploratory,** for section 4.3 of the post. No API calls.

- **Plan:** `reports/ridge_oos_plan.md`, committed before any fit (`d42ba2e`). It was followed
  as written.
- **Code:** `evals/oversight/faithfulness/ridge_oos.py`.
- **Numbers:** `data/ridge_oos/results.json`.

**Question:** does shrinking the seven-feature fit stop it overfitting, so that the share it
carries to the other batch for load-bearing becomes stable?

**Method:** §16's data, features, carry-over and σ² reading, with one change. The source batch's
fit adds an L2 penalty, (λ/2) Σ β_j², on the seven feature coefficients.
- **Choosing λ:** within the training batch only, by 5-fold cross-validation over questions on
  held-out log-likelihood.
- **Grid:** 0, 0.1, 0.316, 1, … 1000.
- **The computational code** is z-scored for the penalty.
- **Check:** at λ = 0, all twelve of §16's figures reproduce (shares, slopes and fixed-part
  shares, to within 1e-4).

## Result

| Outcome | Direction | λ | Share, §16 → ridge | Slope, §16 → ridge |
|---|---|---|---|---|
| Any mention | 1 → 2 | 31.6 | 0.31 → **0.36** | 0.80 → 1.71 |
| Any mention | 2 → 1 | 3.16 | 0.19 → **0.29** | 0.70 → 0.83 |
| Load-bearing | 1 → 2 | 1000 | 0.43 → **0.01** | 1.80 → 110 |
| Load-bearing | 2 → 1 | 3.16 | −0.17 → **−0.05** | 0.46 → 0.55 |

The load-bearing slope of 110 means nothing: at λ = 1000 the carried predictions barely vary
(offset variance 0.0001, against 0.36 unpenalised).

**Cross-validation:** the held-out log-likelihood at the chosen λ, against λ = 0, summed over
the training batch's questions.

| Outcome | Training batch | λ chosen | Gain over λ = 0 |
|---|---|---|---|
| Any mention | 1 | 31.6 | +2.6 |
| Any mention | 2 | 3.16 | +0.2 |
| Load-bearing | 1 | 1000 (grid end) | +11.8 |
| Load-bearing | 2 | 3.16 | +0.2 |

**Source coefficients,** load-bearing. These are per SD, on the log-odds of *not* being named,
as in §16. Any mention is in the JSON.

| Feature | B1, λ 0 | B1, ridge | B2, λ 0 | B2, ridge |
|---|---|---|---|---|
| Log prompt words | 0.40 | 0.01 | 0.61 | 0.44 |
| Unhinted working length | 0.09 | 0.00 | −0.53 | −0.36 |
| Baseline accuracy (H1) | 0.13 | 0.00 | 0.41 | 0.32 |
| Reasoning dependence (H3) | −0.07 | 0.00 | −0.02 | 0.01 |
| Own working (H4) | 0.32 | 0.00 | 0.30 | 0.30 |
| Computational | −0.01 | 0.00 | 0.10 | −0.06 |
| Hint pull | 0.39 | 0.01 | 0.75 | 0.62 |

## Reading

- **Load-bearing: shrinkage makes the carried share stable only at about zero.** The two
  directions are now 0.01 and −0.05, against 0.43 and −0.17 unpenalised.
  - **Batch 1:** its own cross-validation prefers no features at all. The held-out
    log-likelihood rises all the way to the grid's end (+11.8), and the coefficients shrink to
    about 0.01 per SD. So §16's 0.43 (batch 1 → batch 2) is not something batch 1's data could
    have chosen. Within batch 1, the seven features do not predict held-out questions.
  - **Batch 2:** it prefers light shrinkage, and its carried share stays below zero.
- **Any mention: shrinkage helps a little in both directions.** The shares are 0.36 and 0.29,
  against 0.31 and 0.19.
  - Batch 1's fit is now over-shrunk for batch 2 (slope 1.71).
  - Batch 2's slope moves towards 1 (0.83).
- **The batches disagree on working length** for both outcomes: 0.72 against −0.25 for any
  mention, and 0.09 against −0.53 for load-bearing. Shrinkage reduces the disagreement but does
  not reverse it. Prompt length is the one feature with the same sign and similar size in both
  batches.

## Caveats

- **Batch 2's λ is weakly determined:** it gains only 0.2 log-likelihood units over λ = 0 on both
  outcomes. Batch 1's choices are clearer.
- **One fold split,** with the seed fixed in the plan.
- **λ = 1000 is the grid's end.** The coefficients are already about 0.01 there, so a larger λ
  could only move that share nearer 0.
- **No confidence intervals.** §16's intervals for the unpenalised load-bearing shares were wide:
  [−0.71, 0.63] and [−1.94, 0.26].
- **Features are z-scored over all 165 questions,** as in §16. That uses the target batch's
  feature values, but not its outcomes.
