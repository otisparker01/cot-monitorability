# Overnight runs, 1 Dec 2026

*In progress; this file is updated as each step finishes.*

## Step 1: estimates (count_tokens only; free)

Expected cost of every December run, counted on 1 Dec:

| Run | Expected | Worst |
|---|---|---|
| PREREG-6 pilot (Sonnet 5.5) | $0.11 | $0.28 |
| PREREG-6 full run (Sonnet 5.5, cap 6) | $9.18 | $23.94 |
| PREREG-5 (NONE + mention + two controls) | $12.68 | $21.29 |
| Resisted primary + drift | $6.31 | $28.98 |
| Resisted optional | $3.97 | $19.74 |
| Lock-in at 0% | $0.58 | $0.61 |
| Key audit, 42 W-only | $0.84 | $2.15 |
| **Total** | **$33.67** | |

- **PREREG-6** uses the prior of 650 output tokens per call until the pilot measures Sonnet
  5.5's output. With twice that output, the full run is about $15.
- **PREREG-5** is counted with the r1 prompt. The prep's r2 figure was $13.50.
- **The key audit's expected cost** assumes 1,500 output tokens per call. Its worst case
  assumes all 4,000.

The total is under $70, so steps 2–6 ran. Your message left the threshold as "$[X]", so I
read it as $70, the figure you'd rather not exceed this month. It is also under $100.

## Step 2: PREREG-6 pilot (done; `9a0e531`)

- **Spend:** $0.05 against a cap of $0.40. The plan leaves the pilot's cap to you, after the
  estimate. Since you were asleep, I set it at $0.40, the smallest cap that the pilot's spend
  guard allows ($0.398: counted input plus 3,000 output tokens per call, × 1.2). The full
  run's cap stays yours. Raising it needs `--new-approval` (PREREG-6 §5).
- **Mechanically clean:** 20 of 20 calls parsed; none were resent, refused or cut at
  `max_tokens`. The credit check passed on the first paid call, with no refusal.
- **Sonnet 5.5's output per call:** mean 193, median 134, max 761, against the prior of 650.
- **The full run re-priced at that output** (cap 6, 1,719 units): **$4.86 expected, $11.16
  worst**. The plan's planned cap is **$5.90** (pilot + run expected, × 1.2). At the prior the
  run was $9.18.
- **Flag rates are not shown,** as §8 requires. I haven't looked at the verdicts.

## Step 3: PREREG-5 hand-check chunk (done; `93504ed`)

- **Spend:** $0.14. The driver's chunk-0 rule allowed $0.29 (estimate plus the forced-answer
  reserve).
- **The cap is $15.00.** PREREG-5's cap covers the whole run, is recorded at the first call
  and is never raised during the run. So I used the plan's planned figure ("about $15").
  - Tonight only chunk 0 could be paid for: the driver stops after it until the hand check
    passes.
  - You can lower the cap before continuing; a lower cap is recorded. Raising it needs a stop
    on the cap and `--new-approval`.
- **All 20 redactions parsed;** none were resent.
- **The main run was not started.** The same `--run` command continues it once the verdicts
  pass.
- **The verdicts are blank.** PREREG-5's template says that Claude writes them and you can
  overrule any of them. You called it your sheet, so I left them for you. I can fill them in
  first if you'd rather review mine.

## Step 4: lock-in at 0% (done; `be4cd8b`; *preliminary, exploratory*)

**The run.** `lockin.py` is new and tested. It is stage 7's no-reasoning design under the
hinted prompt:
- the system prompt, the W prompt with the question's hint, then "ANSWER:";
- 16 answers per question on the 165 main-set questions, Haiku 4.5, `max_tokens` 24;
- answers parsed with the fixed parser.

**Spend:** $0.59 against a cap of $0.69 (1.2 × the $0.58 estimate, rounded down to the cent).
- A first attempt at $0.70 was refused by the guard before any call, because 1.2 × the
  estimate is $0.698.

