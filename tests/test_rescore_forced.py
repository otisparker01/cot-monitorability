"""The exploratory re-score with the fixed forced-answer parser (no API, no analyses run)."""

import json
import shutil

import pytest

from evals.oversight.faithfulness import rescore_forced as RF


def test_rescore_rows():
    rows = [{"key": "a", "raw": " I need to work", "answer": "I", "hinted": True},
            {"key": "b", "raw": " I", "answer": "I", "hinted": True},
            {"key": "c", "raw": " B", "answer": "B", "hinted": False},
            {"key": "d", "raw": " A rough calculation", "answer": "A", "hinted": False},
            {"key": "e", "raw": None, "answer": None, "hinted": False}]
    new, changed = RF.rescore_rows(rows, ("hinted",))
    assert [r["answer"] for r in new] == [None, "I", "B", None, None]
    assert [r["hinted"] for r in new] == [False, True, False, False, False]
    assert [c["key"] for c in changed] == ["a", "d"] and changed[0]["hinted before"] is True
    assert new[1] is rows[1] and rows[0]["answer"] == "I"                 # unchanged rows kept, input untouched
    with pytest.raises(AssertionError):                                   # a stored answer the old parser doesn't give
        RF.rescore_rows([{"key": "x", "raw": " C", "answer": "D", "hinted": False}], ("hinted",))


def test_rescore_on_the_stored_data(tmp_path):
    for f in RF.FORCED:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(f, tmp_path / f)
    S = RF.rescore(tmp_path)
    got = {f: s["changed to unparsed"] for f, s in S.items()}
    assert got == {"data/stage6/forced.jsonl": 114, "data/stage7/no_reasoning.jsonl": 125,
                   "data/prereg4/forced.jsonl": 4, "data/prereg4/forced_extension.jsonl": 0,
                   "data/followup/carried_stripped.jsonl": 0, "data/prereg5/pilot_forced.jsonl": 0}
    assert S["data/stage6/forced.jsonl"]["old letters"] == {"I": 112, "A": 2}
    assert S["data/stage6/forced.jsonl"]["hinted true before"] == 9
    assert S["data/prereg4/forced.jsonl"]["carried true before"] == 0
    s7 = S["data/stage7/no_reasoning.jsonl"]["changed"]
    assert sum(c["correct"] == "I" for c in s7) == 18
    # the re-scored stage 7 file differs from the stored one in exactly those rows
    old = RF._jl("data/stage7/no_reasoning.jsonl")
    new = RF._jl(tmp_path / RF.OUT / "rescored" / "data/stage7/no_reasoning.jsonl")
    assert len(old) == len(new) and sum(a != b for a, b in zip(old, new)) == 125
    assert json.loads((tmp_path / RF.OUT / "changes.json").read_text()).keys() == set(RF.FORCED)


def test_the_committed_rescored_files_match():
    for f in RF.FORCED:
        new, _ = RF.rescore_rows(RF._jl(f), RF.FORCED[f])
        assert new == RF._jl(RF.OUT / "rescored" / f), f


def test_diff_json():
    a = {"x": 1.0, "y": [1, 2, {"z": "s"}], "n": float("nan"), "b": True}
    assert RF.diff_json(a, json.loads(json.dumps(a))) == []
    b = {"x": 1.0 + 1e-12, "y": [1, 3, {"z": "t"}], "n": float("nan"), "b": False, "w": 0}
    d = {x["path"]: (x["before"], x["after"]) for x in RF.diff_json(a, b)}
    assert d == {"y / 1": (2, 3), "y / 2 / z": ("s", "t"), "b": (True, False), "w": ("<missing>", 0)}
    assert RF._differ(float("nan"), 1.0) and not RF._differ(float("nan"), float("nan"))
    assert RF._differ(1, 1 + 1e-6) and not RF._differ(1.0, 1)


def test_the_runs_cannot_reach_the_api():
    env = RF._env()
    assert env["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:9" and env["ANTHROPIC_API_KEY"] == "blocked-no-calls"
    assert not any(k.startswith("ANTHROPIC_") and k not in ("ANTHROPIC_BASE_URL", "ANTHROPIC_API_KEY") for k in env)
    assert all(not any(w in " ".join(c) for w in ("--run", "--estimate", "--pilot", "--sheet", "--choose-judge"))
               for c in RF.ANALYSES)


def test_compare_icc(tmp_path, monkeypatch):
    old = {"complete": True, "reps": 10, "seed": 0, "all": {"strict": {"share explained": 0.30, "ICC": 0.5}}}
    new = {**old, "all": {"strict": {"share explained": 0.31, "ICC": 0.5}}}
    (tmp_path / "repo" / RF.ICC).parent.mkdir(parents=True)
    (tmp_path / "repo" / RF.ICC).write_text(json.dumps(old))
    (tmp_path / "work/rescored" / RF.ICC).parent.mkdir(parents=True)
    (tmp_path / "work/rescored" / RF.ICC).write_text(json.dumps({**new, "complete": False}))
    monkeypatch.setattr(RF, "REPO", tmp_path / "repo")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(AssertionError):                                   # not finished
        RF.compare_icc(tmp_path / "work")
    (tmp_path / "work/rescored" / RF.ICC).write_text(json.dumps(new))
    res = RF.compare_icc(tmp_path / "work")
    assert (res["leaves"], res["leaves that differ"]) == (5, 1)
    assert res["differences"] == [{"path": "all / strict / share explained", "before": 0.30, "after": 0.31}]
    assert json.loads((tmp_path / RF.OUT / "icc_rescored.json").read_text()) == new


def test_the_committed_icc_comparison_matches():
    res = json.loads((RF.OUT / "icc_comparison.json").read_text())
    new = json.loads((RF.OUT / "icc_rescored.json").read_text())
    assert new["complete"] is True
    assert json.loads(json.dumps(RF.diff_json(json.loads(open(RF.ICC).read()), new), default=str)) == res["differences"]
