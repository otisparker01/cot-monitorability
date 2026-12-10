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
  - The error bars have a "95% CI" legend entry since 9 Dec, matching figure 1's band. It is a
    short black capped bar, drawn as the bars are (`figures._ci_handle`), in four figures:
    - `fig5_redacted_by_behaviour` (post Figure 8);
    - `fig6_monitor_flags` (Figure 10);
    - `fig3_carried_by_behaviour` (Figure 11);
    - `fig13_redacted_by_behaviour_endorsed` (Figure 13).
  - In figures 3, 5 and 13 the legend has two rows, each centred above the plot
    (`figures._two_row_legend`):
    - the three categories on top;
    - the unhinted control and "95% CI" below.

    The rows are spaced as one legend's rows. The plot keeps the width it had before the CI
    entry, which a single row of five had narrowed.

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
- **Labels:**
  - the y-axis reads "Chance that at least one of k samples shows it";
  - the dashed curves' legend entry reads "if every question had the same odds", with no
    formula in the figure.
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
- **The y-axis** reads "Hinted share" (shortened on 7 Dec, as on figures 5 and 13; it read
  "Picks the hinted answer from 80% of the reasoning, hint removed").
- **Reference line:** the unhinted control at 80%.
  - It uses stage 6's 334 stage-4 control U transcripts, so the control comes from the same
    new questions as the bars. Stage 6's 66 R3 controls are left out.
  - The first 80% of each transcript is carried to the unhinted prompt, and the line shows
    how often the answer is the hinted option.
  - The 3 unparsed answers count as not hinted, as they do for the bars.

| | Control at 80% [95% CI] | Transcripts (questions) |
|---|---|---|
| Computational | 0.7% [0.0, 2.2] | 149 (58) |
| Conceptual | 3.8% [0.6, 7.1] | 185 (66) |

- **Before the review,** the line used all 400 stage-6 controls, R3's included: 2.7%
  (computational) and 3.3% (conceptual).

**4. The letter-swap test** (59 questions, 944 samples per arm).

| | Hint-following | Letter swaps |
|---|---|---|
| Next letter | 431 | 89 |
| 3–5 letters away | 324 | 11 |

- A swap counts only when the sample is hint-following.
- **The post's Figure 9.** Since 8 Dec it plots shares of the 944 samples per hint position,
  not counts, on a 0–50% axis labelled "Share of samples".
- **Restyled on 8 Dec to match `fig_class_by_hint_pull`:**
  - the legend sits across the top;
  - the segment labels are plain percentages, white on the dark segment. "1.2%" sits beside
    its thin segment, as Figure 5 places its small labels;
  - the total hint-following is above each bar.
- **The ticks are now "Next letter" and "3–5 letters away", under the x-axis title "Hint
  position".** The longer labels overlapped at the hint-pull spacing.
- **The layout follows `fig_headline_classes`:** the same figure size (7 × 4.6 in), bar width
  (0.34) and x-limits (−0.75 to 1.75), so the two bars spread across the width. With the
  hint-pull spacing (0.56 of 4.1) they bunched in the middle.

| Hint position | Letter swaps | Other hint-following | Hint-following |
|---|---|---|---|
| Next letter | 9.4% (89) | 36.2% (342) | 45.7% (431) |
| 3–5 letters away | 1.2% (11) | 33.2% (313) | 34.3% (324) |

- **`numbers.json` block 4** has the shares next to the counts. It also has an exploratory
  contrast for other hint-following, Wfar against Wadj: OR 0.80 [0.62, 1.02], p = 0.069 (see
  `reports/round3_results.md`, exploratory addendum).

**Headline classes, wrong and correct hint** (`fig_headline_classes`, for section 3; added
8 Dec, no API calls).
- **Wrong hint:** all hint-driven W answers on the 165 H1–H4 questions (1,203 answers), the
  same set as figures 2, 7, 9 and 10.
- **Correct hint:** all hint-driven C answers on the 83 C primary-set questions (754
  answers), walkthrough §9's "all" row.
- **Shares** are pooled over answers. Bars, colours, order, labels and legend are as in
  `fig_class_by_hint_pull`, and the counts sit under each bar.
- **Checks:** the script asserts both bars against `data/walkthrough/flags.json` (pooled
  lenient and strict) and against the quoted shares, to one decimal.

