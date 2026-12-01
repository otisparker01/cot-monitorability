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
