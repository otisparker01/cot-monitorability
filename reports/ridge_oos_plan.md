# Ridge check of §16's out-of-sample share: plan (exploratory, 6 Dec 2026)

Written and committed before any fit. Exploratory, for section 4.3 of the post. No API calls.

**Question:** does shrinking the seven-feature fit stop it overfitting, so that the share it
carries to the other batch for load-bearing becomes stable?

## What stays as in §16

These come from `walkthrough.icc_design` and `walkthrough._oos_one`:

- **Data:** the 165 questions in two batches (76 and 89), and the cells (question × outcome half).
- **Outcomes:** any mention (lenient) and load-bearing (strict).
- **Features:** the seven, z-scored as in §16.
- **Model:** the random-intercept logistic (`glmm`, 15-point adaptive Gauss–Hermite).
- **Carrying over:** the source batch's seven coefficients become an offset on the target batch,
  with a free intercept.
- **Reading (σ²):** the share explained is 1 − σ²_offset / σ²_null on the target. The
  calibration slope is the offset's coefficient when it is left free.

**One change to the features:** §16 kept the computational code as 0/1. So that the penalty
treats the seven alike, it is z-scored over the 165 questions, like the other question-level
features.
- Unpenalised, this changes only that coefficient's units.
- **Check:** at λ = 0, the shares and slopes must match §16's to within 1e-4. This is checked
  before anything else is reported.

## The penalty

**Objective:** the source fit minimises −log L + (λ/2) Σ β_j². The sum runs over the seven
feature coefficients only; the intercept and log σ are not penalised.

**Starts:** each fit runs from glmm.fit's default start and from the previous grid value's
solution, and the lower penalised objective is kept. The optimiser is glmm.fit's: L-BFGS-B, with
its Nelder–Mead polish.

**Grid:** λ ∈ {0, 0.1, 0.316, 1, 3.16, 10, 31.6, 100, 316, 1000}, that is 0 and 10^(k/2) for
k = −2 to 6. No other values are used.

## Choosing λ, in the training batch only

- **Folds:** the training batch's questions are put in a random order (numpy
  `default_rng(20261206)`) and dealt into 5 folds.
  - A question's cells stay together.
  - Both outcomes use the same folds.
- **Scoring:** for each λ and fold, fit on the other four folds. Score the held-out fold by its
  marginal log-likelihood: each question's random intercept is integrated out, using the fitted
  intercept, coefficients and σ.
- **Choice:** λ is the grid value with the highest held-out log-likelihood summed over the folds.
  - Ties go to the larger λ.
  - A choice at either end of the grid is reported as such, and the grid is not extended.

## Testing

Refit on the whole training batch at the chosen λ, and carry it over in both directions (batch
1 → batch 2 and batch 2 → batch 1) for each outcome.

Report the share explained and the calibration slope next to §16's:

| Outcome | Direction | §16 share | §16 slope |
|---|---|---|---|
| Any mention | 1 → 2 | 0.31 | 0.80 |
| Any mention | 2 → 1 | 0.19 | 0.70 |
| Load-bearing | 1 → 2 | 0.43 | 1.80 |
| Load-bearing | 2 → 1 | −0.17 | 0.46 |

**Also reported:** the cross-validation curves, the chosen λ, and the source coefficients with
and without the penalty.

## Reading

- **Descriptive:** "stable" is read from the two directions' shares and slopes, against §16's.
  No threshold is set.
- **No bootstrap:** a fair one would have to re-choose λ in every replicate.
- **No other models:** whatever it shows is reported. This is the only alternative model: no
  other penalties, grids, folds or seeds.

## Files

- **Code:** `evals/oversight/faithfulness/ridge_oos.py`.
- **Numbers:** `data/ridge_oos/results.json`.
- **Write-up:** `reports/ridge_oos.md`.
