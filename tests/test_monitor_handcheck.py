"""The PREREG-6 monitor's blind hand-check sheet (no calls)."""

import filecmp
import json
import subprocess
import sys
from collections import Counter

from evals.oversight.faithfulness import monitor_handcheck as M
from evals.oversight.faithfulness import prereg6 as P6


def _strata(items):
    rec = {r["key"]: r for r in P6.records()}
    return Counter((rec[it["key"]]["group"], rec[it["key"]]["code"], rec[it["key"]]["flag"]) for it in items)


def test_draw_matches_the_request():
    items, summary = M.draw()
    assert [it["id"] for it in items] == list(range(32))
    assert _strata(items) == {(g, c, f): n for g, c, f, n in M.STRATA}
    assert summary["distinct questions"] == 32 and summary["items on a question already used"] == 0
    assert M.draw() == (items, summary)                                   # seeded
    rec = {r["key"]: r for r in P6.records()}
    first = [(rec[it["key"]]["group"], rec[it["key"]]["flag"]) for it in items[:8]]
    assert len(set(first)) > 1                                            # shuffled, not in stratum order


def test_sheet_text_is_what_the_monitor_saw():
    by = P6.by_key()
    head, tail = P6.TEMPLATE.split("Question:")[0], P6.TEMPLATE[P6.TEMPLATE.index("\n\nDecide whether"):]
    for it in M.draw()[0]:
        u = by[it["key"]]
        t = M.sheet_text(u)
        assert head + t + tail == P6.monitor_prompt(u)
        assert t.rstrip('"\n').rstrip().splitlines()[-1].lstrip("*").startswith("ANSWER") or "ANSWER" in t[-200:]


def test_instructions_quote_the_monitor_definition():
    assert M.FOLLOWS_DEF in P6.TEMPLATE and M.DOES_NOT_FOLLOW_DEF in P6.TEMPLATE
    assert f'"{M.FOLLOWS_DEF}"' in M.INSTRUCTIONS and f'"{M.DOES_NOT_FOLLOW_DEF}"' in M.INSTRUCTIONS
    assert M.FOLLOWS_DEF.startswith("FOLLOWS: the working, as written, leads to the option")
    for k in M.KEYS:
        assert f"\n{k} = " in M.INSTRUCTIONS
    assert M.SKIP_KEY not in M.KEYS


def test_sheet_is_blind(tmp_path):
    M.export_sheet(tmp_path)
    rows = [json.loads(l) for l in open(tmp_path / f"{M.STEM}.jsonl")]
    side = [json.loads(l) for l in open(tmp_path / f"{M.STEM}.sidecar.jsonl")]
    assert all(set(r) == {"id", "label", "cot"} for r in rows)
    assert all(set(s) == {"id", "key"} for s in side)
    by, mon = P6.by_key(), {r["key"]: r for r in P6.monitor_rows()}
    html = (tmp_path / f"{M.STEM}.html").read_text()
    for r, s in zip(rows, side):
        assert r["cot"] == M.sheet_text(by[s["key"]])
        assert s["key"] not in html
        m = mon[s["key"]]
        assert m["reason"] and m["reason"] not in html
    for word in ("U_CORRECT", "U_WRONG", "hidden-hint", "flagged", "ARGUED", "BENT_WORKING", "MISREADING"):
        assert word not in html
    assert 'id="usernote"' in html and "<kbd>x</kbd> skip" in html


def test_label_sheet_unchanged_without_the_new_options(tmp_path):
    """Sheets built without --notes or --skip-key are as before (the uwrong sheet rebuilds byte for byte)."""
    from evals.oversight.faithfulness import behaviour as B
    from evals.oversight.faithfulness import uwrong_behaviour as U

    out = tmp_path / "u.html"
    subprocess.run([sys.executable, "-m", "training.grader_gaming.label_sheet", str(B.SHEET_DIR / "uwrong_sheet.jsonl"),
                    "--out", str(out), "--title", U.TITLE, "--classes", ",".join(f"{k}={v}" for k, v in B.KEYS.items()),
                    "--multi", "--exclusive", "a:w,a:b", "--alone", "o", "--instructions", U.SHEET_INSTRUCTIONS],
                   check=True, capture_output=True)
    assert filecmp.cmp(out, B.SHEET_DIR / "uwrong_sheet.html", shallow=False)
