"""Evaluation metrics shared by all tables and figures."""
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from .config import BANDS_QC, N_DAY_BOOTSTRAP, N_SITE_BOOTSTRAP, SEED


def auc(y, s):
    y = np.asarray(y)
    return roc_auc_score(y, s) if len(set(y)) == 2 else np.nan


def rel_err(reading, reference):
    return np.abs(np.asarray(reading) - np.asarray(reference)) / np.asarray(reference)


def err_cut(reading, reference, score, keep=0.5):
    """Reduction (%) in mean relative error of the top `keep` fraction by score against all hours."""
    o = np.argsort(-np.asarray(score), kind="stable")
    k = max(1, int(round(len(o) * keep)))
    e = rel_err(reading, reference)[o]
    return 100 * (1 - e[:k].mean() / e.mean())


def eligible(g, min_n=300, min_class=30):
    n1 = int(g.y.sum())
    return len(g) >= min_n and min(n1, len(g) - n1) >= min_class


def site_bootstrap_indices(n_units=12, b=N_SITE_BOOTSTRAP, seed=SEED):
    """One shared index matrix used for every site-level interval and paired difference."""
    return np.random.default_rng(seed).integers(0, n_units, (b, n_units))


def site_ci(values, idx):
    return tuple(np.percentile(np.asarray(values)[idx].mean(1), [2.5, 97.5]))


def day_block_ci(t, y, s, b=N_DAY_BOOTSTRAP, seed=SEED):
    """95% CI of ROC-AUC by resampling whole calendar days with replacement."""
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


def flag_mask(reading, score, frac=0.2, bands=BANDS_QC):
    """Flag the lowest `frac` of scores inside each reading band."""
    flagged = np.zeros(len(reading), bool)
    for lo, hi in bands:
        ix = np.where((reading >= lo) & (reading < hi))[0]
        if len(ix):
            flagged[ix[np.argsort(score[ix], kind="stable")[: int(round(frac * len(ix)))]]] = True
    return flagged
