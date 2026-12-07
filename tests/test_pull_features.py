"""The defined feature list and the permutation test of pull_features.py."""

import numpy as np

from evals.oversight.faithfulness import feature_search as F
from evals.oversight.faithfulness import pull_features as PF
from evals.oversight.faithfulness import pull_rho


def test_the_list():
    fs = PF.features()
    cols = [f["column"] for f in fs]
    assert len(fs) == 34 and len(set(cols)) == 34 and len({f["name"] for f in fs}) == 34
    assert PF.PULL_COL not in cols
    # every scanned feature but hint pull, plus log prompt words
    assert set(cols) == {c for c, _ in F.FEATS.values()} - {PF.PULL_COL} | {"log_pw"}
    assert cols[:7] == ["log_pw", "U_tok", "U_acc", "reas_dep", "land", "comp", "U_modal"]


def test_permutation_p_matches_pull_rho():
    rng = np.random.default_rng(3)
    x = rng.integers(0, 5, 40).astype(float)          # ties in both
    y = rng.integers(0, 3, 40).astype(float) + 0.3 * x
    r = PF.rho_test(x, y, n_perm=500)
    assert r["p, permutation"] == pull_rho._perm_p(x, y, r["rho"], n_perm=500)


def test_undefined_values_drop_out():
    x = np.arange(10.0)
    y = np.r_[np.arange(8.0), np.nan, np.nan]
    assert PF.rho_test(x, y, n_perm=50)["n"] == 8
    assert PF.rho_test(x, np.ones(10), n_perm=50)["undefined"]
