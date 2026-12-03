#!/usr/bin/env python
"""Single entry point for the analysis.

    python run.py main             build analysis tables from raw inputs; leave-one-site-out scores; frozen-model scores
    python run.py supplement       Supplement analyses (BLUM-i comparison, selection, sensitivity; Optuna search)
    python run.py tables-figures   rebuild every table and figure of the main text from the saved scores
    python run.py verify           compare all regenerated numbers with the manuscript (writes MANUSCRIPT_NUMBER_INVENTORY.csv)
    python run.py all              the four steps above in the order main, tables-figures, supplement, verify

Input data location: PURPLEAIR_DATA_ROOT (default data/); output location: PURPLEAIR_RESULTS (default results/). See README.md.
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = {
    "main": ["scripts/00_prepare_inputs.py", "scripts/01_run_loso.py", "scripts/02_frozen_scores.py"],
    "tables-figures": ["scripts/03_table2_datasets.py", "scripts/04_table3_loso.py", "scripts/05_table4_external.py", "scripts/06_table5_rh_bands.py",
                       "scripts/07_table6_retention_review.py", "scripts/08_sensitivity_reference_floor.py", "scripts/09_sensitivity_tolerance.py",
                       "scripts/10_sensitivity_sarasota.py", "scripts/11_figure2_loso.py", "scripts/12_figure3_external.py", "scripts/13_figure4_score_and_coverage.py"],
    "supplement": ["supplement/blumi/blumi_comparison.py", "supplement/blumi/blumi_selection.py", "supplement/blumi/blumi_sensitivity.py", "supplement/optuna/optuna_sensitivity.py"],
    "verify": ["scripts/verification/verify_against_manuscript.py"],
}


def run(step):
    for script in STEPS[step]:
        t0 = time.time()
        print(f"\n=== {script}", flush=True)
        subprocess.run([sys.executable, str(ROOT / script)], cwd=ROOT, check=True)
        print(f"--- {script} finished in {time.time() - t0:.0f} s", flush=True)


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "all":
        for s in ["main", "tables-figures", "supplement", "verify"]:
            run(s)
    elif cmd in STEPS:
        run(cmd)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
