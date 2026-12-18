"""Read source tables and serialized PDF/SVG files without importing the rendering code."""

import csv
import io
import itertools
import json
import math
import statistics
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pymupdf as pdf
from PIL import Image

A = Path(sys.argv[1])
B = Path(__file__).resolve().parents[3] / "scientific-plotting/templates/plates/inputs"
MM = 25.4 / 72


def rows(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def load(directory):
    marks = json.loads((directory / "marks.json").read_text())
    svg = ET.parse(directory / "figure.svg")
    ids = [el.get("id") for el in svg.iter() if el.get("id")]
    assert len(ids) == len(set(ids))
    assert all(m["svg_id"] in ids for m in marks)
    return marks


def visible(page, m, allowance=0.05):
    for obj in page.get_cdrawings():
        x0, y0, x1, y1 = [z * MM for z in obj["rect"]]
        if (x1 - x0) > 6 or (y1 - y0) > 6 or not obj.get("fill"):
            continue
        if math.dist(((x0 + x1) / 2, (y0 + y1) / 2), (m["x_mm"], m["y_mm"])) < allowance:
            return True
    return False


def check_pair(folder):
    groups = {}
    raw = {}
    for r in rows(B / "paired.csv"):
        if r["value"] != "NA":
            raw[r["unit"], r["condition"], r["id"]] = float(r["value"])
            groups.setdefault((r["unit"], r["condition"]), []).append(float(r["value"]))
    keys = {u for u, c in groups}
    diff = {
        k: statistics.fmean(groups[k, "late"]) - statistics.fmean(groups[k, "early"])
        for k in keys
        if (k, "late") in groups
    }
    pts = load(folder)
    actual = {
        (m["unit"], m["condition"], m["key"]): m["value"] for m in pts if m["kind"] == "point"
    }
    assert actual == raw
    changes = {m["key"]: m["value"] for m in pts if m["kind"] == "paired change"}
    assert set(changes) == set(diff) and all(abs(diff[k] - v) < 1e-10 for k, v in changes.items())
    (estimate,) = [m for m in pts if m["kind"] == "estimate"]
    assert math.isclose(estimate["value"], sum(diff.values()) / len(diff))
    # The demo interval comes from seven paired changes, including a zero.
    assert np.allclose(estimate["interval"], [23 / 21, 13 / 3], atol=0.0001)
    with pdf.open(folder / "figure.pdf") as doc:
        assert all(
            visible(doc[0], m) for m in pts if m["kind"] in ["point", "paired change", "estimate"]
        )
        assert "7 paired changes" in doc[0].get_text()


def check_spatial(folder):
    img = Image.open(folder / "target.png")
    src = np.asarray(img)
    t = rows(folder / "regions.csv")
    for r in t:
        x, y = int(r["x_px"]), int(r["y_px"])
        values = src[y - 42 : y + 43, x - 42 : x + 43]
        assert math.isclose(float(r["value"]), sum(map(int, values.flat)) / 7225)
    with pdf.open(folder / "figure.pdf") as doc:
        page = doc[0]
        embedded = page.get_image_info(xrefs=True)
        assert len(embedded) == 2
        for q, ref, length in zip(embedded, [src, src[375:1125, 600:1800]], [50, 25], strict=True):
            a, b, c, d, e, _f = q["transform"]
            assert b == c == 0 and a > 0 and math.isclose(abs(a / d), 1.6, rel_tol=1e-6)
            values = np.asarray(Image.open(io.BytesIO(doc.extract_image(q["xref"])["image"])))
            if d < 0:
                values = values[::-1]
            assert np.array_equal(values, np.repeat(ref[:, :, None], 3, axis=2))
            target = length * 10 * a / ref.shape[1]
            lines = [
                r
                for r in page.get_cdrawings()
                if r["type"] == "s" and r["width"] > 1.6 and abs(r["rect"][0] - e) < 0.01
            ]
            assert len(lines) == 1 and abs(lines[0]["rect"][2] - e - target) < 0.01
        marks = [m for m in load(folder) if m["kind"] == "region value"]
        assert len(marks) == 6 and all(visible(page, m) for m in marks)


def check_time(folder):
    slots = {}
    for row in rows(B / "time.csv"):
        slots.setdefault(float(row["time"]), {})[row["id"]] = (
            None if row["value"] == "NA" else float(row["value"])
        )
    pts = load(folder)
    times = rows(folder / "times.csv")
    for entry in times:
        values = [v for v in slots[float(entry["time"])].values() if v is not None]
        assert len(values) == int(entry["n"]) and statistics.median(values) == float(
            entry["median"]
        )
    with pdf.open(folder / "figure.pdf") as doc:
        page = doc[0]
        lines = [
            v
            for v in page.get_cdrawings()
            if v["type"] == "s" and abs(v.get("width", 0) - 0.85) < 0.001
        ]
        assert len(lines) == 6 * 5 - 2, "A missing visit must interrupt both adjoining segments."
        for k in ("L1", "L2", "L3", "L4"):
            group = sorted([m for m in pts if m["key"] == k], key=lambda m: m["time"])
            assert [m["value"] for m in group] == [slots[t][k] for t in sorted(slots)]
            u, v = group[0]["x_mm"], group[-1]["x_mm"]
            for m in group:
                assert math.isclose((m["x_mm"] - u) / (v - u), m["time"] / 12, abs_tol=0.00001)
                if m["value"] is not None:
                    assert visible(page, m)
            for first, second in itertools.pairwise(group):
                present = all(k["value"] is not None for k in (first, second))
                expected = [(k["x_mm"], k["y_mm"]) for k in (first, second)]
                assert present == any(
                    np.allclose(np.asarray(line["items"][0][1:]) * MM, expected, atol=0.001)
                    for line in lines
                )


def check_model(width):
    reference = rows(B / "mechanism.csv")
    for design in ("evidence", "mechanism", "integrated"):
        folder = A / f"mechanism-{design}-nature{width}"
        marks = load(folder)
        with pdf.open(folder / "figure.pdf") as doc:
            assert len(marks) == 29 and all(visible(doc[0], m) for m in marks)
        real = {m["key"]: m["value"] for m in marks if m["kind"] == "point"}
        assert real == {r["id"]: float(r["value"]) for r in reference if r["value"] != "NA"}
        pred = {(m["key"], m["model"]): m["value"] for m in marks if m["kind"] == "prediction"}
        assert all(
            pred[r["state"], model] == float(r["prediction_" + model])
            for r in reference
            for model in "ab"
        )


def check_traits(folder):
    table = {r["node"]: r for r in rows(B / "traits.csv") if r["features"]}
    marks = load(folder)
    for k, row in table.items():
        parts = [item for item in marks if item["key"] == k]
        assert len(parts) == 5 and len({m["y_mm"] for m in parts}) == 1
        assert "".join(m["value"] for m in parts if m["kind"] == "feature") == row["features"]
        assert parts[-1]["value"] == (None if row["value"] == "NA" else float(row["value"]))


def check_genome(folder):
    table = {(r["track"], r["id"]): r for r in rows(B / "genome.csv")}
    seen = set()
    for m in load(folder):
        k = m["track"], m["key"]
        assert k not in seen
        row = table[k]
        seen.add(k)
        if row["kind"] == "point":
            assert int(row["start"]) == m["coordinate"] and m["value"] == (
                None if row["value"] == "NA" else float(row["value"])
            )
        else:
            assert [int(row[x]) for x in ("start", "end")] == m["value"] and m["strand"] == row[
                "strand"
            ]
    assert len(seen) == len(table)


for size in (89, 183):
    check_pair(A / f"paired-nature{size}")
    check_spatial(A / f"spatial-nature{size}")
    check_time(A / f"time-nature{size}")
    check_model(size)
    check_traits(A / f"traits-nature{size}")
    check_genome(A / f"genome-nature{size}")
    print(
        size,
        "mm. Matched paired observations, time gaps, regions, pixels, scale bars, rival predictions, tip states and genomic records.",
    )
