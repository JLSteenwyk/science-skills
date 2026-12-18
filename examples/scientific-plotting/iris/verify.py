"""Read the marks from an exported Iris proof without importing the figure code."""

import argparse
import csv
import math
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path
from xml.etree import ElementTree as ET

import pymupdf

HERE = Path(__file__).resolve().parent
MM = 25.4 / 72
COLORS = {
    (0, 68, 136): "Iris setosa",
    (187, 85, 102): "Iris versicolor",
    (221, 170, 51): "Iris virginica",
}


def read_svg(file, positions):
    tree = ET.parse(file)
    ids = [node.get("id") for node in tree.iter() if node.get("id")]
    assert len(ids) == len(set(ids)), "Duplicate vector object ID"
    stops = tree.findall(".//*[@tabindex='0']")
    assert len(stops) == len(positions)
    lookup = {s.get("id"): s for s in stops}
    for bunch in positions.values():
        stop = lookup["position-" + "-".join(f["id"] for f in bunch)]
        rows = stop.findall(".//*[@class='detail']/{*}text")
        values = [node.text for node in rows[4:]]
        assert len(values) == 4 * len(bunch)
        for i, f in enumerate(bunch):
            assert stop.find(f"./*[@id='flower-{f['id']}']/{{*}}path") is not None
            assert values[4 * i : 4 * i + 4] == [
                f["id"],
                f["species"].replace("Iris ", "I. "),
                f"{f['petal_length_cm']} × {f['petal_width_cm']}",
                f"{f['sepal_length_cm']} × {f['sepal_width_cm']}",
            ], f["id"]


def read_pdf(page, positions, pair):
    assert abs(page.rect.width * MM - 183) < 0.01 and abs(page.rect.height * MM - 150) < 0.01
    objects = [(obj, tuple(z * MM for z in obj["rect"])) for obj in page.get_drawings()]
    # Read the axes from the printed ticks. The origin of the page is the upper left.
    xt = sorted(
        x
        for _, (x, y, u, v) in objects
        if x > 58 and x == u and abs(y - 93) < 0.01 and abs(v - y - 1) < 0.01
    )
    yt = sorted(
        [y for _, (x, y, u, v) in objects if y == v and abs(x - 57) < 0.01 and abs(u - 58) < 0.01],
        reverse=True,
    )
    assert len(xt) == 7 and len(yt) == 5
    dx, dy = (xt[-1] - xt[0]) / 6, (yt[-1] - yt[0]) / 4
    for ticks, step in ((xt, dx), (yt, dy)):
        assert all(abs(b - a - step) < 0.001 for a, b in pairwise(ticks))
    # Each of the 150 printed pieces must still have its colored interior, even
    # when exported objects overlap. A matching vector path alone is insufficient.
    pix = page.get_pixmap(dpi=600, alpha=False)
    seen = defaultdict(list)
    for art, (x, y, u, v) in objects:
        if not (art["fill"] and x > 58 and v < 93 and max(u - x, v - y) < 1.75):
            continue
        rgb = tuple(round(c * 255) for c in art["fill"])
        if rgb not in COLORS:
            continue
        cx, cy = (x + u) / 2, (y + v) / 2
        key = round(1 + (cx - xt[0]) / dx, 1), round(4 + (cy - yt[0]) / dy, 1)
        actual = pix.pixel(int(cx * 600 / 25.4), int(cy * 600 / 25.4))
        assert math.dist(rgb, actual) < 5, ("Covered piece", key, actual)
        seen[key].append((COLORS[rgb], x, y, u, v))
    assert set(seen) == set(positions)
    for (pl, sl), group in seen.items():
        flowers = positions[pl, sl]
        assert Counter(g[0] for g in group) == Counter(f["species"] for f in flowers), (pl, sl)
        # The mixed symbol uses half a diamond and half a square. Their outer
        # radii differ by 0.13 mm, so its bounding box is slightly asymmetric.
        cx = (min(g[1] for g in group) + max(g[3] for g in group)) / 2
        cy = (min(g[2] for g in group) + max(g[4] for g in group)) / 2
        across = len({g[0] for g in group}) > 1
        assert abs(cx - xt[0] - dx * (pl - 1)) < (0.08 if across else 0.005)
        assert abs(cy - yt[0] - dy * (sl - 4)) < 0.005
        # Adjacent pieces must have a gap, including the two different species.
        i = 1 if across else 2
        ordered = sorted(group, key=lambda g: g[i])
        assert all(b[i] - a[i + 2] > 0.2 for a, b in pairwise(ordered)), (pl, sl)
    outlines = [
        box for art, box in objects if art["fill"] and box[1] > 110 and box[2] - box[0] > 15
    ]
    assert len(outlines) == 4
    for f, row in zip(pair, (123, 140), strict=True):
        for organ, start, label in (("petal", 51, 92), ("sepal", 113, 165)):
            [(x, y, u, v)] = [b for b in outlines if abs(b[0] - start) < 0.01 and b[1] < row < b[3]]
            assert abs((u - x) / 5 - float(f[organ + "_length_cm"])) < 0.001
            assert abs((v - y) / 5 - float(f[organ + "_width_cm"])) < 0.001
            assert any(
                abs(a - c) < 0.001 and x < a < u and abs(b - y) < 0.001 and abs(d - v) < 0.001
                for _, (a, b, c, d) in objects
            ), "Width guide missed outline"
            region = pymupdf.Rect(label - 5, row - 3, label + 5, row + 3) / MM
            assert page.get_textbox(region).strip() == f[organ + "_width_cm"]


def verify(folder):
    positions = defaultdict(list)
    with (HERE / "iris.csv").open(encoding="ascii") as file:
        rows = list(csv.DictReader(file))
    assert [r["id"] for r in rows] == [f"{i:03}" for i in range(1, 151)]
    assert Counter(r["species"] for r in rows) == dict.fromkeys(COLORS.values(), 50)
    for r in rows:
        positions[float(r["petal_length_cm"]), float(r["sepal_length_cm"])].append(r)
    assert Counter(map(len, positions.values())) == {1: 99, 2: 21, 3: 3}
    [pair] = [g for g in positions.values() if len({r["species"] for r in g}) > 1]
    assert pair == positions[4.9, 6.3] and [f["id"] for f in pair] == ["073", "124"]
    read_svg(folder / "figure.svg", positions)
    with pymupdf.open(folder / "figure.pdf") as doc:
        assert len(doc) == 1
        read_pdf(doc[0], positions, pair)
    print("Verified 150 records at 123 positions, four scaled outlines and all SVG readouts.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable comparisons.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, nargs="?", default=HERE / "proof")
    verify(cli.parse_args().folder)
