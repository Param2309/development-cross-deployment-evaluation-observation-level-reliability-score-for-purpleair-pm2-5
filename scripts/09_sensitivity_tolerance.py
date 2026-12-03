"""Agreement-tolerance sensitivity (Sect. 2.4 and 3.2): tolerances of 25%, 30%, 50% (primary) and 75%.

For each tolerance the labels are recalculated and the primary HGB (reading + RH, same hyperparameters) is refitted: LOSO over the 12 training sites
(equal-weight mean over eligible sites), then one fit on all 12 sites applied unchanged to Phoenix, the pooled U.S. ambient collocations and the three Indian sites.
Inputs: the loaders in purpleair_reliability.data. Output: results/tables/sensitivity_tolerance.csv
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.data import load_india, load_phoenix, load_training, load_us_documented
from purpleair_reliability.metrics import auc, eligible
from purpleair_reliability.models import hgb, label

TOLERANCES = (0.25, 0.30, 0.50, 0.75)


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    D, PH, I = load_training(), load_phoenix(), load_india()
    b = load_us_documented(); AMB = b[~b.smoke].reset_index(drop=True)
    X = lambda d: d[["PA", "RH"]].values
    rows = []
    for tol in TOLERANCES:
        y = label(D.PA, D.Ref, tol)
        per = {}
        for site in sorted(D.site.unique()):
            te = (D.site == site).values
            s = hgb().fit(X(D[~te]), y[~te]).predict_proba(X(D[te]))[:, 1]
            if eligible(pd.DataFrame(dict(y=y[te]))):
                per[site] = auc(y[te], s)
        m = hgb().fit(X(D), y)
        r = dict(tolerance=tol, training_loso_equal_weight=np.mean(list(per.values())), training_sites_eligible=len(per),
                 phoenix=auc(label(PH.PA, PH.Ref, tol), m.predict_proba(X(PH))[:, 1]),
                 ambient_pooled=auc(label(AMB.PA, AMB.Ref, tol), m.predict_proba(X(AMB))[:, 1]))
        yi, si = label(I.PA, I.Ref, tol), m.predict_proba(X(I))[:, 1]
        v = []
        for c in ["Bengaluru", "Delhi", "Hamirpur"]:
            k = (I.City == c).values
            r[f"india_{c}"] = auc(yi[k], si[k]); v.append(r[f"india_{c}"])
        r["india_equal_weight"] = np.mean(v)
        rows.append(r)
        print(r, flush=True)
    pd.DataFrame(rows).to_csv(cfg.TABLES / "sensitivity_tolerance.csv", index=False)


if __name__ == "__main__":
    main()
