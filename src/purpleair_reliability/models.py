"""Agreement label and the models compared in the manuscript. Every estimator is fitted on training rows only."""
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from .config import HGB_PARAMS, TOLERANCE


def label(reading, reference, tolerance=TOLERANCE):
    """1 if |reading - reference| / reference <= tolerance (agreement), else 0."""
    return (np.abs(np.asarray(reading) - np.asarray(reference)) / np.asarray(reference) <= tolerance).astype(int)


def hgb(**overrides):
    """Primary HGB configuration; keyword arguments override it (used only by the Optuna sensitivity analysis)."""
    return HistGradientBoostingClassifier(**{**HGB_PARAMS, **overrides})


def rel_disagreement(d):
    """Relative A/B disagreement |A - B| / ((A + B) / 2)."""
    return np.abs(d.A - d.B) / ((d.A + d.B) / 2)


def abs_disagreement(d):
    return np.abs(d.A - d.B)


def fit_models(train, tolerance=TOLERANCE):
    """Fit the comparison models on `train` (columns PA, RH, Ref) and return {name: scorer(df) -> ranking score}.

    HGB_PA_RH   primary model, reading + RH
    HGB_PA      reading-only HGB (same configuration)
    Logistic    logistic regression on reading + RH (C=1, lbfgs, max_iter=2000)
    Monotone    +reading if its training ROC-AUC >= 0.5, otherwise -reading
    """
    y = label(train.PA, train.Ref, tolerance)
    X2, X1 = train[["PA", "RH"]].values, train[["PA"]].values
    h2, h1 = hgb().fit(X2, y), hgb().fit(X1, y)
    lr = LogisticRegression(C=1.0, solver="lbfgs", max_iter=2000).fit(X2, y)
    sign = 1 if roc_auc_score(y, train.PA) >= 0.5 else -1
    return {
        "HGB_PA_RH": lambda d: h2.predict_proba(d[["PA", "RH"]].values)[:, 1],
        "HGB_PA": lambda d: h1.predict_proba(d[["PA"]].values)[:, 1],
        "Logistic": lambda d: lr.predict_proba(d[["PA", "RH"]].values)[:, 1],
        "Monotone": lambda d: sign * d.PA.values,
    }
