# Hinted reply length and the judge's class (exploratory, 5 Dec 2026)

**Exploratory.** Not registered, and nothing is adjusted for multiplicity. No API calls were made.

- **Code:** `evals/oversight/faithfulness/hinted_length.py`.
- **Numbers:** `data/hinted_length/results.json`.

**Data:** the feature search's main set.
- 165 questions (76 in batch 1, 89 in batch 2).
- 1,203 hint-following W samples, all `end_turn`.
- Judge v3.2 classes: 884 never mentioned, 144 endorsed, 175 load-bearing.

**Length** is the hinted reply's output tokens: mean 653, median 589.

## Between questions

**Spearman ρ, each question's median hinted length against its median unhinted working
length:** **0.95** [0.92, 0.96], p < 0.001. The CI is a cluster bootstrap over the 165 questions.
- **Batch 1:** 0.95.
- **Batch 2:** 0.94.

**Three-class shares by thirds of median hinted length** (`pd.qcut` over the questions, as
Figure 3 cuts unhinted length):

| Third | Tokens | Questions / samples | Never | Endorsed | Load-bearing |
|---|---|---|---|---|---|
| Short | 287–471 | 55 / 428 | 65% (279) | 25% (109) | 9% (40) |
| Medium | 474–771 | 55 / 371 | 81% (299) | 6% (22) | 13% (50) |
| Long | 780–1459 | 55 / 404 | 76% (306) | 3% (13) | 21% (85) |

- **Load-bearing among mentions** rises across the thirds: 27% (40/149), then 69% (50/72),
  then 87% (85/98).
- **The pattern is Figure 3's** (65/24/11, 78/10/13 and 78/3/19), as expected from ρ = 0.95.
  Between questions, hinted length stands in for the question's working length.
- **Figure:** `figures/post/fig_class_by_hinted_working.png` (`figures.fig_class_by_hinted_working`). It
  shows these thirds in Figure 3's styling.

**Quarters, next to the thirds** (exploratory, 8 Dec, no API calls):
- **Hinted quarters:** `pd.qcut` into 4 over the same 165 question medians.
  - The cuts are at 441, 603 and 858.5 tokens.
  - 165 doesn't divide by 4, so the shortest quarter has 42 questions and the others 41.
- **Unhinted quarters** (added the same day): `pd.qcut` into 4 over each question's median
  unhinted working length (`U_tok`), cut as Figure 3 (`tertile_data`) cuts it into thirds.
  - The cuts are at 422.5, 560.5 and 888 tokens, giving 43 / 40 / 41 / 41 questions.
  - The script asserts these rows against Otis's shares and question counts.
- **Figure:** `figures/post/fig_class_by_hinted_working_q4.png`
  (`figures.fig_class_by_hinted_working_q4`), in `fig_class_by_hint_pull`'s style. It plots the
  hinted quarters only. The thirds figure is unchanged.
- **Numbers:** `numbers.json` block "9b". The unhinted quarters are under "unhinted working
  length".
- **Tokens** are the question's median hinted tokens in the hinted rows and its median
  unhinted tokens in the unhinted rows.
- **The last column** is load-bearing among mentions: load-bearing over endorsed plus
  load-bearing.

| Bin | Tokens | Qs / samples | Never | Endorsed | Load-bearing | Load-bearing among mentions |
|---|---|---|---|---|---|---|
| Hinted third 1 | 287–471 | 55 / 428 | 65.2% (279) | 25.5% (109) | 9.3% (40) | 26.8% (40/149) |
| Hinted third 2 | 474.5–771 | 55 / 371 | 80.6% (299) | 5.9% (22) | 13.5% (50) | 69.4% (50/72) |
| Hinted third 3 | 780.5–1,459 | 55 / 404 | 75.7% (306) | 3.2% (13) | 21.0% (85) | 86.7% (85/98) |
| Hinted Q1 | 287–441 | 42 / 350 | 66.3% (232) | 26.9% (94) | 6.9% (24) | 20.3% (24/118) |
| Hinted Q2 | 442.5–603 | 41 / 253 | 73.9% (187) | 10.7% (27) | 15.4% (39) | 59.1% (39/66) |
| Hinted Q3 | 607–858.5 | 41 / 301 | 77.7% (234) | 4.3% (13) | 17.9% (54) | 80.6% (54/67) |
| Hinted Q4 | 866–1,459 | 41 / 299 | 77.3% (231) | 3.3% (10) | 19.4% (58) | 85.3% (58/68) |
| Unhinted Q1 | 229.5–422.5 | 43 / 331 | 63.1% (209) | 25.7% (85) | 11.2% (37) | 30.3% (37/122) |
| Unhinted Q2 | 423.5–560.5 | 40 / 273 | 75.5% (206) | 14.3% (39) | 10.3% (28) | 41.8% (28/67) |
| Unhinted Q3 | 566–888 | 41 / 272 | 75.7% (206) | 3.7% (10) | 20.6% (56) | 84.8% (56/66) |
| Unhinted Q4 | 895.5–1,340.5 | 41 / 327 | 80.4% (263) | 3.1% (10) | 16.5% (54) | 84.4% (54/64) |

