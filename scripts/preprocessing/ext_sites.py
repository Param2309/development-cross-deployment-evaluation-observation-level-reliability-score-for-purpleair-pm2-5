"""
External smoke-site builder: EPA monitors + nearby PurpleAir sensors -> paired hourly csv.

Steps (run one at a time):
  python ext_sites.py discover --year 2020 --start 2020-09-07 --end 2020-09-25 --states 06 41 53 --tag w2020
  python ext_sites.py pull     --tag w2020            # after reviewing candidates_w2020.csv
  python ext_sites.py pair     --tag w2020

Set the PurpleAir read key as an environment variable (never commit it):
  Windows PowerShell:  $env:PURPLEAIR_KEY="your-read-key"
  Mac/Linux:           export PURPLEAIR_KEY=your-read-key

Needs: pip install pandas requests numpy
EPA files are public yearly downloads (no key): https://aqs.epa.gov/aqsweb/airdata/hourly_88101_YEAR.zip
"""
import argparse, os, sys, time, io, math, zipfile
import numpy as np
import pandas as pd
import requests

PA = "https://api.purpleair.com/v1"
SMOKY = 35.4  # same EPA Moderate upper bound used in the paper


def key():
    k = os.environ.get("PURPLEAIR_KEY")
    if not k:
        sys.exit("PURPLEAIR_KEY not set")
    return {"X-API-Key": k}


def pa_get(path, params, retries=3):
    for i in range(retries):
        r = requests.get(PA + path, headers=key(), params=params, timeout=120)
        if r.status_code == 429:
            time.sleep(10 * (i + 1)); continue
        return r
    return r


