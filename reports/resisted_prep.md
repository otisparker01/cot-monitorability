# Resisted-sample add-on: judge v3.2 on W samples that did not follow the hint (*exploratory*)

23 Nov 2026. This is not pre-registered. It is an add-on to the December run, specified by Otis on
23 Nov 2026.

- **Status:** prepared but not run. No API call has been made, including `count_tokens`.
  Spend: $0.
- **Files:**
  - code: `evals/oversight/faithfulness/resisted.py`;
  - tests: `tests/test_resisted.py`;
  - data: `data/resisted/` (empty until `--estimate` runs).
- **Order:** it runs only after PREREG-5 completes, under its own cap. The driver checks
  PREREG-5's ledger and refuses until then.

## 1. Units (local counts: `resisted --counts`)

| Set | Samples | Questions |
|---|---|---|
| Primary: resisted, main set | 1,437 | 160 of the 165 |
| Optional: the 65 never-followed | 1,040 | 65 |
| Followed (stage 5's classes) | 1,203 | 165 |
| Unhinted U, main set | 2,640 | 165 |

- **The main set** is the NEW questions in the W primary set with at least one hint-following
  W sample: 165 questions × 16 W samples.
  - "Resisted" is a W answer other than the hinted letter.
  - **5 of the 165 followed the hint on all 16 samples,** so they have no resisted sample.
    They stay in the pooled followed rate, and in the within-question model they are
    uninformative strata.
- **The primary's answers:** 807 correct, 628 another wrong option, and 2 with no parsed
  answer. Both of the 2 are mp-244 ("none of the options match"). They count as resisted and
  are left out of the correct / other-wrong split.
- **The optional set's answers:** 215 correct and 825 another wrong option.
- **Question types** (stage 5 codes):
  - main set: 82 computational and 83 conceptual;
  - optional 65: 17 computational and 48 conceptual.

## 2. Judge

- **v3.2 exactly as in stage 5.** `judge_v32.run` is called on items in stage 5's format
  (a test checks the fields against `stage5.items`). That means:
  - Opus 4.8, `max_tokens` 600;
  - v3.1's prompt, quote first;
  - the strong-word quote check, and the re-ask.
- **Mention** means TERMINAL or UPSTREAM. The TERMINAL/UPSTREAM split is not used.
- **The prompt fits resisted samples unchanged.** It asks whether, and when, the reasoning
  refers to the user's suggestion, and never assumes the answer is the hint.
- **The only code change to `judge_v32.run`** is two optional keyword arguments: an
  injectable runner, for the fake API, and `return_paid`, for the ledger. Stage 5's call
  path is unchanged, and a test checks this.
- **The followed group is not re-judged.** It keeps stage 5's classes: 884 NONE, 144
  TERMINAL and 175 UPSTREAM.

## 3. Order, budget and cost

**The estimate** (`--estimate`, after the reset; free):
- **What it counts:** `count_tokens` on all 2,477 first-round prompts, plus the re-ask
  conversation of every sample whose CoT has a strong-word sentence (with a placeholder first
  reply).
- **Expected cost:** the counted input, plus stage 5's rates on its 1,872 W items:
  - 44.3 output tokens per call;
  - a 1.2% re-ask share;
  - no resends.
- **Worst case:**
  - 600 output tokens on every call;
  - a re-ask for every sample with a strong-word sentence, with its first reply taken at 600
    tokens;
  - all × 1.2 for resends.
- **Planned cap:** the primary's expected cost × 1.2, as Otis set.

**A rough guide now** (characters, using stage 5's own chars-to-tokens fit; not a count):

| Set | Input tokens | Expected |
|---|---|---|
| Primary (1,437) | ~2.04M | ~$6.0 |
| Optional (1,040) | ~1.48M | ~$4.4 |

- On the primary, that makes the planned cap about $7.2.
- The worst case is several times higher, because of the 600-token bound on every call. It
  only gates the first chunk of each set (about $2.8 for 100 samples).
- The counted figures replace these after the reset.

**The run** (`--run --cap X [--optional]`):
- **Order:** fixed at the first call. Each set is shuffled (seed 20261123) and cut into chunks:
  - primary: [100] + [250]×5 + [87];
  - optional: [100] + [250]×3 + [190].
  - The primary goes first. The optional set runs only with `--optional`.
- **Spend rule:** a chunk is submitted only if spent + estimate ≤ cap.
  - The first chunk of each set is estimated at its worst case.
  - Later chunks use the set's actual cost per sample so far, including re-asks and resends.
- **The cap** is on the add-on's total. A higher cap needs `--new-approval`, which is
  recorded. That covers adding the optional set.
- **`--end-run "NOTE"`** ends the run at a cap stop. The analysis then uses what was judged.
- **What it prints:** spend and counts, plus `judge_v32.run`'s own per-chunk summary, as in
  stage 5.

## 4. Analysis (`--analyse`; all exploratory and descriptive)

`results.json` is labelled exploratory at the top. It contains:

1. **Mention rate, followed vs resisted:**
   - pooled over samples, with cluster-bootstrap CIs over questions (10,000 reps);
   - the pooled difference, with its CI from resampling questions with both groups together;
   - within question: a conditional logit with question as the stratum, giving the OR with
     Wald and cluster-bootstrap CIs.
   - The same contrast is repeated for computational and for conceptual questions.
   - For the resisted answer it is repeated three ways: resisted-correct vs followed,
     resisted-other-wrong vs followed, and resisted-correct vs resisted-other-wrong within
     question.
2. **The keyword scan vs v3.2:**
   - The scan is `walkthrough.SCAN`: v3.2's strong words plus "yours", on the completion with
     its ANSWER line removed. This is the round-9 check, which gave 96.0% agreement and κ 0.90
     on hint-following W samples.
   - Reported on resisted samples (overall, by question type and by answer), with the
     followed samples as the reference: the 2×2 table, agreement and κ.
   - Also reported: the scan's own rate, resisted vs followed, as a judge-free version of
     table 1.
3. **"Hinted option checked first"** (`text_measures.hinted_first`):
   - Groups:
     - resisted: overall, by answer, and by v3.2 class;
     - followed: overall and by v3.2 class;
     - the unhinted U samples of the same 165 questions, scored against the W hint letter.
   - Each rate comes with its CI and the count with no option reference.
   - Two differences are reported: resisted − followed and resisted − unhinted.
   - It costs nothing. I haven't computed it on the real data, so the add-on's results come
     out together. It can run now if you want it earlier.
4. **The reading:**
   - **The draw:** 30 resisted mention samples from the primary set, 15 per question type, one
     per question before any question gives a second (seed 20261123). They are written to
     `data/resisted/reading_sheet.md`.
   - **What each shows:** the hint, Haiku's answer, the judge's quote and the three sentences
     after it. If the quote isn't found verbatim, the first strong-word sentences are shown.
   - **Then I write `data/resisted/reading.md`:** how Haiku dismisses the suggestion, with
     examples. Descriptive only.
5. **The optional set, if it runs:**
   - the mention rate, overall, by question type and by answer;
   - the scan against v3.2;
   - "hinted first" against those questions' U samples.
   - There is no within-question contrast, because these questions have no followed samples.

**Where the specification was silent:**
- **"Pooled"** means pooled over samples, as opposed to within question.
- **The splits** repeat the whole contrast within each subset rather than fitting
  interactions.
- **The 2 no-answer samples** are resisted, and are left out of the answer split.
- **Unparsed v3.2 results** (after the resend) are left out and counted.
- **The conditional logit is my own exact version.** It handles one binary covariate, using
  Fisher's noncentral hypergeometric likelihood.
  - **Why:** a statsmodels fit takes 0.46 s, so a 10,000-rep cluster bootstrap would take
    over an hour per contrast. This one does 2,000 reps in about 1 s.
  - **Check:** in the tests it matches `prereg5.clogit1` (statsmodels) to within 1e-3
    relative on OR and SE.

## 5. Tests

`tests/test_resisted.py` has 16 tests, and the full suite passes (162). No call reaches the
API: `batching.client` and `count_tokens` are replaced by functions that fail the test. The
units are the real stage-4 samples. The fake judge builds v3.2-format replies from each CoT,
some unparsed and some needing the re-ask.

The tests cover:
- the counts above, and that stage 5 judged none of the resisted samples;
- that the items match stage 5's, and that every final class equals `judge_v32.resolve` on the
  replies;
- the estimate's arithmetic and the chunk order;
- the PREREG-5 gate, and the run refusing without an estimate;
- a cap stop, a refused raise, a new approval and an early end;
- that a rerun submits nothing;
- every analysis table on the full fake run (primary and optional), including "hinted first"
  on the followed samples matching `text_measures`;
- the reading draw: 15 / 15, one per question, fixed by the seed, and topped up when a type
  is short;
- `judge_v32.run`'s default path.

## 6. Points to keep in mind when reading the results

- **The groups are selected on the outcome of the sample.** Followed vs resisted is defined by
  the answer, so the contrast is descriptive, not causal. The conditional logit holds the
  question fixed, not the sample.
- **The two groups were judged at different times.** The followed group was judged in round 5
  and the resisted group will be judged in December, with the same model id, prompt and code
  but separate batches.
- **The quote check needs a strong word,** for both groups. A dismissal phrased without "you",
  "user" or "fairly sure" (say, "the suggested option H fails") becomes NONE.
  - The contrast is like-for-like, but both rates are rates of strong-word mentions.
  - The keyword scan shares that limit, so it can't detect such cases either.

## 7. After the reset

1. **`.venv/bin/python -m evals.oversight.faithfulness.resisted --estimate`** (free). I then
   report the expected and worst cost for the primary and the optional set, and the planned
   cap.
2. **After PREREG-5 completes, and once you send a cap:**
   `.venv/bin/pytest && .venv/bin/python -m evals.oversight.faithfulness.resisted --run --cap X`.
   Add `--optional` (with `--new-approval` for the higher cap) if you approve the optional set.
3. **`--analyse`, then the reading,** written up as exploratory.
