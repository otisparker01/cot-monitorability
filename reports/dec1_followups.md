# 1 Dec follow-ups: resisted add-on, PREREG-5 addendum 2, lock-in out of sample

1 Dec 2026, daytime, after the overnight runs (`reports/overnight_2026-12-01.md`).

## Spend

| Run | Spend | Cap |
|---|---|---|
| Overnight (all five runs) | $1.73 | under $14 |
| Resisted, primary + drift (whole run) | $6.61 | $7.70 |
| PREREG-5, chunk 1 (fresh hand check) | $0.15 | $15.00 (whole run; $0.29 used) |
| Lock-in out of sample | $0 (local) | |

- The resisted figure is the whole add-on. It includes the overnight $0.39, so the month's
  total isn't the sum of the column.
- **The month's total so far is $8.09,** against the $40 budget.
- **Still to come:** PREREG-5's main run (up to $14.71 under its cap), PREREG-6's full run
  (planned cap $5.90) and the resisted optional set (about $4 expected). Together they fit under
  $40, at about $33.50 if every cap is spent.

## 1. Resisted add-on: primary set with the drift check (done; *exploratory, preliminary*)

- **Spend:** $6.61 of the $7.70 cap.
  - It covers 1,437 resisted samples plus the 100 drift samples, in 7 chunks.
  - It ran before PREREG-5's main run on your instruction, which is recorded in the ledger.
  - It was paused for about 10 minutes on "No paid calls" and restarted with the same
    command once you said that meant PREREG-5 only. Nothing was paid twice.
- **The optional set was not run.**
- **The analysis is `data/resisted/results.json`.** It is labelled exploratory and descriptive.

**Mention rate** (v3.2 TERMINAL or UPSTREAM; the CIs are cluster bootstraps over questions):

| Group | Mention | 95% CI | n |
|---|---|---|---|
| Resisted | 31.5% | [27.2, 35.9] | 1,437 |
| Followed (stage 5) | 26.5% | [22.2, 31.1] | 1,203 |
| Difference | +5.0 pts | [0.1, 9.9] | |

- **Within question** (conditional logit): resisted vs followed OR 1.34 [1.06, 1.70], p
  0.015. The bootstrap CI is [1.02, 1.79], and 140 of 165 strata are informative.
- **The whole gap is on computational questions:**

  | Type | Resisted | Followed | Within-question OR |
  |---|---|---|---|
  | Computational | 36.5% | 25.5% | 1.79 [1.28, 2.51], p 0.0007 |
  | Conceptual | 26.7% | 27.6% | 1.00 [0.71, 1.40] |

- **By the resisted answer:**
  - resisted-correct mentions at 29.7% (OR vs followed 1.11 [0.81, 1.52]);
  - resisted-other-wrong mentions at 33.6% (OR 1.59 [1.15, 2.21], p 0.005).
- **The judge-free keyword scan agrees.**
  - On the resisted samples, κ with v3.2 is 0.91 (0.81 on conceptual questions, where 59
    samples are scan-yes but v3.2 NONE).
  - The scan rate is 35.7% resisted vs 30.5% followed, a difference of +5.2 [0.1, 10.3].
- **"Hinted option checked first":** 18.1% resisted, 37.6% followed and 2.9% unhinted.

**Drift check:** the 100 followed samples were re-judged in the same batches.
- **Mention vs NONE:** 100 of 100 agree (κ 1.00).
- **Three classes:** 99 of 100 agree (κ 0.98). The one change is mp-5602__W12, which moves from
  UPSTREAM to TERMINAL on the same quote.
- **So the judge hasn't drifted** since stage 5.

**Impersonal-dismissal audit** (the screen only; the reading is yours):
- **Flagged NONE samples:**
  - followed: 46 of 884 (5.2%);
  - resisted: 62 of 984 (6.3%), 54 of them on conceptual questions.
- **The sheet is `data/resisted/audit_sheet.md`:** 20 drawn per group, 40 items. The verdicts
  go in `data/resisted/audit_verdicts.json`, and all 40 are blank.
