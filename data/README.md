# Input data

No third-party data are stored in this repository. Download each source from the DOI given below, place the file under `data/raw/`
(or under `$PURPLEAIR_DATA_ROOT/raw/`) with exactly the filename shown, and check the SHA-256 value. Then run `python run.py main`, which
first builds the analysis tables in `data/processed/` (`scripts/00_prepare_inputs.py`).

```
data/
  raw/         original downloads, unchanged (ignored by git)
  external/    reserved for further public inputs (empty; none are used by the current manuscript)
  processed/   tables built by scripts/00_prepare_inputs.py (ignored by git)
```

## Required files

| Dataset (role) | Source and DOI | Expected path | SHA-256 |
|---|---|---|---|
| Training dataset (12 U.S. AQS sites, 18 sensors) | Mathieu-Campbell et al. (2024), Atmos. Meas. Tech. 17, 6735-6749, https://doi.org/10.5194/amt-17-6735-2024; data release https://doi.org/10.5281/zenodo.14109566 | `raw/training/r0_5km_processeddata_PA_AQS_Jan2021_Aug2023_Final.csv` | `2558e212594177ea85b81d2aa5329889275310ddbd2e1ade6137dab8b670917a` |
| U.S. ambient, documented smoke and nearby-reference smoke records | Barkjohn (2023), U.S. EPA ORD, https://doi.org/10.23719/1528138 (archive `Dataset_PurpleAirSmoke_Barkjohn_3_15_23.zip`, used unopened) | `raw/barkjohn/Dataset_PurpleAirSmoke_Barkjohn_3_15_23.zip` | `f235f42a2d2d8c3e9730c14daffd6c0387977b082b0c0fc948d232d66933b421` |
| Phoenix collocation (three PurpleAir sensors, T640X reference) | Clements (2025), U.S. EPA ORD, https://doi.org/10.23719/1531904 | `raw/phoenix/PA01_durango_pm25pm10.csv` | `da7a80e1751ccc047fac8f36b1c28fd074602990a666d534beb41d9d6b7d1e8c` |
| | | `raw/phoenix/PA03_durango_pm25pm10.csv` | `299e8e029e281371e25fd1fd5742ba7c3e7c8c6dd03a84ca12e6f4349a0672a3` |
| | | `raw/phoenix/PA05_durango_pm25pm10.csv` | `8d8c52b1168de234925f67a8c407ea7bb7384e6747b63bf0178e7247d27f4ac0` |
| | | `raw/phoenix/ref-met_durango_may.csv` | `e314f036488b7c101f3d08e2e562f61f6475027ebbdf571cb3a7a0001219b92f` |
| Delhi, Hamirpur, Bengaluru collocations (PurpleAir and BAM) | Campmier et al. (2023), Dryad, https://doi.org/10.6078/D1RQ70 | `raw/india/Campmier_Manuscript_Data.xlsx` | `ea0fd6f98597762144e027afd304bd14ce11d512650673e165a3f52115e81fbf` |
| BLUM-i official function, lookup matrices and examples (Supplement only) | Caseiro et al. (2022), Environ. Sci.: Atmos. 2, 1400-1410, https://doi.org/10.1039/D2EA00085G; archive https://doi.org/10.5281/zenodo.5549675 | `raw/blumi/Caseiro_BLUMi_official_Zenodo_5549675.zip` | `1626d6d5175b7733a1d44f7e324e2e6f95e57c4d106fa9eee217598c58f982ae` |

Check with `sha256sum -c data/CHECKSUMS.sha256` from the folder that contains `raw/` (the file lists the relative paths above).
The Phoenix data dictionaries and the Indian-data README are optional documentation and are not read by the code.

## Variables used

| Dataset | Variables read |
|---|---|
| Training | `date2`, `AQSID`, `conc` (reference), `sensor_index`, `pm2.5_cf_1_a`, `pm2.5_cf_1_b`, `A_B_Avg`, `humidity_a` |
| U.S. archive | corrected-dataset table inside the zip (`Finaldataset_correcteddatasetwholding_10_26_22.csv`): city, sensor id, hour, PurpleAir reading, RH, reference, record-type fields |
| Phoenix | `datetime`, `Temp`, `RH`, `PM25a_ATM` (channel A) from the three PurpleAir files; `Date`, `PM25` from the reference file |
| India | hourly PurpleAir (CF=1 reading, RH, temperature) and BAM columns of the Delhi, Hamirpur and Bangalore sheets |
| BLUM-i | lookup matrices, example inputs and expected outputs in the archive |

## Preprocessing

`python scripts/00_prepare_inputs.py` reads `raw/` and writes
`processed/us_ambient_and_documented_smoke_hourly.csv`, `processed/us_ambient_and_nearby_smoke_hourly.csv`,
`processed/india_hourly_long.csv` and `results/tables/dataset_construction_counts.csv` (all counts quoted in Methods and Supplement S1).
The U.S. archive holds twelve correction variants of each sensor-hour; the first row per city, sensor and hour is kept after checking that
the variants agree on the uncorrected reading, humidity and reference.
The Phoenix and training tables are filtered in memory by `src/purpleair_reliability/data.py`.
The Phoenix files are read as supplied and require no separate preprocessing step.

## Licences and provenance

Each dataset keeps the licence and attribution terms of its original archive. Those terms were not re-verified for this repository and
are not changed by the code licence. Check the landing page of each DOI before redistributing any file. The row-level analysis tables
built from these sources are derived from PurpleAir and reference data and are therefore not committed.
The development Zenodo archive used during the study has no verified licence and is excluded from redistribution.
