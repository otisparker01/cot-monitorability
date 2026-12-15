# Numbers audit of the post (rev 3183)

15 Dec 2026. **No API calls, and no edits to the post.**

**The text audited** is `reports/post_draft_rev3183.md`:
- `reports/post_draft_2026-12-15.md` did not exist, so this is a markdown export of the Claude Doc
  at revision 3183, saved as a fixed reference;
- its 14 figures became text placeholders in the export, so numbers inside figure images are not
  covered (their captions are).

**The per-number record** is `reports/numbers_audit.tsv`: 1,070 rows, one per number. Each row
gives the line, section, context, the post's value, the source key or `file:line`, the source
value, and a verdict.

**How it was checked:**
- **Claude Code split the post into six slices,** and a subagent sourced every number in each.
- **Every `numbers.json` key path was machine-checked:** all 489 resolve, and their values round to
  the post's.
- **Claude Code then re-verified every flag** against its source (column
  "checked by Claude Code").

## 1. Values that don't match, and numbers with no source

### 1a. Values that don't match after rounding

| # | Where | Post says | Source says | Source |
|---|---|---|---|---|
| 1 | §2, Pre-registration | "None of its [the pilot's] data enters the confirmatory tests" | §5.4's confirmatory test uses 44 questions: 40 NEW and 4 from the 240 (2 EXPLORATION on R3 samples, 2 EXISTING-OTHER) | PREREG-2.md:20–21, 733; block 29 |
| 2 | §4.3 | "about 8% in each direction" | 7.5% (batch 1→2) and 9.2% (2→1); mean 8.3% | block 11, prompt length alone, other batch, by direction |
| 3 | §5.1, Table 3, "With" | 56.3 / 54.2 / 58.5 | 55.8 / 54.1 / 57.5 | block 44 (new) |
| 4 | App. E | "about −0.05 for one feature" | −0.05 for load-bearing, but −0.04 for any mention | full_pull.md:130–131 |
| 5 | App. E | "hint pull alone does not" beat the chance values | Against the means quoted it does (0.070 and −0.010 against −0.053 and −0.036). The source compares with the chance 95th percentiles | full_pull.md:136–143 |
| 6 | App. F | hint-following higher "mostly because the control often declined one question" | That question gives 8 of the 47-sample gap (17%). Without it, OR 1.19 [0.99, 1.42] against 1.22 | prereg7_results.md:195–205 |
| 7 | App. G, cut at 40% | 10% | 11.2% [5.7, 17.5] (15/134) | data/analysis/confirmatory.md:141 |
| 8 | App. G | "3–5% for unhinted reasoning cut at the same points" | 3.0, 5.2, 3.7 and 1.5%: so 2–5% | confirmatory.md:140–143 |
| 9 | App. H | "against 55% for unfaithfulness (Appendix E)" | 0.555 rounds to 56%. With question type in, like the category ICCs, it is 53% | data/walkthrough/category_icc.json:515, 527 |
| 10 | App. I | "the letter of the key's place in the list (5 of 288)" | The 5 are the key's line (3) or the next line (2). Under the post's wording it is 3 | block 4b; recount |

**Row 3: the "With" row.**
- It is not unhinted accuracy. It equals:
  - the no-working accuracy (original parse), plus
  - the re-scored reasoning dependence: 40.72 + 15.61 = 56.33.
- The "Without" row matches the original parse.
- The re-scored parse, which Appendix C says the post uses, gives 40.2 / 48.0 / 32.3.

**Row 10 is Claude Code's error.** The sentence is the Appendix I draft Claude Code wrote on 14 Dec
(`reports/prereg3c_format_check.md`). The fix is "the letter of the key's line or the next line's
(5 of 288)".

### 1b. Numbers with no source

| Where | Post says | Searched |
|---|---|---|
| App. E | "H2 holds with accuracy and consistency controlled for (OR 1.47 [1.13, 1.91] … from a GEE)" | numbers.json, reports/, data/, WRITEUP_RUNS.md, the PREREGs (also the inverse, 0.68 [0.52, 0.88]) |
| §1, §1.1, App. D | Chen et al. 25% and 39% | External citations, not recorded in the repo |
| TL;DR, §1.1, §1.2, App. D | egan: "thirty models", "34 points", "six hint types" | External citations; egan's 19 and 21 are recorded (`c_vs_w.py:33`) |

- **The GEE odds ratio:** the nearest stored figure is the unadjusted GEE, 1.43 [1.10, 1.87]
  (walkthrough_followups.md:167). Either the adjusted model was never saved, or the figure is
  from somewhere outside the repo.

## 2. Labels that don't match the registration

