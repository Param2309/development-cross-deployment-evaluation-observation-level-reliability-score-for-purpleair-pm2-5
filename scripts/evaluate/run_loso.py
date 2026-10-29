"""Leave-one-site-out (LOSO) scoring over the 12 development sites.

Every model is refitted on the 11 training sites and scores the held-out site. Writes
  results/intermediate/loso_scores.csv.gz   one row per development sensor-hour with all held-out scores
  results/intermediate/frozen_scores.csv.gz  not written here (the frozen model is refitted by the scripts that need it)
Usage: python scripts/evaluate/run_loso.py
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.data import load_development
from purpleair_reliability.models import fit_models, hgb, spline_logistic

F2 = ["PA", "RH"]


def rel_disagreement(q):
    return np.abs(q.A - q.B) / ((q.A + q.B) / 2)


def abs_disagreement(q):
    return np.abs(q.A - q.B)


def main():
    cfg.INTERMEDIATE.mkdir(parents=True, exist_ok=True)
    D = load_development()
    assert len(D) == 157085 and D.site.nunique() == 12, (len(D), D.site.nunique())
    cols = ["s_HGB_PA_RH", "s_HGB_PA", "s_Logistic_PA_RH", "s_PA_isotonic", "s_PA_monotone", "s_Spline", "s_HGB_AB4", "s_AB_rel", "s_AB_abs"]
    for c in cols:
        D[c] = np.nan
    for site in sorted(D.site.unique()):
        te = (D.site == site).values
        tr_df, te_df = D[~te], D[te]
        M = fit_models(tr_df)
        for key, name in [("HGB_PA_RH", "s_HGB_PA_RH"), ("HGB_PA", "s_HGB_PA"), ("Logistic_PA_RH", "s_Logistic_PA_RH"), ("PA_isotonic", "s_PA_isotonic"), ("PA_monotone", "s_PA_monotone")]:
            D.loc[te, name] = M[key](te_df)
        D.loc[te, "s_Spline"] = spline_logistic().fit(tr_df[F2].values, tr_df.y.values).predict_proba(te_df[F2].values)[:, 1]
        x4_tr = np.c_[tr_df.PA, tr_df.RH, rel_disagreement(tr_df), abs_disagreement(tr_df)]
        x4_te = np.c_[te_df.PA, te_df.RH, rel_disagreement(te_df), abs_disagreement(te_df)]
        D.loc[te, "s_HGB_AB4"] = hgb().fit(x4_tr, tr_df.y.values).predict_proba(x4_te)[:, 1]
        D.loc[te, "s_AB_rel"] = -rel_disagreement(te_df).values
        D.loc[te, "s_AB_abs"] = -abs_disagreement(te_df).values
        print("held out", site, len(te_df), flush=True)
    assert not D[cols].isna().any().any()
    D.to_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz", index=False, compression=cfg.GZIP)


if __name__ == "__main__":
    main()
