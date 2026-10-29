"""Figure 3: what the score depends on and what it keeps.
(a) reliability score of the HGB model fitted to all development sites over reading (log axis) and RH (descriptive);
(b) share of development hours within +-50% of the reference by reading band (bars) and mean per-site LOSO ROC-AUC within the band (line);
(c) share of hours kept at 50% retention among hours with reference >= 12 and >= 35 ug m-3 (LOSO scores; per-site rank retention).
Inputs: results/intermediate/loso_scores.csv.gz and the development data. Output: results/figures/figure3.{pdf,png}, results/tables/figure3_data_*.csv
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from purpleair_reliability import config as cfg
from purpleair_reliability.data import load_development
from purpleair_reliability.metrics import auc
from purpleair_reliability.models import hgb
from purpleair_reliability.plotting import BLUE, GREY, ORANGE, apply_style, axes_pt, page_figure, save_page, text_pt

BANDS = [(0, 3), (3, 6), (6, 10), (10, 15), (15, 25), (25, 1e9)]
LABELS = ["0–3", "3–6", "6–10", "10–15", "15–25", "25+"]
MIN_N, MIN_CLASS, MIN_UNITS = 100, 1, 3            # per-site eligibility in a band: >= 100 hours with both outcomes present; >= 3 eligible sites (rule not stated in the caption; see docs)
PA_GRID = np.logspace(np.log10(1.5), 2, 160)     # 160 log-spaced readings, 100 humidities; pcolormesh (nearest) sets the axis limits
RH_GRID = np.linspace(15, 90, 100)


def surface(D):
    m = hgb().fit(D[["PA", "RH"]].values, D.y.values)
    X, Y = np.meshgrid(PA_GRID, RH_GRID)
    return m.predict_proba(np.c_[X.ravel(), Y.ravel()])[:, 1].reshape(X.shape)


def band_table(L):
    rows = []
    for (lo, hi), lab in zip(BANDS, LABELS):
        h = L[(L.PA >= lo) & (L.PA < hi)]
        a = [auc(x.y, x.s_HGB_PA_RH) for _, x in h.groupby("site") if len(x) >= MIN_N and (x.y == 1).sum() >= MIN_CLASS and (x.y == 0).sum() >= MIN_CLASS]
        rows.append(dict(band=lab, hours=len(h), pct_within_50=100 * h.y.mean(), mean_site_auc=np.mean(a) if len(a) >= MIN_UNITS else np.nan, n_sites=len(a)))
    return pd.DataFrame(rows)


def retention_table(L):
    """Per-site rank retention: a site's hours are kept when their within-site score rank (descending) is in the top half."""
    L = L.copy()
    L["rule"] = -L.PA
    L["random"] = np.random.default_rng(cfg.SEED).random(len(L))
    rows = []
    for name, col in [("HGB", "s_HGB_PA_RH"), ("Logistic", "s_Logistic_PA_RH"), ("Conc. rule", "rule"), ("Random", "random")]:
        keep = L.groupby("site")[col].rank(pct=True, ascending=False) <= 0.5
        r = dict(score=name)
        for t in (12, 35):
            h = L.Ref >= t
            r[f"n_ref_ge_{t}"] = int(h.sum()); r[f"kept_ref_ge_{t}_pct"] = 100 * keep[h].mean()
        rows.append(r)
    return pd.DataFrame(rows)


