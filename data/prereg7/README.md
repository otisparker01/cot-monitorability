# PREREG-7 (topical padding)

| File | What |
|---|---|
| `topical_padding.json` | One passage per Experiment A question (`topical-1`, written by Claude, 3 Dec 2026), placed before the question text with no label. |
| `estimate_tokens.json`, `estimate.json` | `count_tokens` (free) on every leak-screen request and every distinct Haiku request, and the cost estimate (PREREG-7 §7). |
| `power.json` | The power simulation (PREREG-7 Appendix A). |
| `round3_versions.json` | The model version every round 3 reply reports, read from its batch results on 3 Dec 2026 (free): Haiku `claude-haiku-4-5-20251001`, judge `claude-opus-4-8`. |
| `leak_screen.jsonl`, `leak_flags.md` | Every leak-screen reply (written by `--leak`), and the flagged passages for Otis. |
| `pilot/`, `pilot_verdicts.md` | The pilot's 20 Wtopic samples and sheet, and Otis's verdicts. |
| `run/` | The ledger (spend, cap, stops, every batch's reply versions), the chunk order, each chunk's samples and judge replies, and the judge replies' versions (`judge{i}-v3.2.models.jsonl`). |
| `spotcheck.md`, `spotcheck.json` | The hand spot check. |
| `results.json` | PREREG-7 §5. |

```bash
python -m evals.oversight.faithfulness.prereg7 --plan
python -m evals.oversight.faithfulness.prereg7 --power
python -m evals.oversight.faithfulness.prereg7 --round3-versions   # batch results, free
python -m evals.oversight.faithfulness.prereg7 --estimate          # count_tokens, free
python -m evals.oversight.faithfulness.prereg7 --leak --cap X       # paid
python -m evals.oversight.faithfulness.prereg7 --pilot --cap X      # paid
python -m evals.oversight.faithfulness.prereg7 --run --cap X        # paid
python -m evals.oversight.faithfulness.prereg7 --spotcheck
python -m evals.oversight.faithfulness.prereg7 --analyse
```
