# Observation-level reliability score for PurpleAir PM2.5 measurements

Code, result tables and verification materials for the manuscript *Development and cross-deployment evaluation of an observation-level
reliability score for PurpleAir PM2.5 measurements* (Anand, Yaqoob and Chaudhry; submitted to Atmospheric Measurement Techniques) and its Supplement.

## Scientific question

Can a low-cost sensor reading be ranked by how likely it is to agree with a reference instrument, using only the reading and onboard
relative humidity, so that the ranking works at sites and in conditions the model never saw?

## What the score does

For each hourly PurpleAir PM2.5 reading the score is the output of a gradient-boosted model (scikit-learn `HistGradientBoostingClassifier`)
trained on the reading (CF=1, mean of channels A and B) and relative humidity. The training label is 1 when the reading is within 50% of
the collocated reference concentration (|x - r| / r <= 0.5, reference at least 1 ug m-3) and 0 otherwise. The score is evaluated by
leave-one-site-out ROC-AUC on 12 U.S. sites and then applied unchanged (frozen) to Phoenix, U.S. ambient and smoke collocations, and three
Indian sites.

- The score **ranks** readings. It does not correct the PM2.5 concentration.
- It is **not a calibrated probability**. Only the order of scores is evaluated; values are not tuned or checked for calibration.
- Selection results (retention, review flags) use ranks within each dataset or reading band.

## Datasets

| Group | Content |
|---|---|
| Training dataset | 157,085 hourly observations, 18 sensors at 12 AQS sites in six U.S. states (Mathieu-Campbell et al., 2024) |
| Phoenix | 2,085 sensor-hours, three sensors against a T640X reference (EPA Durango collocation) |
| Ambient collocations | 13 U.S. records |
| Documented smoke collocations | 5 U.S. records with a collocated reference during smoke |
| Nearby-reference smoke records | 10 U.S. records with a reference monitor nearby; kept separate from the documented smoke collocations |
| India | Delhi, Bengaluru and Hamirpur, PurpleAir against BAM (Campmier et al., 2023) |
| BLUM-i | Official lookup and examples, used only in the Supplement (Caseiro et al., 2022) |

Pooled and equal-weight results are reported separately throughout, as are analyses on all observations and on the subsets where BLUM-i is defined.
Sources, DOIs, filenames, checksums and variables: [`data/README.md`](data/README.md). No third-party data are included in the repository.

## Directory structure

```
run.py                 single entry point (see Commands)
config/                notes on locations; example environment file
data/                  raw/ external/ processed/ (git-ignored contents) and README.md with sources and checksums
src/purpleair_reliability/   shared code: data loading, models, metrics, selection, BLUM-i port, plotting
scripts/               numbered analysis scripts 00-13 and scripts/verification/
supplement/blumi/      Supplement BLUM-i comparison, selection and sensitivity (S2-S5, S7, S8)
supplement/optuna/     Supplement Optuna sensitivity (S9)
results/tables/        every table behind a number in the paper
results/figures/       Figures 2-4 (regenerated) and Figure 1 (static)
results/intermediate/  row-level scores (git-ignored)
results/verification/  verification summary and software versions
tests/                 unit tests on synthetic data
MANUSCRIPT_NUMBER_INVENTORY.csv   every reported number, regenerated value and match status
CODE_AUDIT.csv, DISCREPANCIES.md, MANUSCRIPT_RESULTS_CHECK.md   audit of code and results
```

## Environment

Python 3.13 with the versions pinned in `requirements.txt` (numpy 2.5.3, pandas 3.0.5, scikit-learn 1.9.1, scipy 1.18.1,
matplotlib 3.11.2, openpyxl 3.1.5, optuna 5.1.0).

```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && pip install -e .
```

`environment.yml` creates the same environment with conda. Package versions affect the last digits of some tree-based results; use the pinned versions.
The Supplement also reports an R run of the original BLUM-i function. R is not needed for anything in this repository and that run is not repeated here.

## Required data

Download the files listed in `data/README.md` into `data/raw/` and check them with `sha256sum -c data/CHECKSUMS.sha256`. To keep data
elsewhere, set `PURPLEAIR_DATA_ROOT` (and `PURPLEAIR_RESULTS` for outputs); see `config/README.md`.

## Commands

