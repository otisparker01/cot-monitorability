"""terminal_section5: the joint difference bootstrap, the 9 items' reading, the 80% union."""

from collections import Counter

from evals.oversight.faithfulness import terminal_section5 as S


def _rows(group: dict[str, list[int]]) -> list[dict]:
    return [{"qid": q, "y": y} for q, ys in group.items() for y in ys]


def test_diff():
    a = _rows({"q1": [1, 1, 0], "q2": [1, 0], "q3": [1]})
    b = _rows({"q1": [0, 0], "q2": [1, 0, 0], "q4": [0, 1]})
    d = S.diff(a, b, lambda r: r["y"], reps=2000)
    assert abs(d["difference"] - (4 / 6 - 2 / 7)) < 1e-12
    assert d["lo"] <= d["difference"] <= d["hi"]
    assert d["questions resampled"] == 4 and d["questions in a"] == 3 and d["questions in b"] == 3
    same = S.diff(a, a, lambda r: r["y"], reps=500)
    assert same["difference"] == same["lo"] == same["hi"] == 0 and not same["beyond the CIs"]


def test_the_nine_stay_in_mismatch():
    assert len(S.NINE) == 9
    assert all(S.cat3(c) == "MISMATCH" for c, _ in S.NINE.values())
    assert Counter(c for c, _ in S.NINE.values()) == {"MISREADING": 6, "SILENT_SWITCH": 3}


def test_carried_union_covers_the_144():
    car = S.carried_80_terminal()
    assert len(car) == 144 and Counter(v["source"] for v in car.values()) == {"PREREG-4": 140, "stage 6": 4}
