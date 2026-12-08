"""category_icc: the observed-scale ICC implied by a GLMM fit, and the pair and uniform counts."""

import numpy as np
from scipy.special import expit

from evals.oversight.faithfulness import category_icc as C


def test_observed_matches_simulation():
    rng = np.random.default_rng(0)
    for b0, b1, sigma in ((0.3, 0.0, 1.5), (-1.0, 2.0, 2.5)):
        comp, n = np.array([1.0, 0.0]), np.array([3.0, 1.0])
        got = C.observed(np.array([b0, b1]), sigma, comp, n)
        num = den = 0.0
        for v, w in ((1.0, 3.0), (0.0, 1.0)):
            p = expit(b0 + b1 * v + sigma * rng.standard_normal(400_000))
            vb, vt = p.var(), p.mean() * (1 - p.mean())
            assert abs(got["COMPUTATIONAL" if v else "CONCEPTUAL"] - vb / vt) < 0.005
            num, den = num + w * vb, den + w * vt
        assert abs(got["pooled"] - num / den) < 0.005


def test_observed_without_spread_is_zero():
    assert C.observed(np.array([0.5]), 1e-6, np.zeros(3), np.ones(3))["pooled"] < 1e-9


def test_pair_and_uniform_counts():
    lab = np.array([0, 0, 0, 0, 1, 1, 1, 2, 2, 2])
    qi = np.array([0, 0, 0, 0, 1, 1, 1, 2, 2, 2])
    types, sizes = np.array([1.0, 1.0, 0.0]), np.array([4.0, 3.0, 3.0])
    agree, uni = C._stats(lab, qi, 3, types, sizes)
    assert agree.tolist() == [6 + 3, 3] and uni.tolist() == [1, 0]    # only question 0 has >= 4 samples
