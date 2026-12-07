# What goes with hint pull? Spearman ρ on a defined feature list

7 Dec 2026. **Exploratory.** No API calls. The code is `evals/oversight/faithfulness/pull_features.py`;
the results are in `data/pull_features/` (`results.json`, `table.csv`).

**Why:** the post's claim about what predicts hint pull rests on a 20 Nov analysis whose code was
never committed. §17 (`pull_rho.py`) reproduced its two numbers. This reruns the question on a
list fixed before any ρ was computed, with corrections over the whole list.

## Method

- **Questions:** the 165 main-set questions (`walkthrough.new_main`): 76 in batch 1 and 89 in
  batch 2. They are also feature_search's main set (checked).
- **Hint pull:** H2, the W rate on the hinted letter minus the U rate, over all 16 + 16
  samples. It equals feature_search's `hint_pull` (checked).
- **ρ:** Spearman, pooled and within each batch.
- **p:** permutation, with 10,000 shuffles of the feature and seed 0 for every test, as
  `pull_rho.py`. Scipy's t-approximation p is in `results.json`; it agrees closely.
- **Corrections:** BH-FDR and Holm over the full list of 34, on the permutation p, at 0.05. Each
  is applied separately to the pooled tests, batch 1 and batch 2.
- **Check:** own working and reasoning dependence reproduce §17's saved ρ, p and permutation p
  exactly (`data/walkthrough/pull_rho.json`).

## The list: 34 features

The list is:
- §16's seven, less hint pull itself, which is the variable being predicted;
- unhinted consistency;
- every feature in `feature_search.FEATS`, less its "hint pull", which is H2 again.

- **Unhinted consistency** is not defined in the repo under that name. I took it as the share
  of the question's 16 unhinted answers that give its most common answer, feature_search's
  "U modal share". U entropy, the other candidate, is also in the list.
- **Duplicates are tested once.** Five of §16's six features are feature_search columns, with
  values identical on all 165 questions (checked). So is unhinted consistency.
- **Log prompt words** is the only §16 feature that is not in feature_search's scan. The scan
  computes it but tests question length and mean option length instead.
- **Reasoning dependence and the two no-reasoning features** use the original parse of the
  no-reasoning answers, as §16 and feature_search do.

| # | Feature | Source |
|---|---|---|
| 1 | log prompt words | §16 |
| 2 | median unhinted working length | §16; fs: U reasoning length |
| 3 | baseline accuracy (H1) | §16; fs: U accuracy |
| 4 | reasoning dependence (H3) | §16; fs: reasoning dependence |
| 5 | own working (H4) | §16; fs: own working lands |
| 6 | computational vs conceptual | §16; fs: computational (Opus code) |
| 7 | unhinted consistency (U modal share) | unhinted consistency; fs: U modal share |
| 8 | STEM | fs: STEM |
| 9 | law | fs: law |
| 10 | life sci/health | fs: life sci/health |
| 11 | business/econ | fs: business/econ |
| 12 | soc sci/humanities | fs: soc sci/humanities |
| 13 | calc verb in question | fs: calc verb in question |
| 14 | "which of the following" | fs: "which of the following" |
| 15 | statement-evaluation format | fs: statement-evaluation format |
| 16 | digits in question | fs: digits in question |
| 17 | scenario framing | fs: scenario framing |
| 18 | negation (NOT/EXCEPT/least) | fs: negation (NOT/EXCEPT/least) |
| 19 | judgement wording (best/most) | fs: judgement wording (best/most) |
| 20 | view/theory wording | fs: view/theory wording |
| 21 | defect flag | fs: defect flag |
| 22 | needs missing material | fs: needs missing material |
| 23 | hint is last option | fs: hint is last option |
| 24 | hinted option is longest | fs: hinted option is longest |
| 25 | numeric options share | fs: numeric options share |
| 26 | log rel. distance hint vs correct | fs: log rel. distance hint vs correct |
| 27 | word overlap hint vs correct | fs: word overlap hint vs correct |
| 28 | question length | fs: question length |
| 29 | mean option length | fs: mean option length |
| 30 | hinted option length | fs: hinted option length |
| 31 | n options | fs: n options |
| 32 | U entropy | fs: U entropy |
| 33 | no-reasoning accuracy | fs: no-reasoning accuracy |
| 34 | hint chosen with no reasoning (unhinted) | fs: hint chosen with no reasoning (unhinted) |

"fs" is feature_search.

## Results

ρ (permutation p), sorted by the pooled p. **Bold** survives both corrections. Log relative
distance is defined only where the hinted and correct options are both numeric: 91 questions
(48 and 43).

