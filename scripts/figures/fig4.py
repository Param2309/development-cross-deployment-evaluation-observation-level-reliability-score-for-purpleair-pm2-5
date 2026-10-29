"""Figure 4: frozen ROC-AUC against the held-out development sites.
(a) documented collocations; (b) exploratory proximity tests (not documented collocations, not exchangeable with panel a).
Error bars: day-block 95% bootstrap CIs. Inputs: results/tables/table4.csv and results/tables/table2_site_values.csv. Output: results/figures/figure4.{pdf,png}
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from purpleair_reliability import config as cfg
from purpleair_reliability.plotting import BLUE, GREEN, ORANGE, PURPLE, apply_style, save

BAND, BLACK, RED, GREY = "#E4EAF0", "#222222", "#B03A2E", "#8C8C8C"


def point(ax, x, r, marker, colour, mfc=None, dx=0.17, ms=6.2):
    ax.errorbar(x, r.auc_primary, yerr=[[r.auc_primary - r.ci_lo], [r.ci_hi - r.auc_primary]], fmt=marker, color=colour, mfc=mfc or colour,
                mew=1.4, capsize=3, ms=ms, lw=1.5, zorder=3)
    ax.text(x + dx, r.auc_primary, f"{r.auc_primary:.3f}", va="center", fontsize=8)


def main():
    T = pd.read_csv(cfg.TABLES / "table4.csv").set_index("row")
    S = pd.read_csv(cfg.TABLES / "table2_site_values.csv")
    apply_style()
    plt.rcParams.update({"font.size": 9, "xtick.labelsize": 8, "ytick.labelsize": 8.5, "legend.fontsize": 8})
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.6, 3.9), sharey=True, gridspec_kw={"width_ratios": [8, 4.2], "wspace": 0.06})
    for ax in (a, b):
        ax.axhline(0.5, color=RED, lw=0.8, ls="--", zorder=1)
        ax.yaxis.grid(True, color="#EEEEEE", lw=0.5); ax.set_axisbelow(True)
    v = S.auc_HGB_PA_RH
    a.axhspan(v.min(), v.max(), color=BAND, lw=0, zorder=0, label=f"range of held-out development sites ({v.min():.2f}–{v.max():.2f})")
    a.scatter(np.random.default_rng(1).uniform(-0.2, 0.2, len(S)), v, s=13, color=GREY, alpha=0.85, zorder=3, lw=0, label=f"held-out development site (n = {len(S)})")
    a.hlines(v.mean(), -0.32, 0.32, color=BLACK, lw=1.5, zorder=4)
    a.text(0.37, v.mean(), f"mean {v.mean():.3f}", va="center", fontsize=8)
    point(a, 1, T.loc["Phoenix (3 sensors pooled)"], "o", BLUE)
    point(a, 2, T.loc["Barkjohn ambient, pooled (13 cities)"], "s", GREEN)
    point(a, 3, T.loc["Barkjohn smoke, collocated, pooled (5 records)"], "s", GREEN)
    for x, c in [(4.3, "Bengaluru"), (5.3, "Delhi"), (6.3, "Hamirpur")]:
        point(a, x, T.loc[f"India, {c}"], "D", ORANGE, ms=5.6)
    a.axvline(3.65, color="#BBBBBB", lw=0.5, ls=":", zorder=0); a.axvline(0.5, color="#BBBBBB", lw=0.5, ls=":", zorder=0)
    a.set_xticks([0, 1, 2, 3, 4.3, 5.3, 6.3])
    a.set_xticklabels(["Develop-\nment\n(12 sites)", "Phoenix\n(3 sensors)", "Barkjohn\nambient\n(13 cities)", "Barkjohn\nsmoke,\ncollocated\n(5 records)", "India\nBengaluru", "India\nDelhi", "India\nHamirpur"])
    a.set_title("(a) Documented collocations (India: site-level averages of 2–3 units)", loc="left", fontsize=9, pad=6)
    a.set_xlim(-0.55, 6.9); a.set_ylabel("ROC-AUC"); a.set_ylim(0.25, 1.0); a.set_yticks(np.arange(0.3, 1.01, 0.1))
    a.legend(loc="lower left", frameon=False, handlelength=1.4, bbox_to_anchor=(0, 0.02))
    point(b, 0, T.loc["Rubidoux, 4 sensors pooled (1 site)"], "^", PURPLE)
    point(b, 1, T.loc["NCORE (1 sensor)"], "^", PURPLE)
    point(b, 2.1, T.loc["Barkjohn smoke, nearby, pooled (10 cities)"], "^", GREEN, mfc="white", ms=6.5)
    b.set_xticks([0, 1, 2.1]); b.set_xticklabels(["Rubidoux\n(1 site,\n4 sensors)", "NCORE\n(1 site,\n1 sensor)", "Barkjohn\nsmoke,\nnearby\n(10 cities)"])
    b.text(0.5, 0.97, "Coordinate-matched\n0–10 m", ha="center", va="top", fontsize=8, color="#444444")
    b.text(2.1, 0.97, "Nearby\nreference", ha="center", va="top", fontsize=8, color="#444444")
    b.set_title("(b) Exploratory proximity tests", loc="left", fontsize=9, pad=6)
    b.set_xlim(-0.55, 2.8); b.tick_params(left=False); b.axvline(1.55, color="#BBBBBB", lw=0.5, ls=":", zorder=0)
    b.text(2.75, 0.505, "chance", color=RED, fontsize=8, ha="right", va="bottom")
    save(fig, "figure4", cfg.FIGURES)


if __name__ == "__main__":
    main()
