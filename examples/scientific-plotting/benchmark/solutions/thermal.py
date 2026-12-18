"""Regenerate the two-panel heat-transfer figure and summary from the two CSV exports.

Usage: python thermal.py --data challenge2 --out result
The schematic uses the geometry in the supplied methods brief. The input dates
and times are local to the instruments and lie on a shared calendar.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from statistics import median

import matplotlib as mpl

mpl.use("Agg")
import itertools

from matplotlib import pyplot as plt
from matplotlib.colors import to_hex, to_rgb
from matplotlib.patches import FancyBboxPatch, PathPatch, Polygon, Rectangle
from matplotlib.path import Path as MplPath
from pypubfigs import friendly_pal, theme_simple

HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT = 174, 94  # mm
THICKNESS = 30  # mm, illuminated surface at x = 0
CLOCK_LEAD, START, STOP, MAX_GAP = 13, -90, 900, 25  # s
LEFT, RIGHT, TOP, BOTTOM = 72, 169, 16, 81
ROW_SPACE = 3
TRACK = (BOTTOM - TOP - 2 * ROW_SPACE) / 3
INK, SOFT = "#182532", "#455767"
BLUE, ROSE, GOLD = friendly_pal("contrast_three")


def mix(colour, fraction, background="#ffffff"):
    return to_hex(
        [fraction * c + (1 - fraction) * b for c, b in zip(to_rgb(colour), to_rgb(background))]
    )


# Give the light third hue more contrast against paper. Use a pale version of
# the lamp ink for the exposure interval and blue for the glass outline.
OCHRE = mix(GOLD, 0.68, "#000000")
LAMP, BAND = mix(GOLD, 0.70, ROSE), mix(GOLD, 0.21)
GLASS, EDGE = mix(BLUE, 0.065), mix(BLUE, 0.48, INK)


@dataclass(frozen=True)
class Probe:
    id: str
    depth: int
    marker: str
    colour: str
    shape_name: str


PROBES = (
    Probe("T5", 2, "o", ROSE, "circle"),
    Probe("T8", 10, "s", OCHRE, "square"),
    Probe("T2", 24, "^", BLUE, "triangle"),
)


@dataclass(frozen=True)
class Record:
    probe: Probe
    baseline: Decimal
    data: list[tuple[int, Decimal]]
    segments: list[list[tuple[int, Decimal]]]
    peak: tuple[int, Decimal]


def read_csv(file):
    with file.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"Duplicate field names in {file}")
        return list(reader)


def analyse(folder):
    events = read_csv(folder / "switches.csv")
    if len(events) != 2 or {r["state"] for r in events} != {"on", "off"}:
        raise ValueError("Expected a single on/off pulse.")
    switches = {r["state"]: datetime.fromisoformat(r["controller_local"]) for r in events}
    duration = (switches["off"] - switches["on"]).total_seconds()
    if not (0 < duration <= STOP and duration.is_integer()):
        raise ValueError("Unexpected controller interval.")
    rows = {}
    for r in read_csv(folder / "logger.csv"):
        stamp = datetime.fromisoformat(r["logger_local"]) - timedelta(seconds=CLOCK_LEAD)
        elapsed = (stamp - switches["on"]).total_seconds()
        if not elapsed.is_integer() or elapsed in rows:
            raise ValueError(f"Duplicate or fractional second at {stamp}")
        rows[int(elapsed)] = r
    readings = sorted((t, r) for t, r in rows.items() if START <= t <= STOP)
    results = []
    for probe in PROBES:
        field = probe.id + "_degC"
        sample = [(t, Decimal(r[field])) for t, r in readings if r[field].strip()]
        if any(not v.is_finite() for _, v in sample):
            raise ValueError(f"Invalid measurement for {probe.id}")
        # The inclusive window was applied above. Never include t = 0 in baseline.
        base = median(v for t, v in sample if t < 0)
        data = [(t, v - base) for t, v in sample]
        peak = max((x for x in data if x[0] >= 0), key=lambda x: (x[1], -x[0]))
        segments = []
        for t, y in data:
            if not segments or t - segments[-1][-1][0] > MAX_GAP:
                segments.append([])
            segments[-1].append((t, y))
        results.append(Record(probe, base, data, segments, peak))
    return int(duration), results


def configure():
    theme_simple(base_size=8)
    mpl.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "DejaVu Sans"],
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "axes.edgecolor": SOFT,
            "axes.linewidth": 0.6,
            "axes.unicode_minus": True,
            "axes.formatter.useoffset": False,
            "figure.facecolor": "white",
            "axes.facecolor": "none",
            "savefig.facecolor": "white",
            "savefig.bbox": None,
            "pdf.fonttype": 42,
            "path.simplify": False,
            "lines.solid_capstyle": "round",
            "lines.solid_joinstyle": "round",
            "lines.markeredgewidth": 0,
        }
    )


def page():
    fig = plt.figure(figsize=(WIDTH / 25.4, HEIGHT / 25.4))
    # Coordinates on the drawing surface are page millimetres from upper left.
    art = fig.add_axes([0, 0, 1, 1], xlim=(0, WIDTH), ylim=(HEIGHT, 0))
    art.axis("off")
    return fig, art


def text(page, x, y, s, size=8.5, weight="normal", align="center", **kw):
    return page.text(
        x, y, s, ha=align, va="center", fontsize=size, fontweight=weight, linespacing=1.08, **kw
    )


def rule(page, x0, y0, x1, y1, c=INK, w=0.65, **kw):
    page.plot([x0, x1], [y0, y1], color=c, lw=w, solid_capstyle="butt", **kw)


def arrow_tip(page, x, y, sign=1, c=INK, length=1.8, half=0.63):
    page.add_patch(
        Polygon(
            [(x, y), (x - sign * length, y + half), (x - sign * length, y - half)],
            closed=True,
            facecolor=c,
            edgecolor="none",
            zorder=3,
        )
    )


def symbol(ax, p, x, y, size, edge="white", lw=0.65):
    ax.plot(
        [x],
        [y],
        marker=p.marker,
        markersize=size,
        markerfacecolor=p.colour,
        markeredgecolor=edge,
        markeredgewidth=lw,
        linestyle="none",
        zorder=8,
        clip_on=False,
    )


def draw_lamp(art, x, y, end):
    """Side-view infrared source and parallel rays normal to the slab face."""
    # Local outline for a generic lamp, with an open reflector on the right.
    art.add_patch(
        FancyBboxPatch(
            (x - 7.6, y - 3.7),
            4.9,
            7.4,
            boxstyle="round,pad=0,rounding_size=0.6",
            linewidth=0.8,
            facecolor="#CBD4DB",
            edgecolor=SOFT,
        )
    )
    for dy in (-2.2, 0, 2.2):
        rule(art, x - 7.4, y + dy, x - 5.7, y + dy, SOFT, 0.55)
    outline = MplPath(
        [(x, y - 10.6), (x - 8.0, y - 6.6), (x - 8.0, y + 6.6), (x, y + 10.6)],
        [MplPath.MOVETO] + [MplPath.CURVE4] * 3,
    )
    art.add_patch(PathPatch(outline, fc="#EDF0F2", ec=SOFT, lw=1.1))
    art.add_patch(
        FancyBboxPatch(
            (x - 2.7, y - 7.5),
            2.25,
            15,
            boxstyle="round,pad=0,rounding_size=1.08",
            linewidth=0.8,
            facecolor=BAND,
            edgecolor=LAMP,
        )
    )
    rule(art, x - 1.57, y - 6.2, x - 1.57, y + 6.2, LAMP, 1.15)
    for dy in (-7.6, -3.8, 0, 3.8, 7.6):
        rule(art, x + 0.8, y + dy, end - 0.5, y + dy, LAMP, 0.9)
        arrow_tip(art, end, y + dy, c=LAMP, length=1.85, half=0.76)


def cross_section(art, rows):
    x0, x1 = 19, 19 + THICKNESS
    # Only this dimension has physical scale. The vertical arrangement links
    # each junction to its own temperature track and is otherwise arbitrary.
    centres = [TOP + TRACK / 2 + k * (TRACK + ROW_SPACE) for k in range(len(rows))]
    art.add_patch(
        Rectangle((x0, TOP), x1 - x0, BOTTOM - TOP, facecolor=GLASS, edgecolor=EDGE, linewidth=0.85)
    )
    midpoint = (x0 + x1) / 2
    for x in (x0, x1):
        rule(art, x, TOP - 1.0, x, TOP - 5.3, SOFT, 0.55)
    dy = TOP - 3.7
    rule(art, x0, dy, midpoint - 6.1, dy, SOFT)
    rule(art, midpoint + 6.1, dy, x1, dy, SOFT)
    arrow_tip(art, x0, dy, -1, SOFT)
    arrow_tip(art, x1, dy, 1, SOFT)
    text(art, midpoint, dy, f"{THICKNESS} mm", 8.5)
    draw_lamp(art, 10.2, centres[1], x0 - 0.25)
    text(art, 9.3, centres[1] - 17, "Infrared\nlamp")
    text(art, 54.3, centres[1], "Room\nair")
    for row, y in zip(rows, centres):
        p = row.probe
        x = x0 + (x1 - x0) * p.depth / THICKNESS
        symbol(art, p, x, y, 7.4 if p.marker != "^" else 8.6)
        direction = 1 if x < midpoint else -1
        if direction == 1:
            text(art, x + 2.8, y, p.id, 9, "bold", "left")
            text(art, x + 8.3, y, f"{p.depth} mm", 8.6, align="left")
        else:
            text(art, x - 17.6, y, p.id, 9, "bold", "left")
            text(art, x - 2.8, y, f"{p.depth} mm", 8.6, align="right")
    text(art, midpoint, 90.2, "Depth from illuminated face", 9)


def setup_titles(art):
    text(art, 2.4, 4.7, "a", 12, "bold", "left")
    text(art, 8.0, 4.7, "Probe depths in glass", 10, "bold", "left")
    text(art, 60.1, 4.7, "b", 12, "bold", "left")
    text(art, 65.7, 4.7, "Temperature response to one simulated pulse", 10, "bold", "left")
    text(art, 62.8, (TOP + BOTTOM) / 2, "Temperature change (°C)", 9, rotation=90)
    text(art, (LEFT + RIGHT) / 2, 90.2, "Time from lamp switch-on (s)", 9)


def axis_box(fig, top, height, last):
    ax = fig.add_axes(
        [LEFT / WIDTH, 1 - (top + height) / HEIGHT, (RIGHT - LEFT) / WIDTH, height / HEIGHT]
    )
    ax.set_xlim(START, STOP)
    ax.set_ylim(-1.1, 16.9)
    ax.set_yticks([0, 5, 10, 15])
    ax.set_xticks([START, 0, 180, 360, 540, 720, STOP])
    ax.tick_params(
        axis="both", labelsize=8, length=2.5, width=0.55, pad=2.4, direction="out", color=SOFT
    )
    ax.tick_params(axis="x", labelbottom=last, bottom=last)
    ax.spines["bottom"].set_visible(last)
    for v in [0, 5, 10, 15]:
        ax.axhline(v, c="#A3AEB8" if not v else "#DCE3E8", lw=0.55, zorder=0)
    return ax


def window(art, duration):
    def tx(t):
        return LEFT + (t - START) / (STOP - START) * (RIGHT - LEFT)

    start, end = tx(0), tx(duration)
    art.add_patch(
        Rectangle(
            (start, TOP), end - start, BOTTOM - TOP, facecolor=BAND, edgecolor="none", zorder=0
        )
    )
    for x in (start, end):
        rule(art, x, TOP, x, BOTTOM, mix(LAMP, 0.68), 0.6)
    text(art, (start + end) / 2, TOP - 3.7, "Lamp on", 8.5, "bold")


def curve(ax, record):
    p = record.probe
    for segment in record.segments:
        t, y = zip(*segment)
        if min(y) < -1 or max(y) > 16.6:
            raise ValueError("Revisit the temperature scale before rendering.")
        ax.plot(
            t,
            [float(r) for r in y],
            color=p.colour,
            lw=0.8,
            marker=p.marker,
            markersize=1.65 if p.marker != "^" else 1.95,
            markevery=[i for i, s in enumerate(t) if s != record.peak[0]],
            markeredgewidth=0,
            clip_on=False,
            zorder=4,
        )
    t, v = record.peak
    symbol(ax, p, t, float(v), 3.7 if p.marker != "^" else 4.3, lw=0.4)


def tracks(fig, art, records, duration):
    window(art, duration)
    for i, row in enumerate(records):
        ax = axis_box(fig, TOP + i * (TRACK + ROW_SPACE), TRACK, i == len(records) - 1)
        curve(ax, row)
        p = row.probe
        t, y = row.peak
        # Repeat the keyed shape at the sampled maximum and label each track
        # where the source has no readings to obscure.
        ax.plot([478], [12.5], color=p.colour, marker=p.marker, ms=5.8, ls="none", zorder=5)
        text(ax, 511, 12.5, p.id, 8.8, "bold", "left", zorder=5)
        text(ax, 567, 12.5, f"Peak {y:.2f} °C at {t} s", 8.5, align="left", zorder=5)


def render(folder, records, duration):
    configure()
    fig, art = page()
    setup_titles(art)
    cross_section(art, records)
    tracks(fig, art, records, duration)
    fig.savefig(
        folder / "figure.pdf",
        metadata={
            "Title": "Probe depth and temperature response in a glass slab",
            "Subject": "One simulated infrared pulse",
            "CreationDate": None,
            "ModDate": None,
        },
    )
    fig.savefig(folder / "figure.png", dpi=300)
    plt.close(fig)


def write_results(folder, records, duration):
    with (folder / "peaks.csv").open("w", newline="", encoding="utf-8") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(["probe", "depth_mm", "baseline_C", "peak_rise_C", "peak_time_s"])
        for row in records:
            t, v = row.peak
            out.writerow([row.probe.id, row.probe.depth, f"{row.baseline:.2f}", f"{v:.2f}", t])
    peaks = [f"{r.probe.id} ({r.peak[1]:.2f} °C at {r.peak[0]} s)" for r in records]
    peak_line = ", ".join(peaks)

    def trend(column, up, down):
        pairs = list(itertools.pairwise(column))
        if all(a < b for a, b in pairs):
            return up
        if all(a > b for a, b in pairs):
            return down
        if all(a == b for a, b in pairs):
            return "were equal across depths"
        return "did not follow a strictly monotonic pattern with depth"

    amount = trend([r.peak[1] for r in records], "increased with depth", "decreased with depth")
    timing = trend(
        [r.peak[0] for r in records],
        "occurred later at greater depths",
        "occurred earlier at greater depths",
    )
    conclusion = (
        f"Sampled peak rises {amount}. Peaks {timing}. "
        f"In order from the illuminated face, the peaks were {peak_line}. "
    )
    caption = (
        "Temperature response of glass to one simulated infrared pulse. "
        "(a) Arrows show normal incidence on the left face. Only depth is to scale. "
        f"(b) Shading marks the {duration} s exposure. After correction for the {CLOCK_LEAD} s logger lead, "
        f"each trace shows the change from its own median over the {abs(START)} s before switch-on. "
        f"Lines join unsmoothed readings at most {MAX_GAP} s apart. "
        f"Larger symbols mark sampled peaks. {conclusion}"
        "Gaps may conceal higher peaks. One run cannot establish repeatability.\n"
    )
    alt = (
        "In this simulation, the left face of a 30 mm glass slab receives infrared light, and room air contacts the right face. "
        + " ".join(
            f"A {r.probe.shape_name} marks {r.probe.id} at {r.probe.depth} mm." for r in records
        )
        + f" Three aligned traces span −{abs(START)} to {STOP} seconds. The lamp is on from 0 to {duration} seconds. "
        + conclusion
        + " ".join(
            f"{r.probe.id} has "
            + ("gaps of " if len(r.segments) > 2 else "a gap of ")
            + " and ".join(
                f"{right[0][0] - left[-1][0]} s" for left, right in zip(r.segments, r.segments[1:])
            )
            + "."
            for r in records
            if len(r.segments) > 1
        )
        + "\n"
    )
    (folder / "caption.txt").write_text(caption, encoding="utf-8")
    (folder / "alt.txt").write_text(alt, encoding="utf-8")


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--data", type=Path, default=HERE.parent / "challenge2")
    args.add_argument("--out", type=Path, required=True)
    opts = args.parse_args()
    duration, records = analyse(opts.data)
    opts.out.mkdir(exist_ok=False, parents=True)
    render(opts.out, records, duration)
    write_results(opts.out, records, duration)


if __name__ == "__main__":
    main()
