"""§16's design with hint pull on all 16 W samples (walkthrough.icc_design(pull="full"))."""

import numpy as np
import pytest

from evals.oversight.faithfulness import walkthrough as W


@pytest.fixture(scope="module")
def designs():
    main = W.new_main()
    return main, {o: (W.icc_design(main, o), W.icc_design(main, o, pull="full")) for o in ("strict", "lenient")}


def test_only_the_pull_column_changes(designs):
    _, D = designs
    col = W.single_col("pull_other")
    for split, full in D.values():
        keep = [c for c in range(split["X"].shape[1]) if c != col]
        assert np.array_equal(split["X"][:, keep], full["X"][:, keep])
        for k in ("y", "n", "cell_q", "cell_half", "batch"):
            assert np.array_equal(split[k], full[k])
        assert not np.array_equal(split["X"][:, col], full["X"][:, col])
        assert full["correlates"][-1] == "hint pull, all 16" and split["correlates"][-1] == "hint pull, split sample"


def test_full_pull_is_h2_z_scored_over_questions(designs):
    main, D = designs
    h2 = np.array([r["H2"] for r in main])
    z = (h2 - h2.mean()) / h2.std(ddof=1)
    col = W.single_col("pull_other")
    for _, full in D.values():
        assert np.allclose(full["X"][:, col], z[full["cell_q"]])
        # the same for both of a question's cells
        for j in np.unique(full["cell_q"]):
            assert np.ptp(full["X"][full["cell_q"] == j, col]) == 0
