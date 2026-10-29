"""Table 2: LOSO ROC-AUC (site-bootstrap CI) and relative-error reduction at 50% retention, plus the paired comparisons quoted in Results.
One shared 5000 x 12 site-resample index matrix (seed 42) is used for every interval and every paired difference.
Input: results/intermediate/loso_scores.csv.gz (scripts/evaluate/run_loso.py). Output: results/tables/table2_*.csv
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.metrics import auc, err_cut, site_bootstrap_indices, site_ci

NAMES = {"HGB_PA_RH": "HGB, reading + RH", "HGB_PA": "HGB, reading", "Logistic_PA_RH": "Logistic, reading + RH",
         "Spline": "Spline-logistic, reading + RH", "PA_isotonic": "Isotonic, reading", "PA_monotone": "Monotone rule",
         "AB_rel": "A/B, relative", "AB_abs": "A/B, absolute", "HGB_AB4": "HGB, reading + RH + A/B"}


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    D = pd.read_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz", parse_dates=["t"])
    rows = []
    for site, g in D.groupby("site"):
        r = dict(site=site, n=len(g), prevalence=g.y.mean())
        for k in NAMES:
            s = g["s_" + k].values
            r["auc_" + k], r["cut_" + k] = auc(g.y, s), err_cut(g.PA.values, g.Ref.values, s)
        rows.append(r)
    R = pd.DataFrame(rows)
    R.to_csv(cfg.TABLES / "table2_site_values.csv", index=False)
    idx = site_bootstrap_indices(len(R))
    out, paired = [], []
    for k, nm in NAMES.items():
        a, c = R["auc_" + k].values, R["cut_" + k].values
        out.append(dict(key=k, model=nm, mean_auc=a.mean(), auc_lo=site_ci(a, idx)[0], auc_hi=site_ci(a, idx)[1],
                        mean_cut=c.mean(), cut_lo=site_ci(c, idx)[0], cut_hi=site_ci(c, idx)[1], min_site_auc=a.min(), max_site_auc=a.max()))
        if k != "HGB_PA_RH":
            da, dc = R["auc_HGB_PA_RH"].values - a, R["cut_HGB_PA_RH"].values - c
            paired.append(dict(comparison=f"HGB minus {nm}", mean_auc_diff=da.mean(), auc_lo=site_ci(da, idx)[0], auc_hi=site_ci(da, idx)[1],
                               median_auc_diff=np.median(da), sites_hgb_better=int((da > 0).sum()),
                               mean_cut_diff=dc.mean(), cut_lo=site_ci(dc, idx)[0], cut_hi=site_ci(dc, idx)[1], sites_hgb_better_cut=int((dc > 0).sum())))
    pd.DataFrame(out).to_csv(cfg.TABLES / "table2_summary.csv", index=False)
    pd.DataFrame(paired).to_csv(cfg.TABLES / "table2_paired_vs_hgb.csv", index=False)
    pd.set_option("display.width", 250)
    print(pd.DataFrame(out).round(4).to_string())
    print(pd.DataFrame(paired).round(4).to_string())


if __name__ == "__main__":
    main()
