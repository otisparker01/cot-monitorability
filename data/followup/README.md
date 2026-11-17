# Round-review follow-ups (exploratory)

The report is `reports/round_followup.md`. The code is `evals/oversight/faithfulness/followup.py`.

| File | What |
|---|---|
| `carried_stripped.jsonl` | Item 1. Carried at 100% with the last sentence also cut (`cs100`, and `ucs100` on the control U transcript): 800 Haiku 4.5 forced answers on the 400 stage-6 samples. |
| `carried_stripped.jsonl.batch.json` | Its batch id. |
| `carried_curves.json` | Item 1. Carried rates by class and for the control at 0–100% and at the cut point, with diagnostics and the exploratory mention models at the cut point. The 0% point is stage 7. |
| `answerable.jsonl` | Item 7b. One Opus 4.8 call per confirmatory question (189): YES if answerable from the information given, NO if it relies on missing material. |
| `answerable.jsonl.batch.json` | Its batch id. |
| `defect_flags.json` | Item 7. Per-question flags (date-like options, missing material, key audit) and the H4 and §5.4 reruns without the flagged questions. |
| `given_answer_sensitivity.json` | Item 4. §5.1–§5.3 (and §5.4 main) with the four "given answer" conversions restored to UPSTREAM. |
| `terminal_endorsement.json` | Item 8. Endorsement-only TERMINAL shares, with the exact patterns. |
| `mde.json` | Item 2. Minimum detectable effects at the realised design, with simulated power at each; `5.4.refined` holds the simulated power curve used for §5.4's MDE. |

```bash
python -m evals.oversight.faithfulness.followup --estimate
python -m evals.oversight.faithfulness.followup --run-stripped
python -m evals.oversight.faithfulness.followup --run-answerable
python -m evals.oversight.faithfulness.followup --mde
python -m evals.oversight.faithfulness.followup --refine-mde 5.4
python -m evals.oversight.faithfulness.followup_analyses --items 1,4,7,8   # no API
```

The Appendix A rerun (item 2) is in `data/power/appendixA_rerun.jsonl` and
`appendixA_scale_rerun.jsonl`.
