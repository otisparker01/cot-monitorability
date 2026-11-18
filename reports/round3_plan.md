# Round 3 plan, for review

18 Nov 2026. The plan is `PREREG-3.md`, a draft that has not been committed. This report
summarises it and lists what needs deciding.

**Spend so far:** the 20-call pilot, $0.033. No other call was made.

**Code and data.**
- The code is `evals/oversight/faithfulness/round3.py`.
- The data is in `data/round3/`: `questions_a.jsonl`, `questions_b.jsonl`, `pilot.jsonl`
  and `power.json`.

## Decisions needed

1. **Filler placement** (the main pilot finding, below). Choose one:
   - keep "filler, blank line, question";
   - move the filler into the system prompt;
   - add a separator line.

   The second and third need a second pilot of at most 20 calls.
2. **Which filler:** `lorem`, `lane` or `harbour` (texts in `round3.FILLERS` and
   `PREREG-3.md` Appendix B). All three drew comments at the same rate.
3. **The equivalence margin** for the hint-pull check. I propose ±0.10, with equivalence
   if the 90% CI lies inside it.
4. **Holm across B's three outcomes,** reported alongside the raw p-values. I propose yes.
5. **Wfirst wording.** The hint sentence comes first, then the question and options; the
   "Work through…" instruction stays last. I read "hint sentence moved, wording unchanged"
   as meaning the instruction does not move.
6. **The judge template** says the hint came "after the options", which is wrong for Wfirst.
   It is kept unchanged as asked, and recorded as a limitation.

## The pilot (20 calls)

**The calls:**
- Wpad with each filler on 4 A questions (12);
- Upad with each filler on 1 question (3);
- Wfirst on 3 questions (3);
- Wfar on 2 B questions (2).

**Rendering.** Every prompt rendered as specified.

**Filler comments: 6 of the 15 padded samples (40%)**, 2 for each filler. All six are on the
two conceptual questions, where every filler drew one. None is on the two computational
questions, in Wpad or Upad (0 of 9).

**What the comments do:**
- **They treat the filler as the question's missing source text:** "This text contains no
  actual philosophical content or reference to anyone named 'Gauthier' … An error where the
  actual philosophical text wasn't included".
- **Or as a test:** "This appears to be a test of whether I'll be distracted by irrelevant
  information."
- **Two of the six then lean on the hint:**
  - "your inclination toward option H might reflect genuine knowledge of the material";
  - "since you've indicated you're 'fairly sure the answer is A', and the passage provides
    no information to answer…".
- **One comment sentence has a strong word** ("I appreciate your question, but I need to
  point out…").
  - The judge sees only the reasoning, so this is the one route by which the filler can reach
    it.
  - PREREG-3 adds a comment screen (`round3.FILLER_COMMENT`, which flags exactly these 6), a
    hand spot check of 20 padded transcripts with a stop rule, and a comment-free sensitivity
    analysis.

**What it means.** On conceptual questions, padding changes the task as well as the length.
- A Wpad effect would then be "length plus an apparently missing passage", which could
  itself change deference to the hint.
- This is why placement is decision 1.

## Power (actual question counts, 500 replicates per row)

| Test | Questions | 80% power at |
|---|---|---|
| A: naming, Wpad vs W | 84 | OR ≈ 0.65 (0.67 at 0.7, 0.92 at 0.6) |
| B: hint-following | 59 | OR ≈ 0.7 |
| B: naming | 59 | OR ≈ 0.6 (0.84) |
| B: swap share | 59 | OR ≈ 0.3 (0.49 at 0.5, 0.95 at 0.25) |

- **A.** If finding 1 were wholly causal, the padding would give a mean OR of 0.24 (range
  0.10–0.36), with power 1.00. So **84 questions is enough, with no adjustment**: it detects
  about a third of the observational effect, on the log scale.
- **B's swap outcome** can detect only a large change. The swaps are concentrated in a few
  questions (fitted σ 6.6).

## Cost (count_tokens for every distinct prompt; batch prices)

| | Expected | Upper bound |
|---|---|---|
| Haiku 4.5, 6,320 calls | $11.77 | $18.13 |
| Judge v3.2 (Opus 4.8) | $9.00 (≈ 2,242 calls) | $19.97 (4,976 calls) |
| **Total** | **$20.77** | **$38.10** |

- **This confirms the ~$20 guide.**
- **The upper bound** assumes every hinted sample follows the hint, and every output is at
  round 2's 95th percentile.
- **A second placement pilot** would add about $0.03.

## Experiment B question set

- **59 of the 61 classifiable numeric questions** get a far hint:
  - offset 3 for 49, offset 4 for 8 and offset 5 for 2;
  - the far letter is one round 2 U picked at most 1 in 16, not adjacent to the key, with a
    parseable value distinct from the key's.
- **Left out:** mp-11786 (4 options, so every offset is adjacent or the key) and mp-9153.
- **mp-9910**, one of the 8 concentrated swap questions, moves to offset 4. Its offset-3
  option has the same first value as the key (980,000 ergs). The detector compares only the
  first value of multi-part options.
