"""Compare each regenerated figure with the corresponding figure of the v51 manuscript.

For every figure the script
  1. reports page sizes (points),
  2. renders both PDFs and writes a side-by-side image at identical pixel dimensions plus an absolute-difference image,
  3. compares the text strings of the two PDFs,
  4. extracts the PLOTTED quantities from the vector graphics of BOTH PDFs with the same procedure (axes calibrated from the tick labels of each PDF)
     and compares them. Because the same extractor is applied to both files, label-centre calibration bias cancels.
Usage: python scripts/verification/compare_figures.py [--original-dir DIR] [--regenerated-dir DIR] [--out DIR]  (defaults: repo manuscript/v51_figures, $PURPLEAIR_RESULTS/figures, $PURPLEAIR_RESULTS/figure_comparison)
Writes comparison PNGs and results/figure_comparison/figure_comparison_summary.csv
"""
import argparse
import collections
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pdfplumber
from PIL import Image, ImageChops, ImageDraw

from purpleair_reliability import config as cfg

PAIRS = {1: ("figure_arch.pdf", "figure1.pdf"), 2: ("figure_loso.pdf", "figure2.pdf"), 3: ("figure_dep.pdf", "figure3.pdf"), 4: ("figure1.pdf", "figure4.pdf")}


# ------------------------------------------------------------------ helpers
def page(path):
    return pdfplumber.open(str(path)).pages[0]


def render(path, dpi=250):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["pdftoppm", "-png", "-r", str(dpi), "-singlefile", str(path), f"{d}/p"], check=True)
        return Image.open(f"{d}/p.png").convert("RGB").copy()


def numeric_words(p, pred):
    out = []
    for w in p.extract_words():
        t = w["text"].replace("−", "-")
        try:
            v = float(t)
        except ValueError:
            continue
        cx, cy = (w["x0"] + w["x1"]) / 2, (w["top"] + w["bottom"]) / 2
        if pred(cx, cy, w):
            out.append((v, cx, cy, w))
    return out


def fit(pairs, axis, page_=None):
    """Linear map coordinate -> value. Each numeric tick label is snapped to the tick mark adjacent to it (a short line next to the label)
    when the page is given; otherwise the label centre is used. axis 'x' uses cx, 'y' uses cy."""
    v = np.array([a[0] for a in pairs])
    c = []
    for val, cx, cy, w in pairs:
        pos = cx if axis == "x" else cy
        if page_ is not None:
            best = None
            for l in page_.lines:
                L = max(abs(l["x1"] - l["x0"]), abs(l["bottom"] - l["top"]))
                if not (2.0 <= L <= 5.5 and 0.5 <= l["linewidth"] <= 0.9):
                    continue
                if axis == "y" and abs(l["bottom"] - l["top"]) < 0.01 and (w["x1"] - 1 <= l["x0"] <= w["x1"] + 8 or w["x0"] - 9 <= l["x1"] <= w["x0"] + 1) and abs(l["top"] - cy) < 7:
                    cand = l["top"]
                elif axis == "x" and abs(l["x1"] - l["x0"]) < 0.01 and abs(l["x0"] - cx) < 7 and w["top"] - 9 <= l["bottom"] <= w["top"] + 1:
                    cand = l["x0"]
                else:
                    continue
                if best is None or abs(cand - pos) < abs(best - pos):
                    best = cand
            pos = best if best is not None else pos
        c.append(pos)
    k = np.polyfit(np.array(c, float), v, 1)
    return lambda z: np.polyval(k, np.asarray(z, float))


def xlab(p, x0, x1, vals):  # x tick labels along the bottom of a panel
    cand = numeric_words(p, lambda cx, cy, w: x0 * p.width <= cx <= x1 * p.width and cy > 0.82 * p.height and float(w["text"].replace("−", "-")) in vals)
    return fit(sorted(cand, key=lambda t: t[0]), "x", p)


def ylab(p, x0, x1, vals, ymin=0.0, ymax=1.0):
    cand = numeric_words(p, lambda cx, cy, w: x0 * p.width <= cx <= x1 * p.width and ymin * p.height <= cy <= ymax * p.height and float(w["text"].replace("−", "-")) in vals)
    # keep one label per value (the left-most column)
    best = {}
    for v, cx, cy, w in cand:
        if v not in best or cx < best[v][1]:
            best[v] = (v, cx, cy, w)
    return fit(list(best.values()), "y", p)


def centre(o):
    return (o["x0"] + o["x1"]) / 2, (o["top"] + o["bottom"]) / 2


