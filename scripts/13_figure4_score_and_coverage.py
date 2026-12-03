"""Figure 4: relationship between the score, its inputs and high-concentration coverage.
(a) Score surface of the HGB model fitted to all training sites as a function of the PurpleAir reading (log axis) and RH.
(b) Share of the 775 training observations with reference PM2.5 >= 35 ug m-3 retained by HGB, logistic regression, the monotone rule and random selection
under global 50% retention within each training site.
Inputs: the training data and results/tables/figure4b_high_concentration.csv. Outputs: results/figures/figure4.{pdf,png}, results/tables/figure4_data_surface.csv.gz
"""
import numpy as np
import pandas as pd

from purpleair_reliability import config as cfg
from purpleair_reliability.data import load_training
from purpleair_reliability.models import hgb
from purpleair_reliability.plotting import BLUE, GREY, ORANGE, apply_style, axes_pt, page_figure, save_page, text_pt

PA_GRID = np.logspace(np.log10(1.5), 2, 160)
RH_GRID = np.linspace(15, 90, 100)


def main():
    cfg.TABLES.mkdir(parents=True, exist_ok=True)
    D = load_training()
    m = hgb().fit(D[["PA", "RH"]].values, D.y.values)
    X, Y = np.meshgrid(PA_GRID, RH_GRID)
    Z = m.predict_proba(np.c_[X.ravel(), Y.ravel()])[:, 1].reshape(X.shape)
    pd.DataFrame(Z, index=RH_GRID, columns=PA_GRID).to_csv(cfg.TABLES / "figure4_data_surface.csv.gz", compression=cfg.GZIP)
    K = pd.read_csv(cfg.TABLES / "figure4b_high_concentration.csv")

    apply_style()
    fig = page_figure(464.274, 206.0)
    a = axes_pt(fig, 36.0, 80.0, 198.0, 186.0)
    cax = axes_pt(fig, 205.0, 80.0, 215.0, 186.0)
    b = axes_pt(fig, 322.0, 80.0, 452.0, 186.0)
    mesh = a.pcolormesh(PA_GRID, RH_GRID, Z, cmap="viridis", vmin=0, vmax=1, rasterized=True)
    a.set_xscale("log"); a.set_xlabel("PurpleAir reading (µg m$^{-3}$)"); a.set_ylabel("Relative humidity (%)"); a.set_yticks(range(20, 91, 10))
    cb = fig.colorbar(mesh, cax=cax); cb.set_label("Reliability score"); cb.outline.set_linewidth(0.4)
    labels = ["HGB, reading + RH", "Logistic, reading + RH", "Monotone rule", "Random"]
    colours = [BLUE, ORANGE, GREY, "#D0D0D0"]
    for i, r in K.iterrows():
        b.bar(i, r.retained_pct, width=0.62, color=colours[i], lw=0)
        b.annotate(f"{r.retained_pct:.1f}", (i, r.retained_pct), xytext=(0, 3), textcoords="offset points", ha="center", va="baseline", fontsize=7.2)
    b.set_xlim(-0.6, 3.6); b.set_ylim(0, 60); b.set_xticks(range(4)); b.set_xticklabels(labels, rotation=45, ha="right", rotation_mode="anchor", fontsize=7.8)
    b.set_ylabel("High-concentration hours\nretained (%)")
    for x0, t in [(4.0, "(a)"), (258.0, "(b)")]:
        text_pt(fig, x0, 195.0, t, fontsize=10.5, fontweight="bold", va="baseline")
    save_page(fig, "figure4", cfg.FIGURES)
    print(K.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
