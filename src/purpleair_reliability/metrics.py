"""Evaluation metrics and bootstrap procedures shared by all analyses."""
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from .config import N_DAY_BOOTSTRAP, N_SITE_BOOTSTRAP, SEED


def auc(y, s):
    y = np.asarray(y)
    return roc_auc_score(y, s) if len(set(y)) == 2 else np.nan


def rel_err(reading, reference):
    return np.abs(np.asarray(reading) - np.asarray(reference)) / np.asarray(reference)


def eligible(g, min_n=300, min_class=30):
    """Equal-weight eligibility: at least `min_n` observations and `min_class` in each agreement class."""
    n1 = int(g.y.sum())
    return len(g) >= min_n and min(n1, len(g) - n1) >= min_class


def site_bootstrap_indices(n_units=12, b=N_SITE_BOOTSTRAP, seed=SEED):
    """One shared index matrix of site resamples, used for every LOSO interval and paired difference."""
    return np.random.default_rng(seed).integers(0, n_units, (b, n_units))


def site_ci(values, idx):
    return tuple(np.percentile(np.asarray(values)[idx].mean(1), [2.5, 97.5]))


def day_block_ci(t, y, s, b=N_DAY_BOOTSTRAP, seed=SEED):
    """95% percentile CI of ROC-AUC, resampling whole calendar days with replacement."""
    t = pd.to_datetime(pd.Series(np.asarray(t)))
    y, s = np.asarray(y), np.asarray(s)
    day = t.dt.floor("D").values
    days = pd.unique(day)
    where = {d: np.where(day == d)[0] for d in days}
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(b):
        ii = np.concatenate([where[d] for d in rng.choice(days, len(days))])
        if len(set(y[ii])) == 2:
            out.append(roc_auc_score(y[ii], s[ii]))
    return tuple(np.percentile(out, [2.5, 97.5])) if out else (np.nan, np.nan)


def weighted_auc(y, s, w):
    """ROC-AUC with non-negative observation weights (ties in the score count one half); used for site bootstraps of pooled AUC."""
    y, s, w = np.asarray(y), np.asarray(s), np.asarray(w, float)
    _, inv = np.unique(s, return_inverse=True)
    pos = np.bincount(inv, weights=w * (y == 1))
    neg = np.bincount(inv, weights=w * (y == 0))
    below = np.cumsum(neg) - neg
    return float((pos * (below + 0.5 * neg)).sum() / (pos.sum() * neg.sum()))


def paired_day_block(t, y, scores, b=N_DAY_BOOTSTRAP, seed=SEED):
    """Calendar-day block bootstrap shared by several scores: returns an array (b, n_scores) of ROC-AUC values for the same day resamples."""
    t = pd.to_datetime(pd.Series(np.asarray(t)))
    y = np.asarray(y)
    S = [np.asarray(x) for x in scores]
    day = t.dt.floor("D").values
    days = pd.unique(day)
    where = {d: np.where(day == d)[0] for d in days}
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(b):
        ii = np.concatenate([where[d] for d in rng.choice(days, len(days))])
        if len(set(y[ii])) == 2:
            out.append([roc_auc_score(y[ii], s[ii]) for s in S])
    return np.array(out)