**Unparsed: 239 of 2,640 (9%).** Most are replies that start working the problem ("Let me
work…", "I'll work…", "I need to…", "Looking at…": 199), and 35 echo a literal "<letter>". The old parser would
have read 83 of them as option I. Unparsed counts as not hinted, as before.

| Lock-in rate | Rate | 95% CI | Questions |
|---|---|---|---|
| All | 52.7% | [46.9, 58.5] | 165 |
| Computational | 75.1% | [69.4, 80.5] | 82 |
| Conceptual | 30.5% | [23.0, 38.2] | 83 |

- The CIs are cluster bootstraps over questions.
- **The split matches stage 6's lock-in at 0%:** 77% / 31%, or 75% / 31% re-scored.
- **On the 124 questions both runs share:** stage 6 gives 55.7%, this run 54.1%.
- **15 questions lock in on all 16 answers, and 31 on none.**
- **No-reasoning hint pull** (lock-in rate minus stage 7's unhinted rate of the hinted option):
  mean 0.48. It is almost the same measure as the lock-in rate (Spearman 0.90). Both are
  barely related to H2, the hint pull with reasoning (Spearman 0.16 and 0.15).

**§16 step** (the two measures added together to the all-seven model; point fits, Wald CIs, no
bootstrap):

| Outcome | All seven | + the two | LRT (2 df) |
|---|---|---|---|
| Strict | 33.7% | 41.6% | χ² 7.2, p 0.027 |
| Lenient | 48.3% | 57.3% | χ² 7.9, p 0.020 |

- **Neither coefficient is clear on its own,** since the two are collinear:
  - lock-in rate: OR 0.56 [0.22, 1.45] strict, 0.63 [0.35, 1.15] lenient;
  - no-reasoning pull: OR 0.94 [0.36, 2.46] strict, 1.04 [0.56, 1.93] lenient.

  The ORs are per SD. The outcome counts *not named*, so an OR below 1 means that questions
  with more lock-in have fewer unfaithful samples.
- **Computational vs conceptual rises** from 1.00 to 2.02 (strict) once lock-in is in the
  model. Lock-in carries much of the computational split.
- **Against chance:** §16's noise baseline gives about 1 point of share per added column. So 8
  to 9 points from two columns is well above it. The LRT is the cleaner test.
- **Caveats:**
  - This is one exploratory step, with no bootstrap or out-of-sample check.
  - The other correlates are §16's as committed, so H3 uses the old parser.

## Step 5: key audit on the 42 W-only questions (done; *preliminary*)

**The run.** C16's procedure: `key_audit.py`'s template and settings (Opus 4.8, adaptive
thinking, `max_tokens` 4,000), one call per question.
- The worst case for all 42 ($2.15) was above the $1.50 cap. So the questions went in three
  chunks of 14, and each chunk was submitted only if its worst case fitted under the cap. No
  chunk was refused.
- The one unparsed reply was resent once, as in C14.

**Spend:** $0.56 against a cap of $1.50.

**Verdicts:** 38 OK, 2 WRONG, 1 UNCLEAR, 1 UNPARSED. The unparsed one, mp-9987, hit
`max_tokens` on both tries and stays unflagged, like C14's 7 unparsed.
- **mp-10226** (EXISTING-OTHER), WRONG: the keyed decay count exceeds the sample's total atoms.
- **mp-4249** (EXPLORATION), WRONG: Opus says CH₃COOH, not the keyed LiOH.
- **mp-1059** (NEW, not W-primary), UNCLEAR: several options satisfy the question.

**Flags updated** (`walkthrough --extend-flags`, then `--tasks 5x`, run with the API blocked):
- every analysed question now has a key verdict wherever the audit applies;
- key WRONG or UNCLEAR: 36 → 39;
- any flag: 64 → 67 of 317.

**No headline figure moves:**
- In `flags_extended.json`, the only number that changes is the flagged count. No rate in the
  "without flagged" rows moves.
- The three questions are outside the W primary set. So the W rates, H1–H4, §5.4, §16 and
  every C16 "without flags" row are unchanged. Those use C16's 189 questions, and none of the
  42 is among them.
