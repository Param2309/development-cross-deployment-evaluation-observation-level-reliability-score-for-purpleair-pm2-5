# Data

No third-party data are stored in this repository. Source terms are summarised in `DATA_LICENSES.md`: the EPA datasets (ScienceHub licence, ordinarily U.S. public domain, subject to the EPA disclaimer) and the Dryad India data (CC0) could be redistributed in principle but are excluded and rebuilt or downloaded instead; PurpleAir API-derived files may not be redistributed; the development Zenodo record's licence is not yet verified. The repository therefore provides filenames, schemas, checksums and rebuild scripts. The full machine-readable inventory is `DATA_SOURCES.csv`.

Point the code at your copy of the analysis inputs with

    export PURPLEAIR_DATA_ROOT=/path/to/data_root      # default: <repo>/data/raw (git-ignored)

## Layout expected below `PURPLEAIR_DATA_ROOT`

| Path | Role | Source | Raw-to-input stage |
|---|---|---|---|
| `development/r0_5km_processeddata_PA_AQS_Jan2021_Aug2023_Final.csv` | Development corpus (12 AQS sites, 18 sensors) | Mathieu-Campbell et al., doi:10.5281/zenodo.14109565 | none (provider file) |
| `external/Phoenix/{PA01,PA03,PA05}_durango_pm25pm10.csv`, `ref-met_durango_may.csv` | Phoenix collocation | Clements, EPA, doi:10.23719/1531904 | none (provider files) |
| `external/Barkjohn/barkjohn_hourly_unique.csv` | Documented collocations (18 records) | derived from Barkjohn EPA dataset, doi:10.23719/1528138 | **reproduced exactly** by `scripts/preprocessing/build_barkjohn_hourly.py` |
| `external/Barkjohn_nearby_v2/barkjohn_hourly_unique.csv` | Ambient + nearby-reference smoke (23 records) | same | **reproduced exactly**, same script |
| `external/India/pub_long.csv` | Delhi, Bengaluru, Hamirpur | Campmier et al., doi:10.6078/D1RQ70 | **reproduced exactly** by `scripts/preprocessing/prepare_india.py` |
| `external/coordinate_pairs/paired_la2025.csv`, `paired_w2020.csv`, `candidates_*.csv` | Rubidoux and NCORE coordinate-matched pairs | PurpleAir API + EPA AQS | **documented exception** (see below); PurpleAir API-derived, **not redistributed**: obtain PurpleAir data with your own API key |

SHA-256 of every archived analysis input: `provenance/INPUT_SHA256_archived.txt`.

## Required fields

* Development: `date2, AQSID, conc, sensor_index, pm2.5_cf_1_a, pm2.5_cf_1_b, A_B_Avg, humidity_a, temp_Celsius`.
* Barkjohn hourly tables: `hr, city, id, RH, PA, ref, monitortype` (suffix `_S` on `city` marks smoke-labelled records).
* Phoenix: sensor files `datetime, RH, PM25a_ATM`; reference file `Date, PM25`.
* India: `Timestamp, BAM, PA_CF1, PA_RH, City` (plus `PA_ATM, PA_ALT, PA_T, PA_DP`).
* Coordinate pairs: `sensor_id, monitor_id, time_utc, pa_a, pa_b, PA, RH, ab_ok, ref`; candidate tables `monitor_id, sensor_index, name, dist_m`.

All loaders keep hours with reference >= 1 ug/m3 and compute the label |reading - reference| / reference <= 0.5.

## Rebuilding the Barkjohn hourly tables (reproduced stage)

1. Download `Dataset_PurpleAirSmoke_Barkjohn_3_15_23.zip` from doi:10.23719/1528138 (sha256 `f235f42a...b421`, see `DATA_SOURCES.csv`) and extract `Finaldataset_correcteddatasetwholding_10_26_22.csv`.
2. Run `python scripts/preprocessing/build_barkjohn_hourly.py --raw <that csv> --out-root $PURPLEAIR_DATA_ROOT/external`.

The script keeps the first row of every (city, id, hr) key after confirming that all correction variants agree, then writes the two tables described in its docstring. The original preprocessing script was **not recovered**; this is a reconstruction from the readme and the manuscript's record classification. Run against the raw archive it reproduced both archived tables byte for byte (`provenance/barkjohn_rebuild_log.txt`: same SHA-256, 110,200 and 124,014 rows, no duplicate keys, maximum numeric difference 0). The record-to-category assignment (13 ambient, 5 collocated smoke, 10 nearby smoke; Atascadero split at its row gap) comes from the manuscript, not from the row counts.

## India (reproduced stage)

Download `Campmier_Manuscript_Data.xlsx` from the Dryad record and run `python scripts/preprocessing/prepare_india.py <xlsx>`. The output is byte-identical to the archived `pub_long.csv`.

## Rubidoux and NCORE (documented reproducibility exception)

* Sensor IDs: Rubidoux (AQS 06-065-8001-3) 180081, 1854, 2612, 4748; NCORE (AQS 06-027-0002-1) 17107. The strict 0-10 m set (listed in `provenance/coordinate_pairs/strict_selection.csv`) is selected from the candidate tables (`dist_m`, haversine distance computed by `ext_sites.py discover`; the full candidate tables hold PurpleAir API responses and are not redistributed); the loader asserts 1,124 and 453 hours.
* `scripts/preprocessing/ext_sites.py` (`discover`, `pull`, `pair`) is the acquisition and pairing tool; it needs a PurpleAir read key in the environment variable `PURPLEAIR_KEY` and the public AQS hourly file. Fields: CF=1 channels A and B (`pm2.5_cf_1_a`, `pm2.5_cf_1_b`), RH (`humidity_a`, else `humidity`), `PA` = arithmetic mean of A and B, hourly timestamps floored to the hour in UTC, best of -1/0/+1 h shift chosen by correlation with the reference, `ref` = AQS parameter 88101.
* Not archived: the raw PurpleAir history responses and the AQS files for the analysed sensors, the command history and any manual trimming of the candidate tables. The only archived raw extract (sensor 6886, Compton) is not part of the analysis; it has no RH values and the paired file correctly contains no row for it.
* What can be checked: the paired files are internally consistent (`PA` equals the A/B mean, the `ab_ok` flag follows the stated rule, keys are unique, timestamps are on the hour) - see `tests/test_lightweight.py`. The raw-to-paired transformation cannot be reproduced, so the paired files are archived analysis inputs only (accepted as a documented exception; they are not redistributed, and users must obtain PurpleAir data through PurpleAir's official API with their own key). The manuscript's wording ("coordinate-matched") is unchanged.