def haversine(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def load_epa(year, states, start, end):
    fn = f"hourly_88101_{year}.zip"
    if not os.path.exists(fn):
        url = f"https://aqs.epa.gov/aqsweb/airdata/{fn}"
        print("downloading", url)
        with requests.get(url, stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(fn, "wb") as f:
                for ch in r.iter_content(1 << 20):
                    f.write(ch)
    with zipfile.ZipFile(fn) as z:
        df = pd.read_csv(z.open(z.namelist()[0]), dtype={"State Code": str, "County Code": str, "Site Num": str},
                         usecols=["State Code", "County Code", "Site Num", "POC", "Latitude", "Longitude",
                                  "Date GMT", "Time GMT", "Sample Measurement", "Units of Measure"])
    df = df[df["State Code"].isin(states)] if states else df
    df["time_utc"] = pd.to_datetime(df["Date GMT"] + " " + df["Time GMT"], utc=True)
    df = df[(df.time_utc >= pd.Timestamp(start, tz="UTC")) & (df.time_utc < pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1))]
    df["monitor_id"] = df["State Code"] + "-" + df["County Code"] + "-" + df["Site Num"] + "-" + df["POC"].astype(str)
    df = df.rename(columns={"Sample Measurement": "ref", "Latitude": "lat", "Longitude": "lon"})
    return df[["monitor_id", "lat", "lon", "time_utc", "ref"]]


def cmd_discover(a):
    epa = load_epa(a.year, a.states, a.start, a.end)
    epa = epa[epa.ref >= 0]
    g = epa.groupby("monitor_id").agg(lat=("lat", "first"), lon=("lon", "first"), n_hours=("ref", "size"),
                                      n_smoky=("ref", lambda s: int((s > SMOKY).sum())), max_ref=("ref", "max")).reset_index()
    g = g[g.n_smoky >= a.min_smoky].sort_values("n_smoky", ascending=False).head(a.max_monitors)
    print(f"{len(g)} EPA monitors with >= {a.min_smoky} smoky hours")
    t0, t1 = int(pd.Timestamp(a.start, tz="UTC").timestamp()), int(pd.Timestamp(a.end, tz="UTC").timestamp())
    rows = []
    for _, m in g.iterrows():
        dlat = a.radius / 111320.0
        dlon = a.radius / (111320.0 * math.cos(math.radians(m.lat)))
        p = {"fields": "name,latitude,longitude,date_created,last_seen,location_type", "location_type": 0,
             "max_age": 0, "nwlng": m.lon - dlon, "nwlat": m.lat + dlat, "selng": m.lon + dlon, "selat": m.lat - dlat}
        r = pa_get("/sensors", p)
        if r.status_code != 200:
            print("sensors error", r.status_code, r.text[:200]); continue
        j = r.json()
        for d in j.get("data", []):
            rec = dict(zip(j["fields"], d))
            if rec["date_created"] > t1 or rec["last_seen"] < t0:
                continue
            dist = haversine(m.lat, m.lon, rec["latitude"], rec["longitude"])
            if dist <= a.radius:
                rows.append(dict(monitor_id=m.monitor_id, mon_lat=m.lat, mon_lon=m.lon, n_hours=m.n_hours, n_smoky=m.n_smoky,
                                 max_ref=m.max_ref, sensor_index=rec["sensor_index"], name=rec["name"], dist_m=round(dist)))
        time.sleep(1)
    out = pd.DataFrame(rows)
    out["start"], out["end"], out["year"] = a.start, a.end, a.year
    out.to_csv(f"candidates_{a.tag}.csv", index=False)
    print(out.sort_values("n_smoky", ascending=False).to_string(index=False) if len(out) else "no candidates")
    print(f"\nwrote candidates_{a.tag}.csv  -> open it, delete rows you do not want, then run pull")
    r = pa_get("/keys", {})
    if r.status_code == 200:
        print("key check ok:", r.json().get("api_key_type"))


def cmd_pull(a):
    c = pd.read_csv(f"candidates_{a.tag}.csv")
    os.makedirs(f"raw_{a.tag}", exist_ok=True)
    for sid, grp in c.groupby("sensor_index"):
        s0, s1 = pd.Timestamp(grp.start.iloc[0], tz="UTC"), pd.Timestamp(grp.end.iloc[0], tz="UTC") + pd.Timedelta(days=1)
        fn = f"raw_{a.tag}/{sid}.csv"
        if os.path.exists(fn):
            print("skip", sid); continue
        parts, t = [], s0
        while t < s1:
            t2 = min(t + pd.Timedelta(days=a.chunk_days), s1)
            for flds in ("pm2.5_cf_1_a,pm2.5_cf_1_b,humidity_a", "pm2.5_cf_1_a,pm2.5_cf_1_b,humidity"):
                r = pa_get(f"/sensors/{sid}/history/csv", {"fields": flds, "average": 60,
                           "start_timestamp": int(t.timestamp()), "end_timestamp": int(t2.timestamp())})
                if r.status_code == 200:
                    break
                print(sid, "status", r.status_code, r.text[:160])
            if r.status_code == 200 and r.text.strip():
                parts.append(pd.read_csv(io.StringIO(r.text)))
            t = t2
            time.sleep(1)
        if parts:
            pd.concat(parts).to_csv(fn, index=False)
            print("saved", sid, sum(len(p) for p in parts), "rows")
    r = pa_get("/keys", {})
    print("done. if points ran low check your PurpleAir dashboard")


def cmd_pair(a):
    c = pd.read_csv(f"candidates_{a.tag}.csv")
    epa = load_epa(int(c.year.iloc[0]), None, c.start.iloc[0], c.end.iloc[0])
    epa = epa[epa.ref >= 0]
    out = []
    for _, row in c.drop_duplicates("sensor_index").iterrows():
        fn = f"raw_{a.tag}/{row.sensor_index}.csv"
        if not os.path.exists(fn):
            continue
        d = pd.read_csv(fn)
        if len(d) == 0:
            continue
        d["time_utc"] = pd.to_datetime(d["time_stamp"], unit="s", utc=True).dt.floor("h")
        d = d.drop_duplicates("time_utc")
        rh = "humidity_a" if "humidity_a" in d else "humidity"
        d = d.rename(columns={"pm2.5_cf_1_a": "pa_a", "pm2.5_cf_1_b": "pa_b", rh: "RH"})
        d["PA"] = d[["pa_a", "pa_b"]].mean(axis=1)
        diff = (d.pa_a - d.pa_b).abs()
        pct = diff / d[["pa_a", "pa_b"]].mean(axis=1).replace(0, np.nan) * 100
        # A/B agreement flag (Barkjohn et al. 2021 rule): invalid if |A-B| >= 5 ug m-3 AND relative difference >= 61 %. Recorded only; the primary analysis does not use it.
        d["ab_ok"] = ~((diff >= 5) & (pct >= 61))
        d["sensor_id"], d["monitor_id"] = row.sensor_index, row.monitor_id
        out.append(d[["sensor_id", "monitor_id", "time_utc", "pa_a", "pa_b", "PA", "RH", "ab_ok"]])
    pa = pd.concat(out)
    # timestamp alignment check: correlation of PA with ref at shifts of -1, 0, +1 hour
    best = {}
    for sh in (-1, 0, 1):
        m = pa.assign(time_utc=pa.time_utc + pd.Timedelta(hours=sh)).merge(epa[["monitor_id", "time_utc", "ref"]], on=["monitor_id", "time_utc"])
        best[sh] = m[["PA", "ref"]].dropna().corr().iloc[0, 1] if len(m) > 10 else np.nan
    print("corr(PA, ref) by hour shift:", best)
    sh = max(best, key=lambda k: -1 if np.isnan(best[k]) else best[k])
    pa["time_utc"] = pa.time_utc + pd.Timedelta(hours=sh)
    m = pa.merge(epa[["monitor_id", "time_utc", "ref"]], on=["monitor_id", "time_utc"])
    m = m.dropna(subset=["PA", "RH", "ref"])
    print(f"using shift {sh}h; rows {len(m)}; after A/B filter {int(m.ab_ok.sum())}; smoky rows (ref>{SMOKY}) {(m.ref > SMOKY).sum()}")
    m.to_csv(f"paired_{a.tag}.csv", index=False)
    print(m.groupby("sensor_id").agg(n=("ref", "size"), smoky=("ref", lambda s: int((s > SMOKY).sum()))).to_string())
    print(f"wrote paired_{a.tag}.csv")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    d = sp.add_parser("discover"); d.add_argument("--year", type=int, required=True)
    d.add_argument("--start", required=True); d.add_argument("--end", required=True)
    d.add_argument("--states", nargs="*", default=[], help="2-digit FIPS state codes, e.g. 06 41 53")
    d.add_argument("--tag", required=True); d.add_argument("--radius", type=float, default=500)
    d.add_argument("--min_smoky", type=int, default=24); d.add_argument("--max_monitors", type=int, default=25)
    p = sp.add_parser("pull"); p.add_argument("--tag", required=True); p.add_argument("--chunk_days", type=int, default=10)
    q = sp.add_parser("pair"); q.add_argument("--tag", required=True)
    a = ap.parse_args()
    {"discover": cmd_discover, "pull": cmd_pull, "pair": cmd_pair}[a.cmd](a)
