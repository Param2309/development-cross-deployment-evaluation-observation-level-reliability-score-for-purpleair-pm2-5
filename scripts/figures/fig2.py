"""Figure 2: held-out-site (leave-one-site-out) performance.
(a) per-site ROC-AUC for HGB, logistic regression and the monotone rule (-PA), sites ordered by HGB;
(b) mean ROC curves across sites with the 10th-90th percentile band of the HGB curve;
(c) mean relative-error reduction against the fraction of readings retained.
Input: results/intermediate/loso_scores.csv.gz. Output: results/figures/figure2.{pdf,png}, results/tables/figure2_data_*.csv
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve

from purpleair_reliability import config as cfg
from purpleair_reliability.metrics import auc, err_cut
from purpleair_reliability.plotting import BLUE, GREY, ORANGE, apply_style, axes_pt, page_figure, save_page, text_pt

MODELS = [("HGB", "s_HGB_PA_RH", BLUE, "o", 1.6), ("Logistic", "s_Logistic_PA_RH", ORANGE, "s", 1.2), ("−PA", "s_PA_monotone", GREY, "o", 1.2)]
FPR = np.linspace(0, 1, 101)
RETAIN = np.round(np.arange(0.10, 1.0001, 0.05), 2)   # rounded so that 0.5 is exactly 0.5, as in Table 2


def main():
    D = pd.read_csv(cfg.INTERMEDIATE / "loso_scores.csv.gz", parse_dates=["t"])
    sites = sorted(D.site.unique())
    auc_rows, roc, ret = [], {m[0]: [] for m in MODELS}, {m[0]: [] for m in MODELS}
    for s in sites:
        g = D[D.site == s].reset_index(drop=True)
        row = dict(site=s, n=len(g))
        for name, col, *_ in MODELS:
            row[name] = auc(g.y, g[col])
            f, t, _ = roc_curve(g.y, g[col])
            roc[name].append(np.interp(FPR, f, t))
            ret[name].append([err_cut(g.PA.values, g.Ref.values, g[col].values, keep=f) for f in RETAIN])  # same function as Table 2
        auc_rows.append(row)
    A = pd.DataFrame(auc_rows).sort_values("HGB").reset_index(drop=True)
    A["plot_label"] = [f"Site {i + 1}" for i in range(len(A))]
    A.to_csv(cfg.TABLES / "figure2_data_panel_a.csv", index=False)
    R = pd.DataFrame({"fpr": FPR, **{f"{m}_mean_tpr": np.mean(roc[m], 0) for m in roc},
                      "HGB_p10_tpr": np.percentile(roc["HGB"], 10, 0), "HGB_p90_tpr": np.percentile(roc["HGB"], 90, 0)})
    R.to_csv(cfg.TABLES / "figure2_data_panel_b.csv", index=False)
    # Panel c: mean over sites of the site-specific relative-error reductions, computed with the same retention function (round(k), stable sort) as Table 2.
    C = pd.DataFrame({"retained_pct": 100 * RETAIN})
    for m in ret:
        C[f"{m}_mean_of_site_reductions_pct"] = np.mean(ret[m], 0)
    C.to_csv(cfg.TABLES / "figure2_data_panel_c.csv", index=False)

    apply_style()
    fig = page_figure(449.226, 227.268)
    a = axes_pt(fig, 39.17, 33.68, 145.72, 205.55)
    b = axes_pt(fig, 189.05, 68.88, 290.53, 170.36)
    c = axes_pt(fig, 333.87, 33.68, 435.35, 205.55)
    y = np.arange(len(A))
    for i, r in A.iterrows():
        v = [r[m[0]] for m in MODELS]
        a.plot([min(v), max(v)], [i, i], color="#BBBBBB", lw=1.0, zorder=1)
    for name, col, colour, mk, _ in MODELS:
        a.scatter(A[name], y, s=26 if name == "HGB" else 22, color=colour, marker=mk, zorder=3 if name == "HGB" else 2, label=name, lw=0)
    a.axvline(0.5, color="black", ls=":", lw=0.8)
    a.set_yticks(y); a.set_yticklabels(A.plot_label, fontsize=7); a.set_xlim(0.45, 1.0); a.set_ylim(-0.385, 11.715); a.set_xticks([0.6, 0.8, 1.0])
    text_pt(fig, 47.08, 8.99, "ROC-AUC, held-out site", fontsize=8.5, va="baseline")
    text_pt(fig, 75.16, 208.99, f"mean {A.HGB.mean():.3f} vs {A['\u2212PA'].mean():.3f}", color=BLUE, fontsize=7.5, va="baseline")
    h, l = a.get_legend_handles_labels()
    order = [l.index("\u2212PA"), l.index("Logistic"), l.index("HGB")]
    a.legend([h[i] for i in order], [l[i] for i in order], loc="upper left", bbox_to_anchor=(0.16, 0.93), frameon=False, handletextpad=0.1, labelspacing=0.4, borderpad=0)
    b.fill_between(FPR, R.HGB_p10_tpr, R.HGB_p90_tpr, color=BLUE, alpha=0.15, lw=0)
    for name, col, colour, mk, lw in MODELS:
        b.plot(FPR, R[f"{name}_mean_tpr"], color=colour, lw=lw, label=name)
    b.plot([0, 1], [0, 1], color="black", ls=":", lw=0.8)
    text_pt(fig, 205.29, 44.18, "False positive rate", fontsize=8.5, va="baseline"); b.set_ylabel("True positive rate"); b.set_xlim(-0.05, 1.05); b.set_ylim(-0.05, 1.05)
    b.set_xticks([0.0, 0.5, 1.0]); b.set_yticks(np.arange(0, 1.01, 0.2))
    b.legend(loc="lower right", bbox_to_anchor=(1.0, 0.0), frameon=False, handlelength=1.8, borderpad=0, labelspacing=0.5)
    for name, col, colour, mk, lw in MODELS:
        c.plot(C.retained_pct, C[f"{name}_mean_of_site_reductions_pct"], color=colour, lw=lw)
    c.axhline(0, color="black", lw=0.6)
    c.set_xlim(10, 100); c.set_ylim(-2.54, 53.3); c.set_xticks([25, 50, 75, 100]); c.set_yticks(range(0, 51, 10))
    text_pt(fig, 342.29, 8.99, "Readings retained (%)", fontsize=8.5, va="baseline"); c.set_ylabel("Relative-error reduction (%)")
    for x, yb, t in [(7.2, 212.42, "(a)"), (158.61, 174.42, "(b)"), (303.42, 212.42, "(c)")]:
        text_pt(fig, x, yb, t, fontsize=10.5, fontweight="bold", va="baseline")
    save_page(fig, "figure2", cfg.FIGURES)
    print(A.round(3).to_string(index=False)); print(C.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
