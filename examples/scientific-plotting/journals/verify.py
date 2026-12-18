#!/usr/bin/env python3
"""Recover measurements from these particular PDFs without importing the plotting code."""

import csv
import statistics
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pymupdf as pdf

SOURCE = Path(__file__).resolve().parents[3] / "scientific-plotting/templates/bills/measurements.csv"
# Independently specified contrast_three assignments. An accidental swap should fail.
COLORS = {"#004488": "Adelie", "#bb5566": "Chinstrap", "#ddaa33": "Gentoo", "#1f1f1f": "Pooled"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def group(rgb):
    return COLORS["#" + "".join(f"{round(v * 255):02x}" for v in rgb)]


def decode(ticks, words, axis):
    # Match each tick to the adjacent printed number, then invert that axis.
    pos, values = [], []
    for tick in ticks:
        x, y, x1, y1 = tick
        near = [
            w
            for w in words
            if w[4].isdigit()
            and (
                (abs((w[0] + w[2]) / 2 - x) < 0.5 and 0 < (w[1] + w[3]) / 2 - y1 < 10)
                if axis == 0
                else (abs((w[1] + w[3]) / 2 - y) < 1 and 0 < x - (w[0] + w[2]) / 2 < 10)
            )
        ]
        require(len(near) == 1, f"Ambiguous tick at {tick}")
        pos.append(tick[axis])
        values.append(int(near[0][4]))
    m, b = statistics.linear_regression(pos, values)
    require(
        max(abs(m * v + b - w) for v, w in zip(pos, values, strict=True)) < 0.001,
        "Nonlinear or mislabeled axis",
    )
    return lambda v: m * v + b


def verify(path):
    with SOURCE.open(encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if "NA" not in (r["length_mm"], r["depth_mm"])]
    raw = [(r["species"], float(r["length_mm"]), float(r["depth_mm"])) for r in rows]
    with pdf.open(path) as doc:
        page = doc[0]
        drawings = page.get_cdrawings()
        words = page.get_text("words")
    text = [w[4].replace("−", "-") for w in words]
    compact = "compact" in path.stem
    science = path.stem.startswith("bills_science")
    double = science or "_data" in path.stem
    require(("penguin" not in text) == double, "Check art and data-only selection")

    # Locate the 2.3 pt axis ticks, the translucent data marks and the outline rings.
    boxes = [pdf.Rect(d["rect"]) for d in drawings]
    xt = [r for r in boxes if r.width < 0.01 and abs(r.height - 2.3) < 0.01]
    yt = [r for r in boxes if r.height < 0.01 and abs(r.width - 2.3) < 0.01]
    pts = [d for d in drawings if 0 < d.get("fill_opacity", 1) < 0.5]
    fits = [d for d in drawings if abs(d.get("width", 0) - 1.05) < 0.01]
    rings = [r for d, r in zip(drawings, boxes, strict=True) if abs(d.get("width", 0) - 0.76) < 0.01]
    panels = 2 if double else 1
    svg = path.with_suffix(".svg")
    if svg.is_file():
        # The Matplotlib SVG uses PDF points in its viewBox. Check every public
        # sample key against the same axes, including both members of each tie.
        marks = [m for m in ET.parse(svg).iter("{http://www.w3.org/2000/svg}use") if m.get("id")]
        by_id = {m.get("id"): m for m in marks}
        require(len(marks) == len(by_id) == panels * len(rows), "Missing or repeated SVG keys")
    require(
        (len(xt), len(yt), len(pts), len(fits), len(rings))
        == (6 * panels, 5 * panels, len(raw) * panels, 4, 1 + 4 * panels),
        "Incorrect tick, point, fit or ring count",
    )
    for i in range(panels):
        x = decode(xt[6 * i : 6 * i + 6], words, 0)
        y = decode(yt[5 * i : 5 * i + 5], words, 1)

        def center(rect, x=x, y=y):
            a, b, c, d = rect
            return round(x((a + c) / 2), 3), round(y((b + d) / 2), 3)

        pooled_only = double and i == 0
        if svg.is_file():
            prefix = "pooled" if pooled_only else "split"
            for row, (name, length, depth) in zip(rows, raw, strict=True):
                key = f"{prefix}-{name}-{row['sample']}"
                m = by_id[key]
                require(
                    abs(x(float(m.get("x"))) - length) < 0.001
                    and abs(y(float(m.get("y"))) - depth) < 0.001,
                    f"Check SVG position for {key}",
                )
                require(row["individual"] in m.findtext("{*}title", ""), f"Check SVG ID for {key}")
        expected = Counter(("Pooled" if pooled_only else g, u, v) for g, u, v in raw)
        data = pts[i * len(raw) : (i + 1) * len(raw)]
        observed = Counter((group(d["fill"]), *center(d["rect"])) for d in data)
        require(
            observed == expected, f"Incorrect coordinates, multiplicities or species in plot {i + 1}"
        )
        if science:
            require(min(pdf.Rect(d["rect"]).width for d in data) >= 5.99, "Small Science marker")
        tied = Counter((u, v) for (_, u, v), count in expected.items() if count == 2)
        require(
            Counter(map(center, rings[1 + 4 * i : 5 + 4 * i])) == tied,
            "Misplaced or missing overlap rings",
        )
        for line in fits:
            label = group(line["color"])
            if double and pooled_only != (label == "Pooled"):
                continue
            xs, ys = zip(*[(u, v) for g, u, v in raw if label in (g, "Pooled")], strict=True)
            slope, intercept = statistics.linear_regression(xs, ys)
            _, a, b = line["items"][0]
            for point, value in [(a, min(xs)), (b, max(xs))]:
                require(
                    abs(x(point[0]) - value) < 0.001
                    and abs(y(point[1]) - slope * value - intercept) < 0.001,
                    f"Incorrect fit endpoint for {label}",
                )

    # Coefficients and denominators must stay together in the printed table.
    values = []
    for season in ("All", "PAL0708", "PAL0809", "PAL0910"):
        for name in ("Pooled", "Adelie", "Chinstrap", "Gentoo"):
            subset = [
                pair[1:]
                for pair, row in zip(raw, rows, strict=True)
                if name in ("Pooled", pair[0]) and season in ("All", row["season"])
            ]
            r = f"{statistics.correlation(*zip(*subset, strict=True)):+.2f}"
            n = str(len(subset))
            values.append((r, f"({n})") if compact else (n, r))
    printed = [
        (word, text[i + 1]) if compact else (text[i - 1], word)
        for i, word in enumerate(text)
        if word.startswith(("+0.", "-0."))
    ]
    require(printed == values, "Check all printed statistics and their order")
    print(
        f"{path.name}   {len(pts)} points, {len(rings) - 1} overlaps, 4 fitted lines and 16 r/n pairs verified"
    )


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Usage: python verify.py /path/to/bills_*.pdf")
    for name in sys.argv[1:]:
        verify(Path(name))
