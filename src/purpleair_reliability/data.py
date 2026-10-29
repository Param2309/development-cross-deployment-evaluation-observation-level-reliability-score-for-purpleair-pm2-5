"""Loaders for the development corpus and every external evaluation unit.

All loaders keep observations with a reference >= 1 ug m-3 and attach the label `y`.
Expected layout below PURPLEAIR_DATA_ROOT is documented in data/README.md.
"""
import numpy as np
import pandas as pd

from . import config as cfg
from .models import label


def load_development():
    """157,085 hourly sensor-hours, 12 AQS sites. Columns: site, sensor, t, T, PA (A/B mean), RH (onboard), Ref, A, B, y."""
    d = pd.read_csv(cfg.DATA_ROOT / cfg.DEV_FILE)
    d = d.dropna(subset=["A_B_Avg", "conc", "humidity_a", "AQSID"])
    d = d[d.conc >= cfg.MIN_REFERENCE].drop_duplicates(["sensor_index", "date2"])  # 12 duplicate sensor-hours removed
    out = pd.DataFrame({
        "site": d.AQSID.values, "sensor": d.sensor_index.values,
        "t": pd.to_datetime(d.date2, format="mixed").values, "T": d.temp_Celsius.values,
        "PA": d.A_B_Avg.values, "RH": d.humidity_a.values, "Ref": d.conc.values,
        "A": d["pm2.5_cf_1_a"].values, "B": d["pm2.5_cf_1_b"].values,
    }).reset_index(drop=True)
    out["y"] = label(out.PA, out.Ref)
    return out


def load_phoenix():
    """Three PA-II sensors, channel-A ATM PM2.5 and RH averaged to clock hours, paired with the hourly T640x reference."""
    root = cfg.DATA_ROOT / cfg.PHOENIX_DIR
    ref = pd.read_csv(root / "ref-met_durango_may.csv")
    ref["t"] = pd.to_datetime(ref.Date).dt.floor("h")
    parts = []
    for sensor in ["PA01", "PA03", "PA05"]:
        p = pd.read_csv(root / f"{sensor}_durango_pm25pm10.csv")
        p["t"] = pd.to_datetime(p.datetime).dt.floor("h")
        g = p.groupby("t").agg(PA=("PM25a_ATM", "mean"), RH=("RH", "mean")).reset_index()
        g["sensor"] = sensor
        parts.append(g.merge(ref[["t", "PM25"]].rename(columns={"PM25": "Ref"}), on="t"))
    ph = pd.concat(parts).dropna(subset=["PA", "Ref"])
    ph = ph[ph.Ref >= cfg.MIN_REFERENCE].sort_values("t").reset_index(drop=True)
    ph["site"] = "Phoenix Durango"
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


def load_barkjohn_collocated():
    return _barkjohn(cfg.BARKJOHN_COLLOCATED)


def load_barkjohn_nearby():
    return _barkjohn(cfg.BARKJOHN_NEARBY)


def load_india():
    """Three site-level records (Delhi, Bengaluru, Hamirpur); PA_CF1 and PA_RH, BAM reference."""
    p = pd.read_csv(cfg.DATA_ROOT / cfg.INDIA_FILE, parse_dates=["Timestamp"])
    p = p.rename(columns={"PA_CF1": "PA", "PA_RH": "RH", "BAM": "Ref", "Timestamp": "t"})
    p = p[p.Ref >= cfg.MIN_REFERENCE].copy()
    p["City"] = p.City.replace({"Bangalore": "Bengaluru"})
    p["site"] = p.City
    p["sensor"] = p.City + " (site-level multi-unit average)"
    p = p.reset_index(drop=True)
    p["y"] = label(p.PA, p.Ref)
    return p


def load_coordinate_pairs():
    """Rubidoux (AQS 06-065-8001-3, 2025) and NCORE (06-027-0002-1, 2020) coordinate-matched pairs within 10 m."""
    root = cfg.DATA_ROOT / cfg.COORDINATE_PAIR_DIR
    out = {}
    for tag, paired, cand in [("LA2025", "paired_la2025.csv", "candidates_la2025.csv"), ("W2020", "paired_w2020.csv", "candidates_w2020.csv")]:
        d = pd.read_csv(root / paired)
        c = pd.read_csv(root / cand)[["sensor_index", "monitor_id", "dist_m", "name"]]
        d = d.merge(c, left_on=["sensor_id", "monitor_id"], right_on=["sensor_index", "monitor_id"], how="left")
        d["t"] = pd.to_datetime(d.time_utc).dt.tz_localize(None)
        d = d.rename(columns={"ref": "Ref"}).dropna(subset=["PA", "RH", "Ref"])
        d = d[d.Ref >= cfg.MIN_REFERENCE].copy()
        d["sensor"] = d.sensor_id.astype(str)
        out[tag] = d
    rub = out["LA2025"][(out["LA2025"].monitor_id == "06-065-8001-3") & (out["LA2025"].dist_m <= 10)].copy()
    ncore = out["W2020"][(out["W2020"].monitor_id == "06-027-0002-1") & (out["W2020"].dist_m <= 10)].copy()
    assert len(rub) == 1124 and rub.sensor.nunique() == 4 and len(ncore) == 453, "unexpected coordinate-pair counts"
    rub["site"], ncore["site"] = "Rubidoux", "NCORE"
    for d in (rub, ncore):
        d["y"] = label(d.PA, d.Ref)
    return rub.reset_index(drop=True), ncore.reset_index(drop=True)


def load_external_units():
    """List of dicts (name, level, group, df) for every unit evaluated with the frozen model."""
    units = []
    ph = load_phoenix()
    units.append(dict(name="Phoenix (3 sensors pooled)", level="deployment", group="Phoenix", df=ph))
    b1, b2 = load_barkjohn_collocated(), load_barkjohn_nearby()
    for nm, d in [("Barkjohn ambient", b1[~b1.smoke]), ("Barkjohn smoke, collocated", b1[b1.smoke]), ("Barkjohn smoke, nearby", b2[b2.smoke])]:
        d = d.reset_index(drop=True)
        units.append(dict(name=f"{nm}, pooled ({d.city.nunique()} cities)", level="deployment", group=nm, df=d))
        for c, q in d.groupby("city"):
            units.append(dict(name=f"{nm}: {c}", level="city", group=nm, df=q.reset_index(drop=True)))
    ind = load_india()
    for c in ["Bengaluru", "Delhi", "Hamirpur"]:
        units.append(dict(name=f"India, {c}", level="deployment", group="India", df=ind[ind.City == c].reset_index(drop=True)))
    units.append(dict(name="India, pooled (secondary)", level="pooled_secondary", group="India", df=ind))
    rub, ncore = load_coordinate_pairs()
    units.append(dict(name="Rubidoux (4 sensors pooled, 1 site)", level="deployment", group="Rubidoux", df=rub))
    for s, q in rub.groupby("sensor"):
        units.append(dict(name=f"Rubidoux PA{s} ({int(q.dist_m.iloc[0])} m)", level="sensor", group="Rubidoux", df=q.reset_index(drop=True)))
    units.append(dict(name="NCORE (1 sensor, 1 site)", level="deployment", group="NCORE", df=ncore))
    return units
