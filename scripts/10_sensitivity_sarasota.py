"""Sarasota exclusion (Sect. 3.2): Sarasota shares an AQS reference monitor with a training site, so the pooled U.S. ambient ROC-AUC of the frozen
primary model is recomputed without it (12 of 13 ambient records), with a 95% day-block bootstrap CI (1,000 resamples, seed 42).
Input: results/intermediate/frozen_scores.csv.gz. Output: results/tables/sensitivity_sarasota.csv
"""
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.metrics import auc, day_block_ci


def main():
    F = pd.read_csv(cfg.INTERMEDIATE / "frozen_scores.csv.gz", parse_dates=["t"])
    A = F[F.group == "ambient"]
    X = A[A.unit != "Sarasota"]
    lo, hi = day_block_ci(X.t, X.y.values, X.s_HGB_PA_RH.values)
    T = pd.DataFrame([dict(n_all=len(A), records_all=A.unit.nunique(), auc_all=auc(A.y, A.s_HGB_PA_RH), n_excluding_sarasota=len(X), records_excluding_sarasota=X.unit.nunique(),
                           auc_excluding_sarasota=auc(X.y, X.s_HGB_PA_RH), ci_lo=lo, ci_hi=hi, difference=auc(A.y, A.s_HGB_PA_RH) - auc(X.y, X.s_HGB_PA_RH))])
    T.to_csv(cfg.TABLES / "sensitivity_sarasota.csv", index=False)
    print(T.round(4).T.to_string())


if __name__ == "__main__":
    main()
