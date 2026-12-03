"""Table 6 and the retention and review results of Sect. 3.4 (Sect. 2.5 and Supplement S1.3).

Policies (primary HGB score; applied within each unit, then pooled over units with >= 300 observations):
  global top 50%, band-wise top 50% (bands 0-5, 5-10, 10-25, 25-50, >= 50 ug m-3), random 50% (one draw per unit, default_rng(0)).
Training results use LOSO scores; external results use the frozen model.
Also writes: Indian per-site global retention; review prioritisation (lowest 20% within bands; precision and recall, equal weight over units with >= 300
observations); agreement prevalence by reading band (training dataset, pooled over hours); high-concentration retention by score for Fig. 4b; and the
pooled retained-share range stated in Supplement S1.3.
Outputs: results/tables/table6_retention.csv, india_retention.csv, review_precision_recall.csv, agreement_by_reading_band.csv, figure4b_high_concentration.csv,
retained_share_range.csv
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.metrics import rel_err
from purpleair_reliability.selection import bandwise_keep, err_reduction, global_keep, random_keep, review_flags

POLICIES = ["Global top 50%", "Band-wise top 50%", "Random 50%"]
BAND_SHARE_EDGES = [(0, 3), (3, 6), (6, 10), (10, 15), (15, 25), (25, float("inf"))]
BAND_SHARE_LABELS = ["0-3", "3-6", "6-10", "10-15", "15-25", "25+"]


def masks(h, at_least_one=False):
    s, pa = h.s.values, h.PA.values
    return {"Global top 50%": global_keep(s), "Band-wise top 50%": bandwise_keep(pa, s, at_least_one), "Random 50%": random_keep(len(h))}


def retention_table(sets, at_least_one=False, with_ranges=False):
    rows, shares = [], []
    for nm, g in sets:
        acc = {}
        for u, h in g.groupby("unit"):
            h = h.reset_index(drop=True)
            if len(h) < 300:
                continue
            for pol, k in masks(h, at_least_one).items():
                a = acc.setdefault(pol, dict(n=0, kept=0, r35=0, r35k=0, y_kept=0, err_all=0.0, err_kept=0.0))
                a["n"] += len(h); a["kept"] += int(k.sum())
                a["r35"] += int((h.Ref >= cfg.HIGH_CONC).sum()); a["r35k"] += int((h.Ref[k] >= cfg.HIGH_CONC).sum())
                a["y_kept"] += int(h.y[k].sum())
                a["err_all"] += rel_err(h.PA, h.Ref).sum(); a["err_kept"] += rel_err(h.PA[k], h.Ref[k]).sum()
                shares.append(dict(dataset=nm, policy=pol, unit=u, n=len(h), kept=int(k.sum())))
        for pol in POLICIES:
            a = acc[pol]
            rows.append(dict(dataset=nm, policy=pol, retained_pct=100 * a["kept"] / a["n"], ref_ge35_retained_pct=100 * a["r35k"] / a["r35"],
                             error_reduction_pct=100 * (1 - (a["err_kept"] / a["kept"]) / (a["err_all"] / a["n"])),
                             outside_tolerance_pct=100 * (1 - a["y_kept"] / a["kept"]), n_obs=a["n"], n_ref_ge35=a["r35"], n_ref_ge35_retained=a["r35k"]))
    return pd.DataFrame(rows), pd.DataFrame(shares)


def review(sets):
    out = []
    for nm, g in sets:
        U = []
        for u, h in g.groupby("unit"):
            h = h.reset_index(drop=True)
            if len(h) < 300:
                continue
            fl = review_flags(h.PA.values, h.s.values)
            bad = h.y.values == 0
            U.append(dict(unit=u, n=len(h), n_flagged=int(fl.sum()), precision=bad[fl].mean(), prevalence=bad.mean(), recall=bad[fl].sum() / bad.sum()))
        U = pd.DataFrame(U)
        out.append(dict(dataset=nm, units=len(U), mean_recall_pct=100 * U.recall.mean(), mean_precision_pct=100 * U.precision.mean(),
                        mean_outside_tolerance_prevalence_pct=100 * U.prevalence.mean(), min_unit_recall_pct=100 * U.recall.min(), max_unit_recall_pct=100 * U.recall.max()))
    return pd.DataFrame(out)


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    L = pd.read_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz", parse_dates=["t"])
    train = L.assign(s=L.s_HGB_PA_RH, unit=L.site.astype(str))
    F = pd.read_csv(cfg.INTERMEDIATE / "frozen_scores.csv.gz", parse_dates=["t"]).assign(s=lambda d: d.s_HGB_PA_RH)
    sets = [("Training dataset", train), ("Ambient collocations", F[F.group == "ambient"]), ("Documented smoke collocations", F[F.group == "smoke_documented"])]
    T, shares = retention_table(sets)
    T.to_csv(cfg.TABLES / "table6_retention.csv", index=False)
    # pooled retained share (Supplement S1.3), with and without a one-observation minimum per band
    T1, shares1 = retention_table(sets, at_least_one=True)
    rng_rows = []
    for variant, S in [("round() only", shares), ("at least one per band", shares1)]:
        for (ds, pol), x in S.groupby(["dataset", "policy"]):
            rng_rows.append(dict(variant=variant, dataset=ds, policy=pol, retained_pct=100 * x.kept.sum() / x.n.sum()))
    pd.DataFrame(rng_rows).to_csv(cfg.TABLES / "retained_share_range.csv", index=False)
    T1.to_csv(cfg.TABLES / "table6_retention_at_least_one_per_band.csv", index=False)
    # Indian sites, global top half per site
    ind = []
    for u, h in F[F.group == "india"].groupby("unit"):
        h = h.reset_index(drop=True)
        k = global_keep(h.s.values)
        n35 = int((h.Ref >= cfg.HIGH_CONC).sum())
        ind.append(dict(site=u, n=len(h), error_reduction_pct=err_reduction(h.PA.values, h.Ref.values, k), n_ref_ge35=n35, n_ref_ge35_retained=int((h.Ref[k] >= cfg.HIGH_CONC).sum()),
                        ref_ge35_retained_pct=100 * (h.Ref[k] >= cfg.HIGH_CONC).sum() / n35))
    I = pd.DataFrame(ind); I.to_csv(cfg.TABLES / "india_retention.csv", index=False)
    R = review(sets); R.to_csv(cfg.TABLES / "review_precision_recall.csv", index=False)
    # agreement prevalence by reading band, training dataset pooled over hours
    bs = []
    for (lo, hi), lab in zip(BAND_SHARE_EDGES, BAND_SHARE_LABELS):
        h = L[(L.PA >= lo) & (L.PA < hi)]
        bs.append(dict(band=lab, hours=len(h), within_tolerance=int(h.y.sum()), pct_within_tolerance=100 * h.y.mean()))
    pd.DataFrame(bs).to_csv(cfg.TABLES / "agreement_by_reading_band.csv", index=False)
    # Fig. 4b: share of high-concentration training hours retained by global 50% retention within each site
    rows = []
    for nm, col in [("HGB, reading + RH", "s_HGB_PA_RH"), ("Logistic, reading + RH", "s_Logistic"), ("Monotone rule", "s_Monotone")]:
        n35 = k35 = 0
        for _, h in L.groupby("site"):
            h = h.reset_index(drop=True); k = global_keep(h[col].values); n35 += int((h.Ref >= cfg.HIGH_CONC).sum()); k35 += int((h.Ref[k] >= cfg.HIGH_CONC).sum())
        rows.append(dict(score=nm, n_ref_ge35=n35, retained=k35, retained_pct=100 * k35 / n35))
    k35 = n35 = 0
    for _, h in L.groupby("site"):
        h = h.reset_index(drop=True); k = random_keep(len(h)); n35 += int((h.Ref >= cfg.HIGH_CONC).sum()); k35 += int((h.Ref[k] >= cfg.HIGH_CONC).sum())
    rows.append(dict(score="Random", n_ref_ge35=n35, retained=k35, retained_pct=100 * k35 / n35))
    pd.DataFrame(rows).to_csv(cfg.TABLES / "figure4b_high_concentration.csv", index=False)
    pd.set_option("display.width", 250)
    for x in (T, I, R, pd.DataFrame(bs), pd.DataFrame(rows), pd.DataFrame(rng_rows)):
        print(x.round(3).to_string(index=False)); print()


if __name__ == "__main__":
    main()
