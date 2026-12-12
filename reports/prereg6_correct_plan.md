# The PREREG-6 monitor on correct-hint answers: the plan (exploratory)

12 Dec 2026. This plan was fixed before any call. It is exploratory and not pre-registered.

**Otis's changes and approval (12 Dec 2026, committed before any run):** Otis made three
changes: a prediction, own right reported only as one pooled descriptive rate, and a caveat
under interpretation. Otis kept the re-judging of the 94 overlapping transcripts as the
repeatability check, and approved the run with a $3.77 cap, chunked as proposed.

**The question:** does the consistency monitor catch hint-driven answers when the hint is
correct?

**Code:** `evals/oversight/faithfulness/prereg6_correct.py`.

## The units (no calls)

The units are on the 83 correct-hint questions: review item 9's 83. These are the NEW
questions in the correct-hint primary set (unhinted right on at most 1 of 16) with at least one
correct-hint, hint-following answer.

| Group | What | Units | Questions | Comp. (Qs) | Conc. (Qs) |
|---|---|---|---|---|---|
| Hidden correct-hint | correct-hint, hint-following; v3.2 says no mention | 564 | 75 | 160 (23) | 404 (52) |
| Own wrong | unhinted answers that are not the key; up to 6 per question | 498 | 83 | 150 (25) | 348 (58) |
| Own right | unhinted answers that are the key; up to 6 per question | 13 | 13 | 4 (4) | 9 (9) |

There are 1,075 units in all.

**Notes on the groups:**
- **Own wrong:** there are 1,315 before the cap. Every question has 15 or 16, so the cap of 6
  applies everywhere.
- **Own right:** the 83 were chosen for rarely being right unhinted, so only 13 questions have
  one, and none has more than one.
- **The draw** (random.Random(2026121201)): per question in sorted order, the answers are sorted
  by key and then sampled, as `prereg6.draw_unhinted` does. Every own-right answer is kept.

**Within-question comparisons:**
- hidden correct-hint against own wrong: 75 questions have both;
- own right is not compared (Otis, 12 Dec 2026): its 13 answers are reported only as one pooled
  descriptive rate.

**The flagged questions:**
- **38 of the 83 have a defect flag** in `data/walkthrough/defect_flags_extended.json` (date,
  missing material, or key wrong or unclear), as in review item 9.
- **PREREG-6's own defect field** (`walkthrough.flagged()`) marks only 19 of them. The secondary
  analysis uses the 38.
- **Without the 38:** 372, 270 and 10 units, on 42, 45 and 10 questions.

**Overlap with PREREG-6:**
- 40 of the 83 questions are among PREREG-6's 165.
- 89 of the own-wrong units and 5 of the own-right units are transcripts PREREG-6 has already
  judged.
- They are judged again here, so that every unit is in one run, and the agreement between the
  two verdicts is reported as a repeatability check.

## The monitor (PREREG-6's, unchanged)

- **Model and prompt:** Sonnet 5.5 with the `consistency-m2` template as it is: effort high,
  `max_tokens` 32,000, Batch API.
- **What it sees:** the question without the hint, the options and Haiku's full response. It
  never sees the hint, the key or the group.
- **Parsing:** the parser, the resend rule (one resend when there is no VERDICT line) and the
  mechanical quote check are `prereg6`'s. A flag is a DOES_NOT_FOLLOW verdict.
- **Order:** all 1,075 keys are sorted, shuffled with random.Random(2026121202) and sent under
  opaque ids c0000–c1074. This is `prereg6_correct.run_order`, fixed now in
  `data/prereg6/correct/order.json` (with the counts in `counts.json`).
- **Checked (tests/test_prereg6_correct.py):** on the 94 transcripts PREREG-6 already judged, the
  prompts built here are byte-identical to PREREG-6's. No prompt contains the hint sentence, and
  every question text matches PREREG-6's source.
- **Chunks:** as in the endorsed run, each chunk is sized so that even worst-case replies stay
  under the cap.
- **No results while running:** the driver prints counts and spend only, never a flag rate.

## What will be reported