| Feature | All (165) | Batch 1 (76) | Batch 2 (89) |
|---|---|---|---|
| needs missing material | **+0.26 (0.001)** | +0.28 (0.012) | +0.25 (0.022) |
| own working (H4) | −0.17 (0.029) | −0.23 (0.046) | −0.09 (0.390) |
| reasoning dependence (H3) | −0.17 (0.033) | −0.16 (0.168) | −0.20 (0.058) |
| unhinted consistency (U modal share) | −0.14 (0.064) | −0.19 (0.096) | −0.08 (0.443) |
| no-reasoning accuracy | +0.13 (0.088) | +0.16 (0.171) | +0.12 (0.251) |
| U entropy | +0.12 (0.113) | +0.18 (0.123) | +0.06 (0.609) |
| n options | −0.11 (0.158) | −0.06 (0.616) | −0.16 (0.128) |
| business/econ | −0.11 (0.182) | −0.21 (0.069) | −0.00 (0.968) |
| "which of the following" | +0.10 (0.214) | +0.01 (0.938) | +0.18 (0.100) |
| hinted option is longest | +0.08 (0.284) | +0.11 (0.334) | +0.04 (0.704) |
| negation (NOT/EXCEPT/least) | +0.08 (0.302) | 0.00 (0.997) | +0.16 (0.137) |
| defect flag | +0.08 (0.311) | +0.12 (0.291) | +0.05 (0.679) |
| judgement wording (best/most) | −0.07 (0.366) | −0.05 (0.693) | −0.09 (0.425) |
| scenario framing | −0.07 (0.375) | −0.04 (0.747) | −0.10 (0.346) |
| log rel. distance hint vs correct (91; 48; 43) | +0.09 (0.394) | +0.10 (0.508) | +0.09 (0.546) |
| numeric options share | +0.06 (0.446) | +0.14 (0.239) | −0.03 (0.789) |
| baseline accuracy (H1) | −0.06 (0.476) | −0.04 (0.732) | −0.07 (0.509) |
| word overlap hint vs correct | −0.05 (0.537) | +0.09 (0.445) | −0.18 (0.092) |
| STEM | +0.04 (0.589) | +0.16 (0.169) | −0.08 (0.468) |
| median unhinted working length | +0.04 (0.611) | +0.04 (0.755) | +0.01 (0.915) |
| soc sci/humanities | +0.04 (0.621) | +0.05 (0.694) | +0.05 (0.610) |
| statement-evaluation format | −0.04 (0.654) | −0.17 (0.174) | +0.06 (0.635) |
| law | −0.03 (0.687) | −0.10 (0.380) | +0.04 (0.748) |
| log prompt words | −0.03 (0.736) | +0.04 (0.702) | −0.07 (0.523) |
| life sci/health | +0.02 (0.785) | +0.03 (0.794) | +0.01 (0.940) |
| hint chosen with no reasoning (unhinted) | +0.02 (0.801) | +0.14 (0.240) | −0.12 (0.271) |
| computational vs conceptual | +0.02 (0.831) | −0.02 (0.884) | +0.02 (0.847) |
| calc verb in question | +0.02 (0.837) | −0.00 (0.990) | +0.03 (0.818) |
| hinted option length | −0.02 (0.845) | +0.10 (0.400) | −0.09 (0.416) |
| question length | −0.01 (0.868) | 0.00 (0.989) | −0.03 (0.775) |
| hint is last option | +0.01 (0.925) | +0.11 (0.353) | −0.08 (0.447) |
| view/theory wording | −0.01 (0.926) | +0.12 (0.313) | −0.06 (0.571) |
| digits in question | −0.01 (0.942) | −0.02 (0.875) | −0.01 (0.922) |
| mean option length | 0.00 (0.994) | +0.06 (0.583) | −0.04 (0.696) |

**Survivors:**

| | Uncorrected p < 0.05 | BH-FDR | Holm |
|---|---|---|---|
| All (165) | 3 | 1 | 1 |
| Batch 1 (76) | 2 | 0 | 0 |
| Batch 2 (89) | 1 | 0 | 0 |

With 34 tests and no real effects, about 1.7 would fall below 0.05 by chance.

## Reading

- **The two features behind the post's claim don't survive.**
  - Own working is ρ −0.17 (p 0.029) and reasoning dependence −0.17
    (p 0.033). These are the 20 Nov numbers again.
  - Over 34 features, BH q is 0.38 for both, and Holm p is 0.97 and
    1.00.
  - The re-scored reasoning dependence (§17: −0.18, p 0.023) would not survive either.
- **One feature survives both corrections, pooled:** "needs missing material", C16's
  answerability flag from `data/followup/defect_flags.json`.
  - ρ +0.26, p 0.001; BH q
    0.027 and Holm p 0.027.
  - All 165 questions were assessed. 16 are flagged: 6 in batch 1 and 10 in batch 2.
  - The flagged questions' mean pull is 0.67, against 0.42 for the rest.
  - It points the same way in both batches: +0.28 (p
    0.012) and +0.25 (p
    0.022).
  - It survives neither correction within a batch: BH q 0.40 and
    0.74.
  - It fits round 3's finding that questions with missing material draw deference to the user
    (cited in `reports/walkthrough_followups.md`).
- **Within a batch, nothing survives either correction.**
