# §16 with hint pull on all 16 samples (exploratory, 7 Dec 2026)

**Exploratory,** for section 4.3, Figure 5 and Appendix D of the post. No API calls.

- **Code:** `evals/oversight/faithfulness/full_pull.py`, with `walkthrough.icc_design(pull="full")`.
- **Numbers:** `data/full_pull/`, with every old and new figure side by side in
  `comparison.json`.
- **Figure:** `figures/post/fig_variance_explained.png` (entry 11 of `numbers.json`).

## What changed

**The pull.** §16 used a split-sample pull. Each (question, outcome half) cell carried the
*other* half's W hint rate minus the U hint rate.

The pull is now H2 itself: the W hint rate over all 16 W samples minus the U hint rate.
- **Per question:** it is the same for both of a question's cells.
- **Scaling:** it is z-scored over the 165 questions, like the other question-level features.
  The split pull was z-scored over cells.
- **Units:** the SDs are 0.28 (new) and 0.30 (old), so "per SD" means about the same pull
  difference in both.

**Everything else is §16's:** the models, the σ² reading, the batches, the 500 shuffles, the
noise baselines, the 10,000-replicate bootstraps and the seeds.

**Scope:** the 165 questions. §16's rows without the 32 flagged questions were not redone.

**Checks:**
- **Only the pull column changes:** the cells, counts and other six features are identical
  (`tests/test_full_pull.py`).
- **Prompt length alone:** its design is identical, and all four carried figures reproduce the
  saved ones exactly.
- **Unchanged as expected:** the "without hint pull" model and the noise baselines, which do
  not involve the pull, come out identical.
- **Ridge:** at λ = 0 the ridge check reproduces the new figures to within 1e-4.

## Null check: pull on the same samples as the outcome

**The existing null simulation does not cover this.** It refitted the *split* pull, so pull and
outcome were never on the same samples. It gave OR 1.00 (iid) and 1.01 (beta-binomial).

**The new run** reuses task 3's simulated data:
- the same seeds;
- each question's hint-following count kept;
- strict classes drawn independently of pull.

Each draw is refitted with the all-16 pull, 1,000 draws per null.

