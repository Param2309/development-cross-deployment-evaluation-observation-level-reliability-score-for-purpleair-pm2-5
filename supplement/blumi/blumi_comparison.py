"""BLUM-i comparison (Supplement S3-S5, S7): HGB versus the published BLUM-i lookup on identical observations.

HGB scores: LOSO scores for the training sites; the model fitted on all 12 training sites (frozen) for Phoenix and the Indian sites.
BLUM-i: the published PM2.5 mean matrix, applied unchanged. Observations assigned to undefined cells are removed for both methods.
Temperature: training and India in deg C; Phoenix `Temp` in deg F converted with (T - 32) / 1.8 and averaged to clock hours (data/README.md).
The U.S. ambient and smoke records have no PurpleAir temperature field and are not part of this comparison.

Outputs (results/tables): blumi_table_s2.csv, blumi_table_s3.csv, blumi_valid_counts.csv, blumi_sensitivity_s5.csv, blumi_example_check.csv
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.blumi import BlumI, ab_screen_fails, load_examples
from purpleair_reliability.metrics import auc, paired_day_block, site_bootstrap_indices, site_ci, weighted_auc


def load_inputs():
    L = pd.read_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz", parse_dates=["t"])
    F = pd.read_csv(cfg.INTERMEDIATE / "frozen_scores.csv.gz", parse_dates=["t"])
    ph = F[F.group == "phoenix"].copy()
    ph["T"] = (ph["T"] - 32) / 1.8
    ind = F[F.group == "india"].copy()
    return L, ph, ind


def example_check(blumi):
    ex = load_examples(cfg.DATA_ROOT / cfg.BLUMI_ZIP)
    for c in ["current_temp_f", "current_humidity", "published_avg_pm25"]:
        ex[c] = pd.to_numeric(ex[c], errors="coerce")
    mine = blumi.score((ex.current_temp_f.values - 32) / 1.8, ex.current_humidity.values)
    pub = ex.published_avg_pm25.values
    both = ~np.isnan(pub) & ~np.isnan(mine)
    return pd.DataFrame([dict(example_observations=len(ex), published_undefined=int(np.isnan(pub).sum()), python_undefined=int(np.isnan(mine).sum()),
                              undefined_pattern_identical=bool((np.isnan(pub) == np.isnan(mine)).all()), defined_in_both=int(both.sum()),
                              max_abs_difference=float(np.abs(pub[both] - mine[both]).max()), undefined_cells_in_matrix=blumi.n_undefined_cells)])


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    blumi = BlumI(cfg.DATA_ROOT / cfg.BLUMI_ZIP)
    example_check(blumi).to_csv(cfg.TABLES / "blumi_example_check.csv", index=False)
    L, ph, ind = load_inputs()
    for d in (L, ph, ind):
        d["blumi"] = blumi.score(d["T"].values, d.RH.values)
    counts = [dict(dataset=n, observations=len(d), valid=int(d.blumi.notna().sum()), valid_pct=100 * d.blumi.notna().mean(), removed_pct=100 * d.blumi.isna().mean())
              for n, d in [("Training dataset", L), ("Phoenix", ph), ("India", ind)]]
    pd.DataFrame(counts).to_csv(cfg.TABLES / "blumi_valid_counts.csv", index=False)
    V, P, I = L[L.blumi.notna()].reset_index(drop=True), ph[ph.blumi.notna()].reset_index(drop=True), ind[ind.blumi.notna()].reset_index(drop=True)
    HG, BL = "s_HGB_PA_RH", "blumi"
    rows, sites = [], []
    # --- training sites: equal-weight mean over the 12 held-out sites; site bootstrap with the shared index matrix
    ids = sorted(V.site.unique())
    ah = np.array([auc(V[V.site == s].y, V[V.site == s][HG]) for s in ids]); ab = np.array([auc(V[V.site == s].y, V[V.site == s][BL]) for s in ids])
    idx = site_bootstrap_indices(len(ids))
    rows.append(dict(dataset="Training dataset, mean of 12 held-out sites", valid=len(V), hgb=ah.mean(), blumi=ab.mean(), diff=(ah - ab).mean(),
                     diff_lo=site_ci(ah - ab, idx)[0], diff_hi=site_ci(ah - ab, idx)[1], blumi_lo=site_ci(ab, idx)[0], blumi_hi=site_ci(ab, idx)[1]))
    # --- training pooled: paired calendar-day block bootstrap over the pooled training observations (1,000 resamples, seed 42).
    # Day resamples are implemented with observation weights (a day drawn k times enters with weight k), which is equivalent to concatenating the drawn days.
    day = V.t.dt.floor("D").values
    days = pd.unique(day)
    code = pd.Series(day).map({d: i for i, d in enumerate(days)}).values
    pooled = lambda s: weighted_auc(V.y.values, V[s].values, np.ones(len(V)))
    rng, bs = np.random.default_rng(cfg.SEED), []
    for _ in range(cfg.N_DAY_BOOTSTRAP):
        w = np.bincount(rng.choice(len(days), len(days)), minlength=len(days))[code]
        bs.append(weighted_auc(V.y.values, V[HG].values, w) - weighted_auc(V.y.values, V[BL].values, w))
    rows.append(dict(dataset="Training dataset, pooled", valid=len(V), hgb=pooled(HG), blumi=pooled(BL), diff=pooled(HG) - pooled(BL), diff_lo=np.percentile(bs, 2.5), diff_hi=np.percentile(bs, 97.5)))
    # --- Phoenix and India: paired calendar-day bootstrap
    def external(name, d, mean_over=None):
        a, b = auc(d.y, d[HG]), auc(d.y, d[BL])
        B = paired_day_block(d.t, d.y.values, [d[HG].values, d[BL].values])
        diff = B[:, 0] - B[:, 1]
        return dict(dataset=name, valid=len(d), hgb=a, blumi=b, diff=a - b, diff_lo=np.percentile(diff, 2.5), diff_hi=np.percentile(diff, 97.5),
                    blumi_lo=np.percentile(B[:, 1], 2.5), blumi_hi=np.percentile(B[:, 1], 97.5))
    rows.append(external("Phoenix, three sensors pooled", P))
    ci = {c: external(c, I[I.unit == c]) for c in ["Bengaluru", "Delhi", "Hamirpur"]}
    h = np.array([ci[c]["hgb"] for c in ci]); b = np.array([ci[c]["blumi"] for c in ci])
    rows.append(dict(dataset="India, mean of three sites", valid=len(I), hgb=h.mean(), blumi=b.mean(), diff=(h - b).mean()))
    rows.append(external("India, pooled", I))
    pd.DataFrame(rows).to_csv(cfg.TABLES / "blumi_table_s2.csv", index=False)
    # --- Table S3: site-level, paired calendar-day intervals
    for s in ids:
        d = V[V.site == s]
        B = paired_day_block(d.t, d.y.values, [d[HG].values, d[BL].values]); diff = B[:, 0] - B[:, 1]
        sites.append(dict(site=s, valid=len(d), hgb=auc(d.y, d[HG]), blumi=auc(d.y, d[BL]), diff=auc(d.y, d[HG]) - auc(d.y, d[BL]), diff_lo=np.percentile(diff, 2.5), diff_hi=np.percentile(diff, 97.5)))
    for c, r in ci.items():
        sites.append(dict(site=c, valid=r["valid"], hgb=r["hgb"], blumi=r["blumi"], diff=r["diff"], diff_lo=r["diff_lo"], diff_hi=r["diff_hi"]))
    pd.DataFrame(sites).to_csv(cfg.TABLES / "blumi_table_s3.csv", index=False)
    pd.set_option("display.width", 250)
    print(pd.DataFrame(counts).round(3).to_string(index=False)); print(pd.DataFrame(rows).round(4).to_string(index=False)); print(pd.DataFrame(sites).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