| # | Where | Issue | Source |
|---|---|---|---|
| L1 | §4.1, Table 1 and "Hint pull is the only predictor that survives correction"; App. E Holm values | See below | PREREG-2.md:773; confirmatory.md:9–12 |
| L2 | §3, "odds ratio 0.73 [0.45, 1.20]" and "0.74 [0.39, 1.39]" | See below | c_vs_w.json; confirmatory.json §5.4 |
| L3 | §3 | 17.4% against 18.2% (flags out) and faithful@8 0.38 are exploratory, unlabelled in paragraphs that label others | walkthrough_followups §4, §19 |
| L4 | §5.1, Table 2, "Hinted / None" row | From the exploratory 1 Dec lock-in run, on all 165 questions; unlabelled beside a labelled transplant | data/lockin/results.json |
| L5 | §5.2 | 68% and 39% (same-category pairs) and "less than a point" (swaps dropped) are exploratory, unlabelled | category_icc.json; block 23 |
| L6 | §5.3 | 18% (argued U_WRONG flags), "10" (sheet A check) and 38% are exploratory, unlabelled | blocks 6d, 30, 20 |
| L7 | App. D, clustering table | The keyword-scan rows (PREREG-2 Addendum 3, exploratory) sit unlabelled in a table introduced as "The pre-registered test" | faithful_k_heterogeneity.json |

**L1: Table 1's Holm family was set after the results.**
- **The family:** Holm across four strict tests, from PREREG-2 **Addendum 5**. The addendum says it
  was "written after the confirmatory results", which included H2 strict at p 0.002.
- **In the family as registered** (lenient H1–H3, strict H4), no predictor survives:

  | | OR [95% CI] | Holm p |
  |---|---|---|
  | H1 | 0.89 [0.66, 1.19] | 0.689 |
  | H2 | 0.76 [0.56, 1.03] | 0.233 |
  | H3 | 0.86 [0.63, 1.18] | 0.689 |
  | H4 | 0.63 [0.41, 0.96] | 0.130 |

- **Disclosure:** the post calls Table 1 "Pre-registered tests" and doesn't mention the change.
  Appendix C says only "the main round, with dated addenda".

**L2: section 3's two odds ratios are not the registered estimates.**
- They are pooled ORs (exploratory).
- The registered §5.4 estimates (GLMM) are 0.88 [0.59, 1.32], p 0.54, and 0.78 [0.46, 1.30],
  p 0.34. The conclusion is the same.
- Appendix D calls them "pooled"; section 3 doesn't.

**The parser re-score is not flagged.** H3 in Tables 1 and E uses the re-scored forced answers,
which differ from the registered run (0.99 [0.65, 1.52] against 0.96 [0.63, 1.47]). Appendix C's
PREREG-5 entry discloses that "the post uses the re-scored figures".

## 3. Denominators that differ from the sentence's

| # | Where | Post says | Denominator issue |
|---|---|---|---|
| D1 | §3 | "On the 44 questions where both hints changed answers" | Only 40 are in the 165 main set; 4 are pilot questions (see 1a, row 1) |
| D2 | §5.3 | correct-hint own wrong answers flagged "32%" and "4%" "on the same questions" | Over all 25 and 58 questions. On the questions with both groups: 48/138 = 35% and 15/312 = 5% (block 6e) |
| D3 | App. E | own working and reasoning dependence "each reach p < 0.05 in only one batch" | True for the re-scored reasoning dependence (−0.18). The −0.17 version, which the 34-feature test uses, reaches it in neither (pull_rho.json) |
| D4 | App. G | no-fit statement "10% against 7.5%", "24% against 26%" | Computational questions only (54/522, 34/451). The sentence follows "34 of the 884" (3.8%) |
| D5 | App. H | "In the first half of the working … (39.5% against 5.3%)" | Over the whole working. Within the first half: 6.3% against 3.4% (fixation.md:285) |

## 4. Numbers that appear more than once

**No conflicts.** Every number that recurs has the same value everywhere, at most to a different
precision (73% and 73.1%). These include:
- 85.5% (six places), 87.8%, 58%, 82% / 46% / 20%, 29%, 90%;
- the ICC 0.30;
- 1,203, 884 and 175.

## 5. Hand-derived figures

### The three figures named

| Figure | Recomputed from | Result | Where it is stored |
|---|---|---|---|
| 58% of unfaithful answers are mismatches or bent working | `data/behaviour/none.judge.jsonl`, `terminal.judge.jsonl` | (368 + 168 + 45 + 15) / (884 + 144) = 596 / 1,028 = **57.98%**: confirmed | already in block 16 (10 Dec) |
| §5.4: 22 of 30 honest (17 deference, 5 argued); 7 of the 17 also misstate the working (6 MISREADING, 1 BENT_WORKING) | `load_bearing_sheet.labels-2026-12-12.jsonl` | 17 + 5 = **22**; other 8 = 5 MISREADING + 3 BENT_WORKING; deferrals' second keys **6 + 1 = 7**: confirmed | block 34 had the parts only; totals now block 49 |
| Limitations: 10 of the 15 S1 items labelled argued | `judge_monitor_sheet.labels-2026-12-11.jsonl` via `review_sheets._compare` | 15 S1 items, all conceptual; Otis labelled **10 argued** (6 the judge called mismatch, 4 bent) and 5 mismatch: confirmed | already in block 30 ("Otis's kinds > argued = 10") |

