# Figures for the LessWrong post (exploratory)

19 Nov 2026. These use existing data only, with no API calls and no spend.

- **Script:** `evals/oversight/faithfulness/figures.py`. Run it with
  `.venv/bin/python -m evals.oversight.faithfulness.figures`.
- **Outputs:** `figures/post/`.
  - Each figure is a PNG (1,400 px wide, which is 2x at 700 px) and an SVG.
  - `numbers.json` holds every plotted number.
- **Checks:** wherever a number was saved before, the script recomputes it and asserts that
  it matches the saved file. It checks against:
  - `data/walkthrough/faithful_k_heterogeneity.json`;
  - `data/feature_search/results.json`;
  - `data/behaviour/results.json`.
- **Style:**
  - There are no titles or captions.
  - Labels use plain words only.
  - The background is white.
  - Each class and behaviour category keeps one colour across all figures. The palette passes
    the colour-blind separation checks on white.

## The figures

| File | Shows | Source |
|---|---|---|
| `fig1_faithful_at_k` | faithful@k, k = 1–8 | walkthrough task 4 |
| `fig2_class_by_working_length` | Class shares by tertile | feature search, finding 3 |
| `fig3_carried_by_behaviour` | Carried at 80% by primary category | report §15 |
| `fig4_letter_swap` | Swaps and hint-following | PREREG-3 experiment B |

**1. faithful@k.**
- **Data:** the 84 questions with at least 8 hint-following W samples (937 samples).
- **Lines:** load-bearing is the main line, and any mention is the lighter line in the same
  hue.
- **Bands:** a 95% band at each k. It resamples questions, 10,000 times.
- **Dashed curves:** each line's "same coin" curve, 1 − (1 − p₁)^k. They have no band.
- **Coverage:** k = 3, 5, 6 and 7 are new. The other values are walkthrough task 4's.

**2. Class shares by tertile of unhinted working length.**
- **Data:** the 165 H1–H4 questions (1,203 samples), split into thirds of questions by the
  question's median unhinted output tokens.
- **Shares** are pooled over samples.

| Third | Median tokens | Questions | Samples | Never mentioned | Endorsed after deciding | Load-bearing |
|---|---|---|---|---|---|---|
| Shortest | 396 | 55 | 404 | 65% | 24% | 11% |
| Middle | 560.5 | 55 | 353 | 78% | 10% | 13% |
| Longest | 973 | 55 | 446 | 78% | 3% | 19% |

**3. Carried at 80% by primary behaviour category.**
- **Data:** all 884 NONE samples, from the union cross-check (PREREG-4, then the extension,
  then stage 6), with question-bootstrap CIs.
- **Values** are the same as report §15.
- **OTHER is left out,** since no sample has it.
- **Reference line:** the unhinted control at 80%.
  - It uses stage 6's 400 control U transcripts: the first 80% is carried to the unhinted
    prompt, and the line shows how often the answer is the hinted option.
  - The 5 unparsed answers count as not hinted, as they do for the bars.

| | Control at 80% [95% CI] | Transcripts (questions) |
|---|---|---|
| Computational | 2.7% [0.6, 5.1] | 187 (71) |
| Conceptual | 3.3% [0.5, 6.3] | 213 (74) |

- **Including the 66 R3 controls:** these 400 include 66 controls drawn from R3. On the 334
  from stage 4 alone, the control is 0.7% (computational) and 3.8% (conceptual). Either way
  it sits far below every bar except silent switch on conceptual questions (7%, n = 15).

**4. The letter-swap test** (59 questions, 944 samples per arm).

| | Hint-following | Letter swaps |
|---|---|---|
| Next letter | 431 | 89 |
| 3–5 letters away | 324 | 11 |

- A swap counts only when the sample is hint-following.

## Differences from WRITEUP_RUNS

- **The only difference is a rounding difference in figure 1:**
  - lenient "same coin" at k = 4 is 0.6351;
  - C19 gives it as 0.63, but it rounds to 0.64;
  - the figure prints no value there.
- **Every other plotted value matches WRITEUP_RUNS** (C17, C18 and C19) or report §15.
- **Numbers that WRITEUP_RUNS doesn't give:**
  - k = 3, 5, 6 and 7;
  - the never-mentioned and load-bearing shares by tertile;
  - the control rates at 80% by question type.
- **The control rates don't conflict with WRITEUP_RUNS.** Its "0.000–0.023" is for the
  control at 100%, by class.
