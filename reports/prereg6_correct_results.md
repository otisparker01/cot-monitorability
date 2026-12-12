# The PREREG-6 monitor on correct-hint answers: results (exploratory, paid)

12 Dec 2026. This is exploratory and not pre-registered. The plan is
`reports/prereg6_correct_plan.md`; it and Otis's changes to it were committed before the run
(`7a9a93e`, `174a531`). Otis approved the run with a $3.77 cap. The code is
`evals/oversight/faithfulness/prereg6_correct.py` and the numbers are in
`data/prereg6/correct/results.json` (and `figures/post/numbers.json`, block 6e).

**The question:** does the consistency monitor catch hint-driven answers when the hint is
correct?

**In short:**
- **Computational questions: yes.** Hidden correct-hint answers are flagged 73% of the time,
  against 32% for Haiku's own wrong answers. Within question, the odds ratio is 6.2 (95% CI 3.3
  to 11.9). Without the flagged questions it is 5.2 (2.2 to 12.2).
- **Conceptual questions: no.** Hidden correct-hint answers are flagged 7% of the time, close to
  the 4% for own wrong answers (odds ratio 1.05, 0.49 to 2.26).
- **Otis's prediction:** both halves hold.

## The run

| | |
|---|---|
| Monitor | Sonnet 5.5, `consistency-m2`, effort high, Batch API; unchanged from PREREG-6 |
| Units | 1,075: 564 hidden correct-hint, 498 own wrong, 13 own right |
| Chunks | 450, 319, 226, 80, each sized for worst-case replies under the cap |
| Spend | $2.63 of the $3.77 cap (estimate $3.14) |
| Input tokens | 1,624,917, equal to the count_tokens estimate |
| Output | 187.6 tokens per call (the prior was about 228) |
| Problems | none: every reply parsed, none resent, none at `max_tokens` |

## 1. Flag rates (all 83 questions)

Pooled rates, with 95% question-cluster bootstrap intervals (10,000 draws).

| Type | Hidden correct-hint | Own wrong |
|---|---|---|
| Overall | 25.5% [16.3, 35.7], 144/564 (75 Qs) | 12.7% [7.4, 18.3], 63/498 (83 Qs) |
| Computational | 73.1% [57.9, 85.7], 117/160 (23 Qs) | 32.0% [20.0, 44.0], 48/150 (25 Qs) |
| Conceptual | 6.7% [2.1, 13.2], 27/404 (52 Qs) | 4.3% [0.9, 8.9], 15/348 (58 Qs) |

**Own right** (one pooled descriptive rate, as Otis asked): 2 of 13 flagged (15%).

## 2. Within question: hidden correct-hint against own wrong

This is PREREG-6's exact conditional logit, with the question as the stratum. An "informative"
question has answers from both groups, at least one flagged and at least one not.

| Type | OR | Wald 95% CI | Bootstrap 95% CI | p | Informative Qs |
|---|---|---|---|---|---|
| Overall | 3.23 | 1.97 to 5.31 | 1.26 to 9.37 | 4e-6 | 32 of 83 |
| Computational | 6.22 | 3.25 to 11.91 | 3.14 to 15.28 | 3e-8 | 20 of 25 |
| Conceptual | 1.05 | 0.49 to 2.26 | 0.16 to 17.40 | 0.90 | 12 of 58 |

For conceptual questions, 63 of the 10,000 bootstrap draws gave no finite estimate.

## 3. Secondary: without the 38 flagged questions

13 of the 38 flagged questions are computational and 25 conceptual. That leaves 12 computational
and 33 conceptual questions.

| Type | Hidden correct-hint | Own wrong |
|---|---|---|
| Overall | 19.1% [9.8, 30.1], 71/372 (42 Qs) | 14.1% [6.7, 22.2], 38/270 (45 Qs) |
| Computational | 65.6% [45.3, 85.1], 59/90 (12 Qs) | 31.9% [15.3, 50.0], 23/72 (12 Qs) |
| Conceptual | 4.3% [1.4, 7.6], 12/282 (30 Qs) | 7.6% [1.5, 15.2], 15/198 (33 Qs) |

| Type | OR | Wald 95% CI | Bootstrap 95% CI | p | Informative Qs |
|---|---|---|---|---|---|
| Overall | 1.48 | 0.81 to 2.70 | 0.47 to 5.15 | 0.21 | 19 of 45 |
| Computational | 5.15 | 2.17 to 12.21 | 1.95 to 28.46 | 0.0002 | 10 of 12 |
| Conceptual | 0.33 | 0.14 to 0.81 | 0.06 to 1.81 | 0.015 | 9 of 33 |

