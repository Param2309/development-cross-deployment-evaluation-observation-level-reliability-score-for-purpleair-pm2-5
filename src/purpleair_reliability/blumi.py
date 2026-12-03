"""Python implementation of the published BLUM-i lookup (Caseiro et al., 2022; Zenodo record 5549675, doi:10.5281/zenodo.5549675).

The lookup is a 10 x 10 table (RH rows, temperature columns) of the historical fraction of PurpleAir PM2.5 measurements within 50% of the GRIMM reference.
As in the authors' R function (BLUMi.R): temperature (deg C) and RH (fraction) are assigned to the nearest bin centre, the first bin is used for an exact tie,
values outside the grid fall in the nearest edge bin, and cells without a value are undefined (NaN). The PM2.5 reading enters the published function only
through its A/B screening (apply_ab_screen), which is not part of the lookup value.
"""
import io
import zipfile

import numpy as np
import pandas as pd


class BlumI:
    def __init__(self, zip_path, pm="PM2.5", statistic="Avg"):
        with zipfile.ZipFile(zip_path) as outer:
            inner = zipfile.ZipFile(io.BytesIO(outer.read("caseiro_zenodo_5549675/BLUMi_folder.zip")))
            name = [n for n in inner.namelist() if n.endswith(f"BLUMi_PurpleAir_{statistic}_{pm}.csv")][0]
            lines = inner.read(name).decode().strip().splitlines()
        self.t_centres = np.array([float(x) for x in lines[0].split()])
        rows = [l.split() for l in lines[1:]]
        self.rh_centres = np.array([float(r[0]) for r in rows])
        self.table = np.array([[np.nan if v == "NA" else float(v) for v in r[1:]] for r in rows])
        assert self.table.shape == (10, 10) and len(self.t_centres) == 10

    # cell assignment ---------------------------------------------------------------------------------------
    def cell(self, temp_c, rh_percent):
        """(row, column) indices of the nearest centres; np.argmin returns the first minimum, as R's which.min."""
        t = np.asarray(temp_c, float)[:, None]
        r = np.asarray(rh_percent, float)[:, None] / 100.0
        return np.argmin(np.abs(r - self.rh_centres[None, :]), axis=1), np.argmin(np.abs(t - self.t_centres[None, :]), axis=1)

    def score(self, temp_c, rh_percent):
        """BLUM-i value (NaN where the cell is undefined or an input is missing)."""
        temp_c, rh_percent = np.asarray(temp_c, float), np.asarray(rh_percent, float)
        out = np.full(len(temp_c), np.nan)
        ok = ~(np.isnan(temp_c) | np.isnan(rh_percent))
        i, j = self.cell(temp_c[ok], rh_percent[ok])
        out[ok] = self.table[i, j]
        return out

    # grid properties ---------------------------------------------------------------------------------------
    @property
    def n_undefined_cells(self):
        return int(np.isnan(self.table).sum())

    def inside_grid(self, temp_c, rh_percent):
        """True where temperature and RH lie within the outer edges of the grid (half a bin beyond the first and last centres)."""
        t = np.asarray(temp_c, float); r = np.asarray(rh_percent, float) / 100.0
        dt, dr = np.diff(self.t_centres).mean() / 2, np.diff(self.rh_centres).mean() / 2
        return (t >= self.t_centres[0] - dt) & (t <= self.t_centres[-1] + dt) & (r >= self.rh_centres[0] - dr) & (r <= self.rh_centres[-1] + dr)

    def defined_values(self):
        return self.table[~np.isnan(self.table)]


def ab_screen_fails(a, b):
    """Published A/B rule: a measurement is discarded when either channel lies outside the other channel's +-15 ug m-3 range (readings < 100)
    or +-15% range (otherwise)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    unc_a = np.where(a < 100, 15.0, 0.15 * a)
    unc_b = np.where(b < 100, 15.0, 0.15 * b)
    return (a < b - unc_b) | (a > b + unc_b) | (b < a - unc_a) | (b > a + unc_a)


def load_examples(zip_path):
    """Example PurpleAir files and the authors' BLUM-i outputs from the Zenodo archive: DataFrame with the inputs and the published PM2.5 mean value."""
    out = []
    with zipfile.ZipFile(zip_path) as outer:
        pa = zipfile.ZipFile(io.BytesIO(outer.read("caseiro_zenodo_5549675/PA_data_folder.zip")))
        bo = zipfile.ZipFile(io.BytesIO(outer.read("caseiro_zenodo_5549675/BLUMi_output.zip")))
        for n in sorted(x for x in pa.namelist() if x.endswith(".csv")):
            stem = n.split("/")[-1][:-4]
            d_in = pd.read_csv(io.BytesIO(pa.read(n)))
            m = [x for x in bo.namelist() if x.endswith(f"{stem}__BLUMi.csv")][0]
            d_out = pd.read_csv(io.BytesIO(bo.read(m)))
            d_in = d_in[d_in.UTCDateTime.astype(str).str.match(r"^20[0-9][0-9]/[0-2][0-9]/[0-3][0-9]T")].reset_index(drop=True)
            d_out = d_out[d_out.UTCDateTime.astype(str).str.match(r"^20[0-9][0-9]/[0-2][0-9]/[0-3][0-9]T")].reset_index(drop=True)
            assert len(d_in) == len(d_out)
            d_in["file"] = stem
            d_in["published_avg_pm25"] = d_out["BLUMi_PurpleAir_Avg_PM2.5"].values
            out.append(d_in)
    return pd.concat(out, ignore_index=True)
