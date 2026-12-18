#!/usr/bin/env python3
"""Independent answer key for the simulated study. Does not import the plotter."""

import argparse
import csv
import json
import statistics
from pathlib import Path

import pymupdf as pdf


def checks(folder):
    with Path(__file__).with_name("simulated.csv").open(encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    with pdf.open(folder / "illustrated.pdf") as a, pdf.open(folder / "text.pdf") as b:
        if a[0].rect != b[0].rect:
            raise ValueError("Unequal page sizes.")
        region = pdf.Rect(a[0].rect)
        region.x0 = 65 * 72 / 25.4
        if (
            a[0].get_pixmap(clip=region, dpi=300).digest
            != b[0].get_pixmap(clip=region, dpi=300).digest
        ):
            raise ValueError("The measurement panel must be the only changed region.")
        words = [
            (t, (x + x1) * 25.4 / 144, (y + y1) * 25.4 / 144)
            for x, y, x1, y1, t, *_ in a[0].get_text("words")
        ]

    # Recover the two scales from printed labels. A small tolerance allows
    # font bearings. The placements below are for this 178 mm layout only.
    def axis(left, right, expected):
        ticks = sorted(
            (x, int(t.replace("−", "-"))) for t, x, y in words if left < x < right and 69 < y < 72
        )
        if [v for _, v in ticks] != list(expected):
            raise ValueError(f"Review printed ticks {ticks}")
        slope, intercept = statistics.linear_regression(
            *zip(*[(v, x) for x, v in ticks], strict=True)
        )
        if any(abs(slope * v + intercept - x) > 0.15 for x, v in ticks):
            raise ValueError("Uneven tick spacing.")
        return lambda value: slope * value + intercept

    raw = axis(74, 129, range(115, 146, 5))
    change = axis(130, 168, range(-2, 6))
    cases = []

    def add(name, target, expect, region=None, count=None):
        item = {"id": name, "target": target, "expect": expect}
        if region:
            item["box_mm"] = [round(v, 3) for v in region]
        if count is not None:
            item["count"] = count
        cases.append(item)

    add("units", "pdf", "Fork length (mm)", count=1)
    add("direction", "pdf", "Observer 2 − observer 1", count=1)
    pairs = []
    for row in rows:
        key = row["fish"]
        (y,) = [y for t, x, y in words if t == key]
        one = int(row["observer_1_mm"])
        x = raw(one)
        # Test both edges of the blue open circle. Near ties can move vertically.
        for edge, dx in (("left", -1.27), ("right", 1.27)):
            add(
                f"{key} open circle {edge}",
                "mark",
                "#004488",
                [x + dx - 0.2, y - 1.8, x + dx + 0.2, y + 1.8],
            )
        if row["observer_2_mm"] == "NA":
            delta = "NA"
            add(f"{key} no triangle", "mark", "#bb5566", [74, y - 2, 129, y + 2], 0)
            add(f"{key} no square", "mark", "#ddaa33", [131, y - 2, 168, y + 2], 0)
            add(f"{key} missing", "alt", f"missing for {key}")
        else:
            two = int(row["observer_2_mm"])
            value = two - one
            pairs.append(value)
            delta = f"{value:+}" if value else "0"
            x = raw(two)
            add(f"{key} triangle", "mark", "#bb5566", [x - 0.25, y - 1.75, x + 0.25, y + 1.75])
            x = change(value)
            add(f"{key} difference", "mark", "#ddaa33", [x - 0.3, y - 0.3, x + 0.3, y + 0.6])
            if abs(value) == 1:
                add(f"{key} first label", "pdf", str(one), [75, y - 3.2, 127, y + 3.2], 1)
                add(f"{key} second label", "pdf", str(two), [75, y - 3.2, 127, y + 3.2], 1)
            if value == 0:
                add(
                    f"{key} shared reading", "pdf", f"Both {one} mm", [75, y - 2.2, 127, y + 2.2], 1
                )
                add(f"{key} tie", "alt", f"agreed on {key}")
            elif value < 0:
                add(f"{key} reversal", "alt", f"{key} ({delta} mm)")
        add(f"{key} signed label", "pdf", delta, [169, y - 2.2, 177, y + 2.2], 1)
    add("paired count", "pdf", f"{len(pairs)} complete pairs", count=1)
    for target in ["caption", "alt"]:
        add(f"{target} denominator", target, f"{len(rows)} simulated fish")
        add(
            f"{target} direction",
            target,
            f"Observer 2 recorded longer fork lengths in {sum(d > 0 for d in pairs)} of {len(pairs)} complete pairs",
        )
        add(
            f"{target} median",
            target,
            f"median paired difference was {statistics.median(pairs):+g} mm",
        )
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(checks(args.folder), indent=2, ensure_ascii=False))
