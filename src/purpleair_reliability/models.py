"""Labels and models. Every estimator is fitted on development-training rows only."""
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer

from .config import HGB_PARAMS, TOLERANCE


def label(reading, reference):
    """1 if the reading is within +-50% of the reference (reliable), else 0."""
    return (np.abs(np.asarray(reading) - np.asarray(reference)) / np.asarray(reference) <= TOLERANCE).astype(int)


def hgb():
    return HistGradientBoostingClassifier(**HGB_PARAMS)


def spline_logistic():
    """Additive spline-logistic baseline: cubic B-splines, six quantile knots per feature, constant extrapolation, L2 logistic (C=1)."""
    return make_pipeline(
        SplineTransformer(n_knots=6, degree=3, knots="quantile", extrapolation="constant", include_bias=False),
        LogisticRegression(C=1.0, max_iter=5000),
    )


def fit_models(train):
    """Return {name: scorer(df) -> score} fitted on `train` (columns PA, RH, Ref)."""
    y = label(train.PA, train.Ref)
    X2, X1 = train[["PA", "RH"]].values, train[["PA"]].values
    h1, h2 = hgb().fit(X1, y), hgb().fit(X2, y)
    lr = LogisticRegression(max_iter=2000).fit(X2, y)
    iso = IsotonicRegression(out_of_bounds="clip", increasing="auto").fit(train.PA, y)
    sign = 1 if roc_auc_score(y, train.PA) >= 0.5 else -1
    return {
        "HGB_PA": lambda d: h1.predict_proba(d[["PA"]].values)[:, 1],
        "HGB_PA_RH": lambda d: h2.predict_proba(d[["PA", "RH"]].values)[:, 1],
        "Logistic_PA_RH": lambda d: lr.predict_proba(d[["PA", "RH"]].values)[:, 1],
        "PA_isotonic": lambda d: iso.predict(d.PA),
        "PA_monotone": lambda d: sign * d.PA.values,
    }
