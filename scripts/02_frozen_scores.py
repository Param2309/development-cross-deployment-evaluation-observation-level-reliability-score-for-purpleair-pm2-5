"""Fit the models once on all 12 training sites (157,085 observations) and score every external observation without refitting.

Output: results/intermediate/frozen_scores.csv.gz with columns group, unit, sensor, t, PA, RH, Ref, y, T and the four scores
(s_HGB_PA_RH, s_HGB_PA, s_Logistic, s_Monotone). Groups: phoenix, ambient, smoke_documented, smoke_nearby, india.
`unit` is the evaluation unit used for equal-weight summaries: Phoenix (one deployment), a U.S. city/record, or an Indian site.
"""
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.data import load_india, load_phoenix, load_training, load_us_documented, load_us_nearby
from purpleair_reliability.models import fit_models


def main():
    cfg.INTERMEDIATE.mkdir(parents=True, exist_ok=True)
    M = fit_models(load_training())
    b1, b2 = load_us_documented(), load_us_nearby()
    amb1, amb2 = b1[~b1.smoke], b2[~b2.smoke]
    assert amb1[["city", "sensor", "t", "PA", "RH", "Ref"]].reset_index(drop=True).equals(amb2[["city", "sensor", "t", "PA", "RH", "Ref"]].reset_index(drop=True)), "ambient rows differ between the two U.S. tables"
    parts = []
    for grp, d, unit in [("phoenix", load_phoenix(), None), ("ambient", amb1, "city"), ("smoke_documented", b1[b1.smoke], "city"),
                         ("smoke_nearby", b2[b2.smoke], "city"), ("india", load_india(), "City")]:
        d = d.copy()
        d["unit"] = "Phoenix" if unit is None else d[unit]
        d["group"] = grp
        for key in ["HGB_PA_RH", "HGB_PA", "Logistic", "Monotone"]:
            d["s_" + key] = M[key](d)
        if "T" not in d:
            d["T"] = float("nan")
        parts.append(d[["group", "unit", "sensor", "t", "PA", "RH", "Ref", "y", "T"] + [c for c in d.columns if c.startswith("s_")]])
    F = pd.concat(parts, ignore_index=True)
    F.to_csv(cfg.INTERMEDIATE / "frozen_scores.csv.gz", index=False, compression=cfg.GZIP)
    print(F.groupby("group").agg(n=("y", "size"), units=("unit", "nunique"), prevalence=("y", "mean")).round(3))


if __name__ == "__main__":
    main()