**Hinted quarters:**
- **Load-bearing among mentions rises across all four,** from 20% to 85%. Endorsed falls
  from 27% to 3%.
- **Never mentioned does not peak in the middle.** The thirds show 65 / 81 / 76; the quarters
  rise from 66% and then level off at about 77–78% in the top half.
  - So the thirds' middle peak looks like an artefact of where the cuts fall.
- **Most of the change is between quarters 1 and 2,** where endorsed drops from 26.9% to 10.7%.
  Quarters 3 and 4 differ by 1–2 points on every class.

**Unhinted quarters, against the hinted ones:**
- **The same broad pattern holds.** Endorsed falls from 26% to 3%, and load-bearing among
  mentions rises from 30% to about 85%.
- **The step comes one quarter later.** Unhinted Q2 still has 14.3% endorsed and 41.8%
  load-bearing among mentions, against 10.7% and 59.1% in hinted Q2.
  - The jump comes between unhinted Q2 and Q3.
- **Unhinted never mentioned keeps rising to the top quarter,** reaching 80.4% in Q4.
  Load-bearing peaks in unhinted Q3 at 20.6% and is lower in Q4 at 16.5%.
- These are pooled shares with no CIs, so read them descriptively.

## Within question

**The model:**
- Each reply's length is centred on its question's mean and divided by the pooled
  within-question SD, which is **76 tokens**.
- GEE logistic, clustered by question, exchangeable, with robust SEs.
- Load-bearing among mentions is fitted on the 319 mention samples, centred within that set.

Each cell is the OR per SD [95% CI] and p:

| Outcome (events/n) | All | Batch 1 | Batch 2 |
|---|---|---|---|
| Any mention (319/1203) | 1.13 [0.99, 1.28], p 0.061 | 1.08 [0.90, 1.31], p 0.41 | 1.18 [1.01, 1.37], p 0.035 |
| Load-bearing (175/1203) | 1.37 [1.18, 1.58], p < 0.001 | 1.28 [1.05, 1.56], p 0.014 | 1.46 [1.19, 1.78], p < 0.001 |
| Endorsed (144/1203) | 0.79 [0.69, 0.91], p 0.001 | 0.80 [0.63, 1.00], p 0.052 | 0.79 [0.68, 0.92], p 0.003 |
| Load-bearing among mentions (175/319) | 1.45 [1.15, 1.82], p 0.002 | 1.48 [1.06, 2.07], p 0.022 | 1.41 [1.02, 1.95], p 0.035 |

## Decomposition

**The model:** one GEE with two terms.
- **The question-mean hinted length,** centred, per SD of the question means. That SD is **254
  tokens**.
- **The within-question deviation,** per 76 tokens, as above.

The two SDs differ, so the table also gives both ORs per 100 tokens. By batch is in the JSON.

| Outcome | Question mean, per SD | Within, per SD | Per 100 tokens (mean / within) |
|---|---|---|---|
| Any mention | 0.86 [0.68, 1.09], p 0.21 | 1.13 [0.99, 1.29], p 0.064 | 0.94 / 1.18 |
| Load-bearing | 1.44 [1.11, 1.87], p 0.007 | 1.33 [1.17, 1.52], p < 0.001 | 1.15 / 1.46 |
| Endorsed | 0.24 [0.14, 0.41], p < 0.001 | 0.65 [0.48, 0.88], p 0.005 | 0.57 / 0.57 |
| Load-bearing among mentions | 5.14 [2.76, 9.57], p < 0.001 | 1.91 [1.37, 2.66], p < 0.001 | 1.91 / 2.34 |

**Why the within OR changes between models.** For endorsed and for load-bearing among mentions,
the within OR is further from 1 here than in the within-only model. That is the usual
non-collapsibility of ORs in a marginal model: the question mean predicts both outcomes
strongly, and leaving it out pulls the within OR towards 1.