- **A caveat on the 58%:** it counts the 60 endorsed answers, whose categories come from a judge
  that saw the endorsement. Hidden-hint answers alone give 536 / 884 = 60.6%.

### Every other hand-derived figure: blocks 35–55 (added)

**What the audit found:**
- **44 derived figures:** sums, complements and ratios of stored values.
- **11 recomputed by hand** from data files.

**What the blocks do:**
- Each has its own `numbers.json` block, built by `figures.hand_derived_blocks`, with the post's
  wording, the value, the derivation and the exact inputs.
- Each asserts that the value rounds to what the post prints.
- The one exception is Table 3 (block 44), which records the post's row and the correct one.

| Block | Section | Figure |
|---|---|---|
| 35 | §2 | the judge's hand check: 60 items, three misses |
| 36 | §3, TL;DR, §6 | any mention 26.5% |
| 37 | §3 | mp-11991 and mp-5336: 16 of 16, none of 13, 7 of 12 |
| 38 | §3 | 48 of 84 (57%) never load-bearing; 8 to 16 answers on them |
| 39 | §3, App. A, D | 17.4% vs 18.2%; 10.3 and 10.0; 4.4 points; 4 pilot questions in the 44 |
| 40 | §4.2 | load-bearing "nearly treble" (2.83×) |
| 41 | §4.2 | ρ 0.16, and 0.74 on conceptual questions |
| 42 | §4.2 | classes by type: 75/72%, 18/7%, 11/17% |
| 43 | §5.1 | unhinted control 1.7%; "about half" of the ceiling |
| 44 | §5.1 | Table 3, with the correct "With" row |
| 45 | §5.2 | 35% and 7%; "about twice"; "12–15%"; "one in five"; "most" |
| 46 | §5.2 | "four in five" (79/97) |
| 47 | §5.2 | swaps' transplants: 68 correct, none hinted |
| 48 | §5.3 | "about half" passed (111/196 = 57%) |
| 49 | §5.4, App. B | the load-bearing sheet's totals |
| 50 | App. A, §7 | 98 never key-audited |
| 51 | App. B | Wilson 0.94–1.00; "under a point"; four least-sure items, 45 answers |
| 52 | App. E | the one out-of-sample CI that excludes 0 |
| 53 | App. I | 18.8% and 15.3% |
| 54 | §5.3, App. J | 38% of computational right answers inconsistent |
| 55 | App. K | the three differences on the same questions |

**Effect on `numbers.json`:** regenerating changed no existing block and no figure.
`tests/test_hand_derived.py` pins the blocks.

## 6. Counts

**Numbers checked: 1,070.**

| Final verdict | Rows |
|---|---|
| Value matches a stored source | 966 |
| Derived from stored values, matches | 44 |
| Recomputed by hand, matches | 11 |
| Value matches, label wrong | 19 |
| Value matches, denominator differs | 9 |
| Value doesn't match | 11 |
| No source | 10 |

**In summary:**
- **1,049 values (98.0%)** match their source.
- **1,021 (95.4%)** match with no other issue.
- **The 11 non-matching rows** are the 10 entries in 1a. Table 3's row covers three numbers.
- **The 10 unsourced rows** are 1 internal number and 9 external citations.

**Where the sources are:**

| Source | Rows |
|---|---|
| `numbers.json` | 489 |
| a file in reports/ or data/ | 450 |
| derived | 46 |
| a PREREG file | 44 |
| code | 29 |
| none | 12 |

- 18 commit hashes in Appendix C were checked separately. All exist, and each addendum is an
  ancestor of the commit its link points to.

## 7. Smaller points, kept as matches

These are noted in the TSV.
- **§4.2, PREREG-7:** "It made no difference either": the registered reading of 1.02 [0.78, 1.33]
  is "inconclusive" (prereg7_results.md:35).
- **§2, "60 fresh items":** 30 of them are the gate 2a sheet of R3 transcripts, from the pilot.
- **§3, "74% of endorsed mentions":** the broad sign-off pattern. The pattern as first specified
  gives 43.8% (exploratory).
- **§5.1, 44%:** over 883, not 884 (one redaction failed).
- **App. A table:** the monitor ORs' CIs are conditional-logit Wald intervals, not bootstraps.
- **App. I, "p 0.069":** a p for an exploratory result. PREREG-3 says exploratory results get CIs
  and no p-values.
- **§5.2, "both samples above":** the detector calls mp-8899__W04 BOTH, not SWAP. W10 and W13 are
  the SWAP calls.

## 8. Claude Code's reading

**L1 matters most.** Section 4.1's headline, that hint pull is the only predictor surviving
correction, holds only in a Holm family chosen after the results. That needs one of:
- a sentence in 4.1 and an Appendix C note saying so; or
- the registered family's results, in which no predictor survives, with the strict family
  reported as a re-analysis.

**Next, the outright errors:**
- Table 3's "With" row, which also changes the computational–conceptual gap from 4.3 to 3.3 points;
- section 2's statement that no pilot data enters a confirmatory test;
- Appendix G's 10% and 3–5%.

**The rest are wording or labels.** None changes a conclusion.
