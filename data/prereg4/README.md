# PREREG-4: within-question class comparison at 80%

`evals/oversight/faithfulness/prereg4.py`; the plan is `PREREG-4.md`.

| File | What |
|---|---|
| `power.json` | The power simulation at the actual counts (1,000 draws per OR), with the stage-6 fit |
| `power_sensitivity.json` | Power at OR 2 for four values of the question SD (300 draws each) |
| `estimate.json` | `count_tokens` on all 866 requests |
| `forced.jsonl` | The 866 forced answers at 80%, one per hint-following sample, keyed by sample. It includes the 566 NONE samples used by the behaviour-category cross-check. |
| `forced.jsonl.batch.json` | Its batch id |
| `results.json` | `prereg4 --analyse`: the conditional logit, the sensitivity analysis, rates by class and code, and first-reference positions |
| `forced_extension.jsonl` | **Not part of PREREG-4** (exploratory, 18 Nov 2026). The same transplant for the 275 NONE samples that had no carried-at-80% answer: on questions whose hint-following samples are all NONE, and not drawn by stage 6. Each row has `"extension": true`. PREREG-4's analysis does not read it; the behaviour cross-check does, so it covers all 884 NONE samples. |
| `forced_extension.jsonl.batch.json` | Its batch id |
| `estimate_extension.json` | `count_tokens` on the 275 extension requests |

The run-through rule (power ≥ 0.7 at OR 2) was not met. PREREG-4 addendum 1 (`0d6adda`)
replaced it with a reporting rule before any call, and the run followed.
