"""Independent figure audit. Run python verify.py brief/maize.csv proof."""

import argparse
import csv
import json
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree as ET

import pymupdf
from PIL import Image

if not __debug__:
    raise SystemExit("Run the audit without -O to retain the numerical checks.")
args = argparse.ArgumentParser(description=__doc__)
args.add_argument("source", type=Path)
args.add_argument("result", type=Path)
args.add_argument("--checks", type=Path)
a = args.parse_args()


def one(values):
    (first,) = values
    return first


def pretty(q, sign=False):
    n = (abs(q) * 200 + 1) // 2  # round exact halves up
    return ("−" if q < 0 else "+" if sign else "") + f"{n // 100}.{n % 100:02d}"


data = {}
by = defaultdict(list)
with a.source.open() as f:
    for p, k, c, s in list(csv.reader(f))[1:]:
        assert (p, k) not in data
        data[p, k] = tuple(i * F(127, 400) for i in (int(c), int(s), int(c) - int(s)))
        by[p].append(data[p, k][2])
means = {p: mean(d) for p, d in by.items()}
eqpot = mean(means.values())
eqpair = mean(d for group in by.values() for d in group)
assert len(data) == 15 and len(by) == 4
assert sorted(k for k, v in data.items() if v[2] <= 0) == [("I", "02"), ("IV", "04")]
assert sorted(k for k, v in means.items() if v <= 0) == ["I"]
with (a.result / "differences.csv").open() as f:
    rows = list(csv.reader(f))
    assert rows[0] == ["pot", "pair", "crossed_cm", "self_cm", "difference_cm"]
    assert len(rows) == len(data) + 1
    assert {(p, k): tuple(map(F, v)) for p, k, *v in rows[1:]} == data
    assert all(len(x.split(".")[1]) >= 4 for row in rows[1:] for x in row[2:])
doc = pymupdf.open(a.result / "figure.pdf")
assert len(doc) == 1
pdf = doc[0]
mm = 25.4 / 72
assert abs(pdf.rect.width * mm - 183) < 0.001 and pdf.rect.height * mm <= 145
assert not pdf.get_images() and all(
    doc.extract_font(f[0])[3] and f[2] != "Type3" for f in pdf.get_fonts()
)
words = [((l + r) * mm / 2, (t + b) * mm / 2, w) for l, t, r, b, w, *_ in pdf.get_text("words")]
vects = []
for path in pdf.get_drawings():
    x, y, X, Y = [n * mm for n in path["rect"]]
    vects.append((x, y, X, Y, path))


def close(x, y):
    return abs(x - y) < 0.003


ticks = [x for x, y, X, Y, v in vects if close(x, X) and 19 < y < 20.5 and 21 < Y < 22]


def scale(labels):
    pos = []
    for label in labels:
        cx = one(
            x for x, y, w in words if 15 < y < 19 and x > 88 and w == str(label).replace("-", "−")
        )
        pos.append(one(x for x in ticks if abs(x - cx) < 0.08))
    rate = (pos[-1] - pos[0]) / (labels[-1] - labels[0])
    origin = pos[0] - labels[0] * rate
    assert all(close(origin + val * rate, x) for x, val in zip(pos, labels))
    return lambda x: (x - origin) / rate, lambda val: origin + float(val) * rate


h, ph = scale([30, 40, 50, 60])
d, pd = scale([-20, -10, 0, 10, 20])
labels = sorted((y, w) for x, y, w in words if 54 < x < 59 and y > 23 and w in by)
assert len(labels) == len(data)
checks = []


def mark(ident, x, y, colour, rx=0.62, ry=0.55):
    checks.append(
        {
            "id": ident,
            "target": "mark",
            "expect": colour,
            "box_mm": [x - rx, y - ry, x + rx, y + ry],
        }
    )


def interp_row(y, lo=52, hi=181):
    return [w for x, Y, w in words if abs(y - Y) < 0.5 and lo < x < hi]


seen = set()
errors = []
for row, p in labels:
    pot, k, c, s, change = interp_row(row)
    assert pot == p and (p, k) not in seen
    seen.add((p, k))
    ec, es, ed = data[p, k]
    assert [c, s, change] == [pretty(ec), pretty(es), pretty(ed, True)]
    paths = [
        (x, X, (y + Y) / 2, v) for x, y, X, Y, v in vects if abs((y + Y) / 2 - row) < 0.6 and x > 87
    ]
    c1, c2, yy, cv = one(z for z in paths if z[-1]["items"][0][0] == "c")
    s1, s2, sy, sv = one(z for z in paths if z[0] < 128 and z[-1]["items"][0][0] == "re")
    b1, b2, by0, bv = one(z for z in paths if z[0] > 128 and z[-1]["items"][0][0] == "re")
    l, r, ly, _ = one(
        z for z in paths if z[0] < 128 and z[1] - z[0] > 1 and z[-1]["items"][0][0] == "l"
    )
    xc, xs = (c1 + c2) / 2, (s1 + s2) / 2
    assert close(l, min(xc, xs)) and close(r, max(xc, xs))
    assert all(close(y, yy) for y in (sy, by0, ly))
    assert sv["fill"] == (1.0, 1.0, 1.0) and cv["fill"] and sv["color"]
    assert close(d(b1 if ed > 0 else b2), 0)
    errors.extend(
        [abs(z - float(v)) for z, v in zip([h(xc), h(xs), d(b2 if ed > 0 else b1)], [ec, es, ed])]
    )
    name = f"{pot}-{k}"
    mark(name + " crossed", ph(ec), yy, "#004488")
    mark(name + " self", ph(es) - 0.765, yy, "#BB5566", 0.2)
    mark(name + " difference", pd(ed / 2), yy, "#004488" if ed > 0 else "#BB5566", 0.35, 0.35)
