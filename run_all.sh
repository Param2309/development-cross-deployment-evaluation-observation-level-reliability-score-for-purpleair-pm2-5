#!/usr/bin/env bash
# Regenerate every table, figure and verification output from the input data.
# Requires: PURPLEAIR_DATA_ROOT pointing at the data layout in data/README.md; `pip install -e .` done.
# Optional: PURPLEAIR_RESULTS to write somewhere other than ./results
set -euo pipefail
cd "$(dirname "$0")"
run() { echo "== $*"; python "$@"; }

run scripts/evaluate/run_loso.py            # LOSO scores for all models (about 1 min)
run scripts/tables/table1.py
run scripts/tables/table2.py
run scripts/tables/table3_table5.py
run scripts/tables/table4.py                # day-block bootstrap; several minutes
run scripts/evaluate/key_claims.py
for f in 1 2 3 4; do run scripts/figures/fig$f.py; done
run scripts/verification/compare_figures.py # needs poppler (pdftoppm, pdfimages)
run scripts/verification/verify_against_manuscript.py
