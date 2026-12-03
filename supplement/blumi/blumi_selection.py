"""Observation selection with BLUM-i (Supplement S6, Table S4): the main text's 50% retention and 20% review policies applied to HGB and BLUM-i on the
same observations (those with a defined BLUM-i value). Observations tied at a selection boundary share the remaining weight equally.
Policies are applied within each unit (training site, Phoenix, Indian site) and then pooled over units.
Review: lowest-scoring 20% within the five reading bands. Outputs: results/tables/blumi_table_s4.csv
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.blumi import BlumI
from purpleair_reliability.metrics import rel_err
from purpleair_reliability.selection import band_index, tie_weights


def unit_sums(h, score):
    s = h[score].values
    e = rel_err(h.PA.values, h.Ref.values)
    out = np.zeros(len(h), bool)
    keep = tie_weights(s, np.arange(len(h)), 0.5)
    flag = np.zeros(len(h))
    for ix in band_index(h.PA.values):
        flag += tie_weights(s, ix, 0.2, lowest=True)
    bad = (h.y.values == 0)
    hi = (h.Ref.values >= cfg.HIGH_CONC)
    return dict(n=len(h), e_all=e.sum(), kept=keep.sum(), e_kept=(keep * e).sum(), hi=hi.sum(), hi_kept=(keep * hi).sum(),
                flagged=flag.sum(), flagged_bad=(flag * bad).sum(), bad=bad.sum())


def summarise(parts):
    t = {k: sum(p[k] for p in parts) for k in parts[0]}
    return dict(error_reduction_pct=100 * (1 - (t["e_kept"] / t["kept"]) / (t["e_all"] / t["n"])),
                retained_ge35_pct=(100 * t["hi_kept"] / t["hi"]) if t["hi"] else np.nan,
                precision_pct=100 * t["flagged_bad"] / t["flagged"], recall_pct=100 * t["flagged_bad"] / t["bad"])


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    blumi = BlumI(cfg.DATA_ROOT / cfg.BLUMI_ZIP)
    L = pd.read_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz")
    F = pd.read_csv(cfg.INTERMEDIATE / "frozen_scores.csv.gz")
    ph, ind = F[F.group == "phoenix"].copy(), F[F.group == "india"].copy()
    ph["T"] = (ph["T"] - 32) / 1.8
    L["unit"] = L.site.astype(str)
    sets = []
    for name, d, units in [("Training dataset, pooled", L, None), ("Phoenix", ph, None), ("Bengaluru", ind[ind.unit == "Bengaluru"], None),
                           ("Delhi", ind[ind.unit == "Delhi"], None), ("Hamirpur", ind[ind.unit == "Hamirpur"], None), ("India, pooled", ind, None)]:
        d = d.copy()
        d["blumi"] = blumi.score(d["T"].values, d.RH.values)
        d = d[d.blumi.notna()].reset_index(drop=True)
        sets.append((name, d))
    rows = []
    for name, d in sets:
        for lab, col in [("HGB", "s_HGB_PA_RH"), ("BLUM-i", "blumi")]:
            parts = [unit_sums(h.reset_index(drop=True), col) for _, h in d.groupby("unit")]
            rows.append(dict(dataset=name, score=lab, **summarise(parts)))
    T = pd.DataFrame(rows)
    T.to_csv(cfg.TABLES / "blumi_table_s4.csv", index=False)
    pd.set_option("display.width", 200)
    print(T.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