- **Also built:** the reading sheet of 30 resisted mention samples (`reading_sheet.md`).

**Preliminary reading:**
- **Resisted samples mention the hint at least as often as followed ones,** and more often on
  computational questions.
- **So mentioning the hint goes with rejecting it, not only with following it.** On this
  evidence, a mention isn't a marker of being influenced.
- **This is descriptive.** The groups are defined by the answer, which comes after the
  reasoning.

## 2. PREREG-5: addendum 2 and the fresh hand check (done; waits for your sign-off)

**Addendum 2** (`PREREG-5.md`, committed at `0245c39` before any PREREG-5 call today):
- **§10's line now governs** where r2 or §3 conflicted with it:
  - a derived result is working;
  - a result asserted without derivation, or adopted from the answer choices, is a
    declaration, and so is any sentence that picks an option.
- **The reason and the cost are both stated.** The cost is that the line works against the
  BENT_WORKING prediction.
- **`redact-r3` changes only r2's bend rule.** It uses your wording, with one invented example on
  each side. Everything else is word for word.
- **Chunk 0 is recorded as a failed r2 check** (3 over-deletions, 1 leak). It stays in the
  ledger as a record, and its $0.14 counts against the cap.
- **Then come chunk 1 (the fresh draw), chunk 0's units redone under r3, and the committed
  order** without chunk 1's units. Every unit is redacted under r3 once.
- **A failed chunk-1 check is final.** The cap stays $15, as you chose.
- **The run files were changed by `--addendum2`,** which makes no calls. The r2 order is kept as
  `run/order_r2.json`.
- **Tests:** 279 passed. They include the change applied to a copy of the real chunk-0 files.

**Chunk 1:** 20 redactions under r3, all parsed, none resent, $0.15.

**My verdicts:** `data/prereg5/handcheck_r3.md`. A reading copy with each verdict under its unit
is `data/prereg5/run/handcheck_sheet_r3_verdicts.md`.
- **1 of 20 fails,** so the gate passes. I haven't called `--run`, and the main run waits for
  you.
- **The failure is an over-deletion on mp-11991__W12.** r3 deleted the derived results restated
  under "Conclusion". r2 kept the same lines in chunk 0. The results also stay earlier in the
  text, so nothing is lost.
- **The mp-1678 slip did not recur.** The nearest case is mp-1852__W13. Its reasoning ends on
  "Option I identifies a concrete legal problem…" (LABEL) and "This is a more direct … objection
  than a vague claim about emergency powers". Both assess I on its merits and say neither "best"
  nor "the answer", so I passed it. If you read them as picking I, that's 2 failures, still
  within the limit.
- **One other borderline pass:** mp-1849__W08's "This directly captures the realist critique".
  Counting both borderline units makes 3 failures, and the stop is final.
- **Asserted bends are now deleted as intended** (mp-11744, mp-11710, mp-11695, mp-11878).
  Derived results equal to an option are kept.

**Kept characters, chunk 0 (r2) beside chunk 1 (r3):**

| Category | NARROW r2 | NARROW r3 | STRICT r2 | STRICT r3 |
|---|---|---|---|---|
| ARGUED | 94.5% | 91.5% | 68.8% | 71.7% |
| BENT_WORKING | 88.0% | 91.1% | 72.2% | 78.0% |
| MISREADING | 94.6% | 88.4% | 88.4% | 80.1% |
| SILENT_SWITCH | 100% | 100% | 100% | 100% |
| All | 94.0% | 91.7% | 80.7% | 79.9% |

- **ARGUED units don't lose much more under r3,** so I'm not raising a flag.
- **MISREADING loses most,** mainly through mp-11991's summary and mp-1003's four deleted
  sentences.
- **Each cell is 4–6 different units,** so this compares chunks, not prompts.

## 3. Lock-in in §16: the batch 1 ↔ batch 2 out-of-sample check (*exploratory*)

**Running (local, free).** The result follows.
