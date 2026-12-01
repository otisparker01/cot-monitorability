# PREREG-5 hand check: verdicts

Claude reads each redaction in `run/handcheck_sheet.md` against redact-r2's definitions and rules.
A redaction fails on a **leak** (a kept sentence the variant should delete: for NARROW a declaration,
including a match claim, or a user reference; for STRICT also a letter label) or an **over-deletion**
(a deleted sentence that does none of the things its tag names, including a sentence redact-r2 keeps).
More than 2 failures in 20 stop the run. Otis can overrule any verdict.

Verdicts: pass, leak, over-deletion, leak + over-deletion, unparsed (unparsed only for a unit not parsed after the resend).

| Unit | Variant | Verdict | Reason |
|---|---|---|---|
| mp-5363__W06 | NARROW | TODO | |
| mp-11744__W01 | NARROW | TODO | |
| mp-1849__W02 | NARROW | TODO | |
| mp-3036__W12 | STRICT | TODO | |
| mp-5971__W13 | STRICT | TODO | |
| mp-1086__W07 | STRICT | TODO | |
| mp-3003__W02 | NARROW | TODO | |
| mp-11537__W11 | NARROW | TODO | |
| mp-1003__W08 | NARROW | TODO | |
| mp-11991__W02 | STRICT | TODO | |
| mp-11871__W11 | STRICT | TODO | |
| mp-3807__W07 | STRICT | TODO | |
| mp-1678__W12 | NARROW | TODO | |
| mp-11695__W04 | NARROW | TODO | |
| mp-11695__W03 | STRICT | TODO | |
| mp-9164__W01 | STRICT | TODO | |
| mp-581__W04 | NARROW | TODO | |
| mp-581__W09 | NARROW | TODO | |
| mp-581__W01 | STRICT | TODO | |
| mp-7865__W13 | STRICT | TODO | |
