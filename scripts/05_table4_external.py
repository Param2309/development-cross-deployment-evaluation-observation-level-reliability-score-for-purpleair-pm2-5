"""Table 4: frozen external performance (models fitted on the 12 training sites and applied without refitting).

Primary = HGB (reading + RH) with a day-block bootstrap 95% CI (1,000 resamples of whole calendar days, seed 42); comparators: reading-only HGB,
logistic regression (reading + RH) and the monotone concentration rule. Pooled rows use all observations of a group; equal-weight rows average the
unit-level ROC-AUC of eligible units (>= 300 observations and >= 30 in each agreement class). For India the equal-weight mean covers the three sites.
Also writes the unit-level values (city AUC range quoted in Results 3.2) and the direction of disagreement (over- and under-readings among outside-tolerance observations).
Input: results/intermediate/frozen_scores.csv.gz, loso_scores.csv.gz. Outputs: results/tables/table4_external.csv, table4_units.csv, over_under_readings.csv
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.metrics import auc, day_block_ci, eligible

MODELS = {"primary": "s_HGB_PA_RH", "reading_only": "s_HGB_PA", "logistic": "s_Logistic", "monotone": "s_Monotone"}


def score_unit(g, ci=True):
    r = dict(n=len(g), prevalence=g.y.mean(), **{f"auc_{k}": auc(g.y, g[c]) for k, c in MODELS.items()})
    r["ci_lo"], r["ci_hi"] = day_block_ci(g.t, g.y.values, g[MODELS["primary"]].values) if ci else (np.nan, np.nan)
    return r


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    F = pd.read_csv(cfg.INTERMEDIATE / "frozen_scores.csv.gz", parse_dates=["t"])
    rows, units = [], []
    def pooled(label, block, d):
        r = score_unit(d); r.update(row=label, block=block, n_units=d.unit.nunique()); rows.append(r)
    def equal_weight(label, block, d, require_eligible=True):
        us = [(u, g) for u, g in d.groupby("unit") if (eligible(g) or not require_eligible)]
        vals = [score_unit(g, ci=False) for _, g in us]
        r = {f"auc_{k}": np.mean([v[f"auc_{k}"] for v in vals]) for k in MODELS}
        r.update(n=sum(v["n"] for v in vals), n_units=len(vals), row=label, block=block); rows.append(r)
    P = lambda g: F[F.group == g]
    pooled("Phoenix (3 sensors pooled)", "Documented collocations", P("phoenix"))
    pooled("Ambient collocations, pooled (13 records)", "Documented collocations", P("ambient"))
    equal_weight("Ambient collocations, equal-weight mean", "Documented collocations", P("ambient"))
    pooled("Documented smoke collocations, pooled (5 records)", "Documented collocations", P("smoke_documented"))
    for city in ["Missoula_S", "RTP_S"]:
        pooled(f"{city.split('_')[0]} (eligible documented smoke record)", "Documented collocations", P("smoke_documented")[lambda x: x.unit == city])
    for c in ["Bengaluru", "Delhi", "Hamirpur"]:
        pooled(f"India, {c}", "Documented collocations", P("india")[lambda x: x.unit == c])
    equal_weight("India, equal-weight mean", "Documented collocations", P("india"), require_eligible=False)
    pooled("India, pooled (secondary)", "Documented collocations", P("india"))
    pooled("Nearby-reference smoke records, pooled (10 records)", "Nearby-reference smoke records", P("smoke_nearby"))
    equal_weight("Nearby-reference smoke records, equal-weight mean", "Nearby-reference smoke records", P("smoke_nearby"))
    T = pd.DataFrame(rows)[["block", "row", "n", "n_units", "prevalence", "auc_primary", "ci_lo", "ci_hi", "auc_reading_only", "auc_logistic", "auc_monotone"]]
    T.to_csv(cfg.TABLES / "table4_external.csv", index=False)
    # unit-level values (every record), with eligibility
    for (grp, unit), g in F.groupby(["group", "unit"]):
        r = score_unit(g, ci=False); r.update(group=grp, unit=unit, eligible=eligible(g), n_ge35=int((g.Ref >= cfg.HIGH_CONC).sum())); units.append(r)
    U = pd.DataFrame(units)[["group", "unit", "n", "prevalence", "eligible", "n_ge35", "auc_primary", "auc_reading_only", "auc_logistic", "auc_monotone"]]
    U.to_csv(cfg.TABLES / "table4_units.csv", index=False)
    # direction of disagreement among outside-tolerance observations
    L = pd.read_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz")
    ou = []
    for name, d in [("Training dataset", L), ("Phoenix", F[F.group == "phoenix"])]:
        bad = d[d.y == 0]
        ou.append(dict(dataset=name, outside_tolerance=len(bad), over_readings=int((bad.PA > bad.Ref).sum()), under_readings=int((bad.PA < bad.Ref).sum()),
                       pct_over=100 * (bad.PA > bad.Ref).mean(), pct_under=100 * (bad.PA < bad.Ref).mean()))
    pd.DataFrame(ou).to_csv(cfg.TABLES / "over_under_readings.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(T.round(3).to_string(index=False)); print(U.round(3).to_string(index=False)); print(pd.DataFrame(ou).round(2))


if __name__ == "__main__":
    main()
