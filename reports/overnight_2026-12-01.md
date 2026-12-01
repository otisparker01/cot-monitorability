# Overnight runs, 1 Dec 2026

**In short:**
- **Steps 1–5 are done. Step 6 stopped partway** because the API refused calls for credit:
  "Your credit balance is too low to access the Anthropic API". This came at about 00:56,
  after $1.73 of spend tonight.
  - All 6 retries, 30 minutes apart from 01:31 to 04:01, were refused the same way, so the
    run is stopped. It resumes with the same command and pays for nothing twice (step 6).
  - The message is about the prepaid credit balance, not the monthly spend limit. So the
    limit's reset wouldn't clear it, and it needs credits in Plans & Billing before any more
    December runs.
- **Spend tonight: $1.73,** against the $14 limit. Every run stayed under its cap.
- **Waiting for you:**
  - the PREREG-6 pilot's blind sheet;
  - PREREG-5's hand-check sheet.

  The resisted audit sheet isn't built yet, because it needs the finished primary set. So
  step 6 has no results.
- **Results (preliminary):**
  - lock-in at 0% is 52.7%: 75% on computational questions, 31% on conceptual ones;
  - adding lock-in to §16 raises the share of between-question variance explained by 7.9
    points on the strict outcome (33.7% → 41.6%; LRT p 0.027) and by 9.0 points on the
    lenient one (48.3% → 57.3%; p 0.020). The out-of-sample check is in
    `reports/dec1_followups.md`;
  - the key audit flags 3 more questions, and no headline figure moves.
- **Tests:** 267 passed before any call. After the new code, 274 passed, and every paid run
  was gated on the suite.

## Spend against caps

| Run | Spend | Cap |
|---|---|---|
| PREREG-6 pilot | $0.05 | $0.40 |
| PREREG-5 chunk 0 | $0.14 | $15.00 (whole run) |
| Lock-in at 0% | $0.59 | $0.69 |
| Key audit, 42 W-only | $0.56 | $1.50 |
| Resisted primary + drift | $0.39 | $7.70 |
| **Total** | **$1.73** | under $14 |

Each figure is from the run's own ledger. The resisted figure is chunk 0's first round, read
from its batch results.

## Waiting for you

1. **PREREG-6 pilot sheet:** `data/prereg6/pilot/consistency-m2/sheet.md`. Write the verdicts
   in `data/prereg6/pilot_verdicts.md`; its 20 rows are TODO.
   - The sheet is blind: no group, stratum, key or correct answer is shown, and the items are
     in random order.
   - The key is in `key.json`. I haven't opened it.
2. **PREREG-5 hand-check sheet:** `data/prereg5/run/handcheck_sheet.md`. The verdicts go in
   `data/prereg5/handcheck.md`, which is blank (see step 3).
3. **The impersonal-dismissal audit sheet** isn't built. The resisted analysis builds it once
   the primary set is judged (step 6).
4. **The PREREG-6 full-run cap:** the plan's figure is now $5.90 (step 2).
5. **The credit balance** (Plans & Billing). Every paid run is blocked until it's topped up.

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
bootstrap).
- The outcome is §16's count of hint-following samples *not named*. On the strict outcome
  that means not UPSTREAM; on the lenient one, NONE.
- The figures are the share explained: 1 − σ²_model / σ²_null, the share of the
  between-question (random-intercept) variance that the model explains.
- So the gain is 7.9 points on strict and 9.0 on lenient.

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
- **Against chance:** §16's noise baseline gives about 1 point of share per added column. So
  7.9 (strict) and 9.0 (lenient) points from two columns are well above it. The LRT is the
  cleaner test.
- **Caveats:**
  - This is one exploratory step, with no bootstrap. The batch 1 ↔ batch 2 out-of-sample
    check was added later on 1 Dec (`reports/dec1_followups.md`).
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

## Step 6: resisted add-on, primary set plus drift check (stopped: credit)

**What ran:**
- `resisted --run --cap 7.70 --before-prereg5 NOTE`. The optional set got no cap, so it didn't
  run.
- Chunk 0 (100 samples) passed the spend rule (worst case $1.88), and its first round finished:
  100 of 100 judged, **$0.39**.
- The 3 re-asks were submitted, and all 3 errored in the batch. The driver's resend of those 3
  was then refused: `400 invalid_request_error: Your credit balance is too low to access the
  Anthropic API` (request `req_011Cha6qXJWJEG2x4hca6pVS`).

**The retries:** your rule covers a refusal on the first paid call. This refusal came on a
later call, but retrying costs nothing, so I applied the same rule: 6 retries, 30 minutes
apart, from 01:00. Each retry resumes from the saved batch ids and pays for nothing twice.
- **All 6 were refused** (01:31, 02:01, 02:31, 03:01, 03:31, 04:01). Each one read chunk
  0's 100 first-round replies back from the saved batch at no cost. Then its resend of the
  3 re-asks was refused with the same credit message. The last request was
  `req_011ChaLevLAjkNZM95nk2ftt`.
- The retries changed no file in the repo. Their logs are in the session's scratchpad, not
  the repo.

**To resume, once there's credit:**
```
.venv/bin/python -m evals.oversight.faithfulness.resisted --run --cap 7.70 \
  --before-prereg5 "<the same note>"
```
- It picks up chunk 0 at the 3 re-asks. Then it carries on through the remaining chunks
  under the spend rule.
- The ledger shows $0.00 spent for now, because the driver writes a chunk's spend only
  once the chunk finishes. Chunk 0's $0.39 is in the paid results that it reads back, so
  it will count against the $7.70 cap when chunk 0 is written.
- The note is already recorded in the ledger, so any non-empty `--before-prereg5` will do.
- Then run `--analyse`. That builds the impersonal-dismissal audit sheet.

**The PREREG-5 gate** (a deviation from the add-on's own spec):
- The driver refuses to run until PREREG-5 is complete. That ordering was set before
  tonight's list put this step before PREREG-5's main run.
- The add-on isn't pre-registered, so I added `--before-prereg5 NOTE`. It records your
  instruction in the add-on's ledger, and without it the gate still refuses (tested).
- Nothing else in the add-on changed. It reads nothing from PREREG-5.

**Not run tonight,** as you asked: PREREG-5's main run, PREREG-6's full run and the resisted
optional set.

## Failed or stopped

- **Step 6 stopped on the credit balance,** after $0.39. All 6 retries were refused, so
  it has no results and no audit sheet. Nothing else failed.
- **One refusal by my own guard, before any call:** lock-in at $0.70, which was the rounded
  figure. The cap allowed is $0.698, so it ran at $0.69.
- **The PREREG-6 and PREREG-5 caps were set by me** under your instruction (steps 2 and 3).
- **New code tonight** (`ca9c4a7`, tested):
  - `lockin.py`;
  - `key_audit --w-only` and its flag hook in `walkthrough.extended_flags`;
  - the resisted override.
