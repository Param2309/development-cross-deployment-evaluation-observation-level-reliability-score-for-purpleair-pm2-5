"""Numerical claims quoted in the Abstract/Results that are not table cells.
 - development corpus descriptors
 - QC-flag diagnostic (lowest 20% of scores inside five reading bands, units with >= 300 observations): precision, recall, precision lift
 - fixed-threshold analysis (pooled median of development LOSO scores applied unchanged)
 - Rubidoux/NCORE text values (average precision, retained share of reference >= 35)
 - Barkjohn nearby-city range
Precision lift is reported in the three conventions that appear in the analysis: mean of unit lifts (the manuscript value),
ratio of mean precision to mean prevalence, and hours-pooled.
Output: results/tables/key_claims.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from purpleair_reliability import config as cfg
from purpleair_reliability.data import load_coordinate_pairs, load_development
from purpleair_reliability.metrics import auc, flag_mask, rel_err
from purpleair_reliability.models import fit_models

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tables"))
from table3_table5 import build_sets  # noqa: E402


def qc_unit(h):
    h = h.reset_index(drop=True)
    fl = flag_mask(h.PA.values, h.s.values)
    bad = h.y.values == 0
    return dict(n=len(h), n_flagged=int(fl.sum()), precision=bad[fl].mean(), prevalence=bad.mean(), recall=bad[fl].sum() / bad.sum(),
                lift=bad[fl].mean() / bad.mean(), n_bad_flagged=int(bad[fl].sum()), n_bad=int(bad.sum()))


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    out = []
    add = lambda cid, q, v: out.append(dict(claim=cid, quantity=q, value=v))
    dev = load_development()
    add("corpus", "development rows", len(dev)); add("corpus", "development sensors", dev.sensor.nunique()); add("corpus", "development sites", dev.site.nunique())
    sets = {nm: g for nm, g in build_sets()}
    for nm in ["Development", "Barkjohn ambient", "Barkjohn smoke coll."]:
        g = sets[nm]
        U = pd.DataFrame([dict(unit=u, **qc_unit(h)) for u, h in g.groupby("unit") if len(h) >= 300])
        add(f"qc/{nm}", "units", len(U))
        add(f"qc/{nm}", "mean recall (equal weight, %)", 100 * U.recall.mean())
        add(f"qc/{nm}", "mean precision (%)", 100 * U.precision.mean())
        add(f"qc/{nm}", "mean failure prevalence (%)", 100 * U.prevalence.mean())
        add(f"qc/{nm}", "mean of unit precision lifts", U.lift.mean())
        add(f"qc/{nm}", "ratio of mean precision to mean prevalence", U.precision.mean() / U.prevalence.mean())
        add(f"qc/{nm}", "hours-pooled lift", (U.n_bad_flagged.sum() / U.n_flagged.sum()) / (U.n_bad.sum() / U.n.sum()))
        U.to_csv(cfg.TABLES / f"qc_flag_units_{nm.split()[0].lower()}_{nm.split()[-1].lower().strip('.')}.csv", index=False)
    # fixed threshold: pooled median of development LOSO scores, unchanged on every unit with >= 30 kept, >= 30 not kept, >= 1 within-tolerance hour
    thr = float(sets["Development"].s.median())
    add("fixed_threshold", "pooled median of development LOSO scores", thr)
    for nm in ["Development", "Barkjohn ambient", "Barkjohn smoke coll."]:
        rows = []
        for u, h in sets[nm].groupby("unit"):
            keep = h.s >= thr
            if keep.sum() >= 30 and (~keep).sum() >= 30 and h.y.sum() >= 1:
                rows.append(dict(unit=u, kept=keep.mean(), kept_within=h.y[keep].mean(), base=h.y.mean()))
        R = pd.DataFrame(rows)
        add(f"fixed_threshold/{nm}", "units", len(R)); add(f"fixed_threshold/{nm}", "kept share median (%)", 100 * R.kept.median())
        add(f"fixed_threshold/{nm}", "kept share min (%)", 100 * R.kept.min()); add(f"fixed_threshold/{nm}", "kept share max (%)", 100 * R.kept.max())
        add(f"fixed_threshold/{nm}", "mean share of kept hours within tolerance (%)", 100 * R.kept_within.mean()); add(f"fixed_threshold/{nm}", "mean base rate (%)", 100 * R.base.mean())
    # variant used for the development row of the original analysis: threshold = median of the OTHER sites' held-out scores, applied to each held-out site
    D_ = sets["Development"]
    rows = []
    for u, h in D_.groupby("unit"):
        t = D_.s[D_.unit != u].median(); keep = h.s >= t
        rows.append(dict(unit=u, kept=keep.mean(), kept_within=h.y[keep].mean(), base=h.y.mean()))
    R = pd.DataFrame(rows)
    nm = "fixed_threshold_leave_site_out/Development"
    add(nm, "units", len(R)); add(nm, "kept share median (%)", 100 * R.kept.median()); add(nm, "kept share min (%)", 100 * R.kept.min()); add(nm, "kept share max (%)", 100 * R.kept.max())
    add(nm, "mean share of kept hours within tolerance (%)", 100 * R.kept_within.mean()); add(nm, "mean base rate (%)", 100 * R.base.mean())
    # coordinate-matched pairs
    M = fit_models(dev)
    rub, ncore = load_coordinate_pairs()
    for nm, d in [("Rubidoux", rub), ("NCORE", ncore)]:
        s = M["HGB_PA_RH"](d)
        o = np.argsort(-s); k = int(round(len(d) / 2)); kept = np.zeros(len(d), bool); kept[o[:k]] = True
        add(f"pairs/{nm}", "average precision", average_precision_score(d.y, s))
        add(f"pairs/{nm}", "hours with reference >= 35", int((d.Ref >= 35).sum()))
        add(f"pairs/{nm}", "share of reference >= 35 retained at top-half (%)", 100 * kept[(d.Ref >= 35).values].mean() if (d.Ref >= 35).any() else np.nan)
    pd.DataFrame(out).to_csv(cfg.TABLES / "key_claims.csv", index=False)
    pd.set_option("display.width", 200, "display.max_rows", 200)
    print(pd.DataFrame(out).round(4).to_string(index=False))


if __name__ == "__main__":
    main()