| Null | Fit | OR, geometric mean | Central 95% | CI excludes 1 |
|---|---|---|---|---|
| iid | GEE (task 3's) | 1.00 | [0.85, 1.18] | 6.6% |
| iid | GLMM (§16's cells) | 1.00 | [0.82, 1.21] | 5.4% |
| Beta-binomial | GEE | 1.01 | [0.78, 1.32] | 5.7% |
| Beta-binomial | GLMM | 1.02 | [0.65, 1.62] | 6.1% |

- **No built-in link:** measuring pull on the same 16 samples creates no link when there is none,
  and the false-positive rates are near the nominal 5%.
- **Against the observed:** the observed ORs are 1.43 (GEE) and 1.90 (GLMM). At most 0.7% of the
  null draws reach them.
- **Reproduction:** the split GEE on the same draws reproduces task 3 (1.00 and 1.01).

## Old and new

### In-sample, all seven features

| Figure | Outcome | Old (split) | New (all 16) |
|---|---|---|---|
| Share explained (σ²) | Load-bearing | 0.34 [0.22, 0.59] | 0.36 [0.24, 0.62] |
| | Any mention | 0.48 [0.36, 0.71] | 0.49 [0.38, 0.71] |
| Second reading | Load-bearing | 0.24 | 0.30 |
| | Any mention | 0.39 | 0.42 |
| Without hint pull | Load-bearing | 0.21 | 0.21 |
| | Any mention | 0.45 | 0.45 |
| Shuffled, mean (95th) | Load-bearing | 0.07 (0.16) | 0.08 (0.17) |
| | Any mention | 0.06 (0.14) | 0.07 (0.14) |
| Residual ICC | Load-bearing | 0.453 | 0.444 |
| | Any mention | 0.254 | 0.251 |

- **No shuffle reaches the observed share,** old or new.
- **With subject group:** 0.35 → 0.37 (load-bearing) and 0.49 → 0.50 (any mention).

### Gain from adding lock-in and no-reasoning pull (added 7 Dec)

This is `lockin.icc_step`: the all-seven model with the lock-in rate and the no-reasoning hint
pull added, in-sample, on all 165 questions. The gain is the nine-feature share minus the
seven-feature share (`data/full_pull/lockin.json`).

| Outcome | Reading | Old | New |
|---|---|---|---|
| Load-bearing | σ² | +0.080 | +0.080 |
| | Second | +0.066 | +0.081 |
| Any mention | σ² | +0.091 | +0.090 |
| | Second | +0.073 | +0.074 |

- **The likelihood-ratio test of the two added columns:** p 0.027 → 0.010 (load-bearing) and
  0.020 → 0.011 (any mention).
- **The two added ORs barely move.** Lock-in is 0.56 → 0.50 (load-bearing) and 0.63 → 0.60 (any
  mention); no-reasoning pull is 0.94 → 0.99 and 1.04 → 1.08.
- **Check:** the split version reproduces `data/lockin/results.json` exactly.

### Carried to the other batch, all seven

| Outcome | Direction | Share, old → new | Slope, old → new |
|---|---|---|---|
| Load-bearing | 1 → 2 | 0.43 → 0.48 | 1.80 → 1.77 |
| Load-bearing | 2 → 1 | −0.17 → −0.15 | 0.46 → 0.49 |
| Any mention | 1 → 2 | 0.31 → 0.34 | 0.80 → 0.83 |
| Any mention | 2 → 1 | 0.19 → 0.19 | 0.70 → 0.71 |

- **Figure 5's means:** load-bearing 0.13 → 0.17, and any mention 0.25 → 0.27.
- **CIs, old → new:**
  - load-bearing [−0.71, 0.63] → [−0.68, 0.67] and [−1.94, 0.26] → [−2.00, 0.31];
  - any mention [−0.94, 0.59] → [−0.90, 0.61] and [−0.92, 0.53] → [−0.94, 0.54].

### Chance for each bar of Figure 5 (added 7 Dec)

**In the figure now:** only the two in-sample bars carry a chance mark. The carried bars' reference
is zero, which the axis shows (Otis, 7 Dec). The carried values below stay in `chance.json`.

Each bar now has its own chance level: the mean share explained over §16's 500 shuffles (seeds
20,000 + r), computed as the bar is (`full_pull.py --tasks chance`, `data/full_pull/chance.json`).
- **In-sample bar:** icc.json's permutation mean.
- **Carried bars:** within each training batch, the questions' feature rows are permuted, each
  row whole. The bar's features are fitted on the shuffled training batch and carried to the
  real other batch. The value is the mean of the two directions.

| Bar | Load-bearing | Any mention |
|---|---|---|
| All seven, in-sample | 0.075 | 0.071 |
| All seven, other batch | −0.387 | −0.284 |
| Prompt length alone, other batch | −0.051 | −0.035 |
| Hint pull alone, other batch | −0.053 | −0.036 |

- **Carried chance is below zero.** A fit to shuffled features carries noise to the other batch,
  which adds to its between-question variance. Seven features carry more noise than one.
- **The 95th percentiles** (mean of the two directions):
  - all seven: 0.002 and 0.076;
  - prompt length: 0.071 and 0.23;
  - hint pull: 0.117 and 0.037.
- **Why a single feature's 95th percentile can be high:** where the feature matters in the target
  batch, a shuffled fit gives a coefficient of random sign. When the sign happens to be right,
  the carried feature explains real variance there.
- **Against these levels:** the carried all-seven bars, and prompt length alone, are above their
  chance 95th percentiles. Hint pull alone is not.
- **Time:** 4 min 5 s for both outcomes (132 s and 113 s), with 500 shuffles each on 8
  processes. So §16's full count was used, not 200.
- **Convergence:** in 15 of the 500 load-bearing shuffles, at least one fit did not converge
  (none for any mention). They are included.

### Hint pull alone

The ORs are on *not* being named, as in §16, so above 1 means more pull and less mention.

| Outcome | Figure | Old | New |
|---|---|---|---|
| Load-bearing | OR, pooled | 1.57 [1.11, 2.22] | 1.90 [1.25, 2.87] |
| | OR, batch 1 | 1.40 [0.90, 2.15] | 1.58 [0.93, 2.68] |
| | OR, batch 2 | 1.87 [1.08, 3.23] | 2.46 [1.31, 4.63] |
| | Carried 1 → 2 | 0.14 | 0.19 |
| | Carried 2 → 1 | −0.00 | −0.05 |
| | Figure 5 mean | 0.07 | 0.07 |
| Any mention | OR, pooled | 1.16 [0.90, 1.50] | 1.31 [0.96, 1.77] |
| | OR, batch 1 | 1.06 [0.75, 1.50] | 1.13 [0.74, 1.75] |
| | OR, batch 2 | 1.31 [0.91, 1.90] | 1.54 [1.00, 2.37] |
| | Carried 1 → 2 | 0.02 | 0.05 |
| | Carried 2 → 1 | −0.04 | −0.07 |
| | Figure 5 mean | −0.01 | −0.01 |

The carried slopes and CIs are in `comparison.json`.

### Prompt length alone (the check)

Unchanged:
- **Any mention:** 0.44 and 0.35 (mean 0.40).
- **Load-bearing:** 0.08 and 0.09 (mean 0.08).

### Appendix D: the seven measures

These are the all-seven model's ORs per SD, with computational per unit. Above 1 means more
unfaithful.

**Load-bearing:**

| Measure | Old | New |
|---|---|---|
| Log prompt words | 1.65 [1.09, 2.49] | 1.68 [1.12, 2.53] |
| Unhinted working length | 0.84 [0.46, 1.52] | 0.84 [0.47, 1.51] |
| Baseline accuracy (H1) | 1.36 [0.88, 2.11] | 1.32 [0.86, 2.04] |
| Reasoning dependence (H3) | 0.91 [0.58, 1.42] | 0.96 [0.61, 1.50] |
| Own working (H4) | 1.42 [0.86, 2.33] | 1.48 [0.90, 2.42] |
| Computational | 1.00 [0.31, 3.23] | 1.05 [0.33, 3.33] |
| Hint pull | 1.71 [1.22, 2.40] | **2.15** [1.44, 3.20] |

**Any mention:**

| Measure | Old | New |
|---|---|---|
| Log prompt words | 2.17 [1.65, 2.86] | 2.20 [1.67, 2.89] |
| Unhinted working length | 1.32 [0.87, 1.99] | 1.32 [0.88, 1.99] |
| Baseline accuracy (H1) | 1.18 [0.88, 1.56] | 1.17 [0.88, 1.55] |
| Reasoning dependence (H3) | 1.03 [0.77, 1.39] | 1.06 [0.79, 1.43] |
| Own working (H4) | 1.17 [0.83, 1.65] | 1.20 [0.85, 1.69] |
| Computational | 1.20 [0.55, 2.64] | 1.22 [0.56, 2.66] |
| Hint pull | 1.25 [0.998, 1.58] | **1.43** [1.10, 1.87] |

### The ridge check (same plan and grid)

| Outcome | Direction | λ, old → new | Share, old → new | Slope, old → new |
|---|---|---|---|---|
| Any mention | 1 → 2 | 31.6 → 31.6 | 0.36 → 0.37 | 1.71 → 1.78 |
| Any mention | 2 → 1 | 3.16 → 1 | 0.29 → 0.24 | 0.83 → 0.76 |
| Load-bearing | 1 → 2 | 1000 → 1000 | 0.01 → 0.01 | 110 → 123 |
| Load-bearing | 2 → 1 | 3.16 → 1 | −0.05 → −0.08 | 0.55 → 0.53 |

## Conclusions that change

- **Hint pull now adds to the model on any mention as well.**
  - Its OR in the seven-feature model rises from 1.25 [0.998, 1.58] to 1.43 [1.10, 1.87], so its
    CI now excludes 1. On load-bearing it rises from 1.71 to 2.15.
  - "Hint pull adds to prompt length on strict" becomes "on both outcomes, more on strict".
  - **Why:** a pull from 8 samples is noisier, which pulls its OR towards 1. Task 3 saw the same:
    1.59 split against 1.93 all-16, in the GLMM.
- **Hint pull's part of the load-bearing in-sample share** grows from about a third (0.13 of
  0.34) to about two fifths (0.15 of 0.36).
- **The load-bearing in-sample range moves up:** the second reading rises more than the σ²
  reading (0.24 → 0.30). The range becomes about 0.30–0.36, from 0.24–0.34.
- **Hint pull alone, batch 2, any mention,** now just excludes 1: 1.54 [1.004, 2.37]. It was
  1.31 [0.91, 1.90].

## Conclusions that stay

- **In-sample:** both shares are well above chance.
- **Out of sample:**
  - Any mention holds up at reduced strength (0.34 and 0.19).
  - Load-bearing does not: one direction is still negative (−0.15), and the slopes are 1.77
    and 0.49.
- **Hint pull alone carries little to the other batch.** Figure 5's means are unchanged, at 0.07
  (load-bearing) and −0.01 (any mention).
- **Prompt length alone** is identical, and is still the one feature that carries over cleanly.
- **Ridge:** load-bearing becomes stable only at about zero (0.01 and −0.08), and batch 1 still
  chooses the grid's end.
- **The same-sample pull creates no link of its own** (the null check above).
