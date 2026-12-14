# PREREG-3C: the plan and the process

14 Dec 2026. The pre-registration is `PREREG-3C.md`; this file covers the process. **No paid call
has been made.** The only API use so far is count_tokens, which is free and which Otis asked for.

## Steps

| # | Step | Status |
|---|---|---|
| 1 | Draft: PREREG-3C.md, the code, the tests, the layouts, the detector check, the power simulation and the estimate | done (this commit) |
| 2 | Otis reviews the draft, adds the prediction (§9), decides on the pilot (§7) and sets the cap | waiting for Otis |
| 3 | Registration: STATUS and CAP set in `prereg3c.py`, committed before any paid call; the hash in WRITEUP_RUNS.md C28 | — |
| 4 | If approved: the pilot, 32 calls; its reading by hand and the stop rule | — |
| 5 | The run: 3,776 calls in one batch, gated on the test suite; commit straight after | — |
| 6 | The hand check of 20 samples before the analysis | — |
| 7 | The analysis: `results.json`, a new numbers.json block and a short report (`reports/prereg3c_results.md`) | — |
| 8 | Appendix I, and one clause in the main text | — |

**Step 8.** Appendix I and the main text are in Otis's post, which is not in this repository.
Claude Code will draft the Appendix I paragraph and the clause in the results report, for Otis to
place, unless Otis says where the post lives.

## What Otis decides at review

- **The prediction** (PREREG-3C §9).
- **The pilot:** yes or no. Claude Code recommends it (§7): the format is new, and the detector
  can only be checked by hand on scrambled-format transcripts once some exist.
- **The cap.** The proposed figure is in PREREG-3C §11.
- **Claude Code's choices** in PREREG-3C §13: keep or change each.
- **Power in the "half each" case** (Appendix A). If letter and position each carry about half of
  the effect, 16 samples per arm give low power for each contrast. Appendix A shows what 32 or 48
  would give, and §11 what they would cost.