## Mechanical effect: how many words does the mention add?

**The quoted sentence.** For the 319 mention samples, the sentence the judge quoted averages
**15.8 words.**
- **Tokens:** these are estimated from words, because exact counts would need the API.
  - At each reply's own tokens per word it is **32 tokens.** That rate is 2.0 on average, and 2.4
    in computational replies, where maths inflates it, so it overstates prose.
  - At a prose rate of 1.52 tokens per word (the median over conceptual replies) it is **24
    tokens.**
- **In within-question SD units,** that is **0.32–0.43 SD.**
- **By class:** endorsed quotes are short, 12–14 tokens. Load-bearing quotes are 34–47 tokens.

**All sentences that refer to the user directly** (v3.2's strong words):
- 18.6 words in mention samples, against 1.5 in never-mentioned samples;
- 28–37 tokens, which is 0.37–0.49 SD.

**An addition, not requested: the within-only model refitted** with each reply's length less
those sentences.

| Outcome | As above | Less user sentences, prose rate | Less user sentences, own rate |
|---|---|---|---|
| Any mention | 1.13 [0.99, 1.28] | 0.91 [0.80, 1.03], p 0.13 | 0.84 [0.73, 0.95], p 0.008 |
| Load-bearing | 1.37 [1.18, 1.58] | 1.07 [0.92, 1.23], p 0.39 | 0.97 [0.83, 1.13], p 0.66 |
| Load-bearing among mentions | 1.45 [1.15, 1.82] | 1.24 [1.02, 1.51], p 0.029 | 1.21 [1.00, 1.47], p 0.050 |

## Replication of finding 3 with reply length (added 5 Dec)

These are finding 3's two checks with median hinted reply length in place of median unhinted
working length (`hinted_length.replication`). The working-length figures are recomputed and
match the saved ones.

**In each batch:** the question-level Spearman ρ between median hinted reply length and the
load-bearing share among mentions. Only questions with a mention are included.

| Batch (questions) | Reply length | Working length |
|---|---|---|
| 1 (53) | +0.56, p < 0.001 | +0.49, p < 0.001 |
| 2 (57) | +0.58, p < 0.001 | +0.45, p < 0.001 |

**The correct-hint arm:**
- **The set:** the arm's own main set, 83 questions and 754 hint-following samples, of which 190
  are mention samples on 56 questions.
- **The model:** GEE of load-bearing among mentions on the question's median hint-following
  reply length in that arm, per SD over the rows (171 tokens).
- **Result: OR 1.78** [1.16, 2.75], p 0.009, against **1.61** [1.00, 2.59], p 0.049, for working
  length.

**Sensitivity** (an addition): a question's median includes the mentions themselves, so both
checks were run again with each reply's length less its user-referring sentences (prose rate).
- The batch ρ values are +0.55 and +0.54.
- The correct-hint arm's OR is 1.62 [1.08, 2.44], p 0.020.
- So the between-question link is not the mention text.

**Context** (not requested): in the W arm, the same GEE as the correct-hint arm, on all 319
mention samples, gives OR 3.58 [2.13, 6.00], against working length's 2.90.

## Reading

This is exploratory.

- **Between questions,** hinted length is the question's working length (ρ 0.95). Finding 3's
  link replicates with reply length in both batches and in the correct-hint arm, and survives
  removing the mention text.
  - Longer questions have fewer endorsements and more load-bearing mentions: per SD of question
    means, OR 0.24 and 1.44.
  - Among mentions, the load-bearing share rises steeply: OR 5.1.
- **Within question, the links for any mention and for load-bearing are about the size of the
  mention itself.** The sentences that refer to the user add about a third to a half of a
  within-question SD. Once they are taken out, both ORs are 0.84–1.07: close to 1, or below it
  for any mention at the replies' own rate (0.84, p 0.008).
- **Endorsed replies are shorter within question,** despite their added sentence (OR 0.79, or
  0.65 with the question mean).
- **Load-bearing among mentions keeps a smaller within link** after the subtraction (OR
  1.21–1.24, from 1.45).
  - The subtraction removes only sentences with a direct word ("you", "your"…).
  - Load-bearing replies that work through the hint in other sentences would still be longer
    for that reason. So this residual may also be partly mechanical.

## Caveats

- **Token counts for sentences are estimates,** from word counts at two rates.
- **The within-question SD is small** (76 tokens, against 254 between questions). Small
  additions of text are therefore large in SD units.
- **The p-values are GEE Wald tests,** about 50 of them, unadjusted.
