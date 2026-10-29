"""Table 4: frozen external performance. All models are fitted on the 12 development sites (157,085 hours) and applied unchanged.
Primary = HGB(reading, RH) with day-block 95% CI; comparators: reading-only HGB, logistic regression (reading, RH), monotone concentration rule
(development direction kept, score = -reading). Relative-error change at 50% retention uses one cut over the unit's hours.
Equal-weight rows are means over eligible units (>= 300 observations and >= 30 of each class); pooled rows are over all hours.
Output: results/tables/table4.csv
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.data import load_development, load_external_units
from purpleair_reliability.metrics import auc, day_block_ci, eligible, err_cut, rel_err
from purpleair_reliability.models import fit_models

ROWS = [  # (label, unit name, block)
    ("Phoenix (3 sensors pooled)", "Phoenix (3 sensors pooled)", "Documented collocations"),
    ("Barkjohn ambient, pooled (13 cities)", "Barkjohn ambient, pooled (13 cities)", "Documented collocations"),
    ("Barkjohn ambient, equal-weight mean", ("eq", "Barkjohn ambient"), "Documented collocations"),
    ("Barkjohn smoke, collocated, pooled (5 records)", "Barkjohn smoke, collocated, pooled (5 cities)", "Documented collocations"),
    ("  Missoula (eligible city)", "Barkjohn smoke, collocated: Missoula_S", "Documented collocations"),
    ("  RTP (eligible city)", "Barkjohn smoke, collocated: RTP_S", "Documented collocations"),
    ("India, Bengaluru", "India, Bengaluru", "Documented collocations"),
    ("India, Delhi", "India, Delhi", "Documented collocations"),
    ("India, Hamirpur", "India, Hamirpur", "Documented collocations"),
    ("India, equal-weight mean of 3 sites", ("eq", "India"), "Documented collocations"),
    ("India, pooled (secondary)", "India, pooled (secondary)", "Documented collocations"),
    ("Rubidoux, 4 sensors pooled (1 site)", "Rubidoux (4 sensors pooled, 1 site)", "Coordinate-matched pairs within 0-10 m"),
    ("NCORE (1 sensor)", "NCORE (1 sensor, 1 site)", "Coordinate-matched pairs within 0-10 m"),
    ("Barkjohn smoke, nearby, pooled (10 cities)", "Barkjohn smoke, nearby, pooled (10 cities)", "Nearby-reference pairs"),
    ("Barkjohn smoke, nearby, equal-weight mean", ("eq", "Barkjohn smoke, nearby"), "Nearby-reference pairs"),
]


def score_unit(g, M):
    out = {k: M[k](g) for k in ["HGB_PA_RH", "HGB_PA", "Logistic_PA_RH", "PA_monotone"]}
    r = dict(n=len(g), prevalence=g.y.mean(), auc_primary=auc(g.y, out["HGB_PA_RH"]), auc_reading_only=auc(g.y, out["HGB_PA"]),
             auc_logistic=auc(g.y, out["Logistic_PA_RH"]), auc_monotone=auc(g.y, out["PA_monotone"]))
    r["err_change_pct"] = err_cut(g.PA.values, g.Ref.values, out["HGB_PA_RH"])
    r["ci_lo"], r["ci_hi"] = day_block_ci(g.t, g.y.values, out["HGB_PA_RH"])
    return r


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    M = fit_models(load_development())
    res = {}
    for u in load_external_units():
        res[u["name"]] = (u, score_unit(u["df"], M))
    rows = []
    for label_, key, block in ROWS:
        if isinstance(key, tuple):
            members = [(u, r) for u, r in res.values() if u["level"] == "city" and u["group"] == key[1] and eligible(u["df"])] if key[1] != "India" else \
                      [(u, r) for u, r in res.values() if u["group"] == "India" and u["level"] == "deployment"]
            r = {k: np.mean([m[1][k] for m in members]) for k in ["auc_primary", "auc_reading_only", "auc_logistic", "auc_monotone"]}
            r.update(n_units=len(members), n=sum(m[1]["n"] for m in members))
        else:
            r = dict(res[key][1]); r["n_units"] = 1
        r.update(row=label_.strip(), block=block)
        rows.append(r)
    T = pd.DataFrame(rows)
    T["err_change"] = [("" if np.isnan(v) else (f"reduced {v:.1f}%" if v > 0 else f"increased {-v:.1f}%")) for v in T.err_change_pct.fillna(np.nan)]
    T = T[["block", "row", "n", "n_units", "prevalence", "auc_primary", "ci_lo", "ci_hi", "auc_reading_only", "auc_logistic", "auc_monotone", "err_change_pct", "err_change"]]
    T.to_csv(cfg.TABLES / "table4.csv", index=False)
    # supplementary values quoted in the text: sensor-level Rubidoux AUCs and unit-level Barkjohn cities
    sens = [dict(unit=n, n=r["n"], auc_primary=r["auc_primary"]) for n, (u, r) in res.items() if u["level"] == "sensor"]
    pd.DataFrame(sens).to_csv(cfg.TABLES / "table4_rubidoux_sensors.csv", index=False)
    city = [dict(unit=n, n=r["n"], eligible=eligible(u["df"]), auc_primary=r["auc_primary"], ci_lo=r["ci_lo"], ci_hi=r["ci_hi"]) for n, (u, r) in res.items() if u["level"] == "city"]
    pd.DataFrame(city).to_csv(cfg.TABLES / "table4_barkjohn_cities.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(T.round(3).to_string()); print(pd.DataFrame(sens).round(3)); print(pd.DataFrame(city).round(3))


if __name__ == "__main__":
    main()
