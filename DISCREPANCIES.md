# Discrepancies and open items

Each item gives: claim, reproduced value, script and output, reason, resolution, and whether a conclusion changes.
The manuscript and Supplement were not edited. Of 556 printed numbers, 553 match and 3 cannot be reproduced; none is a mismatch.

## 1. Table 5, training sites, 10-25 band, upper confidence limit

- **Claim:** +0.12 (Table 5, training sites, 10-25, 95% interval 0.04 to 0.12).
- **Reproduced value:** 0.1155, which rounds to 0.12. With an independently seeded bootstrap for each row the same limit is 0.1143 and prints as 0.11.
- **Script and output:** `scripts/06_table5_rh_bands.py` (`build_all`), `results/tables/table5_rh_bands.csv`.
- **Reason:** the printed limits come from one random stream consumed in the order dataset, band, comparison. The printed value is reproduced only with that order.
- **Resolution:** the stream order is implemented and documented in the script; no manuscript change needed. The Methods could add one sentence that bootstrap draws share one seeded stream.
- **Conclusion changes:** no.

## 2. Supplement Table S2, training pooled interval: resampling unit

- **Claim:** the Supplement text describes site resampling for the training intervals; the pooled training difference interval is printed as 0.325 to 0.351.
- **Reproduced value:** 0.3253 to 0.3510, obtained by resampling 1,000 calendar days of the pooled training data (seed 42). Resampling the 12 sites instead gives 0.2996 to 0.3953.
- **Script and output:** `supplement/blumi/blumi_comparison.py`, `results/tables/blumi_table_s2.csv`.
- **Reason:** the printed interval comes from day-block resampling. The mean-of-12-sites row uses site resampling (0.330 to 0.422 reproduced).
- **Resolution:** the code follows the printed numbers. The Supplement sentence should say that the pooled training interval uses day resampling. Author decision.
- **Conclusion changes:** no.

## 3. Supplement S4: R run of the original BLUM-i function

- **Claim:** the original R function applied to 177,754 observations agrees with the Python port on all defined cells except one floating-point tie.
- **Reproduced value:** CANNOT REPRODUCE. R is not installed in the build environment.
- **Script and output:** none. The Python port reproduces all 3,013 distributed example observations exactly (`supplement/blumi/blumi_comparison.py`, `results/tables/blumi_example_check.csv`). The three dataset sizes (157,085 + 2,085 + 18,584) sum to 177,754.
- **Reason:** no R runtime; the R result exists only in the Supplement text.
- **Resolution:** left as documented. Needs the authors' original R output or an R run.
- **Conclusion changes:** no (every BLUM-i number in S2-S5 is computed with the Python port).

## 4. Supplement Table S1: Python patch version

- **Claim:** Python 3.13.16.
- **Reproduced value:** the pinned-package run here used Python 3.13.18. R 4.3.3 listed in S1 is not used or installed (see item 3).
- **Script and output:** `results/verification/environment.txt`.
- **Resolution:** all package versions match; the patch release differs. Update S1 or run on 3.13.16. No numerical differences were found between the first and second full runs here.
- **Conclusion changes:** no.

## 5. Supplement S1.2: count of zero PurpleAir readings

- **Claim:** 12 observations with a PurpleAir reading of zero.
- **Reproduced value:** 12 in the documented-collocation table; the nearby-reference table contains 30.
- **Script and output:** `scripts/00_prepare_inputs.py`, `results/tables/dataset_construction_counts.csv`.
- **Reason:** the sentence does not say which table.
- **Resolution:** suggest naming the table. Author decision.
- **Conclusion changes:** no.

## 6. Supplement Table S5, "HGB on observations with undefined BLUM-i cells": unit eligibility

- **Claim:** training mean 0.799 for this row.
- **Reproduced value:** 0.799 with units of at least 30 observations and at least 5 per class; the Supplement does not state the eligibility rule for this row.
- **Script and output:** `supplement/blumi/blumi_sensitivity.py`, `results/tables/blumi_sensitivity_s5.csv`.
- **Reason:** rule inferred from the printed value.
- **Resolution:** state the rule in the Supplement. Author decision.
- **Conclusion changes:** no.

## 7. Supplement S3.2: Phoenix temperature description

- **Claim:** Supplement text on the Phoenix temperature field and units.
- **Reproduced value:** the `Temp` column is used as supplied (range 52 to 111; the data dictionary labels it in degrees Fahrenheit).
- **Script and output:** `scripts/00_prepare_inputs.py`, `dataset_construction_counts.csv`.
- **Reason:** the sentence should be checked against the data dictionary wording.
- **Resolution:** flagged for the authors.
- **Conclusion changes:** no.

## 8. Results with no archived original script

The Optuna search (S9), the r >= 3 and r >= 5 reference-floor check, the tolerance sensitivity, the Sarasota exclusion and the India retention numbers had no saved original script. New scripts were written from the Methods and Supplement text and every printed number matched. Figure 3 was likewise regenerated from saved values because its original plotting script was not available.
These scripts are labelled in `CODE_AUDIT.csv`. No result relies only on an archived output.

## 9. Figure 1 source

Figure 1 is a static PDF. The only TikZ source supplied (`figure_arch.tex`, and an older `figure1_information_flow.tex`) does not match the layout and labels of the Figure 1 in the paper, so neither was kept. Figure 1 is not regenerable from code.

## 10. Reproducibility sentence (standing wording versus current manuscript)

The earlier standing wording, which named a Rubidoux/NCORE raw-to-paired stage as a documented exception, refers to data that the current manuscript does not use (no Rubidoux/NCORE or API data). It was not used. The README states instead that the analysis executes deterministically from the specified inputs and that preprocessing from the public sources is included. Authors should confirm the wording for the paper.

## 11. Unresolved / not changed

- Manuscript code-availability text names a GitHub URL and a Zenodo DOI. Nothing was pushed, released or archived here.
- The licence of the training dataset and the BLUM-i archive is unverified (see `DATA_LICENSES.md`).
