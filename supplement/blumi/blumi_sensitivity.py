"""Sensitivity of the BLUM-i comparison (Supplement S7, Table S5): grid handling, undefined cells and the published A/B screening rule.
Values are equal-weight mean ROC-AUC over units (12 held-out training sites; the three Indian sites), except Phoenix (one deployment).

Variants
  primary          observations assigned to undefined cells removed for both methods
  inside grid      additionally removes observations outside the outer edges of the grid (half a bin beyond the first/last centre)
  undefined=mean   undefined cells receive the mean BLUM-i value of the defined observations of the same unit (site)
  undefined=low    undefined cells receive a score strictly below every defined value
  undefined=high   undefined cells receive a score strictly above every defined value
  HGB on undefined HGB ROC-AUC on the observations assigned to undefined cells; units are included when they have >= 30 observations and >= 5 in each
                   agreement class (the minimum sizes are not stated in the Supplement; this rule reproduces the tabulated training value)
  A/B screen       training data only: observations failing the published A/B rule applied to the CF=1 channel A and B hourly values are removed
Output: results/tables/blumi_sensitivity_s5.csv, blumi_ab_screen_count.csv
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.blumi import BlumI, ab_screen_fails
from purpleair_reliability.metrics import auc

H = "s_HGB_PA_RH"


def eq_mean(d, col):
    v = [auc(g.y, g[col]) for _, g in d.groupby("unit") if g.y.nunique() == 2]
    return float(np.mean(v)), len(v)


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    blumi = BlumI(cfg.DATA_ROOT / cfg.BLUMI_ZIP)
    L = pd.read_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz")
    F = pd.read_csv(cfg.INTERMEDIATE / "frozen_scores.csv.gz")
    L["unit"] = L.site.astype(str)
    ph, ind = F[F.group == "phoenix"].copy(), F[F.group == "india"].copy()
    ph["T"] = (ph["T"] - 32) / 1.8
    sets = {"Training": L, "Phoenix": ph, "India": ind}
    for d in sets.values():
        d["bl"] = blumi.score(d["T"].values, d.RH.values)
    rows = []
    def add(analysis, col, fn):
        r = dict(analysis=analysis)
        for k, d in sets.items():
            if col == "ab" and k != "Training":
                r[f"{k}_HGB"] = r[f"{k}_BLUMi"] = np.nan; continue
            res = fn(d)
            r[f"{k}_HGB"], r[f"{k}_BLUMi"] = res
        rows.append(r)
    both = lambda x, c="bl": (eq_mean(x, H)[0], eq_mean(x, c)[0])
    add("Primary: defined BLUM-i cells", "", lambda d: both(d[d.bl.notna()]))
    add("Inside grid only", "", lambda d: both(d[d.bl.notna() & blumi.inside_grid(d["T"].values, d.RH.values)]))
    unit_mean = lambda d: d.groupby("unit").bl.transform(lambda x: x.fillna(x.mean()))
    add("Undefined cells assigned mean score", "", lambda d: both(d.assign(b2=unit_mean(d)), "b2"))
    add("Undefined cells assigned lowest score", "", lambda d: both(d.assign(b2=d.bl.fillna(-1.0)), "b2"))
    add("Undefined cells assigned highest score", "", lambda d: both(d.assign(b2=d.bl.fillna(2.0)), "b2"))
    def undefined_hgb(d):
        u = d[d.bl.isna()]
        v = [auc(g.y, g[H]) for _, g in u.groupby("unit") if len(g) >= 30 and min(g.y.sum(), len(g) - g.y.sum()) >= 5]
        return (float(np.mean(v)), np.nan)
    add("HGB on observations with undefined BLUM-i cells", "", undefined_hgb)
    def ab(d):
        keep = d.bl.notna() & ~ab_screen_fails(d.A.values, d.B.values)
        return both(d[keep])
    add("Training data with published A/B screen", "ab", ab)
    T = pd.DataFrame(rows)
    T.to_csv(cfg.TABLES / "blumi_sensitivity_s5.csv", index=False)
    valid = L.bl.notna()
    fails = ab_screen_fails(L.A.values, L.B.values)
    pd.DataFrame([dict(training_valid_observations=int(valid.sum()), removed_by_ab_screen=int((valid & fails).sum()), removed_pct_of_valid=100 * (valid & fails).sum() / valid.sum(),
                       removed_by_ab_screen_all_rows=int(fails.sum()), removed_pct_all_rows=100 * fails.mean())]).to_csv(cfg.TABLES / "blumi_ab_screen_count.csv", index=False)
    pd.set_option("display.width", 220)
    print(T.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
