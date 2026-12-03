"""Table 3: leave-one-site-out ROC-AUC (equal-weight mean over 12 held-out sites, site-bootstrap 95% CI) and relative-error reduction at 50% retention,
plus the paired differences quoted in Results 3.1. One shared 5000 x 12 index matrix (seed 42) is used for every interval and paired difference.
Input: results/intermediate/loso_scores.csv.gz. Outputs: results/tables/table3_site_values.csv, table3_summary.csv, table3_paired_vs_hgb.csv
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.metrics import auc, site_bootstrap_indices, site_ci
from purpleair_reliability.selection import err_reduction, global_keep

NAMES = {"HGB_PA_RH": "HGB, reading + RH", "HGB_PA": "HGB, reading", "Logistic": "Logistic, reading + RH", "Monotone": "Monotone rule",
         "AB_rel": "A/B, relative (-d)", "AB_abs": "A/B, absolute (-|A - B|)", "HGB_AB4": "HGB, reading + RH + A/B (four inputs)"}


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    D = pd.read_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz", parse_dates=["t"])
    rows = []
    for site, g in D.groupby("site"):
        r = dict(site=site, n=len(g), prevalence=g.y.mean())
        for k in NAMES:
            s = g["s_" + k].values
            r["auc_" + k] = auc(g.y, s)
            r["cut_" + k] = err_reduction(g.PA.values, g.Ref.values, global_keep(s))
        rows.append(r)
    R = pd.DataFrame(rows)
    R.to_csv(cfg.TABLES / "table3_site_values.csv", index=False)
    idx = site_bootstrap_indices(len(R))
    out, paired = [], []
    for k, nm in NAMES.items():
        a, c = R["auc_" + k].values, R["cut_" + k].values
        out.append(dict(key=k, model=nm, mean_auc=a.mean(), auc_lo=site_ci(a, idx)[0], auc_hi=site_ci(a, idx)[1], mean_cut=c.mean(),
                        cut_lo=site_ci(c, idx)[0], cut_hi=site_ci(c, idx)[1], min_site_auc=a.min(), max_site_auc=a.max(),
                        min_site_cut=c.min(), max_site_cut=c.max()))
        if k != "HGB_PA_RH":
            da, dc = R["auc_HGB_PA_RH"].values - a, R["cut_HGB_PA_RH"].values - c
            paired.append(dict(comparison=f"HGB minus {nm}", mean_auc_diff=da.mean(), auc_lo=site_ci(da, idx)[0], auc_hi=site_ci(da, idx)[1],
                               median_auc_diff=np.median(da), sites_hgb_better=int((da > 0).sum()),
                               mean_cut_diff=dc.mean(), cut_lo=site_ci(dc, idx)[0], cut_hi=site_ci(dc, idx)[1]))
    pd.DataFrame(out).to_csv(cfg.TABLES / "table3_summary.csv", index=False)
    pd.DataFrame(paired).to_csv(cfg.TABLES / "table3_paired_vs_hgb.csv", index=False)
    pd.set_option("display.width", 250)
    print(pd.DataFrame(out).round(4).to_string(index=False)); print(pd.DataFrame(paired).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
