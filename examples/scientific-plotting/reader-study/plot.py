#!/usr/bin/env python3
"""Generate two matched teaching proofs. All measurements are simulated."""

import argparse
import csv
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fish import draw
from pypubfigs import friendly_pal, theme_simple

HERE = Path(__file__).resolve().parent
BLUE, ROSE, GOLD = friendly_pal("contrast_three")
INK = "#202020"
WIDTH, HEIGHT = 178, 82


def data():
    with (HERE / "simulated.csv").open(encoding="utf-8") as stream:
        rows = [
            (
                r["fish"],
                int(r["observer_1_mm"]),
                None if r["observer_2_mm"] == "NA" else int(r["observer_2_mm"]),
            )
            for r in csv.DictReader(stream)
        ]
    if len({i for i, _, _ in rows}) != len(rows):
        raise ValueError("Repeated fish ID.")
    return sorted(rows)


def build(rows, art):
    theme_simple(base_size=8)
    plt.rcParams.update(
        {
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
            "svg.hashsalt": "fork",
            "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"],
            "savefig.bbox": None,
            "text.color": INK,
        }
    )
    fig = plt.figure(figsize=(WIDTH / 25.4, HEIGHT / 25.4), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, WIDTH), ylim=(HEIGHT, 0), aspect="equal")
    ax.axis("off")

    def text(x, y, s, align="left", strong=False, size=8):
        ax.text(
            x, y, s, ha=align, va="center", fontsize=size, weight="bold" if strong else "normal"
        )

    def line(x1, x2, y1, y2, color=INK, width=0.6):
        ax.plot([x1, x2], [y1, y2], lw=width, color=color, solid_capstyle="butt", zorder=0)

    def mark(x, y, kind, key=None):
        marker, size, fc, ec, lw = {
            "first": ("o", 7.2, "white", BLUE, 1.0),
            "second": ("^", 4.6, ROSE, ROSE, 0.5),
            "change": ("s", 4.8, GOLD, INK, 0.6),
        }[kind]
        ax.plot(x, y, marker=marker, ms=size, mfc=fc, mec=ec, mew=lw, ls="", gid=key, zorder=3)

    for x, letter, heading in [
        (2, "a", "Measurement"),
        (66, "b", "Fork length (mm)"),
        (133, "c", "Difference (mm)"),
    ]:
        text(x, 4, letter, strong=True, size=9.5)
        text(x + 5, 4, heading, strong=True, size=8.6)

    if art:
        specimen = fig.add_axes(
            [0, -9 / HEIGHT, 1, 1], xlim=(0, WIDTH), ylim=(HEIGHT, 0), aspect="equal"
        )
        specimen.axis("off")
        draw(specimen, BLUE, INK)
        text(29.5, 22.5, "Fork length", "center")
        text(33, 60.5, "Schematic, not to scale", "center", size=7.4)
    # Keep the same definition, legend, numeric evidence and typography.
    text(
        32.7,
        13.3,
        "Measure from the tip of the snout to\nthe notch between the two tail lobes.",
        "center",
    )
    text(32.7, 72, "Simulated fish measurements", "center", strong=True)
    mark(78, 11.2, "first")
    text(81, 11.2, "Observer 1")
    mark(104, 11.2, "second")
    text(107, 11.2, "Observer 2")
    text(154, 11.2, "Observer 2 − observer 1", "center", size=7.6)
    text(67, 11.2, "Fish", strong=True)

    def raw(v):
        return 77 + (v - 115) * 1.6

    def change(v):
        return 143 + v * 4.5

    pairs = [b - a for _, a, b in rows if b is not None]
    line(143, 143, 15.5, 67, color=".56")
    for idx, (fish, a, b) in enumerate(rows):
        y = 18 + idx * 5.1
        text(67, y, fish)
        # Separate nearly touching symbols perpendicular to the measured axis.
        # A true tie is encoded by a triangle inside an open circle.
        lane = 1.15 if b is not None and 0 < abs(raw(a) - raw(b)) < 2.4 else 0
        if b is not None:
            line(raw(a), raw(b), y - lane, y + lane, width=0.9)
            delta = b - a
            line(change(0), change(delta), y, y, width=0.85)
            mark(change(delta), y, "change", f"{fish}-change")
        mark(raw(a), y - lane, "first", f"{fish}-1")
        if b is not None:
            mark(raw(b), y + lane, "second", f"{fish}-2")
        if lane:
            text(raw(a) - 2.2, y - lane, str(a), "right", size=7.3)
            text(raw(b) + 1.75, y + lane, str(b), size=7.3)
        if b == a:
            text(raw(a) + 2.7, y, f"Both {a} mm", size=7.3)
        difference = "NA" if b is None else (f"{b - a:+}" if b != a else "0").replace("-", "−")
        text(175, y, difference, "right")
    for start, end, fn, ticks in [
        (75, 128, raw, range(115, 146, 5)),
        (131.75, 168, change, range(-2, 6)),
    ]:
        line(start, end, 67, 67)
        for val in ticks:
            x = fn(val)
            line(x, x, 67, 68)
            text(x, 70.6, str(val).replace("-", "−"), "center", size=7.5)
    text(67, 77, "NA = no second reading", size=7.5)
    text(175, 77, f"{len(pairs)} complete pairs", "right", size=7.5)
    return fig


def main(out):
    rows = data()
    pairs = [b - a for _, a, b in rows if b is not None]
    summary = (
        f"Observer 2 recorded longer fork lengths in {sum(d > 0 for d in pairs)} of "
        f"{len(pairs)} complete pairs. The median paired difference was {median(pairs):+g} mm."
    )
    caption = (
        f"Two observers measured the same {len(rows)} simulated fish. {summary} "
        "a, Fork length runs from the snout tip to the tail fork. "
        "b, Each row represents one fish. Open circles and solid triangles identify observers. "
        "Nearby symbols are separated vertically. A triangle inside a circle marks a tie. c, Squares show observer 2 minus observer 1. Only complete pairs contribute to the median. "
        "The simulated readings provide no reference standard for accuracy."
    )
    out.mkdir(parents=True, exist_ok=True)
    for name in ("illustrated", "text"):
        art = name == "illustrated"
        fig = build(rows, art)
        fig.savefig(out / f"{name}.pdf", metadata={"CreationDate": None})
        if art:
            fig.savefig(out / f"{name}.png", dpi=300)

        lead = (
            "A schematic marks the snout and tail fork."
            if art
            else "Text defines the length measurement."
        )
        differences = {i: b - a for i, a, b in rows if b is not None}
        shorter = ", ".join(f"{i} ({v:+} mm)" for i, v in differences.items() if v < 0).replace(
            "-", "−"
        )
        tied = ", ".join(i for i, v in differences.items() if not v)
        missing = ", ".join(i for i, _, b in rows if b is None)
        alt = (
            f"{lead} Paired readings for {len(rows)} simulated fish. {summary} "
            f"Observer 2 recorded a shorter length for {shorter}. The observers agreed on {tied}. "
            f"The second reading is missing for {missing}."
        )
        if art:
            fig.savefig(
                out / f"{name}.svg",
                metadata={
                    "Title": "Fork length in simulated fish",
                    "Description": alt,
                    "Date": None,
                },
            )
            svg = out / f"{name}.svg"
            lines = svg.read_text(encoding="utf-8").splitlines()
            svg.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf-8")
        plt.close(fig)
        for ext, content in [("caption", caption), ("alt", alt)]:
            (out / f"{name}.{ext}.txt").write_text(content + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    main(parser.parse_args().out)
