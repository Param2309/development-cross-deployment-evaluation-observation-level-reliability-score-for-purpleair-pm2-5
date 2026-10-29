"""Paths and fixed settings. Data are located through the PURPLEAIR_DATA_ROOT environment variable (see data/README.md)."""
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA_ROOT = Path(os.environ.get("PURPLEAIR_DATA_ROOT", REPO / "data" / "raw"))
RESULTS = Path(os.environ.get("PURPLEAIR_RESULTS", REPO / "results"))
TABLES = RESULTS / "tables"
FIGURES = RESULTS / "figures"
INTERMEDIATE = RESULTS / "intermediate"

SEED = 42
TOLERANCE = 0.5                       # label: |x - r| / r <= 0.5
MIN_REFERENCE = 1.0                   # observations with r < 1 ug m-3 are excluded
HGB_PARAMS = dict(max_iter=250, learning_rate=0.06, max_leaf_nodes=31, l2_regularization=1.0, random_state=SEED)
N_SITE_BOOTSTRAP = 5000               # site bootstrap, one shared 5000 x 12 index matrix
N_DAY_BOOTSTRAP = 1000                # day-block bootstrap for frozen external intervals
GZIP = {"method": "gzip", "mtime": 0}  # fixed gzip header time, so .csv.gz outputs are byte-identical between runs
BANDS_QC = [(0, 5), (5, 10), (10, 25), (25, 50), (50, float("inf"))]

# Input files below DATA_ROOT
DEV_FILE = "development/r0_5km_processeddata_PA_AQS_Jan2021_Aug2023_Final.csv"
PHOENIX_DIR = "external/Phoenix"
BARKJOHN_COLLOCATED = "external/Barkjohn/barkjohn_hourly_unique.csv"
BARKJOHN_NEARBY = "external/Barkjohn_nearby_v2/barkjohn_hourly_unique.csv"
INDIA_FILE = "external/India/pub_long.csv"
COORDINATE_PAIR_DIR = "external/coordinate_pairs"
