"""Figure 1: information flow of the method (vector diagram drawn directly in page coordinates, points).
Development (reference available) -> frozen score; Deployment (no reference); Evaluation (reference used only to check the scores).
No data are used. Output: results/figures/figure1.{pdf,png}
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from purpleair_reliability import config as cfg

W, H = 410.58, 269.424            # page size in points
DARK_BLUE = "#1F4E79"
DASH = (0, (3, 2))


def box(ax, x0, y0, x1, y1, text, frozen=False):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="white", ec=DARK_BLUE if frozen else "black", lw=1.6 if frozen else 0.9, zorder=2))
    ax.text((x0 + x1) / 2, (y0 + y1) / 2, text, ha="center", va="center", fontsize=8.2, linespacing=1.25, zorder=3)


def section(ax, x0, y0, x1, y1, title):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec="#555555", lw=0.7, ls="--", zorder=1))
    ax.text(x0 + 5.9, y1 - 2.9, title, ha="left", va="top", fontsize=8.0, style="italic")


def arrow(ax, p0, p1, dashed=False):
    ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="-|>", lw=0.9, color="black", mutation_scale=6.5, shrinkA=0, shrinkB=0,
                                                       linestyle=DASH if dashed else "-"), zorder=4)


def line(ax, pts):
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color="black", lw=0.9, ls=DASH, zorder=4, solid_capstyle="butt")


def main():
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Liberation Serif", "Times New Roman", "DejaVu Serif"], "mathtext.fontset": "stix", "pdf.fonttype": 42})
    fig = plt.figure(figsize=(W / 72, H / 72))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    section(ax, 11.2, 179.7, 399.4, 258.5, "Development data (reference $r$ available)")
    section(ax, 11.2, 89.7, 399.4, 164.7, "Deployment (no reference)")
    section(ax, 11.2, 9.1, 399.4, 84.1, "Evaluation (reference used only to check the scores)")
    box(ax, 19.1, 221.7, 86.4, 241.2, "reference $r$")
    box(ax, 19.1, 193.2, 86.4, 215.7, "reading $x$,\nhumidity RH")
    box(ax, 122.1, 202.2, 201.3, 232.2, "label\n$y=\\mathbb{1}\\{|x-r|\\leq 0.5\\,r\\}$")
    box(ax, 233.0, 202.2, 312.3, 232.2, "gradient-boosted\nmodel $(x,\\mathrm{RH})\\to y$")
    box(ax, 340.0, 202.2, 391.5, 232.2, "frozen\nscore $s$", frozen=True)
    box(ax, 19.1, 104.7, 86.4, 134.7, "new reading $x$,\nhumidity RH")
    box(ax, 122.1, 104.7, 189.4, 134.7, "frozen\nscore $s$", frozen=True)
    box(ax, 225.1, 104.7, 296.4, 134.7, "score\n$s(x,\\mathrm{RH})\\in[0,1]$")
    box(ax, 328.1, 104.7, 391.5, 134.7, "rank readings,\nflag low scores")
    box(ax, 38.9, 26.0, 137.9, 56.0, "held-out sites\n(leave-one-site-out)")
    box(ax, 276.6, 26.0, 387.5, 56.0, "external city records\nand deployments")
    for p0, p1 in [((86.4, 230.3), (121.1, 221.2)), ((86.4, 204.5), (121.1, 213.2)), ((201.3, 217.2), (232.0, 217.2)), ((312.3, 217.2), (339.0, 217.2)),
                   ((86.4, 119.7), (121.1, 119.7)), ((189.4, 119.7), (224.1, 119.7)), ((296.4, 119.7), (327.1, 119.7))]:
        arrow(ax, p0, p1)
    line(ax, [(365.7, 202.2), (365.7, 182.0), (155.8, 182.0), (155.8, 142.2)]); arrow(ax, (155.8, 142.2), (155.8, 136.1), dashed=True)
    ax.text(256.8, 185.0, "same function, no refitting", ha="center", va="bottom", fontsize=7.4, style="italic")
    line(ax, [(260.8, 104.7), (260.8, 64.2), (88.4, 64.2)]); line(ax, [(260.8, 64.2), (332.1, 64.2)])
    arrow(ax, (88.4, 64.2), (88.4, 57.3), dashed=True); arrow(ax, (332.1, 64.2), (332.1, 57.3), dashed=True)
    ax.text(302.7, 66.8, "scores compared with $r$", ha="center", va="bottom", fontsize=7.4, style="italic")
    cfg.FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(cfg.FIGURES / "figure1.pdf")
    fig.savefig(cfg.FIGURES / "figure1.png", dpi=300)


if __name__ == "__main__":
    main()
