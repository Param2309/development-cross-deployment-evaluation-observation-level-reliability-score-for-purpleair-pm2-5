"""Build the two Barkjohn hourly analysis tables from the public EPA dataset (doi:10.23719/1528138).

Source file: Finaldataset_correcteddatasetwholding_10_26_22.csv, inside Dataset_PurpleAirSmoke_Barkjohn_3_15_23.zip.
Documentation: Readme_PAsmoke_1_18_22.docx in the same archive (PA = raw PurpleAir cf_1 PM2.5, RH, ref, monitortype; suffix _S marks a
primarily smoke-impacted record).

Steps (each is supported by the readme or by the manuscript's data description):
  1. Read columns hr, city, id, RH, PA, ref, monitortype. The file repeats every (city, id, hr) once per correction variant
     (1,513,776 rows, 126,148 distinct keys). The check below confirms that RH, PA, ref and monitortype are identical across variants
     for every key; the first row of each key is kept (file order preserved).
  2. Record classification (names from Tables 1 and 2 of Barkjohn et al. 2022, as described in the manuscript):
       ambient collocated (13):        Appleton, Atascadero*, Cedar Rapids, Decatur, Denver, Edmond, Marysville, Missoula, Phoenix, RTP, Sarasota, Topeka, Wilmington
       smoke, collocated (5):          Happy Camp_S, Missoula_S, Oakley_S, Pinehurst_S, RTP_S
       smoke, nearby reference (10):   Atascadero_S*, Bend_S, Boise_S, El Portal_S, Forks of S._S, Hoopa_S, Keeler_S, Oakridge_S, Oroville_S, Tulelake_S
     *Atascadero is one record in the file: its rows up to 2019-10-24 are the ambient collocation and its rows from 2020-08-01 are the nearby
      smoke pair; no row lies between. Rows on or after ATASCADERO_SPLIT are relabelled Atascadero_S. Any split date inside the gap gives the same result.
  3. Output 1 (documented collocations, 18 records) -> Barkjohn/barkjohn_hourly_unique.csv
     Output 2 (13 ambient + 10 nearby smoke records)   -> Barkjohn_nearby_v2/barkjohn_hourly_unique.csv
     No r >= 1 filter is applied here (it is applied by the loaders in src/purpleair_reliability/data.py).

Usage:
  python scripts/preprocessing/build_barkjohn_hourly.py --raw PATH/Finaldataset_correcteddatasetwholding_10_26_22.csv --out-root OUTDIR [--compare-root DIR_WITH_ARCHIVED_TABLES]
"""
import argparse
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

KEY = ["city", "id", "hr"]
COLS = ["hr", "city", "id", "RH", "PA", "ref", "monitortype"]
AMBIENT = ["Appleton", "Atascadero", "Cedar Rapids", "Decatur", "Denver", "Edmond", "Marysville", "Missoula", "Phoenix", "RTP", "Sarasota", "Topeka", "Wilmington"]
SMOKE_COLLOCATED = ["Happy Camp_S", "Missoula_S", "Oakley_S", "Pinehurst_S", "RTP_S"]
SMOKE_NEARBY = ["Bend_S", "Boise_S", "El Portal_S", "Forks of S._S", "Hoopa_S", "Keeler_S", "Oakridge_S", "Oroville_S", "Tulelake_S"]
ATASCADERO_SPLIT = "2020-01-01"          # inside the empty interval 2019-10-24 13:00 .. 2020-08-01 00:00


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def build(raw_csv):
    raw = pd.read_csv(raw_csv, usecols=COLS, dtype={"hr": str}, keep_default_na=False, na_values=["NA", ""])
    g = raw.groupby(KEY, sort=False)
    for c in ["RH", "PA", "ref", "monitortype"]:                      # variants must agree before the first row is kept
        assert int((g[c].nunique(dropna=False) > 1).sum()) == 0, f"{c} differs between correction variants"
    u = raw.drop_duplicates(KEY, keep="first").reset_index(drop=True)[COLS]
    assert u.duplicated(KEY).sum() == 0
    split = (u.city == "Atascadero") & (u.hr >= ATASCADERO_SPLIT)
    assert not ((u.city == "Atascadero") & (u.hr > "2019-10-24 13:00:00") & (u.hr < "2020-08-01")).any(), "Atascadero rows inside the assumed gap"
    coll = u[u.city.isin(AMBIENT + SMOKE_COLLOCATED) & ~split]
    v = u.copy()
    v.loc[split, "city"] = "Atascadero_S"
    near = v[v.city.isin(AMBIENT + SMOKE_NEARBY + ["Atascadero_S"])]
    return raw, u, coll.reset_index(drop=True), near.reset_index(drop=True)


def compare(new, archived_path):
    a = pd.read_csv(archived_path, dtype={"hr": str}, keep_default_na=False, na_values=["NA", ""])
    out = dict(rows_new=len(new), rows_archived=len(a), same_columns=new.columns.tolist() == a.columns.tolist())
    if len(new) == len(a):
        out["same_row_order_and_keys"] = bool((new[KEY].values == a[KEY].values).all())
        out["max_abs_diff"] = {c: float(np.nanmax(np.abs(new[c].to_numpy(float) - a[c].to_numpy(float)))) for c in ["RH", "PA", "ref"]}
        out["monitortype_equal"] = bool((new.monitortype.fillna("") == a.monitortype.fillna("")).all())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True); ap.add_argument("--out-root", required=True); ap.add_argument("--compare-root", default=None)
    a = ap.parse_args()
    raw, u, coll, near = build(a.raw)
    print(f"raw rows {len(raw)}; distinct keys {len(u)}; r>=1 rows are kept here (filter applied downstream)")
    root = Path(a.out_root)
    for name, df, sub in [("collocated", coll, "Barkjohn"), ("nearby", near, "Barkjohn_nearby_v2")]:
        p = root / sub / "barkjohn_hourly_unique.csv"; p.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(p, index=False)
        print(f"{name}: {len(df)} rows, {df.city.nunique()} records, {df.hr.min()} .. {df.hr.max()}, duplicate keys {int(df.duplicated(KEY).sum())}, sha256 {sha256(p)}")
        if a.compare_root:
            print("  vs archived:", compare(df, Path(a.compare_root) / sub / "barkjohn_hourly_unique.csv"), "archived sha256", sha256(Path(a.compare_root) / sub / "barkjohn_hourly_unique.csv"))


if __name__ == "__main__":
    main()
