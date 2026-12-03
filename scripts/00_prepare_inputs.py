"""Build the analysis input tables from the downloaded source files and record the dataset-construction counts.

Reads  (below $PURPLEAIR_DATA_ROOT/raw)
  training/r0_5km_processeddata_PA_AQS_Jan2021_Aug2023_Final.csv   Mathieu-Campbell et al. (2024)
  barkjohn/Dataset_PurpleAirSmoke_Barkjohn_3_15_23.zip              Barkjohn (2023); the member Finaldataset_correcteddatasetwholding_10_26_22.csv is read in place
  india/Campmier_Manuscript_Data.xlsx                                Campmier et al. (2023a)
Writes (below $PURPLEAIR_DATA_ROOT/processed)
  us_ambient_and_documented_smoke_hourly.csv   13 ambient + 5 documented smoke collocation records
  us_ambient_and_nearby_smoke_hourly.csv       13 ambient + 10 nearby-reference smoke records
  india_hourly_long.csv                        Delhi, Bengaluru (sheet name "Bangalore") and Hamirpur
and results/tables/dataset_construction_counts.csv.

U.S. records. The source file repeats every city-sensor-hour once per correction variant (1,513,776 rows, 126,148 distinct keys).
The script first checks that RH, PA, ref and monitortype are identical across variants for every key and then keeps the first row of each key.
Record classification follows Tables 1 and 2 of Barkjohn et al. (2022) as described in Sect. 2.1.2 of the manuscript:
  ambient (13):                  Appleton, Atascadero, Cedar Rapids, Decatur, Denver, Edmond, Marysville, Missoula, Phoenix, RTP, Sarasota, Topeka, Wilmington
  documented smoke (5):          Happy Camp_S, Missoula_S, Oakley_S, Pinehurst_S, RTP_S
  nearby-reference smoke (10):   Atascadero_S, Bend_S, Boise_S, El Portal_S, Forks of S._S, Hoopa_S, Keeler_S, Oakridge_S, Oroville_S, Tulelake_S
Atascadero is a single city in the file. Observations from 2020-01-01 onward are assigned to the nearby-reference record Atascadero_S, following the
source documentation (Supplement S1.1); no Atascadero row lies between 2019-10-24 and 2020-08-01, so any split date in that interval gives the same result.
The reference floor and missing-value filters are applied by the loaders in src/purpleair_reliability/data.py, not here.
"""
import zipfile

import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.data import training_counts

KEY = ["city", "id", "hr"]
COLS = ["hr", "city", "id", "RH", "PA", "ref", "monitortype"]
AMBIENT = ["Appleton", "Atascadero", "Cedar Rapids", "Decatur", "Denver", "Edmond", "Marysville", "Missoula", "Phoenix", "RTP", "Sarasota", "Topeka", "Wilmington"]
SMOKE_DOCUMENTED = ["Happy Camp_S", "Missoula_S", "Oakley_S", "Pinehurst_S", "RTP_S"]
SMOKE_NEARBY = ["Bend_S", "Boise_S", "El Portal_S", "Forks of S._S", "Hoopa_S", "Keeler_S", "Oakridge_S", "Oroville_S", "Tulelake_S"]
ATASCADERO_SPLIT = "2020-01-01"
INDIA_RENAME = {"Index": "Timestamp", "BAM (ug/m3)": "BAM", "PA_CF1 (ug/m3)": "PA_CF1", "PA_ATM (ug/m3)": "PA_ATM", "PA_ALT (ug/m3)": "PA_ALT",
                "PA_RH (%)": "PA_RH", "PA_Temperature (°C)": "PA_T", "PA_DewPoint (°C)": "PA_DP"}
INDIA_COLS = ["Timestamp", "BAM", "PA_CF1", "PA_ATM", "PA_ALT", "PA_RH", "PA_T", "PA_DP", "City"]