def main():
    L = pd.read_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz", parse_dates=["t"])
    Z = surface(load_development())
    B, K = band_table(L), retention_table(L)
    B.to_csv(cfg.TABLES / "figure3_data_panel_b.csv", index=False)
    K.to_csv(cfg.TABLES / "figure3_data_panel_c.csv", index=False)
    pd.DataFrame(Z, index=RH_GRID, columns=PA_GRID).to_csv(cfg.TABLES / "figure3_data_panel_a_surface.csv.gz", compression=cfg.GZIP)

    apply_style()
    fig = page_figure(464.274, 260.892)
    a = axes_pt(fig, 35.08, 55.78, 124.91, 238.73)
    cax = axes_pt(fig, 128.2, 55.78, 137.35, 238.73)
    b = axes_pt(fig, 224.69, 55.78, 296.32, 238.73)
    c = axes_pt(fig, 376.37, 55.78, 448.0, 238.73)
    mesh = a.pcolormesh(PA_GRID, RH_GRID, Z, cmap="viridis", vmin=0, vmax=1, rasterized=True)
    a.set_xscale("log")
    text_pt(fig, 29.0, 27.16, "PurpleAir reading (\u00b5g m$^{-3}$)", fontsize=8.5, va="baseline"); a.set_ylabel("Relative humidity (%)"); a.set_yticks(range(20, 91, 10))
    cb = fig.colorbar(mesh, cax=cax); cb.set_label("Reliability score"); cb.outline.set_linewidth(0.4)
    x = np.arange(len(B))
    b.bar(x, B.pct_within_50, width=0.70, color="#9CC3DE", lw=0)
    b.set_xlim(-0.63, 5.63); b.set_ylim(0, 100); b.set_xticks(x); b.set_xticklabels(B.band, rotation=45, ha="right", rotation_mode="anchor", fontsize=7.8)
    text_pt(fig, 215.5, 18.45, "Reading band (\u00b5g m$^{-3}$)", fontsize=8.5, va="baseline")
    b.set_ylabel("Hours within \u00b150% (%)", color=BLUE)
    b2 = b.twinx(); b2.plot(x, B.mean_site_auc, color=ORANGE, marker="o", lw=1.4, ms=4.0); b2.axhline(0.5, color=ORANGE, ls=":", lw=0.6)
    b2.set_ylim(0.4, 1.0); b2.set_ylabel("Within-band AUC", color=ORANGE)
    b2.spines["right"].set_visible(True); b2.spines["top"].set_visible(False); b2.spines["left"].set_visible(False)
    colours = [BLUE, ORANGE, GREY, "#D0D0D0"]
    for i, r in K.iterrows():
        c.bar(i - 0.19, r.kept_ref_ge_12_pct, width=0.38, color=colours[i], lw=0)
        c.bar(i + 0.19, r.kept_ref_ge_35_pct, width=0.38, facecolor=colours[i], alpha=0.45, hatch="////", edgecolor=colours[i], lw=0)
        for dx, v in [(-0.19, r.kept_ref_ge_12_pct), (0.19, r.kept_ref_ge_35_pct)]:
            c.annotate(f"{v:.0f}" if v >= 2 else f"{v:.1f}", (i + dx, v), xytext=(0, 3.0), textcoords="offset points", ha="center", va="baseline", fontsize=6.8)
    c.set_xlim(-0.566, 3.566); c.set_ylim(0, 60); c.set_xticks(range(len(K))); c.set_xticklabels(K.score, rotation=45, ha="right", rotation_mode="anchor", fontsize=7.8)
    c.set_ylabel("Share of hours kept (%)")
    c.legend(handles=[Patch(facecolor="#777777", label="Ref \u2265 12 \u00b5g m$^{-3}$"), Patch(facecolor="#DDDDDD", hatch="////", edgecolor="#777777", lw=0, label="Ref \u2265 35 \u00b5g m$^{-3}$")],
             loc="center left", bbox_to_anchor=(0.04, 0.55), frameon=False, fontsize=7.0, handlelength=2.0, handleheight=0.7, handletextpad=0.8, labelspacing=0.8, borderpad=0)
    for x0, yb, t in [(9.93, 246.05, "(a)"), (192.46, 246.05, "(b)"), (347.72, 246.05, "(c)")]:
        text_pt(fig, x0, yb, t, fontsize=10.5, fontweight="bold", va="baseline")
    save_page(fig, "figure3", cfg.FIGURES)
    print(B.round(3).to_string(index=False)); print(K.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