# ------------------------------------------------------------------ figure-specific extraction of plotted values
def extract_fig2(p):
    out = {}
    W, H = p.width, p.height
    # panel c (right): curves with 19 points
    fy = ylab(p, 0.66, 0.78, {0.0, 10.0, 20.0, 30.0, 40.0, 50.0})
    fx = xlab(p, 0.66, 1.0, {25.0, 50.0, 75.0, 100.0})
    c19 = sorted([o for o in p.curves if len(o["pts"]) == 19], key=lambda o: -o["linewidth"] if False else o["pts"][0][1])
    for name, o in zip(["c_HGB", "c_Logistic", "c_minusPA"], c19):
        pts = np.array(o["pts"]); out[name] = np.c_[fx(pts[:, 0]), fy(pts[:, 1])]
    # panel b: 101-point curves, x = FPR, y = TPR
    by = ylab(p, 0.36, 0.5, {0.0, 0.2, 0.4, 0.6, 0.8, 1.0})
    bx = fit(sorted(numeric_words(p, lambda cx, cy, w: 0.38 * W <= cx <= 0.68 * W and cy > 0.69 * H and w["text"] in ("0.0", "0.5", "1.0")), key=lambda t: t[0]), "x", p)
    c101 = sorted([o for o in p.curves if len(o["pts"]) == 101 and o["linewidth"] > 0], key=lambda o: o["pts"][len(o["pts"]) // 2][1])
    for name, o in zip(["b_HGB", "b_Logistic", "b_minusPA"], c101):
        pts = np.array(o["pts"]); out[name] = np.c_[bx(pts[:, 0]), by(pts[:, 1])]
    band = [o for o in p.curves if len(o["pts"]) in (204, 404)]
    if band:
        pts = np.array(band[0]["pts"]); n = (len(pts) - 4) // 2
        out["b_band_upper_p90"] = np.c_[bx(pts[: n, 0]), by(pts[: n, 1])]
    # panel a: marker centres per row
    ax_ = fit(sorted(numeric_words(p, lambda cx, cy, w: cx < 0.4 * W and cy > 0.82 * H and w["text"] in ("0.6", "0.8", "1.0")), key=lambda t: t[0]), "x", p)
    rows = sorted([(float(w["text"]), (w["top"] + w["bottom"]) / 2) for w in p.extract_words() if w["x0"] < 0.12 * W and w["text"].isdigit()], key=lambda t: t[0])
    marks = []
    for o in p.curves:
        if len(o["pts"]) == 10:
            marks.append(centre(o))
    for r in p.rects:
        if 3 < r["width"] < 8 and 3 < r["height"] < 8:
            marks.append(centre(r))
    xs_all = np.round([m[0] for m in marks], 1)
    legend_x = {x for x in set(xs_all) if np.sum(xs_all == x) >= 3}          # legend markers share one x position
    marks = [m for m in marks if round(m[0], 1) not in legend_x]
    tab = []
    for site, ry in rows:
        xs = sorted(ax_(m[0]) for m in marks if abs(m[1] - ry) < 1.2)
        tab.append([site] + list(np.round(xs[:3], 4)) + [np.nan] * (3 - len(xs[:3])))
    out["a_marker_rows"] = np.array(tab, float)
    return out


def extract_fig3(p):
    out = {}
    W, H = p.width, p.height
    left = ylab(p, 0.40, 0.50, {0.0, 20.0, 40.0, 60.0, 80.0, 100.0})
    right = ylab(p, 0.62, 0.70, {0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0})
    bars = sorted([r for r in p.rects if r["non_stroking_color"] == (0.611764705882353, 0.7647058823529411, 0.8705882352941177) or (isinstance(r["non_stroking_color"], tuple) and len(r["non_stroking_color"]) == 3 and abs(r["non_stroking_color"][0] - 0.6118) < 0.002)], key=lambda r: r["x0"])
    out["b_bar_pct"] = np.array([left(r["top"]) for r in bars])
    line = [o for o in p.curves if len(o["pts"]) == 6 and o["linewidth"] > 1]
    if line:
        out["b_line_auc"] = np.array([right(y) for y in np.array(line[0]["pts"])[:, 1]])
    cy = ylab(p, 0.72, 0.80, {0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0})
    cr = [r for r in p.rects if r["x0"] > 0.78 * W and r["height"] > 0.5 and r["non_stroking_color"] != 1.0 and r["bottom"] > 0.6 * H and r["bottom"] < 0.8 * H]
    cr = sorted(cr, key=lambda r: r["x0"])
    out["c_bar_pct"] = np.array([cy(r["top"]) - cy(r["bottom"]) for r in cr])
    imgs = sorted(p.images, key=lambda i: i["x0"])
    out["a_images"] = imgs
    return out


def extract_fig4(p):
    out = {}
    fy = ylab(p, 0.0, 0.1, {0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0})
    eb = [l for l in p.lines if abs(l["x0"] - l["x1"]) < 0.01 and abs(l["linewidth"] - 1.5) < 0.01]
    rows = sorted([(round((l["x0"]), 1), float(fy(l["bottom"])), float(fy(l["top"]))) for l in eb])
    out["errorbar_lo_hi"] = np.array([[r[1], r[2]] for r in rows])
    out["errorbar_x_pt"] = np.array([r[0] for r in rows])
    return out


def extract_fig1(p):
    out = {}
    out["rects"] = np.array(sorted([[r["x0"], p.height - r["bottom"], r["x1"], p.height - r["top"]] for r in p.rects if r["width"] < p.width - 1]))
    return out


EXTRACT = {1: extract_fig1, 2: extract_fig2, 3: extract_fig3, 4: extract_fig4}


# ------------------------------------------------------------------ comparison
def words(p):
    """Multiset of non-space characters on the page (robust to rotated and split text)."""
    return collections.Counter(ch for w in p.extract_words() for ch in w["text"])


def raster_pair(pdf_a, pdf_b):
    out = []
    for pdf in (pdf_a, pdf_b):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["pdfimages", "-png", str(pdf), f"{d}/im"], check=True)
            out.append([np.asarray(Image.open(f).convert("RGB")).astype(int) for f in sorted(Path(d).glob("im-*.png"))])
    return out


def side_by_side(orig, regen, out, title):
    w, h = orig.size
    regen_rs = regen.resize((w, h), Image.LANCZOS)
    diff = ImageChops.difference(orig, regen_rs)
    gap = 12
    canvas = Image.new("RGB", (3 * w + 2 * gap, h + 30), "white")
    d = ImageDraw.Draw(canvas)
    for i, (im, lab) in enumerate([(orig, "v51 manuscript figure"), (regen_rs, "regenerated (resized to the same pixel size)"), (ImageChops.invert(diff), "absolute difference (white = identical)")]):
        canvas.paste(im, (i * (w + gap), 30)); d.text((i * (w + gap) + 4, 8), f"{title}: {lab}", fill="black")
    canvas.save(out)
    return float(np.asarray(diff).mean())


def compare_arrays(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.shape != b.shape:
        return np.nan, f"shape {a.shape} vs {b.shape}"
    return float(np.nanmax(np.abs(a - b))), ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--original-dir", default=str(cfg.REPO / "provenance" / "v51_original_figures")); ap.add_argument("--regenerated-dir", default=str(cfg.FIGURES)); ap.add_argument("--out", default=str(cfg.RESULTS / "figure_comparison"))
    a = ap.parse_args()
    od, rd, out = Path(a.original_dir), Path(a.regenerated_dir), Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rows = []
    for n, (of, rf) in PAIRS.items():
        po, pr = page(od / of), page(rd / rf)
        wo, wr = words(po), words(pr)
        missing, extra = sorted((wo - wr).elements()), sorted((wr - wo).elements())
        mad = side_by_side(render(od / of), render(rd / rf), out / f"figure{n}_comparison.png", f"Figure {n}")
        rows.append(dict(figure=n, item="page size (pt) original | regenerated", original=f"{po.width:.1f} x {po.height:.1f}", regenerated=f"{pr.width:.1f} x {pr.height:.1f}", value=""))
        rows.append(dict(figure=n, item="characters only in original | only in regenerated (non-space character multiset)", original="".join(missing), regenerated="".join(extra), value=len(missing) + len(extra)))
        rows.append(dict(figure=n, item="mean absolute pixel difference (0-255) after resize", original="", regenerated="", value=round(mad, 2)))
        eo, er = EXTRACT[n](po), EXTRACT[n](pr)
        for k in eo:
            if k.endswith("images"):
                continue
            d, note = compare_arrays(eo[k], er[k])
            rows.append(dict(figure=n, item=f"plotted values: {k} (max abs difference, data units)", original=str(np.asarray(eo[k]).shape), regenerated=str(np.asarray(er[k]).shape), value=round(d, 4) if d == d else note))
        if n == 3:
            io, ir = raster_pair(od / of, rd / rf)
            for nm, (ia, ib) in zip(["score surface (panel a)", "colour bar"], zip(io, ir)):
                same = ia.shape == ib.shape
                rows.append(dict(figure=n, item=f"raster {nm}: share of identical pixels | mean abs channel difference (0-255)", original=str(ia.shape), regenerated=str(ib.shape),
                                 value=f"{(np.abs(ia - ib).sum(2) == 0).mean():.4f} | {np.abs(ia - ib).mean():.3f}" if same else "size differs"))
    S = pd.DataFrame(rows)
    S.to_csv(out / "figure_comparison_summary.csv", index=False)
    pd.set_option("display.width", 250, "display.max_colwidth", 80)
    print(S.to_string(index=False))


if __name__ == "__main__":
    main()
