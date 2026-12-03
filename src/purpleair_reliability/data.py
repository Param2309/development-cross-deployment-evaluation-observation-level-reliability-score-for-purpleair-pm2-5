"""Loaders for the training dataset and every external evaluation unit.

All loaders keep observations with a reference concentration >= 1 ug m-3 and attach the agreement label `y`.
Input locations are set in config.py and documented in data/README.md.
"""
import pandas as pd

from . import config as cfg
from .models import label


def training_counts():
    """Dataset-construction counts reported in Sect. 2.1.1."""
    d = pd.read_csv(cfg.DATA_ROOT / cfg.TRAINING_FILE)
    complete = d.dropna(subset=["A_B_Avg", "conc", "humidity_a", "AQSID"])
    floor = complete[complete.conc >= cfg.MIN_REFERENCE]
    final = floor.drop_duplicates(["sensor_index", "date2"])
    return dict(rows_in_file=len(d), complete_candidates=len(complete), removed_reference_below_1=len(complete) - len(floor),
                duplicate_sensor_hours_removed=len(floor) - len(final), final_observations=len(final),
                sensors=final.sensor_index.nunique(), sites=final.AQSID.nunique())


def load_training():
    """157,085 hourly sensor-hours, 12 AQS sites, 18 sensors.
    Columns: site, sensor, t, T (PurpleAir temperature, deg C), PA (CF=1 A/B mean), RH (humidity_a), Ref, A, B, y."""
    d = pd.read_csv(cfg.DATA_ROOT / cfg.TRAINING_FILE)
    d = d.dropna(subset=["A_B_Avg", "conc", "humidity_a", "AQSID"])
    d = d[d.conc >= cfg.MIN_REFERENCE].drop_duplicates(["sensor_index", "date2"])
    out = pd.DataFrame({
        "site": d.AQSID.values, "sensor": d.sensor_index.values,
        "t": pd.to_datetime(d.date2, format="mixed").values, "T": d.temp_Celsius.values,
        "PA": d.A_B_Avg.values, "RH": d.humidity_a.values, "Ref": d.conc.values,
        "A": d["pm2.5_cf_1_a"].values, "B": d["pm2.5_cf_1_b"].values,
    }).reset_index(drop=True)
    out["y"] = label(out.PA, out.Ref)
    return out


def load_phoenix():
    """Three PA-II sensors: channel-A ATM PM2.5, RH and temperature averaged to clock hours, paired with the hourly T640X reference.
    T is the PurpleAir `Temp` column as supplied (the archive's data dictionary labels it in degrees Fahrenheit)."""
    root = cfg.DATA_ROOT / cfg.PHOENIX_DIR
    ref = pd.read_csv(root / "ref-met_durango_may.csv")
    ref["t"] = pd.to_datetime(ref.Date).dt.floor("h")
    parts = []
    for sensor in ["PA01", "PA03", "PA05"]:
        p = pd.read_csv(root / f"{sensor}_durango_pm25pm10.csv")
        p["t"] = pd.to_datetime(p.datetime).dt.floor("h")
        g = p.groupby("t").agg(PA=("PM25a_ATM", "mean"), RH=("RH", "mean"), T=("Temp", "mean")).reset_index()
        g["sensor"] = sensor
        parts.append(g.merge(ref[["t", "PM25"]].rename(columns={"PM25": "Ref"}), on="t"))
    ph = pd.concat(parts).dropna(subset=["PA", "Ref"])
    ph = ph[ph.Ref >= cfg.MIN_REFERENCE].sort_values("t").reset_index(drop=True)
    ph["site"] = "Phoenix"
    ph["y"] = label(ph.PA, ph.Ref)
    return ph


def _barkjohn(path):
    d = pd.read_csv(cfg.DATA_ROOT / path)
    d["t"] = pd.to_datetime(d.hr)
    d = d.dropna(subset=["PA", "RH", "ref"])
    d = d[d.ref >= cfg.MIN_REFERENCE].rename(columns={"ref": "Ref"}).reset_index(drop=True)
    d["smoke"] = d.city.str.endswith("_S")
    d["sensor"] = d.id.astype(str)
    d["site"] = d.city
    d["y"] = label(d.PA, d.Ref)
    return d


def load_us_documented():
    """13 ambient + 5 documented smoke collocation records (suffix _S marks smoke)."""
    return _barkjohn(cfg.AMBIENT_DOCUMENTED_CSV)


def load_us_nearby():
    """13 ambient + 10 nearby-reference smoke records."""
    return _barkjohn(cfg.AMBIENT_NEARBY_CSV)


def load_india():
    """Delhi, Bengaluru and Hamirpur site-level records: PA_CF1, PA_RH, BAM reference, PurpleAir temperature (deg C)."""
    p = pd.read_csv(cfg.DATA_ROOT / cfg.INDIA_CSV, parse_dates=["Timestamp"])
    p = p.rename(columns={"PA_CF1": "PA", "PA_RH": "RH", "BAM": "Ref", "Timestamp": "t", "PA_T": "T"})
    p = p[p.Ref >= cfg.MIN_REFERENCE].copy()
    p["City"] = p.City.replace({"Bangalore": "Bengaluru"})
    p["site"] = p.City
    p["sensor"] = p.City
    p = p.reset_index(drop=True)
    p["y"] = label(p.PA, p.Ref)
    return p


def load_external_units():
    """List of dicts (name, level, group, df) for every unit evaluated with the frozen model.

    groups: phoenix, ambient, smoke_documented, smoke_nearby, india.
    levels: deployment (one row of a results table), record (a single city/site record inside a pooled group)."""
    units = [dict(name="Phoenix", level="deployment", group="phoenix", df=load_phoenix())]
    b1, b2 = load_us_documented(), load_us_nearby()
    for grp, d in [("ambient", b1[~b1.smoke]), ("smoke_documented", b1[b1.smoke]), ("smoke_nearby", b2[b2.smoke])]:
        d = d.reset_index(drop=True)
        units.append(dict(name=f"{grp} pooled", level="deployment", group=grp, df=d))
        for c, q in d.groupby("city"):
            units.append(dict(name=f"{grp}: {c}", level="record", group=grp, df=q.reset_index(drop=True)))
    ind = load_india()
    for c in ["Bengaluru", "Delhi", "Hamirpur"]:
        units.append(dict(name=f"india: {c}", level="deployment", group="india", df=ind[ind.City == c].reset_index(drop=True)))
    units.append(dict(name="india pooled", level="pooled_secondary", group="india", df=ind))
    return units