def build_us_tables():
    with zipfile.ZipFile(cfg.DATA_ROOT / cfg.BARKJOHN_ZIP) as z, z.open(cfg.BARKJOHN_MEMBER) as f:
        raw = pd.read_csv(f, usecols=COLS, dtype={"hr": str}, keep_default_na=False, na_values=["NA", ""])
    g = raw.groupby(KEY, sort=False)
    for c in ["RH", "PA", "ref", "monitortype"]:
        assert int((g[c].nunique(dropna=False) > 1).sum()) == 0, f"{c} differs between correction variants"
    u = raw.drop_duplicates(KEY, keep="first").reset_index(drop=True)[COLS]
    split = (u.city == "Atascadero") & (u.hr >= ATASCADERO_SPLIT)
    assert not ((u.city == "Atascadero") & (u.hr > "2019-10-24 13:00:00") & (u.hr < "2020-08-01")).any(), "Atascadero rows inside the assumed gap"
    documented = u[u.city.isin(AMBIENT + SMOKE_DOCUMENTED) & ~split].reset_index(drop=True)
    v = u.copy()
    v.loc[split, "city"] = "Atascadero_S"
    nearby = v[v.city.isin(AMBIENT + SMOKE_NEARBY + ["Atascadero_S"])].reset_index(drop=True)
    return len(raw), len(u), documented, nearby


def build_india():
    sheets = pd.read_excel(cfg.DATA_ROOT / cfg.INDIA_XLSX, sheet_name=None)
    parts = []
    for name, d in sheets.items():
        d = d.rename(columns=INDIA_RENAME)
        d["City"] = name
        parts.append(d)
    return pd.concat(parts, ignore_index=True)[INDIA_COLS]


def main():
    out = cfg.DATA_ROOT / cfg.PROCESSED
    out.mkdir(parents=True, exist_ok=True)
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    n_raw, n_keys, documented, nearby = build_us_tables()
    documented.to_csv(cfg.DATA_ROOT / cfg.AMBIENT_DOCUMENTED_CSV, index=False)
    nearby.to_csv(cfg.DATA_ROOT / cfg.AMBIENT_NEARBY_CSV, index=False)
    india = build_india()
    india.to_csv(cfg.DATA_ROOT / cfg.INDIA_CSV, index=False)
    counts = training_counts()
    counts.update(us_source_rows=n_raw, us_distinct_city_sensor_hours=n_keys, us_documented_table_rows=len(documented), us_nearby_table_rows=len(nearby),
                  us_documented_records=documented.city.nunique(), us_nearby_records=nearby.city.nunique(), india_rows=len(india))
    for name, d in [("documented", documented), ("nearby", nearby)]:
        ok = d.dropna(subset=["PA", "RH", "ref"])
        counts[f"us_{name}_table_after_filters"] = int((ok.ref >= cfg.MIN_REFERENCE).sum())
    # additional descriptive counts quoted in Sect. 2.1 and Supplement S1/S3
    sites = pd.read_csv(cfg.DATA_ROOT / cfg.TRAINING_FILE, usecols=["AQSID"]).AQSID.astype(str).unique()
    state = lambda a: a[3:5] if a.startswith("840") else a[:2]       # AQS site code: state FIPS is the first two digits (after the "840" country prefix)
    counts["training_states"] = len({state(a) for a in sites})
    amb = documented[~documented.city.str.endswith("_S")]
    counts["us_ambient_hours_reference_above_35"] = int((amb.ref > 35).sum())
    counts["us_documented_filtered_PA_equal_zero"] = int((documented.dropna(subset=["PA", "RH", "ref"]).query("ref >= 1").PA == 0).sum())
    counts["us_rows_per_city_sensor_hour"] = n_raw // n_keys
    ph = pd.concat([pd.read_csv(cfg.DATA_ROOT / cfg.PHOENIX_DIR / f"{s}_durango_pm25pm10.csv", usecols=["Temp"]) for s in ["PA01", "PA03", "PA05"]])
    counts["phoenix_temp_min"], counts["phoenix_temp_max"] = float(ph.Temp.min()), float(ph.Temp.max())
    pd.DataFrame([dict(quantity=k, value=v) for k, v in counts.items()]).to_csv(cfg.TABLES / "dataset_construction_counts.csv", index=False)
    for k, v in counts.items():
        print(f"{k:45s} {v}")


if __name__ == "__main__":
    main()
