"""Table 2: external dataset sample sizes, agreement prevalence, number of sensors/records and measurement period.
Input: results/intermediate/frozen_scores.csv.gz. Output: results/tables/table2_datasets.csv
N counts observations with r >= 1 ug m-3 and complete reading, RH and reference (the loaders' filters).
"""
import pandas as pd

from purpleair_reliability import config as cfg


def main():
    F = pd.read_csv(cfg.INTERMEDIATE / "frozen_scores.csv.gz", parse_dates=["t"])
    rows = []
    def add(name, d):
        rows.append(dict(dataset=name, N=len(d), prevalence=round(d.y.mean(), 3), sensors=d.sensor.nunique(), records=d.unit.nunique(),
                         start=d.t.min(), end=d.t.max()))
    add("Phoenix", F[F.group == "phoenix"])
    add("Ambient collocations", F[F.group == "ambient"])
    add("Documented smoke collocations", F[F.group == "smoke_documented"])
    add("Nearby-reference smoke records", F[F.group == "smoke_nearby"])
    for c in ["Delhi", "Bengaluru", "Hamirpur"]:
        add(f"India, {c}", F[(F.group == "india") & (F.unit == c)])
    add("Three US groups combined", F[F.group.isin(["ambient", "smoke_documented", "smoke_nearby"])])
    T = pd.DataFrame(rows)
    T.to_csv(cfg.TABLES / "table2_datasets.csv", index=False)
    print(T.to_string(index=False))


if __name__ == "__main__":
    main()
