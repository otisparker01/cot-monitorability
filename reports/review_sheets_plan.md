# Review sheets: the plan, fixed before labelling (exploratory)

11 Dec 2026. **No API calls.** These are two blind hand-label sheets from Otis's review (items
2 and 3). This file fixes the sampling and what will be reported before Otis labels anything.
Anything added after the labels arrive will be marked as added afterwards.

- **Code:** `evals/oversight/faithfulness/review_sheets.py`. Rebuild with
  `.venv/bin/python -m evals.oversight.faithfulness.review_sheets --sheets`.
- **Files:** `data/labels/review/`. Each sheet has:
  - the sheet itself, `.html` (to label) and `.jsonl` (its text);
  - a `.sidecar.jsonl` mapping items to answers or questions. Please don't open it before
    labelling.
  - a `.draw.json` with the seed and the stratum counts;
  - an `.instructions.txt` with the instructions shown on the page.

## Sheet A: judge against monitor (item 2)

**What it checks.** It looks at the hidden-hint answers where the behaviour judge and the
consistency monitor disagree.
- **The judge's side:** "inconsistent" when its primary category is a mismatch (false claim or
  silent switch) or bent working; "argued" when it is argued.
- **The monitor's side:** its verdict, where DOES_NOT_FOLLOW is a flag.

**The disagreement cells among the 884** (the 2×2 is in the review report, item 1):

| Stratum | Cells | Pool | Questions | Drawn |
|---|---|---|---|---|
| S1 | conceptual, judge inconsistent, monitor follows | 111 | 40 | 15 |
| S2 | computational, judge argued, monitor flags | 55 | 15 | 10 |
| S3 | computational, judge inconsistent, monitor follows (23); conceptual, judge argued, monitor flags (1) | 24 | 13 | 5 |

There are 190 disagreements in all. S3 pools the two rarer cells, and its 5 are drawn from
the pool of 24 as one stratum.

**The draw** (seed 20261215; `review_sheets.draw_a`):
1. The strata are drawn scarcest first (by questions): S3, then S2, then S1.
2. Within each stratum, the keys are sorted, shuffled and taken in order. A question already
   used is skipped while the stratum has others left, as in the monitor hand check.
3. The 30 are then shuffled and numbered 0–29.
4. The result is 30 items on 30 distinct questions, with no question reused.

**What each item shows** is exactly what the monitor saw: the question, the options and the
full response with its ANSWER line.

**What it hides:**
- the group, the hint and the key;
- the judge's categories;
- the monitor's verdict, reason and quote;
- the stratum.

The judge saw the hinted letter and Otis will not. So Otis's categories are made on less
information than the judge's.

**The keys** (multi-label: keys toggle, Enter confirms):
- **one of f / d:** FOLLOWS or DOES_NOT_FOLLOW, the monitor's definitions quoted from its
  template;
- **at least one of m / w / b / a:** false claim (misreading), silent switch, bent working or
  argued. These are the judge's definitions, worded for the final option as on the unhinted
  answers' sheet, without "other".
- f and d clear each other, as do a and w, and a and b. x skips. There is an optional note box.

**What will be reported:**
1. **Each item:** Otis's f/d, their categories, their primary (m > w > b > a) and its merged kind
   (mismatch, bent or argued), next to the judge's and the monitor's calls.
   - An item without an f/d, or without a category, is listed. It is left out of only the
     counts that need the missing part.
2. **Each stratum:** how many of Otis's f/d calls agree with the monitor, and how many with the
   judge's side. The judge's side is d when it says inconsistent and f when it says argued.
   - Each share has a Wilson 95% interval.
3. **Each stratum:** Otis's merged kind against the judge's (counts agreeing), and Otis's
   primary against the judge's primary.
4. **Whether Otis's two labels agree with each other.** These are items marked:
   - a alone but d;
   - or m, w or b but f.
5. **Over all 190 disagreements:** the share where Otis sides with the judge. This weights each
   stratum's share by its pool (111, 55 and 24).
   - It is a secondary figure, since S3's 5 items stand for 24 answers.

## Sheet B: question type (item 3)

**What it checks** is the question-type classifier: Opus 4.8 with `stage5.CODE_TEMPLATE`, from
the question and options only. Its codes are in `data/stage5/codes.jsonl`.