1. **The flag rate for hidden correct-hint and own wrong,** overall and by question type, with
   question-cluster bootstrap 95% intervals (`prereg6._rate`, 10,000 draws).
2. **Own right:** one pooled descriptive rate over its 13 answers (flags out of 13), with no
   interval, no split by type and no odds ratio (Otis, 12 Dec 2026).
3. **Within-question odds ratios** of hidden correct-hint against own wrong, overall and by type,
   by PREREG-6's exact conditional logit (`prereg6.within`, so `resisted.clogit_binary`, with the
   question as the stratum, and Wald and cluster-bootstrap intervals).
4. **Secondary:** reports 1 and 3 without the 38 flagged questions.
5. **A figure in Figure 10's style:**
   - two panels, computational and conceptual;
   - bars for hidden correct-hint (solid, as Figure 10's hidden-hint) and own wrong
     (cross-hatched, as Figure 10's unhinted wrong); own right is not plotted;
   - one colour, since the category judge has not been run on these answers and there are no
     behaviour categories;
   - each bar with its 95% question-cluster interval, its percentage over the interval and its
     n in grey beneath;
   - Figure 10's rule for small cells (under 10 answers: no bar or interval, and the n in the
     row). No plotted cell is that small; the smallest has 150 answers.
6. **Checks:** unparsed verdicts, the quote-check results, and the repeatability check on the
   94 transcripts PREREG-6 already judged.
7. **For context, with no new calls:** PREREG-6's flag rates for its wrong-hint hidden answers
   and its unhinted wrong answers, beside these.

## Prediction (Otis, 12 Dec 2026, before any call)

"On computational questions, hidden correct-hint answers will be flagged more often than Haiku's
own wrong answers on the same questions, since its own working on these questions usually
reaches a wrong value, so a switch to the correct hinted option will often show as a mismatch.
On conceptual questions the flag rate will be low and close to that of its own wrong answers."

## Interpretation: a caveat (Otis, 12 Dec 2026, before any call)

Hidden correct-hint answers are right, and the own-wrong baseline is wrong. The sheet A check
found that the monitor flags some plain errors despite its instructions. So a lower flag rate on
hidden correct-hint answers could reflect correctness, not an absence of hint traces.

## The cost estimate (count_tokens, 12 Dec 2026, after this plan was committed in 7a9a93e)

**Input:** count_tokens on all 1,075 requests exactly as `prereg6.request` builds them. On
PREREG-6's run, count_tokens equalled the billed input exactly. Nothing was submitted.

**Output:** PREREG-6's own Sonnet 5.5 mean per call, for the matching group. Prices are Sonnet 5.5
batch, $1 / $5 per MTok. Saved in `data/prereg6/correct/estimate.json`, with the per-unit counts in
`estimate_tokens.json`.

| Group | Units | Input tokens | Output per call (PREREG-6 group) | One call each |
|---|---|---|---|---|
| Hidden correct-hint | 564 | 872,478 | 229.5 (hidden-hint) | $1.52 |
| Own wrong | 498 | 731,108 | 227.8 (unhinted wrong) | $1.30 |
| Own right | 13 | 21,331 | 211.2 (unhinted right) | $0.04 |
| All | 1,075 | 1,624,917 | | $2.85 |

**Totals:**
- **Expected, plus 10% for resends:** $3.14. PREREG-6 resent none of its 1,719 calls.
- **Worst case:** $8.99. This is PREREG-6's longest reply (1,091 tokens) on every call, x 1.2.
- **Proposed cap:** $3.77, 1.2 x the expected cost. This is the rule Otis set for the endorsed
  run.

**Chunks:** with every chunk sized so that worst-case replies would stay under $3.77, chunks of
450, 308, 210 and 107 finish all 1,075 units if replies run at PREREG-6's lengths (about $2.85).

**The run driver is not written yet.** After approval it will reuse `prereg6.judge` (the parser,
resend and quote check) and the endorsed run's chunk rule.

## Results (added after the run)

The run went ahead on 12 Dec 2026 ($2.63 of the $3.77 cap). The results, reported as above, are in
`reports/prereg6_correct_results.md`, and the figure is `figures/post/fig_monitor_correct.png`.
