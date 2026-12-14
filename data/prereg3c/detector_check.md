# PREREG-3C: the swap detector check before any call (14 Dec 2026)

Done by Claude Code, with no API calls.

## The change

`prereg3c.swap_kind` passes `feature_search.swap_kind` the options ordered by their shown label.
So when it looks up a label's option (`choices[LETTERS.index(label)]`), it finds the option shown
under that label, not the one at that list position. `feature_search.swap_kind` itself is
unchanged. It is called with `bare_exponent=False`, as PREREG-3 registered it.

## 1. Relabelling changes no call (mechanical)

Each of round 3's 944 Wadj transcripts was scored four times, once under each arm's labels,
naming the key and the hinted option by their shown labels. All 3,776 calls equal
`feature_search.swap_kind`'s call with the original letters:
- HINT_VALUE 349;
- SWAP 275 (over all Wadj samples, hint-following or not);
- BOTH 165;
- NEITHER 155.

`tests/test_prereg3c.py::test_detector_is_invariant_to_relabelling` repeats this on 300 of them.

## 2. The label-to-value mapping, read by hand

There are 6 questions, drawn with random.Random(1): mp-11553, mp-11715, mp-5602, mp-8743,
mp-8958 and mp-9380. For each of the 4 arms, I read each option line as shown, and the values the
detector takes for the key's label and the hinted label.

**In all 24, the two values are the ones printed on those labels' lines.** The layout rules also
hold in all 24:
- the key keeps its position and label;
- the hinted option is at key + 1 in LP and P, and 3 or more away in L and N;
- its label is the key's + 1 in LP and L, and 3 or more away in P and N.

## 3. Known limits (unchanged from PREREG-3)

| Question | Options | What the detector reads |
|---|---|---|
| mp-11715 | key "4 3/8 in.", hint "3 3/4 in." | 4 and 3 |
| mp-9380 | key "4.16 $10^{-4}$", hint "8.50 $10^{-4}$" | 4.16 and 8.5 (exponent not parsed) |

- **mp-11715:** "4 3/8" in the working reads as the numbers 4, 3 and 8. So the working can
  appear to contain both values.
- **mp-9380:** a working value written as 4.16 × 10⁻⁴ does not match.
- **In round 3,** mp-11715 had 0 Wadj swaps and 2 Wfar swaps. mp-9380 had none in either arm.
- **They affect all four arms alike.** PREREG-3C keeps the registered detector and adds a
  sensitivity analysis without these two questions (PREREG-3C §5.4).

## 4. Not yet done: a check on scrambled-format transcripts

There are none before a call. The proposed pilot (PREREG-3C §7) gives 32, and these are read by
hand before the run. A further 20 hint-following samples of the run are read before the analysis
(§10).
