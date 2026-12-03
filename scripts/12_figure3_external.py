"""Figure 3: primary-model ROC-AUC at the held-out training sites and the external evaluation datasets.
Grey points: the 12 held-out training sites (horizontal line = their mean, shaded band = observed range). External points with 95% day-block bootstrap CIs:
Phoenix (3 sensors pooled), U.S. ambient and documented smoke collocations (pooled over 13 and 5 records), Bengaluru, Delhi and Hamirpur, and the nearby-reference
smoke records (pooled over 10 records; separated by the dotted line because they are not documented collocations).
Inputs: results/tables/table3_site_values.csv, table4_external.csv. Outputs: results/figures/figure3.{pdf,png}, results/tables/figure3_data.csv
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.plotting import BLUE, GREEN, GREY, ORANGE, apply_style, axes_pt, page_figure, save_page

COLUMNS = [  # (table4 row, tick label, colour, marker, filled)
    ("Phoenix (3 sensors pooled)", "Phoenix\n(3 sensors)", BLUE, "o", True),
    ("Ambient collocations, pooled (13 records)", "Ambient\ncollocations\n(13 records)", GREEN, "s", True),
    ("Documented smoke collocations, pooled (5 records)", "Documented\nsmoke\ncollocations\n(5 records)", GREEN, "s", True),
    ("India, Bengaluru", "Bengaluru", ORANGE, "D", True),
    ("India, Delhi", "Delhi", ORANGE, "D", True),
    ("India, Hamirpur", "Hamirpur", ORANGE, "D", True),
    ("Nearby-reference smoke records, pooled (10 records)", "Nearby-reference\nsmoke records\n(10 records)", GREEN, "^", False),
]


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    S = pd.read_csv(cfg.TABLES / "table3_site_values.csv")
    T = pd.read_csv(cfg.TABLES / "table4_external.csv").set_index("row")
    site = S.auc_HGB_PA_RH.values
    rows = [dict(column="Training sites (mean)", value=site.mean(), ci_lo=site.min(), ci_hi=site.max())]
    for key, *_ in COLUMNS:
        r = T.loc[key]
        rows.append(dict(column=key, value=r.auc_primary, ci_lo=r.ci_lo, ci_hi=r.ci_hi))
    pd.DataFrame(rows).to_csv(cfg.TABLES / "figure3_data.csv", index=False)

    apply_style()
    fig = page_figure(512, 332)
    ax = axes_pt(fig, 37.2, 41.0, 501.0, 314.0)
    ax.set_xlim(-0.553, 7.612); ax.set_ylim(0.45, 1.0)
    ax.grid(axis="y", color="#EAEAEA", lw=0.6, zorder=0); ax.set_axisbelow(True)
    ax.axhspan(site.min(), site.max(), color="#E3E3E3", lw=0, zorder=1)
    ax.axhline(0.5, color="#333333", ls=(0, (4, 3)), lw=1.0, zorder=2)
    jit = np.random.default_rng(cfg.SEED).uniform(-0.15, 0.15, len(site))
    ax.scatter(0 + jit, np.sort(site), s=15, color=GREY, lw=0, zorder=3)
    ax.plot([-0.3, 0.3], [site.mean()] * 2, color="#222222", lw=2.2, zorder=4, solid_capstyle="butt")
    ax.axvline(6.5, color="#AAAAAA", ls=":", lw=0.9, ymax=0.62 if False else 1.0, zorder=2)
    ticks = [(0, "Training sites\n(n = 12)")]
    for i, (key, lab, colour, mk, filled) in enumerate(COLUMNS, start=1):
        r = T.loc[key]
        ax.errorbar(i, r.auc_primary, yerr=[[r.auc_primary - r.ci_lo], [r.ci_hi - r.auc_primary]], fmt="none", ecolor=colour, elinewidth=1.5, capsize=3.6, capthick=1.5, zorder=5)
        ax.scatter(i, r.auc_primary, s=30 if mk != "^" else 34, marker=mk, color=colour if filled else "white", edgecolor=colour, linewidth=1.3, zorder=6)
        ax.text(i + 0.2, r.auc_primary, f"{r.auc_primary:.3f}", va="center", ha="left", fontsize=8.1, color="#111111")
        ticks.append((i, lab))
    ax.set_xticks([t[0] for t in ticks]); ax.set_xticklabels([t[1] for t in ticks], fontsize=8.1, linespacing=1.1)
    ax.set_yticks(np.arange(0.5, 1.001, 0.1)); ax.set_ylabel("ROC-AUC")
    ax.tick_params(axis="x", length=3)
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    ax.legend(handles=[Line2D([0], [0], color="#222222", lw=2.2, label=f"training-site mean ({site.mean():.3f})"),
                       Patch(facecolor="#E3E3E3", label=f"training-site range ({site.min():.3f}–{site.max():.3f})"),
                       Line2D([0], [0], color="#333333", ls=(0, (4, 3)), lw=1.0, label="chance (0.5)")],
              loc="upper right", frameon=False, fontsize=8.1, handlelength=2.0, borderpad=0.2, labelspacing=0.35)
    save_page(fig, "figure3", cfg.FIGURES)
    print(pd.DataFrame(rows).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