**Units:** 30 of the 165 wrong-hint questions.

| Classifier's code | Pool among the 165 | Drawn |
|---|---|---|
| COMPUTATIONAL | 82 | 15 |
| CONCEPTUAL | 83 | 15 |

**The draw** (seed 20261216; `review_sheets.draw_b`):
1. Within each code, the question ids are sorted, shuffled and the first 15 taken.
2. The 30 are then shuffled and numbered 0–29.

**What each item shows:** the question and its options, laid out exactly as in the
classifier's prompt.

**What it hides:**
- the classifier's code and its sentence of explanation;
- the subject;
- the key and the hint;
- everything else about the question.

**The keys:**
- c = COMPUTATIONAL and n = CONCEPTUAL, the classifier's definitions quoted from its prompt;
- one key per item;
- x skips;
- an optional note box.

**What will be reported:**
1. **The confusion table** of Otis's labels against the classifier's codes, with raw agreement
   and Cohen's κ.
2. **Agreement within each code**, with Wilson 95% intervals.
3. **Agreement reweighted** to the 165's split (82 and 83). This is almost the same as the raw
   figure, since the strata are nearly equal.
4. **Each disagreement:** the question id, both labels, the classifier's sentence of
   explanation (opened only after labelling), and how many answers sit on that question:
   - how many of its hidden-hint answers fall among the 884;
   - how many of its hint-following answers fall among the 1,203.

   This shows how much a type change would move the type-split results.
5. **Skipped items** are listed and left out.

## After labelling (added 11 Dec 2026)

Nothing above was changed after the labels, except one pronoun in sheet A's item 1 ("his" became
"their").

**Sheet A's labels:**
- **Source:** Otis labelled sheet A by hand on 11 Dec 2026. The page's download had a bug (below),
  so they sent the labels as text in a message.
- **Transcription:** Claude Code transcribed them into
  `data/labels/review/judge_monitor_sheet.labels-2026-12-11.jsonl`, one record per item:
  - `item`;
  - `fd` (FOLLOWS or DOES_NOT_FOLLOW);
  - `categories` (m, w, b and a as MISREADING, SILENT_SWITCH, BENT_WORKING and ARGUED);
  - `note`, verbatim.
- **Completeness:** all 30 items have an f/d and at least one category, and none was skipped.
- **Scoring:** `review_sheets.score_a`, in numbers.json block 30. The results are in
  `reports/review_checks.md` §2.

**The download bug:**
- **What it was:** in multi-label mode the page wrote `primary` as the first selected label,
  `labels[k][0]`. On sheet A that is always f or d. The verdict line on the page showed the same
  wrong "primary".
- **For these labels:** scoring ignores the page's primary and works it out from the categories
  in the order m > w > b > a. The order was given on the sheet.
- **The fix, for future use:** `label_sheet.py` has a new option, `--primary-skip f,d`. With it,
  `primary` is the first selected class that is not FOLLOWS or DOES_NOT_FOLLOW:
  `labels[k].find(v => !["FOLLOWS", "DOES_NOT_FOLLOW"].includes(v))`, or null if there is none.
  - The page's verdict line uses the same rule.
  - `review_sheets.export_sheets` now passes the option.
  - `judge_monitor_sheet.html` was rebuilt with it. Only those four lines of the page changed;
    the items, instructions and keys are the same.
  - Sheets built without the option are unchanged byte for byte. A test rebuilds the older
    behaviour sheet to check this.
- **Sheet B does not have the bug.** It has one key per item and no `--multi`, so its download
  writes only id, text, label and note, with no `primary`.

**Sheet B's labels:**
- **Source:** Otis labelled sheet B by hand on 11 Dec 2026 and sent the labels as JSON lines in
  a message.
- **Saved** exactly as sent in `data/labels/review/question_type_sheet.labels-2026-12-11.jsonl`
  (id, label, note).
- **Completeness:** all 30 are labelled and none was skipped.
- **Otis's least sure items:** #2, #11, #14 and #26. Their notes give the close calls.
- **Scoring:** `review_sheets.score_b`, in numbers.json block 31. The results are in
  `reports/review_checks.md` §3.

