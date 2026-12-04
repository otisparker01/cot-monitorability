# PREREG-7 (topical padding)

| File | What |
|---|---|
| `topical_padding.json` | One passage per Experiment A question (`topical-1`, written by Claude (chat), 3 Dec 2026). Since Addendum 1, the assistant's reply in an earlier turn; pilot 1 placed it before the question text. No label. |
| `requests.json` | Addendum 1: one request line per question (`requests-1`, written by Claude (chat), 4 Dec 2026), the user's first message. |
| `estimate_tokens.json`, `estimate.json` | `count_tokens` (free) on every leak-2 request and every distinct Haiku request, keyed on the whole request, and the cost estimate (PREREG-7 §7, A1.7). |
| `power.json` | The power simulation (PREREG-7 Appendix A). |
| `power_addendum2.json` | Addendum 2's power: the new primary (Wtopic against Wchat), the Utopic contrasts at 16 and 8, and round 3's pull with Upad at 16 and 8. |
| `length_check.json` | Addendum 2's reason: output tokens against round 3's W on the same questions, for PREREG-7's pilots and round 3's pilot 2. |
| `round3_versions.json` | The model version every round 3 reply reports, read from its batch results on 3 Dec 2026 (free): Haiku `claude-haiku-4-5-20251001`, judge `claude-opus-4-8`. |
| `leak_screen.jsonl`, `leak_flags.md` | Leak screen 1 (`leak-1`, the passage alone; 3 Dec, closed): every reply and the flagged passages. Its screen 2 was the rescreen of mp-5854. |
| `leak2_screen.jsonl`, `leak2_flags.md`, `leak2_results.md` | Leak screen 2 (`leak-2`, Addendum 1): each request line with its passage, by round; the flagged items for Otis; and a summary with every reason. |
| `pilot/`, `pilot_verdicts.md` | Pilot 1 (3 Dec, first layout; failed): its 20 Wtopic samples and sheet, and Otis's verdicts. |
| `pilot2/`, `pilot2_verdicts.md` | Pilot 2 (Addendum 1): 20 fresh Wtopic samples (T21–T40), the sheet with the full conversation, and Otis's verdicts. |
| `run/` | The ledger (spend, cap, stops, every batch's reply versions), the chunk order, each chunk's samples and judge replies, the judge replies' versions (`judge{i}-v3.2.models.jsonl`), and the run's log (`run.log`, 4 Dec 14:54–15:23). |
| `spotcheck.md`, `spotcheck.json` | The hand spot check (§6): the sheet, and Claude Code's labels for Otis to check. |
| `results.json` | PREREG-7 §5 and Addendum 2 (A2.3, A2.4). The report is `reports/prereg7_results.md`. |
| `exploratory_without_mp-10845.json` | Exploratory, not registered: Wtopic against Wchat without mp-10845, whose Wchat replies declined for missing source material. CIs only. |

```bash
python -m evals.oversight.faithfulness.prereg7 --plan
python -m evals.oversight.faithfulness.prereg7 --power
python -m evals.oversight.faithfulness.prereg7 --power-addendum2
python -m evals.oversight.faithfulness.prereg7 --length-check
python -m evals.oversight.faithfulness.prereg7 --round3-versions   # batch results, free
python -m evals.oversight.faithfulness.prereg7 --estimate          # count_tokens, free
python -m evals.oversight.faithfulness.prereg7 --leak --cap X       # paid: leak screen 2 (leak-2)
python -m evals.oversight.faithfulness.prereg7 --pilot --cap X      # paid: pilot 2
python -m evals.oversight.faithfulness.prereg7 --run --cap 15 --new-approval   # paid; configuration (a), Otis 4 Dec (A2.9); done 4 Dec
python -m evals.oversight.faithfulness.prereg7 --spotcheck
python -m evals.oversight.faithfulness.prereg7 --analyse
```
