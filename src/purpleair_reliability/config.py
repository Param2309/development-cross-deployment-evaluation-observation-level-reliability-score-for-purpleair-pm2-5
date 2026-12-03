"""Paths and fixed analysis settings.

Third-party input data are located through the PURPLEAIR_DATA_ROOT environment variable
(default: <repository>/data). Outputs are written below PURPLEAIR_RESULTS (default: <repository>/results).
"""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA_ROOT = Path(os.environ.get("PURPLEAIR_DATA_ROOT", REPO / "data"))
RESULTS = Path(os.environ.get("PURPLEAIR_RESULTS", REPO / "results"))
TABLES = RESULTS / "tables"
FIGURES = RESULTS / "figures"
INTERMEDIATE = RESULTS / "intermediate"
VERIFICATION = RESULTS / "verification"

SEED = 42
TOLERANCE = 0.5                 # agreement label: |x - r| / r <= 0.5
MIN_REFERENCE = 1.0             # observations with r < 1 ug m-3 are excluded
HGB_PARAMS = dict(max_iter=250, learning_rate=0.06, max_leaf_nodes=31, l2_regularization=1.0, random_state=SEED)
N_SITE_BOOTSTRAP = 5000         # resamples of the 12 held-out sites
N_DAY_BOOTSTRAP = 1000          # resamples of whole calendar days (external datasets)
HIGH_CONC = 35.0                # ug m-3, "high-concentration hour"
GZIP = {"method": "gzip", "mtime": 0}   # fixed gzip header time so .csv.gz outputs are byte-identical between runs

# Reading bands (ug m-3)
BANDS_RH = [(0, 5), (5, 10), (10, 25), (25, 50)]                          # Table 5
BANDS_SELECT = [(0, 5), (5, 10), (10, 25), (25, 50), (50, float("inf"))]  # band-wise selection and review

# Raw inputs below DATA_ROOT/raw (see data/README.md)
TRAINING_FILE = "raw/training/r0_5km_processeddata_PA_AQS_Jan2021_Aug2023_Final.csv"
PHOENIX_DIR = "raw/phoenix"
BARKJOHN_ZIP = "raw/barkjohn/Dataset_PurpleAirSmoke_Barkjohn_3_15_23.zip"
BARKJOHN_MEMBER = "Dataset_PurpleAirSmoke_Barkjohn_1_18_23/Finaldataset_correcteddatasetwholding_10_26_22.csv"
INDIA_XLSX = "raw/india/Campmier_Manuscript_Data.xlsx"
BLUMI_ZIP = "raw/blumi/Caseiro_BLUMi_official_Zenodo_5549675.zip"

# Tables derived from the raw inputs by scripts/00_prepare_inputs.py
PROCESSED = "processed"
AMBIENT_DOCUMENTED_CSV = f"{PROCESSED}/us_ambient_and_documented_smoke_hourly.csv"
AMBIENT_NEARBY_CSV = f"{PROCESSED}/us_ambient_and_nearby_smoke_hourly.csv"
INDIA_CSV = f"{PROCESSED}/india_hourly_long.csv"
