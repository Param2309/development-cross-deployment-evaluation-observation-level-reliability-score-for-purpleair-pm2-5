"""Convert the public Campmier et al. workbook (doi:10.6078/D1RQ70, Campmier_Manuscript_Data.xlsx)
into the long-format table read by the evaluation code.

Usage:
    python scripts/preprocessing/prepare_india.py PATH/TO/Campmier_Manuscript_Data.xlsx [OUT.csv]
Default output: $PURPLEAIR_DATA_ROOT/external/India/pub_long.csv
"""
import sys
from pathlib import Path

import pandas as pd

from purpleair_reliability import config as cfg

RENAME = {"Index": "Timestamp", "BAM (ug/m3)": "BAM", "PA_CF1 (ug/m3)": "PA_CF1", "PA_ATM (ug/m3)": "PA_ATM", "PA_ALT (ug/m3)": "PA_ALT",
          "PA_RH (%)": "PA_RH", "PA_Temperature (\u00b0C)": "PA_T", "PA_DewPoint (\u00b0C)": "PA_DP"}
COLS = ["Timestamp", "BAM", "PA_CF1", "PA_ATM", "PA_ALT", "PA_RH", "PA_T", "PA_DP", "City"]


def main(xlsx, out):
    sheets = pd.read_excel(xlsx, sheet_name=None)
    parts = []
    for name, d in sheets.items():
        d = d.rename(columns=RENAME)
        d["City"] = name
        parts.append(d)
    long = pd.concat(parts, ignore_index=True)
    long = long[COLS]
    out.parent.mkdir(parents=True, exist_ok=True)
    long.to_csv(out, index=False)
    return long


if __name__ == "__main__":
    xlsx = sys.argv[1]
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else cfg.DATA_ROOT / cfg.INDIA_FILE
    long = main(xlsx, out)
    print(long.groupby("City").size()); print(long.columns.tolist()); print(long.head(2))
