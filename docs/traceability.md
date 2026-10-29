# Traceability: manuscript item -> script -> output

All commands run from the repository root after `pip install -e .` with `PURPLEAIR_DATA_ROOT` set. `run_all.sh` runs everything in this order. `run_loso.py` must run first (the tables and figures read `results/intermediate/loso_scores.csv.gz`).

| Item | Script | Main inputs | Output |
|---|---|---|---|
| LOSO scores (all models) | `scripts/evaluate/run_loso.py` | development file | `results/intermediate/loso_scores.csv.gz` |
| Table 1 | `scripts/tables/table1.py` | all evaluation units | `results/tables/table1.csv` |
| Table 2 and paired comparisons | `scripts/tables/table2.py` | LOSO scores | `table2_summary.csv`, `table2_paired_vs_hgb.csv`, `table2_site_values.csv` |
| Table 3 | `scripts/tables/table3_table5.py` | LOSO scores, Barkjohn collocated | `table3.csv` |
| Table 4 | `scripts/tables/table4.py` | frozen model, all external units | `table4.csv`, `table4_rubidoux_sensors.csv`, `table4_barkjohn_cities.csv` |
| Table 5 | `scripts/tables/table3_table5.py` | LOSO scores, Barkjohn collocated | `table5.csv`, `table5_all_comparisons.csv` |
| Figure 1 | `scripts/figures/fig1.py` | none (vector diagram) | `results/figures/figure1.pdf/.png` |
| Figure 2 | `scripts/figures/fig2.py` | LOSO scores | `figure2.pdf/.png`, `figure2_data_panel_{a,b,c}.csv` |
| Figure 3 | `scripts/figures/fig3.py` | LOSO scores, model fitted on all development rows | `figure3.pdf/.png`, `figure3_data_panel_*.csv` |
| Figure 4 | `scripts/figures/fig4.py` | `table4.csv`, `table2_site_values.csv` | `figure4.pdf/.png` |
| Abstract / Results / Discussion / Conclusions numbers | `scripts/evaluate/key_claims.py` | LOSO scores, external units | `key_claims.csv`, `qc_flag_units_*.csv` |
| Comparison with the manuscript | `scripts/verification/verify_against_manuscript.py` | all tables above | `results/verification_matrix.csv` |
| Figure comparison with the original v51 PDFs | `scripts/verification/compare_figures.py` | `provenance/v51_original_figures/*.pdf` | `results/figure_comparison/` |

Manuscript figure numbers map to files as: Fig. 1 `figure_arch.pdf`, Fig. 2 `figure_loso.pdf`, Fig. 3 `figure_dep.pdf`, Fig. 4 `figure1.pdf` (file names in `manuscript/figures/`; the original v51 PDFs are in `provenance/v51_original_figures/`).

## Conventions that matter when reading the outputs

* Table 2 and Figure 2c use the same estimator: the mean over sites of per-site relative-error reductions, computed with `metrics.err_cut` (stable sort, k = round(n x fraction)). v53 Figure 2c was regenerated this way; the v51 figure plotted a ratio of site-mean errors.
* Figure 3b's within-band AUC uses eligibility n >= 100 per band with both classes present (>= 3 sites); Table 5 uses n >= 60 and >= 15 per class (>= 3 units).
* Precision lift in the QC-flag text is the mean of unit lifts (1.53, 1.58, 1.35). Pooled-hours and ratio-of-means variants are in `key_claims.csv`.
* The fixed-threshold analysis (v53) uses one threshold, 0.658, the pooled median of all development LOSO scores, applied unchanged to every unit. `key_claims.csv` also keeps the leave-site-out variant used by the v51 development row, for reference only.
