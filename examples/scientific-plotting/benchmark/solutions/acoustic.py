#!/usr/bin/env python3
"""Rebuild the synthetic acoustic insert figure and tables from sweeps.csv.

Usage: python acoustic.py [path/to/sweeps.csv] --out directory
Dependencies and method details are in README.md. No sampling or jitter.
"""

import argparse
import csv
import math
import os
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from statistics import fmean, stdev

os.environ.setdefault("MPL_IGNORE_SYSTEM_FONTS", "1")  # bundled DejaVu Sans
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import pymupdf
from pypubfigs import friendly_pal, theme_simple

W, H = 88, 94  # exact page dimensions in mm
PT_PER_MM = 72 / 25.4
TARGET = 3.0
BLUE, ROSE, _ = friendly_pal("contrast_three")
INK, GREY, RULE = "#19242E", "#55616B", "#CED5DB"


@cache
def student_975(df):
    """Student t quantile by bisection, using an angular integral.

    Put t = sqrt(df) tan(theta). The t density in theta is proportional
    to cos(theta) ** (df-1) between -pi/2 and pi/2. Symmetry assigns 95%
    of the positive half to [0,theta] at the 97.5th percentile.
    """
    if df < 1:
        raise ValueError("At least two eligible housings per band are needed.")

    def integral(theta):
        # Integral from 0 to theta of cos(x) ** (df-1), by parts.
        s, c = math.sin(theta), math.cos(theta)
        power = df - 1
        value = s if power % 2 else theta
        for k in range(2 + power % 2, power + 1, 2):
            value = (s * c ** (k - 1) + (k - 1) * value) / k
        return value

    low, high = 0.0, math.pi / 2
    area = 0.95 * integral(high)
    for _ in range(60):
        mid = (low + high) / 2
        if integral(mid) < area:
            low = mid
        else:
            high = mid
    return math.sqrt(df) * math.tan((low + high) / 2)


def energy_db(levels):
    """Energy mean for equal-duration reads. Empty cells stay missing."""
    if not levels:
        return None
    # Center on the maximum for stability. The offset cancels exactly.
    peak = max(levels)
    return peak + 10 * math.log10(fmean(10 ** ((v - peak) / 10) for v in levels))


@dataclass
class Band:
    hz: int
    points: list  # (housing, dB)
    mean: float
    low: float
    high: float

    @property
    def n(self):
        return len(self.points)


def analyze(source):
    cells = defaultdict(list)
    seen = set()
    qc = Counter()
    with source.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        for row in rows:
            h, hz, state = row["housing"], int(row["band_hz"]), row["state"]
            key = h, hz, state, int(row["read"])
            if key in seen or not h or hz <= 0 or state not in ("bare", "insert"):
                raise ValueError(f"Invalid or duplicate read {key}")
            seen.add(key)
            qc[row["qc"]] += 1
            if row["qc"] == "ok":
                level = float(row["level_db"])
                if not math.isfinite(level):
                    raise ValueError(f"Non-finite level at {key}")
                cells[h, hz, state].append(level)

    # Within-state reads are technical repeats. Only the resulting state
    # levels are paired, on (housing, band), independent of read number.
    bands, audit = [], []
    housings = sorted({key[0] for key in seen})
    for hz in sorted({key[1] for key in seen}):
        points = []
        for h in housings:
            bare, insert = (cells[h, hz, state] for state in ("bare", "insert"))
            b, i = energy_db(bare), energy_db(insert)
            delta = None
            if b is not None and i is not None:
                delta = b - i
                points.append((h, delta))
            audit.append((h, hz, len(bare), len(insert), b, i, delta))
        values = [value for _, value in points]
        n = len(values)
        if n < 2:
            raise ValueError(f"Too few eligible housings at {hz} Hz for a t interval")
        mean = fmean(values)
        half = student_975(n - 1) * stdev(values) / math.sqrt(n)
        bands.append(Band(hz, points, mean, mean - half, mean + half))

    print(f"{len(housings)} housings, {len(seen)} reads, QC {dict(sorted(qc.items()))}")
    print(f"Mean ≥ {TARGET:g} dB (Hz)", [b.hz for b in bands if b.mean >= TARGET])
    print(
        f"Lower 95% endpoint > {TARGET:g} dB (Hz)",
        [b.hz for b in bands if b.low > TARGET],
    )
    return bands, audit


def tables(out, bands, audit):
    with (out / "bands.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["band_hz", "n", "mean_db", "lo95_db", "hi95_db"])
        for b in bands:
            writer.writerow([b.hz, b.n, *(f"{v:.9f}" for v in (b.mean, b.low, b.high))])
    with (out / "housings.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "housing",
                "band_hz",
                "bare_ok",
                "insert_ok",
                "bare_db",
                "insert_db",
                "attenuation_db",
            ]
        )
        for h, hz, nb, ni, b, i, d in audit:
            writer.writerow([h, hz, nb, ni, *("" if v is None else f"{v:.9f}" for v in (b, i, d))])


