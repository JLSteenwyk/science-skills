#!/usr/bin/env python3
"""Two views of simulated paired RNA counts. Run in the desired output directory.

Cite Steenwyk & Rokas (2021), doi:10.1128/MRA.00871-21, and Hunter (2007).
"""
from importlib.metadata import version

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
import numpy as np
from pypubfigs import friendly_pal, theme_simple

# One row per plant. Each tissue has included and skipped full-length read counts.
# Keep plant IDs paired when replacing these simulated values.
ids = ["P1", "P2", "P3", "P4", "P5", "P6"]
root = np.array([[8, 32], [12, 28], [16, 64], [21, 29], [9, 21], [24, 16]])
leaf = np.array([[32, 8], [33, 17], [48, 12], [35, 15], [21, 9], [18, 22]])
counts = np.stack([root, leaf])
assert counts.shape == (2, len(ids), 2) and len(set(ids)) == len(ids)
assert (counts >= 0).all() and (counts.sum(axis=2) > 0).all()
pooled = counts.sum(axis=1)
inclusion = 100 * counts[:, :, 0] / counts.sum(axis=2)
higher = (inclusion[1] > inclusion[0]).sum()

theme_simple(base_size=8)
plt.rcParams.update({"savefig.bbox": None, "pdf.fonttype": 42, "svg.fonttype": "none", "axes.linewidth": .65})
included, skipped, cassette = friendly_pal("contrast_three")
width, height = 178, 119  # millimeters
fig = plt.figure(figsize=(width / 25.4, height / 25.4), facecolor="white")
# Illustration in physical coordinates measured from the top left. Plots below
# have independent numeric axes. Resizing the plate requires reflowing the art.
art = fig.add_axes([0, 0, 1, 1])
art.set(xlim=(0, width), ylim=(height, 0))
art.axis("off")


def label(x, y, text, size=8, align="center", **kw):
    art.text(x, y, text, ha=align, va="center", fontsize=size, **kw)


def heading(x, y, letter, text):
    label(x, y, letter, 11, "left", weight="bold")
    label(x + 6, y, text, 9.4, "left")


def transcript(x, y, keep, scale=1):
    """The same exon glyph doubles as a compact key above the bars."""
    color = included if keep else skipped
    exons = [1, 2, 3] if keep else [1, 3]
    w, h = 10 * scale, 6 * scale
    for index, exon in enumerate(exons):
        cx = x + (index - (len(exons) - 1) / 2) * w
        art.add_patch(Rectangle((cx - w/2, y - h/2), w, h, edgecolor="white",
                                linewidth=.65, facecolor=cassette if exon == 2 else color))
        if scale == 1:
            label(cx, y, str(exon), color="black" if exon == 2 else "white", weight="bold")


def protein(y, keep):
    # Illustrative segments only. No protein measurements are available.
    color = included if keep else skipped
    art.annotate("", (129, y), (107, y),
                 arrowprops=dict(arrowstyle="-|>", lw=.9, ls="--", color=color))
    for dx in ([-10, 0, 10] if keep else [-5, 5]):
        ink = cassette if dx == 0 else color
        art.add_patch(FancyBboxPatch((150 + dx - 4.7, y - 3), 9.4, 6,
                      boxstyle="round,pad=0,rounding_size=3", edgecolor=ink,
                      facecolor=matplotlib.colors.to_rgba(ink, .12), lw=1, ls="--"))


heading(4, 6, "a", "Skipping exon 2 could shorten the protein")
label(174, 6, "Simulated data", 8, "right", style="italic")
for x, name in [(28, "Splice junctions"), (87, "Observed RNA forms"), (150, "Proposed proteins")]:
    label(x, 16, name, 8.5, weight="bold")
for y, keep, color in [(32, True, included), (50, False, skipped)]:
    art.plot([6, 50], [y, y], color="black", lw=.7)
    for i, x in enumerate([10, 28, 46], 1):
        fill = cassette if i == 2 else "white"
        art.add_patch(Rectangle((x-4, y-2.6), 8, 5.2, fc=fill, ec="black", lw=.65, zorder=3))
        label(x, y, str(i), zorder=4)
    for left, right in ([(14, 24), (32, 42)] if keep else [(14, 42)]):
        t = np.linspace(0, 1, 65)
        art.plot(left + t * (right-left), y - 2.6 - 5*np.sin(np.pi*t), color=color, lw=1.2)
    art.annotate("", (65, y), (53, y), arrowprops=dict(arrowstyle="-|>", color=color, lw=1))
    transcript(87, y, keep)
    protein(y, keep)
art.plot([4, 174], [59, 59], color="black", alpha=.25, lw=.6)

heading(4, 66, "b", "Pooled reads by tissue")
heading(92, 66, "c", f"Higher inclusion in leaves for {higher} of {len(ids)} plants")
for x, keep, name in [(15, True, "Included"), (54, False, "Skipped")]:
    transcript(x, 75, keep, .48)
    label(x + 9, 75, name, align="left")
for x, marker, name in [(111, "o", "Root"), (140, "s", "Leaf")]:
    art.plot(x, 75, marker, ms=5, mec=included, mfc="white" if marker == "o" else included)
    label(x + 4, 75, name, align="left")


def percent_axis(left, title):
    ax = fig.add_axes([left/width, 14/height, 60/width, 25/height])
    ax.set(xlim=(0, 100), xticks=[0, 25, 50, 75, 100])
    ax.set_xlabel(title, fontsize=8.5)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=5)
    ax.tick_params(axis="x", length=2, width=.65)
    return ax


bars = percent_axis(24, "Share of informative reads (%)")
bars.set(ylim=(1.5, -.5), yticks=[0, 1],
         yticklabels=[f"{t}\nn = {n}" for t, n in zip(["Root", "Leaf"], pooled.sum(axis=1))])
for y, row in enumerate(pooled):
    start = 0
    for count, color in zip(row, [included, skipped]):
        share = 100 * count / row.sum()
        bars.barh(y, share, height=.57, left=start, color=color)
        bars.text(start + share/2, y, str(count), color="white", ha="center", va="center",
                  weight="bold")
        start += share

pairs = percent_axis(111, "Reads including exon 2 (%)")
y = np.arange(len(ids))
pairs.set(ylim=(len(ids)-.5, -.5), yticks=y, yticklabels=ids)
pairs.hlines(y, *inclusion, color=included, alpha=.55, lw=1)
pairs.scatter(inclusion[0], y, s=23, facecolors="white", edgecolors=included, zorder=3)
pairs.scatter(inclusion[1], y, s=20, marker="s", color=included, zorder=3)

fig.savefig("evidence.pdf")
fig.savefig("evidence.png", dpi=300)
plt.close(fig)
print(f"matplotlib {matplotlib.__version__}, pypubfigs {version('pypubfigs')}, numpy {np.__version__}")