assert seen == set(data)
for p, m in means.items():
    yy = one(y for x, y, w in words if 59 < x < 64 and y > 23 and w == p)
    assert interp_row(yy) == [
        "Pot",
        p,
        "mean",
        "Crossed",
        "taller",
        "in",
        str(sum(x > 0 for x in by[p])),
        "of",
        str(len(by[p])),
        "pairs",
        pretty(m, True),
    ]
    x, y, X, Y, shape = one(
        z
        for z in vects
        if z[0] > 128 and abs((z[1] + z[3]) / 2 - yy) < 0.5 and len(z[4]["items"]) == 4
    )
    assert shape["fill"]
    errors.append(abs(d((x + X) / 2) - float(m)))
    mark(p + " mean", pd(m), (y + Y) / 2, "#18252B", 0.33, 0.43)
assert max(errors) < 0.001, errors
# Recover the printed soil-to-tip dimensions and compare with the ends of actual blade paths.
lines = sorted(
    (x, y, Y) for x, y, X, Y, v in vects if x < 51 and close(x, X) and Y - y > 25 and x > 1
)
assert len(lines) == 2 and close(lines[0][-1], lines[1][-1])
for i, (ax, top, bottom) in enumerate(lines):
    assert close(bottom - top, float(data["I", "02"][i]))
    guides = [
        (l, r)
        for l, t, r, b, v in vects
        if close(top, t) and close(top, b) and r - l > 3 and r < 51
    ]
    l, r = one(guides)
    assert close(l if i == 0 else r, ax)
    tip = r if i == 0 else l
    coords = [
        (pt.x * mm, pt.y * mm)
        for _, __, ___, ____, v in vects
        if v["fill"]
        for seg in v["items"]
        if seg[0] == "c"
        for pt in (seg[1], seg[-1])
    ]
    assert any(close(tip, x) and close(top, y) for x, y in coords)
    assert any(close(y, bottom) and ((6 < x < 21) if i == 0 else (31 < x < 43)) for x, y in coords)
summary = [
    w
    for x, y, w in sorted(words, key=lambda t: t[1])
    if 30 < x < 46 and y > 121 and w.startswith(("+", "−"))
]
assert summary == [pretty(v, True) for v in (eqpair, eqpot, eqpot - eqpair)], summary
for name, expect, target in [
    ("paired count", "Crossed plant taller in 13 of 15 pairs", "pdf"),
    ("pot count", "3 of 4 pot means above zero", "pdf"),
    ("one pair", "30.48 − 51.75 = −21.27 cm", "pdf"),
    ("conversion", "0.3175 cm per eighth inch", "caption"),
    ("counts", "Pots I–IV held 3, 3, 5 and 4 pairs", "caption"),
    ("negative pair", "pot IV, pair 04 (−15.24 cm)", "alt"),
    ("weight change", f"a decrease of {pretty(eqpair - eqpot)} cm", "alt"),
]:
    text = pdf.get_text() if target == "pdf" else (a.result / f"figure.{target}.txt").read_text()
    assert expect in text, expect
    checks.append({"id": name, "expect": expect, "target": target})
svg = ET.parse(a.result / "figure.svg")
tags = svg.getroot()
assert (
    tags.get("width") == "183mm"
    and len(tags.findall(".//{*}text")) > 100
    and not tags.findall(".//{*}image")
)
assert all(svg.find(f".//*[@id='pair-{p}-{k}']") is not None for p, k in data)
with Image.open(a.result / "figure.png") as png:
    assert all(abs(v - 600) < 1 for v in png.info["dpi"])
    assert all(
        abs(actual - expect * 600 / 25.4) < 1.1 for actual, expect in zip(png.size, (183, 143))
    )
if a.checks:
    a.checks.write_text(json.dumps(checks, ensure_ascii=False, indent=2))
print("All 15 pairs and four pot means agree with the source and signed labels.")
print("Maximum absolute PDF recovery error (cm)", max(errors))
print("Heights of drawn tip guides (mm)", [round(b - t, 5) for _, t, b in lines])
print("Means (cm), pairs, pots, shift", float(eqpair), float(eqpot), float(eqpot - eqpair))
print(
    "Vector page, fonts, editable labels, SVG pair IDs, PNG dimensions, caption and alt checks passed."
)
