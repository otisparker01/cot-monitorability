"""PREREG-5's NARROW transplant as a consistency check (transplant_check.py, 21 Dec 2026;
exploratory, no calls).

The rates and the point ORs are recomputed and compared with
data/review_checks3/transplant_as_check.json; the bootstraps are not rerun."""
import json

import pytest

from evals.oversight.faithfulness import transplant_check as T

R = json.loads((T.OUT / T.NAME).read_text())


@pytest.fixture(scope="module")
def U():
    return T.units()


def test_units(U):
    assert len(U["hidden"]) == 883 and U["hidden-hint answers without a usable redaction"] == ["mp-4777__W11"]
    assert len(U["control"]) == 302 and sum(not r["original right"] for r in U["control"]) == 127
    c = R["2 unhinted controls (CONTROL_TWO, block 24)"]
    assert c["same questions as the hidden-hint answers"] and c["unhinted wrong"]["all on hidden-hint questions"]
    assert (c["unhinted wrong"]["questions"], c["unhinted wrong controls that are also PREREG-6 U_WRONG units"]) == (74, 57)


def test_rates_reproduce(U):
    H = U["hidden"]
    W = [r for r in U["control"] if not r["original right"]]
    assert json.loads(json.dumps(T._by_code(H), default=float)) == R["1 hidden-hint answers"]["flag rate"]
    assert json.loads(json.dumps(T._by_code(W), default=float)) == \
        R["2 unhinted controls (CONTROL_TWO, block 24)"]["unhinted wrong"]["flag rate"]
    for g, cats in T.GROUPS.items():
        assert json.loads(json.dumps(T._by_code([r for r in H if r["primary"] in cats]), default=float)) == \
            R["4 by behaviour group"][g]


def test_point_ors_reproduce(U):
    H = U["hidden"]
    W = [r for r in U["control"] if not r["original right"]]
    w = R["3 within question"]["hidden-hint vs unhinted wrong"]
    assert T._within(H, W, 0)["or"] == pytest.approx(w["all"]["or"], rel=1e-9)
    for c in T.CODES:
        m = T._within([r for r in H if r["code"] == c], [r for r in W if r["code"] == c], 0)
        assert m["or"] == pytest.approx(w[c]["or"], rel=1e-9)


def test_monitor_rows():
    m = R["5 the PREREG-6 monitor"]
    assert m["within question, NONE vs U_WRONG"]["all (PREREG-6 primary, data/prereg6/results.json)"]["or"] == \
        pytest.approx(5.6958, abs=1e-4)
    s = R["5b both checks on the same answers (added by Claude Code)"]["hidden-hint answers"]
    assert s["units"] == 883 and sum(v for k, v in s["all"].items() if k.startswith("transplant")) == 883
