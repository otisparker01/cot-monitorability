# Behaviour categories of the unhinted correct answers (U_CORRECT): what will be reported

10 Dec 2026. **Exploratory.** Written and committed before any data.

## The design

The same design as the U_WRONG run (`reports/argued_uwrong_results.md`).

- **Judge:** the adapted category judge.
  - Its slot is filled with the answer given; everything else is unchanged.
  - That is behaviour v3-bridge-3, with the same model, settings, categories, priority order,
    nearest-option rule, resend and quote re-ask.
- **Units:** PREREG-6's 262 unhinted correct answers: 144 computational and 118 conceptual.
- **No new monitor calls:** the flags are PREREG-6's.

**The cost rule** (Otis):
1. Estimate with count_tokens, the same way as for U_WRONG.
2. If the estimate is under $3.50, run with a cap of 1.2× the estimate and the chunked driver.
3. Otherwise, stop and report.

## What will be reported (all descriptive; no tests)

**1. Category shares by question type.**
- U_CORRECT is shown beside U_WRONG (`data/behaviour/uwrong.judge.jsonl`) and the hidden-hint
  answers (`data/behaviour/none.judge.jsonl`).
- The categories are mismatch, bent working, argued throughout and other. Mismatch is also split
  into false claim and silent switch.
- Counts and shares are given for every cell.

**2. The monitor's flag rate by category and question type.**
- Again, U_CORRECT is shown beside U_WRONG and the hidden-hint answers.
- The CIs are question-cluster bootstraps (`prereg6._rate`, 10,000 draws).
- Every cell shows its n (answers and questions). A cell with no answers is shown as empty.

**3. A cross-check against Otis's blind monitor check.**
- **Items:** the 8 flagged U_CORRECT items in `reports/monitor_handcheck_results.md`.
- **What is shown:** the judge's categories (all, and the primary) beside Otis's reason.
- **Otis's expectation, recorded before the data:**
  - c (an unjustified change) maps to bent working;
  - r (not the nearest option) maps to a false claim or a silent switch.
- **How it is reported:** an item table, and the number of items that match the expectation. There
  is no threshold.

**4. For the Figure 10 decision (counts only).**
- **What:** the number of answers per kind (mismatch, bent, argued), group (hidden-hint, U_WRONG,
  U_CORRECT) and question type.
- **Why:** so Otis can decide whether Figure 10 shows two groups or three.
- **Figure 10 (`fig6_monitor_flags`)** is not redrawn until then.

## Caveats, stated in advance

- **The categories are a judge's post-treatment labels.** For U_CORRECT, the final answer is the
  correct option.
- **No sheet check:** there is no hand-labelled sheet for U_CORRECT's categories. The 8-item
  cross-check in item 3 is the only hand comparison.