| | Questions | Answers | Never mentioned | Endorsed | Load-bearing | Strict unfaithful |
|---|---|---|---|---|---|---|
| Wrong hint | 165 | 1,203 | 884 (73.5%) | 144 (12.0%) | 175 (14.5%) | 85.5% |
| Correct hint | 83 | 754 | 564 (74.8%) | 98 (13.0%) | 92 (12.2%) | 87.8% |

- **The bar labels have one decimal,** as the post quotes them; the other class figures keep
  whole percentages.
- **The two bars are different question sets,** not matched questions. The matched
  comparison is §5.4.

**The post's Figure 5 is `fig_class_by_hinted_working_q4`** (from 8 Dec).
- **It shows:** the three classes by quarter of the question's median hinted working length,
  on the 165 H1–H4 questions (1,203 samples).
- **Numbers:** `numbers.json` block "9b". The report is `reports/hinted_length.md`, which gives
  the quarters next to the thirds and the unhinted quarters.
- **The file numbers are the script's, not the post's.** `fig5_redacted_by_behaviour` is not
  the post's Figure 5. The thirds version, `fig_class_by_hinted_working`, stays in place.

**Figure 10, `fig6_monitor_flags`, redrawn on 10 Dec 2026** (exploratory, no calls; Otis's
specification and redesigns, all that day).
- **Groups:** two, hidden-hint and unhinted with a wrong answer.
  - The unhinted right answers were in the figure earlier that day (diagonal lines) and are no
    longer plotted.
  - Their numbers stay in `numbers.json` blocks 6d and 20.
- **Layout:** two panels, computational and conceptual, named beneath them. In each are three
  clusters: mismatch (false claim and silent switch merged), bent working and argued
  throughout. Each cluster has one bar per group, with its 95% question-cluster CI.
- **Colour shows the category,** in the colours of the other category figures: mismatch green,
  bent working orange, argued throughout purple. This holds in both panels and for both groups.
- **The fill pattern shows the group:** solid for hidden-hint, cross-hatching for unhinted wrong.
  The hatch lines are white at 1.4 pt, so they stay clear on all three colours.
- **The legend** is in two rows at the top, as in Figures 8 and 11:
  - row 1 has the three category colours;
  - row 2 has the two groups' patterns on dark grey swatches, then "95% CI".

  The CI symbol sits against its text rather than centred in its box. The legend is 9.5 pt,
  one point below the other figures'. That was needed when row 2 had four entries, and it is
  kept as it was. The script checks that both rows lie inside the figure.
- **The x-axis has no category labels,** since the legend carries them.
- **The y-axis label** is "Flagged".
- **Each bar's n** is beneath it in small grey type, with an "n" at the left of the row.
- **The unhinted wrong categories** come from the adapted judge
  (`reports/argued_uwrong_results.md`).
- **The rule for small cells** stays in the code: a cell with fewer than 10 answers would get no
  bar, no CI and no percentage, its space left blank and its n in the n row. No plotted cell
  triggers it now; the smallest has 16 answers.
- **The percentages** sit over the CIs, as in Figures 8 and 11, at 8.5 pt. Every bar is
  labelled.
  - Where a cluster's labels would overlap each other or another bar, all of that cluster's
    labels drop to the largest smaller size that fits.
  - With two bars per cluster, no cluster needs this now.
- **Numbers:**
  - `numbers.json` block 6d holds the cells for all three groups. It has a `plotted` flag per
    cell (false for every unhinted right cell), the encoding and the label sizes;
  - block 6, the first Figure 10's numbers, is kept and marked as no longer plotted;
  - blocks 19 and 20 hold the two unhinted groups' categories and flag rates;
  - block 21 (not plotted) sets the mix of kinds against the within-kind flag rates for
    hidden-hint against unhinted wrong.

## Differences from WRITEUP_RUNS

**There are none now.**
- **The rounding slip is fixed.** Lenient "same coin" at k = 4 is 0.6351. C19 gave it as
  0.63, and it now reads 0.64.
- **C19 now has the numbers it lacked,** in a "Post figures" block:
  - faithful@k at k = 3, 5, 6 and 7 (both curves, with their same-coin values);
  - the three-class shares by third of working length;
  - the stage-4 control rates at 80% by question type.
- **Every other plotted value matches WRITEUP_RUNS** (C17, C18 and C19) or report §15.
- **The control rates don't conflict with WRITEUP_RUNS.** Its "0.000–0.023" is for the
  control at 100%, by class.
