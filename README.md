# Observation-level reliability score for PurpleAir PM2.5 measurements

Code, scripts and verification material for the manuscript **"Development and cross-deployment evaluation of an observation-level reliability score for PurpleAir PM2.5 measurements"** (Param Anand, Irfan Yaqoob, Shafique Ahmad Chaudhry), manuscript version v53.

## Purpose

A model trained on 157,085 hourly sensor-hours from 12 AQS sites (18 sensors) ranks raw PurpleAir observations according to a reference-defined agreement criterion (reading within 50 % of the reference, reference >= 1 ug/m3), using the reported PM2.5 reading and the onboard relative humidity. Reference measurements are needed to build the training labels and to evaluate the score, but not as deployment inputs: the score is **reference-free at deployment**. It is a ranking score, not a calibrated probability. It is evaluated by leave-one-site-out testing and by applying the frozen model unchanged to documented collocations (Barkjohn et al. ambient and smoke, Phoenix, India) and to exploratory nearby-reference and coordinate-matched pairs (Barkjohn nearby smoke, Rubidoux, NCORE).

**Calibration versus ranking.** Concentration calibration returns a corrected PM2.5 value. This work does not change the reported concentration: it ranks individual observations by reference-defined agreement. The score is not a corrected concentration or a calibrated probability.

## Repository metadata (planned)

* Full title (used for the article, `CITATION.cff` and any archive metadata): *Development and cross-deployment evaluation of an observation-level reliability score for PurpleAir PM2.5 measurements*.
* Planned GitHub repository, **not yet created and not publicly accessible**: owner `Param2309`, name `observation-level-reliability-score-for-purpleair-pm2-5`, planned URL https://github.com/Param2309/observation-level-reliability-score-for-purpleair-pm2-5. The slug is used only for the repository name and URL.
* No release version, release date or DOI exists yet.

## Status

Pre-release, unpublished, no DOI. The archived analysis executes deterministically from the specified analysis inputs. Public-source preprocessing is reproduced for the Barkjohn and India datasets; the Rubidoux/NCORE raw-to-paired stage remains a documented exception. Details: `data/README.md`, `DATA_SOURCES.csv`, `docs/reproducibility.md`.

## Requirements and installation

Python 3.13 (tested; 3.11 or later should work). poppler (`pdftoppm`, `pdfimages`) is needed only for the figure-comparison step. A TeX distribution with `pdflatex` and `bibtex` is needed only to compile the manuscript.

    python -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt -e .
    pip install pytest                       # for the lightweight tests

## Inputs

Inputs are not distributed here (source terms and exclusions are in `DATA_LICENSES.md`). Obtain them as described in `data/README.md`, then

    export PURPLEAIR_DATA_ROOT=/path/to/data_root

* Downloaded from the public providers: development corpus (Zenodo), Phoenix files (EPA), Barkjohn raw archive (EPA), Campmier workbook (Dryad).
* Rebuilt by scripts here: Barkjohn hourly tables (`scripts/preprocessing/build_barkjohn_hourly.py`) and the India table (`prepare_india.py`).
* To be obtained by the user from PurpleAir: the Rubidoux/NCORE paired files (`external/coordinate_pairs/`) are PurpleAir API-derived and are not redistributed; the acquisition tool is `scripts/preprocessing/ext_sites.py`, which needs the user's own PurpleAir API key in `PURPLEAIR_KEY`. Their raw-to-paired stage is a documented reproducibility exception.

## Run

    PURPLEAIR_DATA_ROOT=/path/to/data_root ./run_all.sh

Expected runtime about 5 minutes on 2 CPU cores (the day-block bootstrap in Table 4 dominates). Lightweight checks only (seconds): `pytest -q tests`.

All random seeds are fixed (42 unless stated in the scripts); two executions of the pipeline wrote identical result tables.

## Outputs

`results/tables/` (Tables 1-5, figure data, key claims), `results/figures/` (Figures 1-4, PDF and PNG), `results/figure_comparison/` (original versus regenerated figures), `results/verification_matrix.csv` (regenerated values against the numbers printed in v53), `provenance/` (checksums and manifests), `reports/` (audit reports).

## Which script produces what

| Item | Script |
|---|---|
| LOSO scores (all models) | `scripts/evaluate/run_loso.py` |
| Table 1 | `scripts/tables/table1.py` |
| Table 2 | `scripts/tables/table2.py` |
| Tables 3 and 5 | `scripts/tables/table3_table5.py` |
| Table 4 | `scripts/tables/table4.py` |
| Figures 1-4 | `scripts/figures/fig1.py` ... `fig4.py` |
| Numerical claims in Abstract/Results/Discussion | `scripts/evaluate/key_claims.py` |
| Comparison with the manuscript | `scripts/verification/` |

The full mapping, with inputs and output files, is in `docs/traceability.md`.

## Directory structure

    src/purpleair_reliability/   config, loaders, model, metrics, plotting helpers
    scripts/preprocessing/       Barkjohn hourly build, India conversion, PurpleAir/AQS pairing tool
    scripts/evaluate, tables, figures, verification/
    tests/                       lightweight checks
    configs/model.yaml           frozen settings (documentation; code is authoritative)
    manuscript/                  locked v53 LaTeX project (compiles with the Copernicus class)
    provenance/                  checksums, candidate lists, rebuild logs, original v51 figure PDFs
    reports/                     verification and provenance reports
    data/                        data documentation (raw data are git-ignored)
    results/                     regenerated tables and figures

## Known preprocessing exceptions

1. The original Barkjohn preprocessing script was not recovered. The rebuild script reproduces both archived tables exactly, but the record classification is taken from the manuscript.
2. Rubidoux/NCORE: raw PurpleAir extracts, AQS files and manual-trimming records were not archived; the paired files are used as archived analysis inputs (documented exception).
3. Figures 1-3 plotting scripts are reconstructions (the originals were lost); they match the v51 figures in plotted values and text, not pixel for pixel.
4. Phoenix: only channel-A ATM PM2.5 and RH are available in the archived files.

## Compiling the manuscript

    cd manuscript && pdflatex main && bibtex main && pdflatex main && pdflatex main

## Licence and citation

Code: BSD-3-Clause (`LICENSE`). Manuscript figures 1-4 (author-generated): CC BY 4.0 (`manuscript/figures/LICENSE_FIGURES.md`). Data licences are separate and unchanged (`DATA_LICENSES.md`); PurpleAir API-derived data are not redistributed. Cite the article; `CITATION.cff` carries the software citation without a DOI until an archived release exists.
