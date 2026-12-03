"""Unit tests on small synthetic inputs (no study data needed). Run: python -m pytest tests"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.blumi import ab_screen_fails
from purpleair_reliability.metrics import auc, day_block_ci, eligible, site_bootstrap_indices
from purpleair_reliability.models import abs_disagreement, hgb, label, rel_disagreement
from purpleair_reliability.selection import bandwise_keep, err_reduction, global_keep, random_keep, review_flags, top_mask


def test_label_boundary_inclusive():
    assert list(label([15.0, 15.1, 5.0, 0.0], [10.0, 10.0, 10.0, 10.0])) == [1, 0, 1, 0]


def test_label_uses_configured_tolerance():
    assert cfg.TOLERANCE == 0.5 and cfg.MIN_REFERENCE == 1.0


def test_auc_single_class_is_nan():
    assert np.isnan(auc([1, 1, 1], [0.1, 0.2, 0.3]))
    assert auc([0, 1], [0.1, 0.9]) == 1.0


def test_eligibility_thresholds():
    g = pd.DataFrame({"y": [1] * 30 + [0] * 270})
    assert eligible(g)
    assert not eligible(pd.DataFrame({"y": [1] * 29 + [0] * 271}))
    assert not eligible(pd.DataFrame({"y": [1] * 100 + [0] * 199}))


def test_site_bootstrap_matrix_is_fixed():
    a, b = site_bootstrap_indices(), site_bootstrap_indices()
    assert a.shape == (5000, 12) and (a == b).all()


def test_disagreement_definitions():
    d = pd.DataFrame({"A": [10.0], "B": [20.0]})
    assert abs_disagreement(d)[0] == 10.0
    assert abs(rel_disagreement(d)[0] - 10 / 15) < 1e-12


def test_top_half_rounding_and_stable_ties():
    s = np.array([1.0, 1.0, 1.0, 1.0, 1.0])
    k = global_keep(s)
    assert k.sum() == round(0.5 * 5) == 2 and list(np.where(k)[0]) == [0, 1]
    assert top_mask(np.array([3.0, 1.0, 2.0]), np.arange(3), 0.5, at_least_one=True).sum() == 2


def test_bandwise_keeps_half_in_each_band():
    reading = np.array([1, 2, 3, 4, 6, 7, 8, 9], float)
    score = np.array([4, 3, 2, 1, 4, 3, 2, 1], float)
    keep = bandwise_keep(reading, score)
    assert keep[:4].sum() == 2 and keep[4:].sum() == 2


def test_random_keep_is_reproducible():
    assert (random_keep(100) == random_keep(100)).all() and random_keep(100).sum() == 50


def test_review_flags_lowest_fifth_per_band():
    reading = np.full(10, 2.0)
    score = np.arange(10.0)
    assert list(np.where(review_flags(reading, score))[0]) == [0, 1]


def test_error_reduction_sign():
    ref = np.array([10.0, 10.0, 10.0, 10.0])
    rd = np.array([10.0, 11.0, 20.0, 30.0])
    keep = np.array([True, True, False, False])
    assert err_reduction(rd, ref, keep) > 0
    assert err_reduction(rd, ref, ~keep) < 0


def test_ab_screen_rule():
    assert not ab_screen_fails([10.0], [20.0])[0]      # within 15 ug m-3
    assert ab_screen_fails([10.0], [40.0])[0]
    assert not ab_screen_fails([200.0], [220.0])[0]    # within 15%
    assert ab_screen_fails([200.0], [260.0])[0]


def test_hgb_configuration_matches_manuscript():
    m = hgb()
    assert (m.max_iter, m.learning_rate, m.max_leaf_nodes, m.l2_regularization, m.random_state) == (250, 0.06, 31, 1.0, 42)


def test_day_block_ci_is_deterministic():
    rng = np.random.default_rng(1)
    t = pd.date_range("2021-01-01", periods=400, freq="h")
    y = rng.integers(0, 2, 400)
    s = y + rng.normal(0, 1, 400)
    assert day_block_ci(t, y, s) == day_block_ci(t, y, s)