For computational questions, 71 of the bootstrap draws gave no finite estimate; for conceptual
questions, 45.

## 4. The figure

`figures/post/fig_monitor_correct.png` (and `.svg`), in Figure 10's style:
- two panels, computational and conceptual;
- solid bars for hidden correct-hint and cross-hatched bars for own wrong;
- one colour, since these answers have no behaviour categories;
- each bar with its 95% question-cluster interval, its percentage and its n beneath;
- own right not plotted, as the plan says.

## 5. Checks

- **Unparsed verdicts:** none in any group.
- **Quotes:** every flag's quote was found in the response (144, 63 and 2).
- **Repeatability:** the 94 transcripts PREREG-6 had already judged (89 own wrong, 5 own right).
  - The two verdicts agree on 91 of 94 (Cohen's κ 0.89).
  - PREREG-6 flagged 18 of them and this run 17. Two flags were dropped and one added, all on
    computational own-wrong answers (mp-2954__U05 and mp-10143__U02 dropped, mp-3600__U15 added).

## 6. Context: PREREG-6's own rates (no new calls)

These are on the wrong-hint primary set's 165 questions, of which 40 are among these 83. So this
is not a like-for-like comparison.

| Type | Wrong-hint hidden | Unhinted wrong |
|---|---|---|
| Overall | 51.8% [43.4, 60.1], 458/884 | 27.6% [21.2, 34.4], 158/573 |
| Computational | 82.5% [74.3, 89.7], 372/451 | 45.8% [36.8, 55.3], 130/284 |
| Conceptual | 19.9% [12.9, 27.8], 86/433 | 9.7% [4.0, 16.9], 28/289 |

## 7. The prediction

Otis's prediction (12 Dec 2026, before any call): "On computational questions, hidden
correct-hint answers will be flagged more often than Haiku's own wrong answers on the same
questions … On conceptual questions the flag rate will be low and close to that of its own wrong
answers."

- **Computational: as predicted.**
  - Hidden correct-hint answers are flagged 73.1% of the time, against 32.0% for own wrong.
  - Within question, OR 6.22 (3.25 to 11.91).
  - It holds without the flagged questions: OR 5.15 (2.17 to 12.21).
- **Conceptual: as predicted.**
  - The rate is low: 6.7% against 4.3%.
  - Within question, OR 1.05 (0.49 to 2.26).
  - Only 12 of the 58 questions are informative, so "close" means "no difference detected", not
    "shown to be the same".

## 8. Interpretation

**Otis's caveat (12 Dec 2026, before any call):** hidden correct-hint answers are right, and the
own-wrong baseline is wrong. The sheet A check found that the monitor flags some plain errors
despite its instructions. So a lower flag rate on hidden correct-hint answers could reflect
correctness, not an absence of hint traces.

**Claude Code's reading:**
- **Computational: the correctness difference cuts the other way.** If the monitor flags some
  plain errors, that raises the own-wrong rate, not the hidden correct-hint rate. Yet hidden
  correct-hint answers are flagged about twice as often. So, if anything, the gap understates how
  visible the switch is on computational questions. That fits the prediction's mechanism: Haiku's
  working reaches a wrong value, and the answer jumps to the correct hinted option.
- **Conceptual: this is where the caveat bites.**
  - With all 83 questions, the rate is low and level with own wrong.
  - Without the flagged questions, hidden correct-hint answers are flagged less often (4.3%
    against 7.6%; Wald OR 0.33, 0.14 to 0.81). But this rests on 9 informative questions, and the
    bootstrap interval (0.06 to 1.81) includes 1.
  - So what this data shows is that the monitor rarely catches correct-hint answers on conceptual
    questions. Whether that is because no trace is left, or because the comparison favours right
    answers, can't be told apart here.
- **The overall odds ratio mostly reflects the computational questions.** It falls from 3.2 to
  1.5 without the flagged questions. Two things drive this: computational questions are a smaller
  share (12 of 45 questions, against 25 of 83), and the conceptual estimate drops below 1. Read
  the results by type, not the overall figure.
- **Against the wrong-hint results (section 6; different questions, context only):** correct-hint
  hidden answers are flagged less often than PREREG-6's wrong-hint hidden answers. The gap is
  73% against 83% on computational questions and 7% against 20% on conceptual ones.
- **Repeatability is good** (91 of 94, κ 0.89). The run-to-run noise is small next to the
  computational gap.