def paper():
    theme_simple(base_size=8)
    mpl.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "pdf.fonttype": 42,
            "figure.facecolor": "white",
            "savefig.facecolor": "white",
            "lines.solid_capstyle": "butt",
            "savefig.bbox": None,
        }
    )
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))
    ax = fig.add_axes((0, 0, 1, 1), xlim=(0, W), ylim=(H, 0))
    ax.set_axis_off()
    return fig, ax


def text(ax, x, y, word, *, ha="center", weight="normal", c=INK, size=8, **kw):
    return ax.text(x, y, word, ha=ha, va="center", color=c, weight=weight, fontsize=size, **kw)


def line(ax, x1, y1, x2, y2, c=INK, lw=0.65, style="-", z=1):
    ax.plot([x1, x2], [y1, y2], color=c, lw=lw, ls=style, zorder=z)


DOT = 1.32  # centerline diameter, mm
EDGE = 0.88  # pt
GAP = 0.27  # mm
SPACING = DOT + EDGE / PT_PER_MM + GAP


def dot(ax, x, y):
    ax.plot(x, y, "o", ms=DOT * PT_PER_MM, mec=BLUE, mfc="white", mew=EDGE, zorder=4)


def interval(ax, a, x, b, y):
    line(ax, a, y, b, y, lw=1.16, z=4)
    for pos in (a, b):
        line(ax, pos, y - 0.86, pos, y + 0.86, lw=0.88, z=4)
    ax.plot(x, y, "D", ms=4.6, mfc=INK, mew=0, zorder=5)


def pack(points, coord):
    """Keep every measured position exact, stack only in the other dimension."""
    fixed = []
    for key, val in sorted(points, key=lambda p: (p[1], p[0])):
        x = coord(val)
        neighbors = [(a, y) for _, a, y in fixed if abs(x - a) < SPACING]
        candidates = [0.0]
        for a, y in neighbors:
            rad = math.sqrt(SPACING**2 - (x - a) ** 2)
            candidates.extend((y + rad, y - rad))
        offset = min(
            (
                y
                for y in candidates
                if all(math.hypot(x - a, y - b) >= SPACING - 1e-8 for a, b in neighbors)
            ),
            key=lambda y: (abs(y), y),
        )
        fixed.append((key, x, offset))
    shift = (max(p[2] for p in fixed) + min(p[2] for p in fixed)) / 2
    return [(key, x, y - shift) for key, x, y in fixed]


def legend(ax):
    dot(ax, 7, 3.55)
    text(ax, 9.55, 3.55, "One housing", ha="left")
    interval(ax, 32, 35.5, 39, 3.55)
    text(ax, 41.1, 3.55, "Mean and pointwise 95% CI", ha="left")


def describe(out, bands):
    def selected(test):
        return ", ".join(str(b.hz) for b in bands if test(b)) or "none"

    summary = (
        f"Bands reaching {TARGET:g} dB by mean (Hz) include {selected(lambda b: b.mean >= TARGET)}. "
        f"Bands with the full pointwise interval above target (Hz) include {selected(lambda b: b.low > TARGET)}."
    )
    caption = (
        "Attenuation by octave band with a removable acoustic insert. Circles show individual housings in synthetic data. "
        "Energy averages of accepted readings within each state give the bare and insert levels. "
        "Attenuation is bare minus insert. Only housings with both levels contribute in each band (n). "
        "Diamonds show equally weighted means. Bars show two-sided pointwise 95% Student t intervals. "
        "The solid rule marks zero and the dashed rule marks the target. " + summary
    )
    detail = []
    for b in bands:
        closest = min(b.points, key=lambda x: abs(x[1]))
        detail.append(
            f"At {b.hz} Hz, {sum(v < 0 for h, v in b.points)} of {b.n} housings fall below zero. "
            f"The mean is {b.mean:.2f} dB (95% CI {b.low:.2f} to {b.high:.2f})."
        )
        if abs(closest[1]) < 0.02:
            detail.append(f"The value nearest zero is {closest[1]:.4g} dB for {closest[0]}.")
    alt = "Synthetic attenuation measurements. " + summary + " " + " ".join(detail)
    for kind, statement in (("caption", caption), ("alt", alt)):
        (out / f"attenuation.{kind}.txt").write_text(statement + "\n", encoding="utf-8")