```
python run.py main            # build analysis tables from raw inputs, leave-one-site-out scores, frozen scores
python run.py supplement      # Supplement analyses: BLUM-i comparison, selection, sensitivity; Optuna search
python run.py tables-figures  # rebuild all tables and Figures 2-4 from the saved scores
python run.py verify          # compare every regenerated number with the manuscript; writes MANUSCRIPT_NUMBER_INVENTORY.csv
python run.py all             # main, tables-figures, supplement, verify
python -m pytest tests        # unit tests
```

Run `main` first, then `tables-figures`, then `supplement`; `verify` needs all three. Each script can also be run alone from the repository root.

## Expected outputs

- `results/tables/*.csv`: Tables 2-6, per-site and per-unit values, sensitivity analyses, Supplement tables S2-S5, Optuna trials
- `results/figures/figure2|3|4.pdf` and `.png`
- `MANUSCRIPT_NUMBER_INVENTORY.csv` and `results/verification/inventory_status_summary.csv`

## Paper item to code

| Paper item | Script(s) | Main outputs |
|---|---|---|
| Sect. 2.1, Supplement S1 (dataset counts) | `scripts/00_prepare_inputs.py` | `dataset_construction_counts.csv` |
| Table 2 | `scripts/03_table2_datasets.py` | `table2_datasets.csv` |
| Table 3, Fig. 2 | `scripts/01_run_loso.py`, `04_table3_loso.py`, `11_figure2_loso.py` | `table3_*.csv`, `figure2.*` |
| Table 4, Fig. 3 | `scripts/02_frozen_scores.py`, `05_table4_external.py`, `12_figure3_external.py` | `table4_*.csv`, `figure3.*` |
| Table 5 | `scripts/06_table5_rh_bands.py` | `table5_rh_bands.csv` |
| Table 6, Fig. 4 | `scripts/07_table6_retention_review.py`, `13_figure4_score_and_coverage.py` | `table6_retention.csv`, `figure4.*` |
| Reference-floor, tolerance and Sarasota checks | `scripts/08_*.py`, `09_*.py`, `10_*.py` | `sensitivity_*.csv` |
| Supplement S2, S3 (BLUM-i comparison) | `supplement/blumi/blumi_comparison.py` | `blumi_table_s2.csv`, `blumi_table_s3.csv` |
| Supplement S4 (BLUM-i selection) | `supplement/blumi/blumi_selection.py` | `blumi_table_s4.csv` |
| Supplement S5 (BLUM-i sensitivity) | `supplement/blumi/blumi_sensitivity.py` | `blumi_sensitivity_s5.csv` |
| Supplement S9 (Optuna) | `supplement/optuna/optuna_sensitivity.py` | `optuna_*.csv/json` |
| Fig. 1 | static file, `results/figures/figure1_static_diagram.pdf` | not generated by code |

## Verification

`python run.py verify` holds every number printed in the main text, tables, figure annotations and Supplement and compares it with the
value regenerated here, rounded to the printed precision. Results are in `MANUSCRIPT_NUMBER_INVENTORY.csv` (status EXACT, ROUNDING MATCH, MISMATCH
or CANNOT REPRODUCE per number). The script exits with an error if any number is a mismatch. `MANUSCRIPT_RESULTS_CHECK.md` and
`DISCREPANCIES.md` summarise the outcome and every item that needs a note.

The analysis executes deterministically from the specified inputs (fixed seeds, fixed bootstrap index matrices, pinned versions).
Preprocessing from the public source files is included for all datasets used in the current manuscript.

## Known limitations

- Figure 1 is a static diagram; no code regenerates it.
- The R run of the original BLUM-i function on 177,754 observations (Supplement S4) is not repeated. The Python port matches the distributed
  example outputs exactly, but the R comparison itself is documented in the Supplement only.
- Table 5 confidence limits depend on the order in which one random stream is consumed (dataset, band, comparison); see `scripts/06_table5_rh_bands.py`.
- Software versions differ in the Python patch release from Supplement Table S1 (3.13.18 here, 3.13.16 reported).
- The agreement label depends on the chosen tolerance and reference floor; sensitivity to both is reported in the manuscript and in `results/tables/sensitivity_*.csv`.
- The score was evaluated for PurpleAir PA-II sensors at hourly resolution against reference monitors; it makes no statement about other sensors or averaging times.
- Third-party data remain under their original licences; see `data/README.md`.

## Citation and licence

Cite the manuscript; see `CITATION.cff`. Code: BSD-3-Clause, copyright Param Anand (see `LICENSE`). Third-party datasets are not licensed by this
repository. Manuscript Figures 1-4 are CC BY 4.0 with the paper.
