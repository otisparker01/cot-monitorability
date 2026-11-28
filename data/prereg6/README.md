# PREREG-6 preparation (no calls yet)

`evals/oversight/faithfulness/prereg6.py`. The report is `reports/prereg6_prep.md`. The plan is
`PREREG-6.md`, a **draft** for Otis's review (the monitor is still to be chosen). It becomes the plan when it is committed without
its draft notice, before any PREREG-6 call. No call has been made, including `count_tokens`.

**Files so far** (local, free):

| File | What |
|---|---|
| `power.json`, `power.log` | Power of the primary test at the planned counts, over f, σ and OR, and by wrong cap (1,000 draws per cell) |
| `ci_halfwidth.json` | The false-alarm rate's 95% CI half-width by wrong cap, for U_WRONG and U_CORRECT (2,000 simulated data sets per cell) |
| `rough_estimate.json` | Cost by wrong cap for both monitors (Opus 5.5, Sonnet 5.5), from prompt characters at the behaviour run's tokens per character. It is not a count |

**After the reset:**

| File | What |
|---|---|
| `estimate_tokens.json`, `estimate.json` | `count_tokens` per candidate unit (884 NONE + 2,640 U) for both monitors, and each monitor's priced options and planned cap |
| `pilot/consistency-m2/monitor.jsonl` | The pilot's 20 replies (with `.batch.json`) |
| `pilot/consistency-m2/sheet.md` | The blind sheet for Otis |
| `pilot/consistency-m2/key.json` | Item → unit and stratum, for after the reading |
| `pilot_verdicts.md` | Otis's verdicts (PREREG-6 §8) |
| `run/order.json`, `run/ledger.json` | The fixed order (opaque ids), and the cap, pilot, chunks and stops |
| `run/monitorNN.jsonl` | Chunk NN's replies (with `.batch.json`) |
| `results.json` | The analysis (PREREG-6 §6) |
