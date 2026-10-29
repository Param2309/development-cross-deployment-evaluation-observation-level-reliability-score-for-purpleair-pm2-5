"""Table 1 (data-derived columns): N (reference >= 1 ug m-3), prevalence of the reliable label, number of sensors/cities, period.
The descriptive columns (pairing, PurpleAir field, reference method, status) are documentation and live in provenance/PROVENANCE_LEDGER.csv.
Output: results/tables/table1.csv
"""
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.data import load_external_units


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    rows = []
    for u in load_external_units():
        if u["level"] not in ("deployment", "pooled_secondary"):
            continue
        d = u["df"]
        rows.append(dict(unit=u["name"], n=len(d), prevalence=round(d.y.mean(), 3), n_sensors=d.sensor.nunique(),
                         n_cities=d.city.nunique() if "city" in d else "", start=str(pd.to_datetime(d.t).min().date()), end=str(pd.to_datetime(d.t).max().date())))
    T = pd.DataFrame(rows)
    T.to_csv(cfg.TABLES / "table1.csv", index=False)
    print(T.to_string(index=False))


if __name__ == "__main__":
    main()
