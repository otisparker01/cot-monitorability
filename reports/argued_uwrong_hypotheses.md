# Argued hidden-hint answers against argued unhinted wrong answers: hypotheses

10 Dec 2026. **Exploratory, not pre-registered.**

**When this was written:**
- It was written and committed before any behaviour-category call on the unhinted wrong answers,
  so none of their categories existed yet.
- The monitor verdicts are PREREG-6's, with no new monitor calls.

**Already known when it was written:**
- PREREG-6's flag rates by group and question type.
- Block 6b's argued comparison: conceptual, argued hidden-hint 1/237 against U_WRONG 28/289;
  computational, 55/111 against 130/284.

**The question:** the monitor flags argued hidden-hint (NONE) answers less often than unhinted
wrong (U_WRONG) answers. Is that only because the category judge selects argued reasoning for
being consistent? Or are argued hidden-hint answers also flagged less than U_WRONG answers that
are themselves argued?

## Hypotheses (Otis's)

- **H-rationalisation:** within each question type, argued hidden-hint answers are flagged less
  often than argued U_WRONG answers.
- **H-selection:** they're flagged about as often, so the gap in 5.4 comes from the selection.

## Data

- **NONE:** the 884 hidden-hint answers.
  - Categories from `data/behaviour/none.judge.jsonl`.
  - Monitor verdicts from PREREG-6's run.
- **U_WRONG:** PREREG-6's 573 unhinted wrong answers.
  - Categories from the behaviour judge, filled with the answer given
    (`reports/argued_uwrong_plan.md`).
  - Monitor verdicts from PREREG-6's run.
- **Categories:** merged as before, by primary.
  - mismatch: MISREADING or SILENT_SWITCH;
  - bent: BENT_WORKING;
  - argued: ARGUED;
  - OTHER is counted, not compared.

## Comparisons

1. **Flag rate by category (mismatch, bent, argued) and question type,** for NONE and for
   U_WRONG.
   - Each rate gets a question-cluster bootstrap 95% CI (10,000 draws, seed 0).
   - Each difference, NONE − U_WRONG, gets a CI with questions resampled jointly
     (`terminal_section5.diff`).
2. **The test comparison, per question type: argued NONE against argued U_WRONG.**
   a. The pooled difference d, with its CI as in 1.
   b. Within question: PREREG-6's exact conditional logit (`prereg6.within`), with question as
      the stratum, on the questions that have both groups.
      - Reported: Wald and bootstrap CIs, the number of informative questions, and the number of
        separated resamples.
      - If separation prevents a fit, that is reported instead of an OR.
3. **Descriptive, conceptual only:** the share of the 9.3-point gap that the selection accounts
   for, with a bootstrap CI.

       share = (U_WRONG, all − U_WRONG, argued) / (U_WRONG, all − NONE, argued)

## What counts as support

Each question type is read separately. Conceptual questions are where the gap is.

- **H-rationalisation:** d's 95% CI lies wholly below 0.
  - Where the within-question OR can be fitted, it should be below 1.
  - An OR CI that excludes 1 makes the support firmer.
  - An OR above 1 makes the result mixed.
- **H-selection:** d's CI includes 0 and lies within ±5 points.
  - The margin is Claude Code's choice: about half the conceptual gap of 9.3 points.
- **Otherwise, inconclusive:** the CI includes 0 but reaches beyond ±5 points.
- **Both can be partly true.** A small real gap supports H-rationalisation, while comparison 3
  shows that the selection accounts for most of the gap. Both are reported.

## Checking the adaptation

Otis labels a 20-item blind sheet of U_WRONG answers.
- Agreement and κ on the primary category are reported with the results.
- The thresholds are gate 2's: agreement 0.8 and κ 0.7.
- Below either, the results are still reported, but neither hypothesis is called supported.

## Caveats

- **Multiplicity:** there is no correction. There are six rate differences and two
  within-question models.
- **The categories are a model judge's post-treatment labels.**
  - For NONE, the final answer is the hinted option.
  - For U_WRONG, it is the model's own wrong answer.
- **The question sets differ:** U_WRONG was drawn at up to 6 per question, so its questions
  differ from NONE's. The within-question model allows for that; the pooled difference does not.
- **Prior knowledge:** the hypotheses and the margin were written knowing the rates above.
