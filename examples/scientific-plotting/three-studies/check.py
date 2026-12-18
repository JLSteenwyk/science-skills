"""Verify the three-study exports from their source records. No plotting code is imported."""

import argparse
import csv
import math
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

import pymupdf

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
LEAVES = BASE.parents[1] / "scientific-plotting/templates/leaf-series"
sys.path.insert(0, str(LEAVES))
from verify import MM, records, vectors


def table(file):
    with file.open(encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))


def near(a, b):
    return abs(a - b) < 0.001


def pixel_check(pix, x, y, color):
    actual = pix.pixel(int(x * 600 / 25.4), int(y * 600 / 25.4))
    assert math.dist(actual, color) < 5, ("Covered mark", x, y, actual)


def iris(paths, pix, index, bucket):
    rows = table(BASE / "iris/iris.csv")
    assert len(rows) == 150
    bars = sorted((y, x, u, v) for d, (x, y, u, v) in paths if d["fill"] and x < 60 and y > 59)
    ticks = sorted(
        x for _, (x, y, u, v) in paths if x < 60 and near(x, u) and near(y, 90) and near(v, 91)
    )
    assert len(ticks) == 4 and len(bars) == 4
    marks = {m["key"]: m for m in bucket["flowers sharing values"]}
    fields = ["petal_length_cm", "sepal_length_cm"]
    for (label, extra), (y, x, u, v) in zip(
        [
            ("None", []),
            ("Petal", ["petal_width_cm"]),
            ("Sepal", ["sepal_width_cm"]),
            ("Both", ["petal_width_cm", "sepal_width_cm"]),
        ],
        bars,
        strict=True,
    ):
        # Count matches by comparing rows pairwise, independently of the grouped sums.
        selected = []
        for r in rows:
            n = sum(all(t[k] == r[k] for k in fields + extra) for t in rows)
            item = index["a", r["id"], label]
            assert int(item["value"]) == n
            if n > 1:
                selected.append(r["id"])
                assert item["svg_id"] == marks[label]["svg_id"]
            else:
                assert not item["svg_id"]
        assert selected == marks[label]["ids"]
        assert near(x, ticks[0]) and near(60 * (u - x) / (ticks[-1] - ticks[0]), len(selected))
        pixel_check(pix, (x + u) / 2, (y + v) / 2, (120, 156, 192))
    assert selected == ["102", "143"]

    for row, inner in [(22, rows[72]), (33, rows[123])]:
        for kind, at in [("petal", 10.5), ("sepal", 32.5)]:
            [(x, y, u, v)] = [
                b for d, b in paths if d["fill"] and near(b[0], at) and b[1] < row < b[3]
            ]
            assert near((u - x) / 3, float(inner[kind + "_length_cm"]))
            assert near((v - y) / 3, float(inner[kind + "_width_cm"]))
            assert any(
                x < a < u and near(a, c) and near(b, y) and near(d, v) for _, (a, b, c, d) in paths
            )


def maize(paths, pix, index, bucket):
    src = table(BASE / "benchmark/botany/brief/maize.csv")
    ticks = sorted(
        x
        for _, (x, y, u, v) in paths
        if 60 < x < 120 and near(x, u) and near(y, 90) and near(v, 91)
    )
    assert len(ticks) == 5
    points = [
        ((x + u) / 2, (y + v) / 2, d["items"][0][0])
        for d, (x, y, u, v) in paths
        if d["fill"] and 60 < x < 120 and y > 59
    ]
    assert len(points) == len(src) == 15
    marks = {m["key"]: m for m in bucket["paired difference"]}
    for r in src:
        key = r["pot"] + "-" + r["pair"]
        cross, same = (int(r[k + "_eighths"]) * 2.54 / 8 for k in ("crossed", "self"))
        delta = cross - same
        item = index["b", key, "crossed minus self"]
        assert near(float(item["value"]), delta) and item["svg_id"] == marks[key]["svg_id"]
        column = ticks[2] + delta * (ticks[-1] - ticks[0]) / 50
        center = 63 + 7.2 * ["I", "II", "III", "IV"].index(r["pot"])
        [hit] = [pt for pt in points if near(pt[0], column) and abs(pt[1] - center) < 3]
        points.remove(hit)
        x, y, kind = hit
        assert kind == ("l" if delta < 0 else "c")
        pixel_check(pix, x, y, (187, 85, 102) if delta < 0 else (0, 68, 136))
        if key == "I-02":
            guides = sorted(
                (x, y, v)
                for _, (x, y, u, v) in paths
                if 60 < x < 120 and near(x, u) and v - y > 10 and near(v, 39)
            )
            for (a, b, h), val in zip(guides, (cross, same), strict=True):
                assert near((h - b) / 0.42, val)
                # The dashed guide must meet the drawn terminal blade.
                assert any(
                    d["fill"] and near(y, b) and abs(x - a) < 15 for d, (x, y, u, v) in paths
                )
    assert not points


def oaks(paths, index, bucket, masks):
    ranks = {m["key"]: m for m in bucket["oak ranks"]}
    assert set(ranks) == {k for k in masks if k.startswith("05-")}
    actual = Counter()
    for d, (x, y, u, v) in paths:
        if x < 125 or y < 62 or u - x < 20:
            continue
        [(kind, start, end)] = d["items"]
        assert kind == "l"
        actual[round(start.y * MM, 3), round(end.y * MM, 3)] += 1
    expected = Counter()
    for key, mark in ranks.items():
        left, right = mark["value"]
        for kind, value in [("mask", left), ("table", right)]:
            entry = index["c", key, kind]
            assert value == float(entry["value"]) == masks[key][kind + "_rank"]
            assert mark["svg_id"] == entry["svg_id"]
        expected[tuple(round(65 + 28 * (v - 1) / 11, 3) for v in (left, right))] += 1
    assert len(ranks) == 12 and actual == expected


def check(folder):
    _, masks = records(LEAVES / "input", BASE / "leaves/proof")
    bucket = vectors(folder, masks)
    assert {f["key"] for f in bucket["outline"]} == {"05-03", "05-05"}
    index = {(r["panel"], r["id"], r["comparison"]): r for r in table(folder / "records.csv")}
    assert len(index) == 150 * 4 + 15 + 12 * 2
    svg = ET.parse(folder / "figure.svg")
    for marks in bucket.values():
        for m in marks:
            title = svg.find(f".//*[@id='{m['svg_id']}']/{{*}}title")
            assert title.text.startswith(m["key"] + " · ")
    with pymupdf.open(folder / "figure.pdf") as pdf:
        assert len(pdf) == 1
        page = pdf[0]
        assert near(page.rect.width * MM, 183) and near(page.rect.height * MM, 102)
        pix = page.get_pixmap(dpi=600, alpha=False)
        paths = [(d, tuple(k * MM for k in d["rect"])) for d in page.get_drawings()]
        iris(paths, pix, index, bucket)
        maize(paths, pix, index, bucket)
        oaks(paths, index, bucket, masks)
        words = page.get_text()
        assert all(t in words for t in ("073", "124", "I-02", "IV-04", "05-03", "05-05"))
        for row in ("05-03", "05-05"):
            for kind in ("mask", "table"):
                assert f"{float(masks[row][kind]):.3f}" in words
    print(
        "Matched all four counts, scaled flower parts, 15 pairs, both seedling heights, oak areas and 12 rank paths."
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O for data checks.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", nargs="?", type=Path, default=HERE / "proof")
    check(cli.parse_args().folder)
