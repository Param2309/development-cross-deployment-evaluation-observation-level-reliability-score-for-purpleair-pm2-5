"""Reference-floor sensitivity (Sect. 2.4 and 3.1): minimum reference concentration of 1 (primary), 3 and 5 ug m-3.

ROC-AUC: the floor is applied to the training and held-out observations and the HGB (reading + RH) is refitted within every LOSO fold.
Relative-error reduction: the original LOSO scores (floor 1) are evaluated on the restricted held-out records, without refitting.
Both are equal-weight means over the 12 held-out sites. For completeness the ROC-AUC of the original scores on the restricted records is also reported.
Input: results/intermediate/loso_scores.csv.gz. Output: results/tables/sensitivity_reference_floor.csv
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.metrics import auc, eligible
from purpleair_reliability.models import hgb
from purpleair_reliability.selection import err_reduction, global_keep


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    L = pd.read_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz")
    rows = []
    for floor in (1, 3, 5):
        d = L[L.Ref >= floor].reset_index(drop=True)
        d["s_refit"] = np.nan
        for site in sorted(d.site.unique()):
            te = (d.site == site).values
            d.loc[te, "s_refit"] = hgb().fit(d.loc[~te, ["PA", "RH"]].values, d.y[~te]).predict_proba(d.loc[te, ["PA", "RH"]].values)[:, 1]
        per = lambda f: np.mean([f(g) for _, g in d.groupby("site")])
        rows.append(dict(reference_floor=floor, n=len(d), sites=d.site.nunique(), eligible_sites=sum(eligible(g) for _, g in d.groupby("site")),
                         auc_refit_training_and_heldout_restricted=per(lambda g: auc(g.y, g.s_refit)),
                         error_reduction_refit_pct=per(lambda g: err_reduction(g.PA.values, g.Ref.values, global_keep(g.s_refit.values))),
                         auc_original_scores_restricted_evaluation_only=per(lambda g: auc(g.y, g.s_HGB_PA_RH)),
                         error_reduction_original_scores_pct=per(lambda g: err_reduction(g.PA.values, g.Ref.values, global_keep(g.s_HGB_PA_RH.values)))))
    T = pd.DataFrame(rows)
    T.to_csv(cfg.TABLES / "sensitivity_reference_floor.csv", index=False)
    print(T.round(4).T.to_string())


if __name__ == "__main__":
    main()
