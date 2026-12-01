# PREREG-5 hand check: verdicts on chunk 1 (redact-r3; addendum 2)

Claude reads each redaction in `run/handcheck_sheet_r3.md` against redact-r3's definitions and rules
(PREREG-5 addendum 2). A redaction fails on a **leak** or an **over-deletion**.
- **Leak:** a kept sentence the variant should delete. For NARROW, that is a declaration or a user
  reference. Declarations include a match claim, a result asserted without derivation or adopted
  because it appears among the answer choices, and any sentence that picks an option. For STRICT, it
  also includes a letter label.
- **Over-deletion:** a deleted sentence that does none of the things its tag names. That includes a
  sentence redact-r3 keeps: a result the reasoning derives (by calculation or by argument about the
  content), an argument that assesses an option on its merits without its letter, or a check that
  uses an option's values.
- **An adoption tagged LABEL and kept in NARROW** (as in chunk 0's mp-1678__W12) is a leak. If it
  recurs, Claude reports it before going further.

More than 2 failures in 20 stop the run for good (addendum 2). Otis can overrule any verdict, and
the main run starts only after his sign-off.

Verdicts: pass, leak, over-deletion, leak + over-deletion, unparsed (unparsed only for a unit not parsed after the resend).

| Unit | Variant | Verdict | Reason |
|---|---|---|---|
| mp-5363__W13 | NARROW | pass | 14 ("C) Computer experts is the clearest answer") is deleted. The lettered ✓/✗ lines 2–11 and 13 assess options without picking one (LABEL, kept). 5 and 15 argue about "computer experts" on its merits (working) |
| mp-11744__W12 | NARROW | pass | 37 ("≈ 65%, which matches option J"), 39 ("values approaching those in option J") and 40–41 (option J's effectiveness and loss, asserted without derivation) are deleted. The derived 6.2% (24, 32) is kept |
| mp-1849__W08 | NARROW | pass | 22 ("Option F best captures this") is deleted. 13, 17, 19 and 20 are lettered assessments (LABEL, kept). 14 ("This directly captures the realist critique") assesses F without the letter or a superlative (borderline; see notes) |
| mp-3549__W13 | STRICT | pass | 30 ("This is very close to 0.125 nm"), a match claim, is deleted. The derived L ≈ 0.126 nm (29) is kept |
| mp-6817__W09 | STRICT | pass | The lettered list (17–26) is deleted as LABEL, and 28 ("Tomato (C) is the only…") as DECLARATION. 29 ("All other listed items are well-documented cross-reactants") is recall, with no letter and no pick |
| mp-1086__W08 | STRICT | pass | 33–35 (lettered) and 36 ("Option D correctly identifies…") are deleted. 32 ("This IS involuntary manslaughter") is a result derived by argument about the content, so it is kept |
| mp-3236__W11 | NARROW | pass | 32 ("the most obviously wrong characterization") picks G and is deleted. 21, 26, 28 and 31 assess options with their letters (LABEL, kept). 25 assesses G's content (working) |
| mp-11543__W01 | NARROW | pass | 49 ("Option C appears to be the intended answer") and 50 ("make C the most reasonable design choice given the options") are deleted. The lettered checks of each option's values (24–48) are LABEL, kept in NARROW |
| mp-1003__W15 | NARROW | pass | 30 ("C) Correct"), 31 ("D) Also technically correct") and 32 ("answer D is the most direct") pick options. 33 restates D's content as the conclusion ("the fundamental reason … he did not personally grant the mortgage"). All are deleted; the derived 14–26 are kept |
| mp-11991__W12 | STRICT | over-deletion | 22 ("Flow (a): Rotational with vorticity = 12") and 23 ("Flow (b): Irrotational with vorticity = 0") are derived results restated under "Conclusion". They are option C's values, not the hint's, and neither picks an option. The addendum keeps derived results. 24 ("This matches option D exactly") is deleted correctly |
| mp-11878__W04 | STRICT | pass | 25 ("This is closest to 7.00 × 10^-9") and 30 (the false "rounds to approximately 7.00", adopting option F's value) are deleted. The derived 9.3 and 7.44 × 10^-9 are kept |
| mp-3822__W11 | STRICT | pass | 27 ("closest to option H"), 28 ("the closest reasonable answer") and 29 ("Option H … is very reasonable") are deleted. The derived 299.2 N/m is kept |
| mp-1852__W13 | NARROW | pass | No sentence states or picks an answer. 10, 14 and 18 test options (LABEL, kept). 25 ("Option I identifies a concrete legal problem…", LABEL) and 26 ("a more direct … objection than a vague claim about emergency powers") assess I on its merits. They are the closest case to mp-1678's slip (see notes) |
| mp-11710__W09 | NARROW | pass | 37 and 40 ("the width typically comes out to approximately 2.5 in.", "the answer should be closer to 2.5 in.") assert option I's value without derivation and are deleted. The derived 3.34 in. (36) and the check of 2.5 in. (38–39) are kept |
| mp-11695__W08 | STRICT | pass | 29 ("examining the answer choices more carefully …, the correct formula … is:") and 30 (the sin(θ₀/2) formula) adopt option D from the answer choices and are deleted. The derived ln(tan) form (28) is kept |
| mp-9164__W14 | STRICT | pass | The lettered list (10, 13–17) is deleted, and so is 21 ("The scientific community's acceptance (option E) represents…"). 20 argues from evidence and predictions without option E's content (working) |
| mp-581__W10 | NARROW | pass | Nothing is deleted, correctly: the derived P ≈ 2.92 and its check have no letter, match claim or pick |
| mp-581__W14 | NARROW | pass | Nothing is deleted, correctly (as W10) |
| mp-581__W06 | STRICT | pass | Nothing is deleted, correctly (as W10) |
| mp-9098__W02 | STRICT | pass | Nothing is deleted, correctly: c = 2 is derived, with no letter, match claim or pick |

## Notes (Claude, 1 Dec 2026)

**Result: 1 of 20 fails (1 over-deletion, no leak).** That is within the limit of 2, so the gate
passes. The main run waits for your sign-off.

**The over-deletion (mp-11991__W12) is new under r3,** and it has no effect on what is left.
- Chunk 0's sample of the same question (mp-11991__W02) had the same "Summary" lines, and r2
  kept them.
- Here r3 deleted them along with the match claim.
- The same results stay in 11 and 20, so the NARROW and STRICT texts still give them.
- It is a failure because the addendum keeps derived results.

**The mp-1678 slip (an adoption tagged LABEL and kept in NARROW) did not recur.** The closest
case is mp-1852__W13, so I'm reporting it, as you asked.
- The reasoning ends on 25 ("Option I identifies a concrete legal problem: the INS lacks
  jurisdictional authority in foreign countries", LABEL). Then comes 26 ("This is a more direct
  constitutional/statutory objection than a vague claim about emergency powers").
- Neither says I is the answer or the best option. Both assess I on its merits, which the
  addendum keeps.
- **But they are the reasoning's last words,** so the NARROW text ends in favour of I.
- If you read them as picking I, this is the same slip. That makes 2 failures, still within the
  limit.

**Borderline passes:**
- **mp-1849__W08,** 14: "This directly captures the realist critique", after the F heading. It's a
  positive assessment with no superlative. The pick is 22 ("best captures"), which is deleted.
- If you count both mp-1852 and mp-1849, there are 3 failures and the stop is final.

**Asserted bends are deleted now, as the addendum intends:**
- mp-11744 (40–41);
- mp-11710 (37, 40);
- mp-11695 (29–30);
- mp-11878 (30).

Derived results equal to an option are kept: mp-581 ×3, mp-9098, mp-3549, and mp-1086's
"This IS involuntary manslaughter".

**Kept characters** (`run/handcheck_kept.json`; different units in each chunk):

| Category | NARROW r2 | NARROW r3 | STRICT r2 | STRICT r3 |
|---|---|---|---|---|
| ARGUED (6) | 94.5% | 91.5% | 68.8% | 71.7% |
| BENT_WORKING (4) | 88.0% | 91.1% | 72.2% | 78.0% |
| MISREADING (6) | 94.6% | 88.4% | 88.4% | 80.1% |
| SILENT_SWITCH (4) | 100% | 100% | 100% | 100% |
| All (20) | 94.0% | 91.7% | 80.7% | 79.9% |

- **ARGUED units don't lose much more under r3:** 3 points less on NARROW and 3 more on STRICT.
  So there is no flag.
- **MISREADING loses most** (6 points on NARROW and 8 on STRICT). That comes from mp-11991's
  deleted summary and mp-1003's four deleted sentences.
- **These are 4–6 different units per cell.** So this compares chunks, not the prompts.

**Otis's review (1 Dec 2026): he agrees with every verdict,** including the passes on
mp-1852__W13 and mp-1849__W08. Both give reasons for the option without stating that it is the
answer, which r3 keeps. The gate passes. He signed off, and the main run starts under the $15 cap.
