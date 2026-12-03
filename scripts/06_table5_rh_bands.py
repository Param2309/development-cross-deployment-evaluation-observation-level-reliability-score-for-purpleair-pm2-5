"""Table 5: within-reading-band difference in ROC-AUC between HGB (reading + RH) and reading-only HGB.

For every evaluation unit (training site or U.S. ambient city) and reading band (0-5, 5-10, 10-25, 25-50 ug m-3) a unit is eligible when it has
>= 60 observations and >= 15 in each agreement class in the band. A band is summarised when >= 3 units are eligible: equal-weight mean of the unit-level
differences with a 95% percentile bootstrap CI over units (5,000 resamples, seed 42; see build_all for the random-stream order).
Training results use LOSO scores; ambient results use the frozen model. The documented smoke records and the Indian sites have no band with >= 3 eligible
units; the whole-record RH differences quoted in Results 3.3 are written to rh_whole_record_differences.csv.
Inputs: results/intermediate/loso_scores.csv.gz, frozen_scores.csv.gz. Outputs: results/tables/table5_rh_bands.csv, table5_all_comparisons.csv, rh_whole_record_differences.csv
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.metrics import auc


BANDS_ALL = cfg.BANDS_SELECT + [(0, float("inf"))]       # 0-5, 5-10, 10-25, 25-50, 50+, and the whole record ("all")
NAMES_ALL = ["0-5", "5-10", "10-25", "25-50", "50+", "all"]


def unit_differences(h, band):
    """Unit-level AUC(primary) - AUC(reading-only) and AUC(primary) - AUC(-reading) among eligible units, in order of the unit key."""
    d_read, d_rule = [], []
    for _, x in h.groupby("unit"):
        if len(x) >= (60 if band != "all" else 100) and (x.y == 1).sum() >= 15 and (x.y == 0).sum() >= 15:
            a = auc(x.y, x.s_HGB_PA_RH)
            d_read.append(a - auc(x.y, x.s_HGB_PA))
            d_rule.append(a - auc(x.y, -x.PA))
    return d_read, d_rule


def build_all(sets):
    """All within-band comparisons. Bootstrap draws (5,000 per interval) come from ONE random stream (default_rng(42)) that is consumed in the order
    dataset -> band -> comparison ('primary minus reading-only', then 'primary minus monotone rule'), so the interval limits depend on that order.
    The rule comparison is therefore computed even though only the reading-only comparison is tabulated in the manuscript."""
    rng = np.random.default_rng(cfg.SEED)

    def boot(d, b=5000):
        d = np.asarray(d)
        return np.percentile([rng.choice(d, len(d)).mean() for _ in range(b)], [2.5, 97.5])

    rows = []
    for name, g in sets:
        for (lo, hi), bn in zip(BANDS_ALL, NAMES_ALL):
            h = g[(g.PA >= lo) & (g.PA < hi)]
            d_read, d_rule = unit_differences(h, bn)
            if len(d_read) >= 3:
                for lab, d in [("primary - reading-only", d_read), ("primary - monotone rule", d_rule)]:
                    lo_, hi_ = boot(d)
                    rows.append(dict(dataset=name, band=bn, comparison=lab, units=len(d), mean_diff=np.mean(d), ci_lo=lo_, ci_hi=hi_, units_positive=int(np.sum(np.array(d) > 0))))
    return pd.DataFrame(rows)


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    L = pd.read_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz")
    L["unit"] = L.site.astype(str)
    F = pd.read_csv(cfg.INTERMEDIATE / "frozen_scores.csv.gz")
    sets = [("Training sites", L), ("Ambient collocations", F[F.group == "ambient"]), ("Documented smoke collocations", F[F.group == "smoke_documented"]), ("Indian sites", F[F.group == "india"])]
    A = build_all(sets)
    A.to_csv(cfg.TABLES / "table5_all_comparisons.csv", index=False)
    T = A[(A.comparison == "primary - reading-only") & (~A.band.isin(["50+", "all"]))]
    T.to_csv(cfg.TABLES / "table5_rh_bands.csv", index=False)
    W = []
    for (grp, unit), g in F.groupby(["group", "unit"]):
        if grp in ("india", "smoke_documented", "smoke_nearby"):
            W.append(dict(group=grp, unit=unit, n=len(g), auc_primary=auc(g.y, g.s_HGB_PA_RH), auc_reading_only=auc(g.y, g.s_HGB_PA), diff=auc(g.y, g.s_HGB_PA_RH) - auc(g.y, g.s_HGB_PA)))
    g = F[F.group == "smoke_nearby"]
    W.append(dict(group="smoke_nearby", unit="pooled", n=len(g), auc_primary=auc(g.y, g.s_HGB_PA_RH), auc_reading_only=auc(g.y, g.s_HGB_PA), diff=auc(g.y, g.s_HGB_PA_RH) - auc(g.y, g.s_HGB_PA)))
    pd.DataFrame(W).to_csv(cfg.TABLES / "rh_whole_record_differences.csv", index=False)
    pd.set_option("display.width", 250)
    print(T.round(4).to_string(index=False)); print(pd.DataFrame(W).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
