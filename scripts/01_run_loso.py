"""Leave-one-site-out (LOSO) scoring over the 12 training sites.

Each model is refitted on 11 sites and scores the held-out site. Output:
  results/intermediate/loso_scores.csv.gz   one row per training sensor-hour with every held-out score
Scores: s_HGB_PA_RH (primary), s_HGB_PA (reading only), s_Logistic, s_Monotone, s_HGB_AB4 (reading, RH, relative and absolute A/B
disagreement), s_AB_rel (-d), s_AB_abs (-|A-B|).
"""
import numpy as np

from purpleair_reliability import config as cfg
from purpleair_reliability.data import load_training
from purpleair_reliability.models import abs_disagreement, fit_models, hgb, rel_disagreement


def main():
    cfg.INTERMEDIATE.mkdir(parents=True, exist_ok=True)
    D = load_training()
    assert len(D) == 157085 and D.site.nunique() == 12, (len(D), D.site.nunique())
    names = {"HGB_PA_RH": "s_HGB_PA_RH", "HGB_PA": "s_HGB_PA", "Logistic": "s_Logistic", "Monotone": "s_Monotone"}
    cols = list(names.values()) + ["s_HGB_AB4", "s_AB_rel", "s_AB_abs"]
    for c in cols:
        D[c] = np.nan
    for site in sorted(D.site.unique()):
        te = (D.site == site).values
        tr_df, te_df = D[~te], D[te]
        M = fit_models(tr_df)
        for key, col in names.items():
            D.loc[te, col] = M[key](te_df)
        x4 = lambda q: np.c_[q.PA, q.RH, rel_disagreement(q), abs_disagreement(q)]
        D.loc[te, "s_HGB_AB4"] = hgb().fit(x4(tr_df), tr_df.y.values).predict_proba(x4(te_df))[:, 1]
        D.loc[te, "s_AB_rel"] = -rel_disagreement(te_df).values
        D.loc[te, "s_AB_abs"] = -abs_disagreement(te_df).values
        print("held out", site, len(te_df), flush=True)
    assert not D[cols].isna().any().any()
    D.to_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz", index=False, compression=cfg.GZIP)


if __name__ == "__main__":
    main()
