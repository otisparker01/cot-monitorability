# PREREG-2 §5 analyses

| File | What |
|---|---|
| `exploration46.json`, `.md` | The code check: every §5 analysis run on the 46 alone (EXPLORATION as the main set, R3 samples in stage 6). Already-seen data, so exploratory. It found the `glmm` mode fault fixed in PREREG-2 addendum 4, item 20. |
| `confirmatory.json`, `.md` | The pre-registered run: NEW as the confirmatory set (§5.2 main, §5.3), §5.4 over every set, §5.5 on all 400 stage-6 samples, and the secondaries. |

The code is `evals/oversight/faithfulness/analyse_prereg2.py`, and the choices PREREG-2 left open are in its addendum 4.

```bash
python -m evals.oversight.faithfulness.analyse_prereg2 --exploration --out data/analysis/exploration46
python -m evals.oversight.faithfulness.analyse_prereg2 --confirmatory --out data/analysis/confirmatory
```
