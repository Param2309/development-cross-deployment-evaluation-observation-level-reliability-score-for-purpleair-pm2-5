"""Retention (global and band-wise), random-selection and review policies (Sect. 2.5, Supplement S1.3).

Policies are applied within one evaluation unit (a held-out site, city or deployment) and the results are then pooled.
Selection counts use Python's round() on the unit (or band) size; ties at a boundary are resolved by row order (stable sort).
"""
import numpy as np

from .config import BANDS_SELECT
from .metrics import rel_err


def top_mask(score, idx, frac=0.5, at_least_one=False):
    """Boolean mask over len(score) that keeps the `frac` highest scores among positions `idx`."""
    keep = np.zeros(len(score), bool)
    m = int(round(frac * len(idx)))
    if at_least_one and len(idx):
        m = max(1, m)
    if m:
        keep[idx[np.argsort(-score[idx], kind="stable")[:m]]] = True
    return keep


def band_index(reading, bands=BANDS_SELECT):
    return [np.where((reading >= lo) & (reading < hi))[0] for lo, hi in bands]


def global_keep(score):
    return top_mask(score, np.arange(len(score)))


def bandwise_keep(reading, score, at_least_one=False):
    keep = np.zeros(len(score), bool)
    for ix in band_index(reading):
        if len(ix):
            keep |= top_mask(score, ix, at_least_one=at_least_one)
    return keep


def random_keep(n, seed=0):
    """One draw per unit: the observations with the highest uniform random values (NumPy default_rng(seed)) are retained."""
    return top_mask(np.random.default_rng(seed).random(n), np.arange(n))


def review_flags(reading, score, frac=0.2):
    """Flag the lowest-scoring `frac` of each reading band (ascending sort, ties by row order)."""
    flagged = np.zeros(len(score), bool)
    for ix in band_index(reading):
        if len(ix):
            flagged[ix[np.argsort(score[ix], kind="stable")[: int(round(frac * len(ix)))]]] = True
    return flagged


def err_reduction(reading, reference, keep):
    """Percentage reduction in mean relative error of the retained set against the full set."""
    e = rel_err(reading, reference)
    return 100 * (1 - e[keep].mean() / e.mean())


def tie_weights(score, idx, frac, lowest=False):
    """Retention weights for the `frac` highest (or lowest) scores among positions `idx`, with observations tied at the boundary sharing the
    remaining weight equally (the expected result of random tie-breaking). Used only for the BLUM-i comparison (Supplement S6)."""
    w = np.zeros(len(score))
    if len(idx) == 0:
        return w
    s = np.asarray(score, float)[idx]
    s = s if lowest else -s                      # smaller is selected first
    k = int(round(frac * len(idx)))
    if k == 0:
        return w
    cut = np.sort(s)[k - 1]
    below, tied = s < cut, s == cut
    ww = np.zeros(len(idx))
    ww[below] = 1.0
    ww[tied] = (k - below.sum()) / tied.sum()
    w[idx] = ww
    return w
