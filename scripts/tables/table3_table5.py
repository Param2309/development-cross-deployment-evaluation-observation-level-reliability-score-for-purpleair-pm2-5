"""Table 3 (retention policies) and Table 5 (within-band discrimination).

Scores: development = leave-one-site-out scores (results/intermediate/loso_scores.csv.gz); Barkjohn and India = the frozen development model.
Reading-only comparator: development LOSO reading-only HGB, or the frozen reading-only HGB.
Units are development sites, Barkjohn cities (ambient / smoke-labelled collocated) and the three Indian site records.

Table 3: per unit with >= 300 observations; retained-hour counts are summed over units (pooled over the set).
Table 5: mean over units of [AUC(score) - AUC(reading-only)] inside a reading band, 95% bootstrap CI over units (5000 resamples).
  The bootstrap draws come from ONE random stream (seed 42) consumed in the order set -> band -> comparison, as in the original analysis; the
  'score minus monotone rule' comparison is therefore computed (and its draws consumed) even though only 'score minus reading-only' is tabulated.
Output: results/tables/table3.csv, table5.csv, table5_extra_all_hours.csv
"""
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from purpleair_reliability import config as cfg
from purpleair_reliability.data import load_barkjohn_collocated, load_development, load_india
from purpleair_reliability.metrics import rel_err
from purpleair_reliability.models import fit_models

BANDS = [(0, 5), (5, 10), (10, 25), (25, 50), (50, 1e9)]
BAND_NAMES = ["0-5", "5-10", "10-25", "25-50", "50+"]
POLICIES = ["Global top 50%", "Band-wise top 50%", "Flag lowest 20%", "Random 50%"]


def policy_masks(h):
    n, s, pa = len(h), h.s.values, h.PA.values

    def top(score, idx, q=0.5):
        k = np.zeros(n, bool)
        m = int(round(q * len(idx)))
        if m:
            k[idx[np.argsort(-score[idx], kind="stable")[:m]]] = True
        return k

    allx = np.arange(n)
    out = {"Global top 50%": top(s, allx)}
    band_keep, flag = np.zeros(n, bool), np.zeros(n, bool)
    for lo, hi in BANDS:
        ix = np.where((pa >= lo) & (pa < hi))[0]
        if len(ix):
            band_keep |= top(s, ix)
            flag[ix[np.argsort(s[ix], kind="stable")[: int(round(0.2 * len(ix)))]]] = True
    out["Band-wise top 50%"], out["Flag lowest 20%"] = band_keep, ~flag
    out["Random 50%"] = top(np.random.default_rng(0).random(n), allx)
    return out


def build_sets():
    D = pd.read_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz", parse_dates=["t"])
    dev = D.assign(s=D.s_HGB_PA_RH, s_only=D.s_HGB_PA, unit=D.site.astype(str))
    train = load_development()
    M = fit_models(train)
    B = load_barkjohn_collocated()
    B["s"], B["s_only"], B["unit"] = M["HGB_PA_RH"](B), M["HGB_PA"](B), B.city
    I = load_india()
    I["s"], I["s_only"], I["unit"] = M["HGB_PA_RH"](I), M["HGB_PA"](I), I.City
    return [("Development", dev), ("Barkjohn ambient", B[~B.smoke]), ("Barkjohn smoke coll.", B[B.smoke]), ("India", I)]


def table3(sets):
    rows = []
    for nm, g in sets:
        acc = {}
        for _, h in g.groupby("unit"):
            h = h.reset_index(drop=True)
            if len(h) < 300:
                continue
            for pol, k in policy_masks(h).items():
                a = acc.setdefault(pol, dict(n=0, kept=0, r12=0, r12k=0, r35=0, r35k=0, y_kept=0, err_all=0.0, err_kept=0.0))
                a["n"] += len(h); a["kept"] += k.sum()
                a["r12"] += (h.Ref >= 12).sum(); a["r12k"] += (h.Ref[k] >= 12).sum()
                a["r35"] += (h.Ref >= 35).sum(); a["r35k"] += (h.Ref[k] >= 35).sum()
                a["y_kept"] += h.y[k].sum()
                a["err_all"] += rel_err(h.PA, h.Ref).sum(); a["err_kept"] += rel_err(h.PA[k], h.Ref[k]).sum()
        for pol in POLICIES:
            a = acc[pol]
            rows.append(dict(set=nm, policy=pol, kept_pct=100 * a["kept"] / a["n"], ref_ge35_retained_pct=100 * a["r35k"] / a["r35"],
                             ref_ge12_retained_pct=100 * a["r12k"] / a["r12"], error_cut_pct=100 * (1 - (a["err_kept"] / a["kept"]) / (a["err_all"] / a["n"])),
                             outside_tol_pct=100 * (1 - a["y_kept"] / a["kept"]), n_hours=a["n"], n_ref_ge12=a["r12"], n_ref_ge35=a["r35"]))
    return pd.DataFrame(rows)


def table5(sets):
    rng = np.random.default_rng(cfg.SEED)

    def boot(d, b=5000):
        d = np.asarray(d)
        return np.percentile([rng.choice(d, len(d)).mean() for _ in range(b)], [2.5, 97.5])

    rows = []
    for nm, g in sets:
        for (lo, hi), bn in list(zip(BANDS, BAND_NAMES)) + [((0, 1e9), "all")]:
            h = g[(g.PA >= lo) & (g.PA < hi)]
            d_read, d_rule = [], []
            for _, x in h.groupby("unit"):
                if len(x) >= (60 if bn != "all" else 100) and (x.y == 1).sum() >= 15 and (x.y == 0).sum() >= 15:
                    a = roc_auc_score(x.y, x.s)
                    d_read.append(a - roc_auc_score(x.y, x.s_only))
                    d_rule.append(a - roc_auc_score(x.y, -x.PA))
            if len(d_read) >= 3:
                for lab, d in [("score - reading-only", d_read), ("score - rule", d_rule)]:
                    lo_, hi_ = boot(d)
                    rows.append(dict(set=nm, band=bn, comparison=lab, units=len(d), mean_diff=np.mean(d), ci_lo=lo_, ci_hi=hi_, units_positive=int(np.sum(np.array(d) > 0))))
    return pd.DataFrame(rows)


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    sets = build_sets()
    t3 = table3(sets)
    t3.to_csv(cfg.TABLES / "table3.csv", index=False)
    t5 = table5(sets)
    t5.to_csv(cfg.TABLES / "table5_all_comparisons.csv", index=False)
    t5[(t5.comparison == "score - reading-only") & (t5.band != "all")].to_csv(cfg.TABLES / "table5.csv", index=False)
    pd.set_option("display.width", 250)
    print(t3.round(1).to_string(index=False))
    print(t5[t5.comparison == "score - reading-only"].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
