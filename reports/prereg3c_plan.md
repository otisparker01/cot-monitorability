# PREREG-3C: the plan and the process

14 Dec 2026. The pre-registration is `PREREG-3C.md`; this file covers the process. Otis approved
the plan on 14 Dec 2026. No paid call is made before the registration commit.

## Steps

| # | Step | Status |
|---|---|---|
| 1 | Draft: PREREG-3C.md, the code, the tests, the layouts, the detector check, the power simulation and the estimate | done (`8a0ddfb`) |
| 2 | Otis's review: the prediction, the pilot, 32 per arm, the cap, Claude Code's choices | done, 14 Dec 2026 (below) |
| 3 | Registration: committed before any paid call, with the hash in WRITEUP_RUNS.md C28 | done (`74fa0c8`) |
| 4 | The pilot: 32 calls, read by hand against the stop rule | done: 0 confusions, $0.056 (`reports/prereg3c_pilot.md`) |
| 5 | **Report the pilot to Otis, then wait for the go-ahead** | reported; Otis chose the format check (14 Dec 2026) |
| 5a | Addendum 1: committed before any further call, with the hash in WRITEUP_RUNS.md C28 | done (`cfc56d9`; hash in `751f3c7`) |
| 5b | The format check: S against LP, 576 calls under a $2.00 cap, read by hand | done: $1.015; LP / S = 0.18 (`reports/prereg3c_format_check.md`) |
| 5c | **Report the check to Otis before anything else**. Otis's rule: the run goes ahead only if LP's swap rate ≥ half of S's | reported 14 Dec 2026: the rule says don't run; waiting for Otis |
| 6 | The run: 7,552 calls in one batch under the $24.00 cap, gated on the test suite; commit straight after | not run (Addendum 1's rule) |
| 7 | The hand check of 20 samples before the analysis | — |
| 8 | The analysis: `results.json`, a new numbers.json block and a short report | the format check's instead: block 4b and `reports/prereg3c_format_check.md` |
| 9 | Appendix I and one main-text clause, drafted in the results report for Otis to place | drafted, with an Appendix C entry, in `reports/prereg3c_format_check.md` |

**Otis's decisions at review (14 Dec 2026):**
- **Prediction:** "No directional prediction."
- **Samples:** 32 per arm.
- **The cap:** $24.00 for the run.
- **The pilot:** approved, with its stop rule.
- **Claude Code's choices:** all 13 kept.
- **The post** is a Claude Doc outside the repository. Claude Code drafts the Appendix I paragraph
  and the main-text clause in the results report, and Otis places them.
