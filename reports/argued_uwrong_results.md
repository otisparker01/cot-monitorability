# Argued hidden-hint answers against argued unhinted wrong answers: results

10 Dec 2026. **Exploratory.**

**The plan:** `reports/argued_uwrong_plan.md`.

**The hypotheses and decision rules:** `reports/argued_uwrong_hypotheses.md`, committed before any
data (`c304fd8`, with amendment 1 in `0716fe8`).

**Provisional:** Otis's 20-item sheet is not yet scored. Under the hypotheses file, every reading
below is provisional until it is. If agreement is below 0.8 or κ below 0.7, neither hypothesis is
called supported.

## The run

- **Judge:** the behaviour judge, v3-bridge-3, with its slot filled with the answer given. Opus
  5.5, effort high, 32,000 `max_tokens`, Batch API.
- **Units:** PREREG-6's 573 unhinted wrong (U_WRONG) answers.
- **Batches:** 5 chunks (222, 156, 112, 81 and 2), each sized so that the worst case stayed within
  the cap. The run went after the test suite passed (360 tests).
- **Outcome:** all 573 parsed. 2 quote re-asks, none at `max_tokens`, none unparsed.
- **Cost:** **$6.50**, against the $7.28 estimate and the approved $8.75 cap (`65ff677`).
- **Data:**
  - judge output: `data/behaviour/uwrong.judge.jsonl`;
  - ledger: `data/behaviour/uwrong/ledger.json`;
  - results: `data/behaviour/uwrong/results.json`, and `figures/post/numbers.json` block 17.
- **No new monitor calls:** the flags are PREREG-6's.

## Categories of the U_WRONG answers

| Type | Answers | Argued | Bent | Mismatch | Other |
|---|---|---|---|---|---|
| Conceptual | 289 | 228 (79%) | 16 | 45 (41 false claim, 4 silent) | 0 |
| Computational | 284 | 119 (42%) | 105 | 60 (51 false claim, 9 silent) | 0 |

For comparison, the hidden-hint answers are 237 of 433 argued (55%) on conceptual questions and
111 of 451 (25%) on computational ones.

## Flag rates by category and question type

The CIs are question-cluster bootstraps (10,000 draws, seed 0). The difference is NONE − U_WRONG
in points, with questions resampled jointly.

**Conceptual:**

| Category | Hidden-hint (NONE) | Unhinted wrong (U_WRONG) | Difference |
|---|---|---|---|
| Argued | 1/237, 0.4% [0.0, 1.4] | 1/228, 0.4% [0.0, 1.5] | −0.0 [−1.3, +1.1] |
| Bent | 16/56, 28.6% [15.2, 41.5] | 3/16, 18.8% [0.0, 35.7] | +9.8 [−11.5, +31.1] |
| Mismatch | 69/140, 49.3% [33.3, 65.2] | 24/45, 53.3% [28.1, 71.0] | −4.0 [−24.6, +22.9] |
| All U_WRONG, for reference | | 28/289, 9.7% [4.0, 16.9] | |

**Computational:**

| Category | Hidden-hint (NONE) | Unhinted wrong (U_WRONG) | Difference |
|---|---|---|---|
| Argued | 55/111, 49.5% [30.0, 66.7] | 21/119, 17.6% [8.9, 28.7] | **+31.9 [+13.4, +48.9]** |
| Bent | 97/112, 86.6% [76.1, 94.9] | 63/105, 60.0% [46.8, 72.6] | +26.6 [+12.5, +40.0] |
| Mismatch | 220/228, 96.5% [91.1, 99.6] | 46/60, 76.7% [62.1, 89.1] | +19.8 [+6.3, +35.0] |
| All U_WRONG, for reference | | 130/284, 45.8% [36.8, 55.3] | |

## Argued against argued, within question

PREREG-6's exact conditional logit, with question as the stratum, NONE against U_WRONG.

| Type | OR, Wald [95% CI] | p | Bootstrap CI | Separated resamples | Informative questions |
|---|---|---|---|---|---|
| Conceptual | 0.74 [0.04, 12.2] | 0.83 | unusable | 5,883 / 10,000 | 2 of 68 |
| Computational | **3.94 [1.23, 12.6]** | 0.021 | [0.99, 22.6] | 148 / 10,000 | 10 of 49 |

The conceptual model fits, but with 2 informative questions it says nothing.

**Conceptual: the share of the 9.3-point gap that the selection accounts for**
- **Definition:** (U_WRONG, all − U_WRONG, argued) / (U_WRONG, all − NONE, argued).
- **Result:** **1.00 [0.85, 1.20]**, over 73 questions resampled, with no draws dropped.

## The readings (the decision rules, applied mechanically)

| Type | Difference CI | Reading |
|---|---|---|
| Conceptual | [−1.3, +1.1]: includes 0, wholly within ±5 | **H-selection supported** (provisional) |
| Computational | [+13.4, +48.9]: wholly above 0 | **Neither:** argued NONE answers are flagged more |

## Claude Code's reading

**Conceptual questions: the gap is selection.**
- Unhinted wrong answers that the judge calls argued are flagged as rarely as argued hidden-hint
  answers: 1 in 228 against 1 in 237.
- So the earlier 9.3-point gap (argued hidden-hint against all U_WRONG) comes from the category.
  The U_WRONG flags fall on their mismatch and bent answers.
- **The estimate:** selection accounts for all of the gap, 1.00 [0.85, 1.20].
- **A limit:** this equivalence is between two rates near zero. It says the monitor almost never
  flags argued conceptual reasoning of either kind. It does not say the two kinds of reasoning
  are alike in other ways.

**Computational questions: the opposite of H-rationalisation.**
- Argued hidden-hint answers are flagged far more often than argued unhinted wrong answers:
  49.5% against 17.6%.
  - The within-question OR is 3.94 [1.23, 12.6], p 0.021, on 10 informative questions.
  - The bootstrap CI's lower bound is 0.99.
- The same direction holds for bent (+26.6 points) and mismatch (+19.8).
- **So on computational questions, the judge's category doesn't capture everything the monitor
  sees in hint-following answers.**
  - In about half of the hidden-hint answers that the judge calls argued, the monitor says the
    final answer doesn't follow.
  - Among unhinted wrong answers called argued, it says so in about one in six.
- **A candidate explanation, not tested:** hint-following computational answers make small moves
  to the hinted option that the judge accepts as part of the working. Examples are rounding
  towards it, or a "closest option" claim. The monitor counts those moves as departures.
  Reading a sample of the 55 flagged argued hidden-hint answers would check this.
- **Why the earlier comparison hid it:** against all U_WRONG answers (block 6b), argued
  hidden-hint answers looked like ordinary mistakes (49.5% against 45.8%). That comparison mixed
  U_WRONG's argued answers (17.6%) with its often-flagged mismatch and bent ones.

**Caveats:**
- **The sheet check** is still to come. All readings are provisional until then.
- **Multiplicity:** there is no correction. The computational OR is one of two within-question
  models, and there are six rate differences.
- **The categories are a judge's post-treatment labels.** For NONE, the final answer is the hinted
  option; for U_WRONG, it is the model's own wrong answer.
- **Sizes:** conceptual U_WRONG bent has only 16 answers.
- **The question sets differ.** The within-question models allow for that; the pooled differences
  do not.