def draw(out, bands):
    # Tables and plot share the same x centers. Thin rules separate octaves.
    fig, ax = paper()
    legend(ax)
    top, bottom, left, right = 8.4, 78, 12, 87.3
    step = (right - left) / len(bands)
    lo, hi = -3.5, 7.3

    def y(value):
        return bottom - (value - lo) * (bottom - top) / (hi - lo)

    for v in range(-3, 8):
        line(ax, left - 1, y(v), left, y(v))
        text(ax, left - 3.6, y(v), str(v).replace("-", "−"))
    line(ax, left, top, left, bottom)
    line(ax, left, bottom, right, bottom)
    text(
        ax,
        2.75,
        (top + bottom) / 2,
        "Attenuation, bare − insert (dB)",
        rotation=90,
        size=8.6,
    )

    line(ax, left, y(0), right, y(0), c=GREY, lw=0.85, z=2)
    line(
        ax,
        left,
        y(TARGET),
        right,
        y(TARGET),
        c=ROSE,
        lw=0.90,
        style=(0, (3.5, 2.3)),
        z=2,
    )
    knockout = {"facecolor": "white", "edgecolor": "none", "pad": 0.45}
    text(ax, 76, y(0) - 2.70, "No change", c=GREY, bbox=knockout)
    text(
        ax,
        24.5,
        y(TARGET) - 2.70,
        f"{TARGET:g} dB target",
        weight="bold",
        c=ROSE,
        bbox=knockout,
    )

    text(ax, 10.45, 81.5, "Hz", ha="right", weight="bold")
    text(ax, 10.45, 86.4, "n", ha="right", style="italic")
    text(ax, 10.45, 91.3, "Mean", ha="right")
    for j, band in enumerate(bands):
        x = left + (j + 0.5) * step
        if j:
            line(ax, x - step / 2, top, x - step / 2, bottom, c=RULE, lw=0.43, z=0)
        text(ax, x, 81.5, str(band.hz), weight="bold")
        text(ax, x, 86.4, str(band.n))
        text(ax, x, 91.3, f"{band.mean:.2f}".replace("-", "−"))

        # Dot positions are unchanged along the dB axis. Horizontal offsets
        # are only for legibility and do not pair housings across bands.
        summary_x = x + 3.7
        cloud = pack(band.points, y)
        radius = (DOT + EDGE / PT_PER_MM) / 2
        for housing, pos, offset in cloud:
            dx = x - 1.65 + offset
            if (
                dx - radius <= x - step / 2
                or dx + radius >= summary_x - 1.16
                or pos - radius <= top
                or pos + radius >= bottom
            ):
                raise ValueError(f"Check mark clearance at {band.hz} Hz for {housing}")
            dot(ax, dx, pos)
            # A point on top of the zero rule needs a numeric cue at print size.
            # Keep the real position. Only use a clear outer margin of the cloud.
            if 0 < abs(pos - y(0)) < radius:
                sign = -1 if pos == min(p[1] for p in cloud) else 1
                if sign == 1 and pos != max(p[1] for p in cloud):
                    raise ValueError(f"Choose an inset or separate sign key for {housing}.")
                value = dict(band.points)[housing]
                if abs(value) < 0.0005:
                    raise ValueError(f"Choose the precision of the near-zero label for {housing}.")
                line(ax, dx, pos + sign * (radius + 0.25), x, pos + sign * 3.1, c=GREY)
                text(ax, x, pos + sign * 4.9, f"{value:+.3f}".replace("-", "−"), size=7.6)
        if y(band.high) < top or y(band.low) > bottom or summary_x + 1.15 > x + step / 2:
            raise ValueError("Reflow the plot for this band count or attenuation range.")
        line(ax, summary_x, y(band.low), summary_x, y(band.high), lw=1.16, z=4)
        for bound in (band.low, band.high):
            line(ax, summary_x - 0.86, y(bound), summary_x + 0.86, y(bound), lw=0.88, z=4)
        ax.plot(summary_x, y(band.mean), "D", ms=4.6, mfc=INK, mew=0, zorder=5)

    pdf = out / "attenuation.pdf"
    fig.savefig(
        pdf,
        metadata={
            "Title": "Attenuation by octave band with a removable acoustic insert",
            "Subject": "Synthetic housing measurements and pointwise 95% Student t intervals",
            "CreationDate": None,
            "ModDate": None,
        },
    )
    plt.close(fig)
    # The preview is an exact rendering of the exported page at 10 px/mm.
    with pymupdf.open(pdf) as doc:
        doc[0].get_pixmap(dpi=254, alpha=False).save(out / "attenuation.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "csv",
        nargs="?",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "challenge1/sweeps.csv",
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    study, audit = analyze(args.csv)
    args.out.mkdir(parents=True, exist_ok=False)
    draw(args.out, study)
    describe(args.out, study)
    tables(args.out, study, audit)
