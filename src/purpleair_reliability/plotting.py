"""Shared figure style (sans-serif, Okabe-Ito colours, vector text)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, GREEN, PURPLE, GREY, BLACK = "#0072B2", "#D55E00", "#009E73", "#7B3F99", "#7A7A7A", "#222222"


def apply_style():
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Liberation Sans", "Arial", "DejaVu Sans"],
        "font.size": 8.5, "axes.labelsize": 8.5, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 7.2,
        "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
        "figure.dpi": 200, "savefig.dpi": 200, "pdf.fonttype": 42,
    })


def panel_label(ax, text, x=-0.02, y=1.04):
    ax.text(x, y, text, transform=ax.transAxes, fontsize=10.5, fontweight="bold", va="bottom", ha="right")


def save(fig, stem, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    fig.savefig(outdir / f"{stem}.pdf", bbox_inches="tight")
    fig.savefig(outdir / f"{stem}.png", bbox_inches="tight")
    plt.close(fig)


def page_figure(width_pt, height_pt):
    """Figure whose canvas equals the page size in points; axes are then placed in page coordinates with `axes_pt`."""
    fig = plt.figure(figsize=(width_pt / 72, height_pt / 72))
    fig._page = (width_pt, height_pt)
    return fig


def axes_pt(fig, x0, y0, x1, y1, **kw):
    """Axes from a box (left, bottom, right, top) in points measured from the lower-left page corner."""
    w, h = fig._page
    return fig.add_axes([x0 / w, y0 / h, (x1 - x0) / w, (y1 - y0) / h], **kw)


def text_pt(fig, x, y, s, **kw):
    w, h = fig._page
    return fig.text(x / w, y / h, s, **kw)


def save_page(fig, stem, outdir, png_dpi=300):
    outdir.mkdir(parents=True, exist_ok=True)
    fig.savefig(outdir / f"{stem}.pdf")
    fig.savefig(outdir / f"{stem}.png", dpi=png_dpi)
    plt.close(fig)
