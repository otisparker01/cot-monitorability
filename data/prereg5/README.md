# PREREG-5 preparation (exploratory; pilot only)

`evals/oversight/faithfulness/prereg5.py`. The report is `reports/prereg5_prep.md`. The plan is
`PREREG-5.md`, committed before any full-run call; its hash is in WRITEUP_RUNS.md (C20). The
pilot and the cost table below ran under prompt `redact-r1`. The full run uses `redact-r2`.

| File | What |
|---|---|
| `pilot_ledger.json` | Pilot units, `count_tokens` input per unit (before any call), the pessimistic plan, and the actual spend per step ($0.158) |
| `pilot_redact_opus-4-8.jsonl`, `pilot_redact_opus-5-5.jsonl` | One row per unit: status, deleted sentences and tags, NARROW and STRICT texts, raw replies, tokens. With their `.batch.json` batch ids |
| `pilot_forced.jsonl` | 36 forced answers (Haiku 4.5) on the parsed redactions, with their batch id. **Checked for format only.** Their hinted and correct shares were not looked at, and the pilot units are redone in any full run |
| `pilot_summary.json` | Format and token findings, with no outcome shares |
| `pilot_handcheck.md` | Claude's verdict on each of the 20 pilot redactions |
| `pilot_handcheck_raw.md` | The 20 redactions, sentences numbered, deletions struck through |
| `power.json`, `power.log` | Power of the primary test at the actual counts, including the 80% planning fit and the contrast on the 80% answers |
| `estimate_tokens.json` | `count_tokens` per unit: redaction under both Opus models, and forced answers with the full text |
| `estimate.json`, `estimate.log` | The cost table: each option, each redactor, expected and worst |
| `pilot.run.log` | The pilot's run log: the plan, batch ids, replies and spend |

**The full run** (`prereg5 --run --cap X`; nothing has run yet) writes:

| File | What |
|---|---|
| `run/order.json` | The 16 chunks, the hand-check draw and the configuration, fixed at the first call |
| `run/ledger.json` | The cap and its approvals, each chunk's spend, stops, the hand-check gate and any early end |
| `run/redactNN.jsonl` | Chunk NN's redactions, with `.batch.json` batch state (a rerun resumes) |
| `run/handcheck_sheet.md`, `handcheck.md` | Chunk 0's 20 redactions, and Claude's verdicts |
| `run/forced_tokens.json` | `count_tokens` of each forced prompt with the full reasoning (the reserve) |
| `run/scan.json` | The leakage scan, by group and variant |
| `run/forced.jsonl` | Both forced answers for every parsed redaction |
| `results.json` | The analysis (PREREG-5 §6, plus the exploratory kept share by category) |
