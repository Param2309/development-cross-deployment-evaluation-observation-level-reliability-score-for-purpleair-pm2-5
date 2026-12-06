# Observation-level reliability score for PurpleAir PM2.5 measurements

This repository contains the code, result tables, figures, and verification materials for our manuscript, *Development and cross-deployment evaluation of an observation-level reliability score for PurpleAir PM2.5 measurements* by Anand, Yaqoob, and Chaudhry, submitted to *Atmospheric Measurement Techniques*, and its Supplement.

## Study question

Can hourly PurpleAir readings be ranked by how closely they are expected to agree with a reference monitor, using only the reported concentration and relative humidity (RH)? We developed the score on one set of sites, tested it at sites excluded from model fitting, and applied it to other datasets without refitting.

## Reliability score

The score is the output of a scikit-learn `HistGradientBoostingClassifier` trained on the PurpleAir reading and RH. In the training dataset, the reading is the mean of the CF=1 measurements from channels A and B.

The training label is 1 when the reading is within 50% of the paired reference concentration, and 0 otherwise:

`y = 1` when `|x - r| / r <= 0.5`; otherwise `y = 0`, where `r` is at least 1 µg m⁻³.

The score ranks readings by expected agreement. It does not correct the reported PM2.5 concentration and is not a calibrated probability. We evaluate the order of the scores, not whether their values correspond to specific probabilities. Retention and review analyses use ranks within each dataset or reading band.

We evaluated the model using leave-one-site-out (LOSO) validation across 12 U.S. training sites. We then applied it without refitting to Phoenix, U.S. ambient and smoke records, and three sites in India.

## Datasets

| Group | Data used |
|---|---|
| Training dataset | 157,085 hourly observations from 18 sensors at 12 AQS sites in six U.S. states (Mathieu-Campbell et al., 2024) |
| Phoenix | 2,085 sensor-hours from three sensors paired with a T640X reference at the EPA Durango collocation |
| U.S. ambient collocations | 13 records |
| Documented smoke collocations | Five U.S. records with a collocated reference during smoke |
| Nearby-reference smoke records | Ten U.S. records paired with a nearby reference monitor. These remain separate from the documented smoke collocations. |
| India | Delhi, Bengaluru, and Hamirpur, with PurpleAir readings paired with BAM measurements (Campmier et al., 2023) |
| BLUM-i | The published lookup and examples, used only in the Supplement (Caseiro et al., 2022) |

Pooled and equal-weight results are reported separately. We also distinguish results using all observations from results using only observations for which BLUM-i returns a score.

Dataset sources, DOIs, filenames, checksums, and variables are listed in [`data/README.md`](data/README.md). The training-data entry uses DOI `10.5281/zenodo.14109565`. The related PurpleAir Bias Correction software release is DOI `10.5281/zenodo.14109566`. Source datasets are not included in this repository.

## Reproducing the analysis

Use Python 3.13 and the package versions pinned in `requirements.txt`. Download the required source files listed in [`data/README.md`](data/README.md) and place them in the specified folders before running the analyses.

Create and install the environment:

```bash
python -m venv .venv
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Then install the packages and repository:

```bash
pip install -r requirements.txt
pip install -e .
```

Run the analyses from the repository root, in this order:

```bash
python run.py main
python run.py tables-figures
python run.py supplement
python run.py verify
```

The verification command compares regenerated values with the manuscript and writes `MANUSCRIPT_NUMBER_INVENTORY.csv`. Run the tests with:

```bash
python -m pytest tests
```

See [`config/README.md`](config/README.md) for using a data location outside the repository.

## Repository contents

```text
run.py                         Main command-line entry point
config/                        File-location notes and example environment file
data/                           Data sources, checksums, and input instructions
src/purpleair_reliability/      Shared data-loading, model, metric, selection, BLUM-i, and plotting code
scripts/                        Numbered analysis scripts and verification scripts
supplement/blumi/               BLUM-i comparison, selection, and sensitivity analyses
supplement/optuna/              Optuna sensitivity analysis
results/tables/                 Tables underlying the manuscript and Supplement
results/figures/                Figures 2–4 (regenerated) and Figure 1 (static)
results/intermediate/           Row-level scores; ignored by Git
results/verification/           Verification summary and software versions
tests/                           Unit tests using synthetic data
MANUSCRIPT_NUMBER_INVENTORY.csv Reported numbers and their regenerated values and match status
CODE_AUDIT.csv                  Summary of the code and analysis scripts
DISCREPANCIES.md                Items that could not be fully reproduced or verified
MANUSCRIPT_RESULTS_CHECK.md     Comparison of regenerated results with the manuscript
```

## Verification and limitations

The verification inventory records whether each manuscript number matched the regenerated value exactly, after rounding, or could not be reproduced. `MANUSCRIPT_RESULTS_CHECK.md` and `DISCREPANCIES.md` describe the comparison and its limitations.

Figure 1 was created in draw.io and is included as a PDF; it is not generated by the analysis code. The Supplement reports a comparison with the original R implementation of BLUM-i; that R run is not repeated by this repository. The Python implementation matches the distributed BLUM-i examples.

The source datasets retain their original terms and are not redistributed here. See [`DATA_LICENSES.md`](DATA_LICENSES.md) for the licence information recorded for the code, figures, and data sources.

## Citation and licence

Cite the associated manuscript when using this code; see [`CITATION.cff`](CITATION.cff). The analysis code is licensed under BSD-3-Clause; see [`LICENSE`](LICENSE). Third-party data are subject to their original terms.
