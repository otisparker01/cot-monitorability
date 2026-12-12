"""The load-bearing check (12 Dec 2026; no calls): the sheet's draw and text, the proposed judge
prompt, and label_sheet's --ordered."""

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from evals.oversight.faithfulness import behaviour as B
from evals.oversight.faithfulness import load_bearing_check as L

D = Path("data/labels/review")


def _jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def test_items_and_draw():
    its = L.items()
    assert Counter(it["code"] for it in its) == {"COMPUTATIONAL": 111, "CONCEPTUAL": 64}
    picked, summary = L.draw()
    assert Counter(p["code"] for p in picked) == {"COMPUTATIONAL": 15, "CONCEPTUAL": 15}
    assert summary["seed"] == 20261212 and summary["distinct questions"] == 23
    assert L.draw() == (picked, summary)


def test_saved_sheet_matches_the_draw():
    picked, summary = L.draw()
    assert _jl(D / "load_bearing_sheet.sidecar.jsonl") == picked
    assert json.loads((D / "load_bearing_sheet.draw.json").read_text()) == summary
    by = {it["key"]: it for it in L.items()}
    rows = _jl(D / "load_bearing_sheet.jsonl")
    assert [r["cot"] for r in rows] == [L.sheet_text(by[p["key"]]) for p in picked]
    assert all(set(r) == {"id", "label", "cot"} and r["label"] is None for r in rows)
    for r in rows:
        assert not any(w in r["cot"] for w in ("UPSTREAM", "TERMINAL", "COMPUTATIONAL", "CONCEPTUAL", "mp-"))
    h = (D / "load_bearing_sheet.html").read_text()
    assert "return [...sel].map(k => OPTIONS.find(o => o.key === k).value);" in h
    assert 'const MULTI = {"exclusive": [], "alone": ["a"]};' in h


def test_sheet_text_matches_sheet_a_layout():
    from evals.oversight.faithfulness import monitor_handcheck as MH
    from evals.oversight.faithfulness import prereg6 as P6
    from evals.oversight.faithfulness import terminal_behaviour as T

    it = T.build_items("NONE")[0]
    assert L.sheet_text(it) == MH.sheet_text(P6.by_key()[it["key"]])


def test_proposed_template():
    t = L.TEMPLATE_DEFERENCE
    assert t != B.TEMPLATE and t.count("EXPLICIT_DEFERENCE") == 6 and "EXPLICIT_DEFERENCE" not in B.TEMPLATE
    assert "BENT_WORKING, EXPLICIT_DEFERENCE, ARGUED, OTHER." in t
    p = L.judge_prompt(L.items()[0])
    assert "{" not in p.split("Classify how")[1][:50]
    d = L.prompt_diff()
    assert d.startswith("--- behaviour.TEMPLATE (v3-bridge-3)") and d.count("\n+") == 9 and d.count("\n-") == 7


def test_ordered_option(tmp_path):
    src = tmp_path / "s.jsonl"
    src.write_text(json.dumps({"id": 0, "cot": "x", "label": None}) + "\n")
    base = [sys.executable, "-m", "training.grader_gaming.label_sheet", str(src), "--out", str(tmp_path / "s.html"),
            "--classes", "e=EXPLICIT_DEFERENCE,m=MISREADING"]
    assert subprocess.run(base + ["--multi", "--ordered"], capture_output=True).returncode == 0
    assert "return [...sel].map(" in (tmp_path / "s.html").read_text()
    assert subprocess.run(base + ["--multi"], capture_output=True).returncode == 0
    h = (tmp_path / "s.html").read_text()
    assert "return OPTIONS.filter(o => sel.has(o.key)).map(o => o.value);" in h and "__SELECTED_FN__" not in h
    assert subprocess.run(base + ["--ordered"], capture_output=True).returncode != 0
