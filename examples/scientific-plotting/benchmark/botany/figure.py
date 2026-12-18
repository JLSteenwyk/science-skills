#!/usr/bin/env python3
"""Rebuild Darwin's maize plate from the supplied eighth-inch transcription.
Use the scientific-plotting requirements and run python figure.py --out rebuilt
"""

from __future__ import annotations

import argparse
import csv
import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from decimal import ROUND_HALF_UP
from decimal import Decimal as D
from itertools import groupby
from pathlib import Path

# Stable fonts, identifiers and build timestamps on repeat renders.
os.environ.setdefault("SOURCE_DATE_EPOCH", "0")
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_hex, to_rgb
from matplotlib.patches import Circle, Ellipse, PathPatch, Polygon, Rectangle
from matplotlib.path import Path as Bezier
from matplotlib.textpath import TextPath
from pypubfigs import friendly_pal, theme_simple

theme_simple()
mpl.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 8,
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
        "svg.hashsalt": "Darwin-XCVII",
        "savefig.bbox": None,
        "savefig.facecolor": "white",
        "path.simplify": False,
        "text.usetex": False,
        "axes.unicode_minus": True,
    }
)
W, H = 183, 143  # native millimetres, y increases downwards
C, S, _ = friendly_pal("contrast_three")
INK = "#18252B"
MUTE = "#47555A"
GRID = "#D8DDDE"
PAPER = "#FFFFFF"
BAND = "#EDF1F1"
POTS = ("I", "II", "III", "IV")
COUNTS = (3, 3, 5, 4)
EXAMPLE = ("I", "02")
K = D("2.54") / 8


def mix(a, amount, b=PAPER):
    return to_hex(amount * np.array(to_rgb(a)) + (1 - amount) * np.array(to_rgb(b)))


def fmt(x, signed=False):
    n = x.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(n, "+.2f" if signed else ".2f").replace("-", "−")


def avg(xs):
    values = list(xs)
    return sum(values, D(0)) / len(values)


@dataclass(frozen=True)
class Pair:
    pot: str
    pair: str
    c: D
    s: D

    @property
    def d(self):
        return self.c - self.s

    @property
    def id(self):
        return f"{self.pot}-{self.pair}"


def read(path):
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        src = csv.DictReader(f)
        if src.fieldnames != ["pot", "pair", "crossed_eighths", "self_eighths"]:
            raise ValueError("Expected the original four-column maize.csv")
        for r in src:
            key = r["pot"], r["pair"]
            if key in rows:
                raise ValueError(f"Duplicate key {key}")
            hs = r["crossed_eighths"], r["self_eighths"]
            if None in r or any(not x or not x.isdigit() for x in hs):
                raise ValueError(f"Invalid or missing measurement at {key}")
            rows[key] = Pair(*key, *(K * int(x) for x in hs))
    keys = [(p, f"{i + 1:02}") for p, n in zip(POTS, COUNTS) for i in range(n)]
    if set(rows) != set(keys):
        raise ValueError(f"Unexpected keys for Table XCVII: {set(keys) ^ set(rows)}")
    return {k: rows[k] for k in keys}


class Study:
    def __init__(self, rows):
        self.rows = rows
        self.group = {p: [r for r in rows.values() if r.pot == p] for p in POTS}
        self.means = {p: avg(r.d for r in g) for p, g in self.group.items()}
        self.n = len(rows)
        self.taller = sum(r.d > 0 for r in rows.values())
        self.positive = sum(d > 0 for d in self.means.values())
        self.by_pair = avg(r.d for r in rows.values())
        self.by_pot = avg(self.means.values())
        self.shift = self.by_pot - self.by_pair
        self.example = rows[EXAMPLE]
        # Narrative, drawing extent and tick limits are specific to this historical table.
        if (
            [(r.pot, r.pair) for r in rows.values() if r.d < 0] != [EXAMPLE, ("IV", "04")]
            or self.taller != 13
            or [p for p in POTS if self.means[p] < 0] != ["I"]
            or self.positive != 3
        ):
            raise ValueError("Changed scientific result. Review the entire plate and narrative.")
        if any(min(r.c, r.s) < 30 or max(r.c, r.s) > 60 or abs(r.d) > 25 for r in rows.values()):
            raise ValueError("Review the calibrated scales.")

    def table(self, out):
        with (out / "differences.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["pot", "pair", "crossed_cm", "self_cm", "difference_cm"])
            for r in self.rows.values():
                w.writerow([r.pot, r.pair, *[format(x, ".4f") for x in (r.c, r.s, r.d)]])

    def texts(self, art):
        r = self.example
        z = self.rows["IV", "04"]
        movement = "fell" if self.shift < 0 else "rose" if self.shift > 0 else "was unchanged"
        comparison = (
            ("a decrease of " if self.shift < 0 else "an increase of ")
            + fmt(abs(self.shift))
            + " cm"
            if self.shift
            else "no change"
        )
        intro = (
            "a, One pair on opposite sides of pot I. The AI-assisted drawing scales only leaf-tip heights. Blade shapes, posture and leaf number are schematic. "
            if art
            else "a, Leaf-tip heights of one pair on opposite sides of pot I. "
        )
        cap = (
            "Young maize in Darwin’s Table XCVII (1876, p. 234). "
            + intro
            + f"b, Lines link crossed (filled circle) and self-fertilised (open square) plants in all {self.n} same-age pairs. "
            "Pots I–IV held 3, 3, 5 and 4 pairs, respectively. "
            "c, Bars give crossed minus self-fertilised height. Diamonds mark pot means. "
            f"Only pairs I–02 and IV–04 favoured the self-fertilised plant. "
            f"d, The descriptive mean {movement} from {fmt(self.by_pair, True)} to {fmt(self.by_pot, True)} cm when each pot received equal weight. "
            "Calculations used unrounded heights (0.3175 cm per eighth inch)."
        )
        view = (
            "A schematic of young maize on opposite sides of a shared pot shows "
            if art
            else "Two height guides for one pair in a shared pot show "
        )
        alt = (
            f"Crossed maize was taller in {self.taller} of {self.n} pairs and on average in {self.positive} of {len(POTS)} pots. "
            + view
            + f"pot I, pair 02. The crossed plant reached {fmt(r.c)} cm at its leaf tip and the self-fertilised plant {fmt(r.s)} cm. "
            f"Their difference, crossed minus self-fertilised, was {fmt(r.d)} cm. "
            "Each row links the two heights to a signed bar. The only other negative pair was "
            f"pot IV, pair 04 ({fmt(z.d)} cm). Pot means from I to IV were "
            + ", ".join(fmt(self.means[p], True) for p in POTS)
            + f" cm. The mean {movement} from {fmt(self.by_pair, True)} cm with equal pair weights to {fmt(self.by_pot, True)} cm with equal pot weights, "
            f"{comparison}."
        )
        return cap, alt


class Page:
    """One coordinate frame in physical mm. Keys become editable groups in the SVG."""

    def __init__(self, profile):
        self.profile = profile
        if profile == "nature":
            available = mpl.font_manager.fontManager.get_font_names()
            self.face = next(
                f for f in ("Arial", "Liberation Sans", "DejaVu Sans") if f in available
            )
        self.fig = plt.figure(figsize=(W / 25.4, H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set(xlim=(0, W), ylim=(H, 0))
        self.ax.axis("off")
        self.counter = 0
        self.layers = {}

    def group(self, ident, label):
        self.current = ident
        self.layers[ident] = label

    def put(self, artist, role):
        self.counter += 1
        artist.set_gid(f"{self.current}--{role}-{self.counter}")
        artist.set_clip_on(False)
        artist.set_zorder(self.counter)
        if isinstance(artist, mpl.patches.Patch):
            self.ax.add_patch(artist)

    def text(self, x, y, s, pt=8.0, anchor="left", bold=False, col=INK, role="text"):
        style = {}
        if self.profile == "nature":
            style["fontfamily"] = self.face
            pt = 8 if role == "letter" else 7
            col = "#464646" if col == MUTE else "#191919"
        self.put(
            self.ax.text(
                x,
                y,
                s,
                fontsize=pt,
                ha=anchor,
                va="center",
                color=col,
                fontweight="bold" if bold else "normal",
                **style,
            ),
            role,
        )

    def head(self, x, y, letter, title):
        self.text(x, y, letter, 11, bold=True, role="letter")
        self.text(
            x + (3.8 if self.profile == "nature" else 5.2), y, title, 9.4, bold=True, role="heading"
        )

    def line(self, x, y, u, v, col=INK, lw=0.65, dash=False, role="rule"):
        (obj,) = self.ax.plot(
            [x, u],
            [y, v],
            lw=lw,
            c=col,
            solid_capstyle="butt",
            dash_capstyle="butt",
            linestyle=(0, (2.0, 1.55)) if dash else "-",
        )
        self.put(obj, role)

    def rect(self, x, y, w, h, fill, stroke="none", lw=0, role="rect"):
        self.put(Rectangle((x, y), w, h, facecolor=fill, edgecolor=stroke, lw=lw), role)

    def path(self, points, fill, stroke="none", lw=0.5, role="path", closed=True):
        pts = np.array(points).reshape((-1, 2))
        assert len(pts) % 3 == 1
        codes = [Bezier.MOVETO] + [Bezier.CURVE4] * (len(pts) - 1)
        if closed:
            codes.append(Bezier.CLOSEPOLY)
            pts = np.vstack((pts, pts[0]))
        self.put(
            PathPatch(
                Bezier(pts, codes),
                facecolor=fill,
                edgecolor=stroke,
                lw=lw,
                joinstyle="round",
                capstyle="round",
            ),
            role,
        )

    def mark(self, x, y, crossed, role="marker"):
        if crossed:
            self.put(Circle((x, y), 0.91, fc=C, ec="none", lw=0), role)
        else:
            self.rect(x - 0.765, y - 0.765, 1.53, 1.53, PAPER, S, 1.04, role)

    def diamond(self, x, y):
        self.put(
            Polygon(
                [(x - 0.58, y), (x, y - 1.39), (x + 0.58, y), (x, y + 1.39)],
                closed=True,
                fc=INK,
                ec="none",
                lw=0,
            ),
            "pot-mean",
        )

    def export(self, out, alt):
        title = "Leaf-tip heights in Darwin’s young maize"
        meta = {"Title": title, "Subject": alt, "Creator": "Matplotlib | Darwin, Table XCVII"}
        self.fig.savefig(out / "figure.pdf", metadata=meta)
        self.fig.savefig(out / "figure.png", dpi=600, metadata={"Title": title, "Description": alt})
        self.fig.savefig(out / "figure.svg", metadata={"Title": title, "Description": alt})
        plt.close(self.fig)
        # Preserve paint order. Give each record a single named group with a tooltip.
        ns = "http://www.w3.org/2000/svg"
        for k, v in (
            ("", ns),
            ("xlink", "http://www.w3.org/1999/xlink"),
            ("dc", "http://purl.org/dc/elements/1.1/"),
            ("rdf", "http://www.w3.org/1999/02/22-rdf-syntax-ns#"),
            ("cc", "http://creativecommons.org/ns#"),
        ):
            ET.register_namespace(k, v)
        tree = ET.parse(out / "figure.svg")
        root = tree.getroot()
        root.set("width", f"{W}mm")
        root.set("height", f"{H}mm")
        root.set("role", "img")
        root.set("aria-labelledby", "plate-title plate-description")
        tag = lambda n: f"{{{ns}}}{n}"
        desc = ET.Element(tag("desc"), id="plate-description")
        desc.text = alt
        root.insert(0, desc)
        name = root.find(tag("title"))
        if name is None:
            name = ET.Element(tag("title"))
            name.text = title
            root.insert(0, name)
        name.set("id", "plate-title")
        axes = root.find(".//*[@id='axes_1']")
        nodes = list(axes)
        axes[:] = []
        for key, stuff in groupby(nodes, key=lambda e: e.attrib.get("id", "").split("--")[0]):
            if key not in self.layers:
                axes.extend(stuff)
                continue
            g = ET.SubElement(axes, tag("g"), id=key)
            ET.SubElement(g, tag("title")).text = self.layers[key]
            g.extend(stuff)
        ids = [i.attrib["id"] for i in root.iter() if "id" in i.attrib]
        assert len(ids) == len(set(ids))
        assert set(self.layers) <= set(ids)
        tree.write(out / "figure.svg", encoding="utf-8", xml_declaration=True)


def shoot(page, x, base, height, colour, flip, group):
    """Side view. Only the soil-to-terminal-tip distance is quantitative.
    The blade model follows a cubic midrib. The two margins and surface tint
    share its endpoints. Sheaths overlap around a short central shoot.
    """
    page.group(group, group.replace("-", " ") + " | schematic shoot")

    def at(u, v):
        return np.array([x + flip * height * u, base - height * v])

    def path(a, fill, stroke="none", lw=0.5, role="blade", closed=True):
        page.path([at(*p) for p in a], fill, stroke, lw, role, closed)

    outline = mix(colour, 0.70, INK)
    path(
        [
            (-0.026, 0),
            (-0.022, 0.17),
            (-0.020, 0.29),
            (-0.014, 0.50),
            (-0.008, 0.53),
            (0.008, 0.53),
            (0.015, 0.50),
            (0.016, 0.31),
            (0.025, 0.17),
            (0.028, 0),
        ],
        mix(colour, 0.28),
        outline,
        0.56,
        "shoot",
    )
    # collar height, side, midrib control points, tip and approximate half-width
    geometry = [
        (0.136, 1, (0.050, 0.294), (0.177, 0.353), (0.219, 0.151), 0.022),
        (0.216, -1, (0.054, 0.355), (0.171, 0.451), (0.232, 0.284), 0.024),
        (0.289, 1, (0.055, 0.440), (0.177, 0.617), (0.226, 0.493), 0.025),
        (0.365, -1, (0.057, 0.544), (0.153, 0.752), (0.206, 0.659), 0.024),
        (0.436, 1, (0.043, 0.635), (0.111, 0.832), (0.159, 0.852), 0.022),
        (0.491, -1, (0.018, 0.673), (0.012, 0.873), (0.065, 1.00), 0.019),
    ]
    for i in range(len(geometry) - 1, -1, -1):
        v, d, p, q, t, w = geometry[i]
        k = 0.023 - i * 0.0018
        # An alternating sheathing base narrows at the collar of each blade.
        mid = np.array([(k * d * 0.55, v), (d * p[0], p[1]), (d * q[0], q[1]), (d * t[0], t[1])])
        if i == len(geometry) - 1:
            terminal = at(*mid[3])
        tangents = np.array([mid[1] - mid[0], mid[2] - mid[0], mid[3] - mid[1], mid[3] - mid[2]])
        dxy = np.column_stack((tangents[:, 1], -tangents[:, 0]))
        dxy /= np.linalg.norm(dxy, axis=1)[:, None]
        delta = dxy * np.array([k * 0.72, w * 1.8, w * 0.61, 0.0])[:, None]
        lo, hi = mid - delta, mid + delta

        def patch(a, b, fill, edge="none", lw=0, role="blade"):
            path(np.vstack([a, b[-2::-1]]), fill, edge, lw, role)

        patch(lo, hi, mix(colour, 0.205 + 0.04 * (i % 2)), outline, 0.55, "blade")
        patch(mid, hi, mix(colour, 0.52 + 0.065 * (i % 2)), role="blade-fold")
        path(mid, "none", outline, 0.38, "midrib", False)
        # Each thin highlight follows the midrib without crossing the blade margin.
        path(mid + 0.26 * delta, "none", mix(colour, 0.055), 0.29, "midrib-light", False)
        if i in (1, 2, 3, 4):
            path(mid - 0.54 * delta, "none", mix(colour, 0.53), 0.25, "parallel-vein", False)
        a = v - 0.117
        path(
            [
                (-d * k, a),
                (-d * k * 1.07, a + 0.031),
                (-d * k * 0.98, v - 0.037),
                (-d * k * 0.20, v + 0.014),
                (d * k * 0.26, v + 0.007),
                (d * k * 0.88, v + 0.009),
                (d * k * 1.26, v - 0.004),
                (d * k * 1.04, v - 0.033),
                (d * k * 1.01, a + 0.023),
                (d * k * 0.99, a),
                (d * k * 0.50, a - 0.004),
                (-d * k * 0.38, a - 0.005),
                (-d * k, a),
            ],
            mix(colour, 0.29 + 0.11 * (i % 2)),
            outline,
            0.49,
            "sheath",
        )
        path(
            [
                (d * k * 0.20, a + 0.002),
                (d * k * 0.29, a + 0.028),
                (d * k * 0.26, v - 0.024),
                (d * k * 0.78, v),
            ],
            "none",
            mix(colour, 0.07),
            0.45,
            "sheath-light",
            False,
        )
    return {"soil": at(0, 0), "tip": terminal}


def vessel(page, pot, pair, base):
    """Shallow frontal perspective, level reference at both shoot bases."""
    page.group("a-pot", f"Pot {pot}, pair {pair}, viewed from the side")
    y = base
    page.path(
        [
            (6.2, y + 1),
            (7.8, y + 5.8),
            (9.2, y + 10.4),
            (10.5, y + 14.4),
            (14, y + 16.0),
            (39, y + 16.0),
            (42.5, y + 14.4),
            (43.8, y + 10.4),
            (45.2, y + 5.8),
            (46.8, y + 1),
        ],
        "#F0ECE3",
        "#514F47",
        0.76,
        "pot",
    )
    page.path(
        [
            (6.3, y + 1.8),
            (7.9, y + 6.2),
            (9.2, y + 10.4),
            (10.6, y + 14.3),
            (11.5, y + 14.8),
            (13.9, y + 15),
            (16, y + 15.2),
            (14.8, y + 11),
            (13.8, y + 5),
            (13.4, y + 2),
        ],
        "#DAD3C4",
        role="pot-shade",
    )
    page.path(
        [(6.2, y + 1), (7.8, y + 5.8), (9.2, y + 10.4), (10.5, y + 14.4)],
        "none",
        "#514F47",
        0.76,
        "left-contour",
        False,
    )
    page.path(
        [
            (6.9, y + 3.1),
            (15, y + 5.6),
            (38, y + 5.6),
            (46.1, y + 3.1),
            (46, y + 3.6),
            (45.7, y + 4.3),
            (45.5, y + 5),
            (35, y + 7.1),
            (18, y + 7.1),
            (7.5, y + 5),
        ],
        "#D0C9B9",
        role="rim-shadow",
    )
    page.path(
        [
            (4.9, y),
            (6.5, y - 0.25),
            (45, y - 0.25),
            (48.1, y),
            (48.2, y + 1.5),
            (48.1, y + 2.6),
            (47.7, y + 3.2),
            (39, y + 5.9),
            (14, y + 5.9),
            (5.3, y + 3.2),
            (4.9, y + 2.6),
            (4.8, y + 1.5),
            (4.9, y),
        ],
        "#E5DED1",
        "#514F47",
        0.75,
        "rim",
    )
    page.put(Ellipse((26.5, y), 43.2, 4.3, fc="#F4F1EB", ec="#514F47", lw=0.7), "pot-mouth")
    page.put(Ellipse((26.5, y + 0.14), 40.6, 2.9, fc="#B2AB9A", ec="#5C5A51", lw=0.5), "soil")
    page.text(26.5, y + 10.2, f"Pot {pot}, pair {pair}", 8.2, "center", True, role="example-id")


def illustration(page, s, art):
    r = s.example
    base = 79.35
    scale = 1.0  # vertical mm of artwork per cm of measured height
    page.group("a-heading", "Leaf-tip measurement")
    page.head(2.6, 5.2, "a", "Height to the leaf tip")
    page.text(2.8, 11.0, "One same-age maize pair", 8.4, col=MUTE)
    if art:
        vessel(page, r.pot, r.pair, base)
    else:
        page.line(4, base, 49, base, INK)
        page.text(26.5, base + 5, "Opposite sides of the same pot", 8, "center")
        page.text(26.5, base + 10.2, f"Pot {r.pot}, pair {r.pair}", 8.2, "center", True)
    for j, (x, value, col, flip, name, bracket, center) in enumerate(
        [(15.1, r.c, C, 1, "Crossed", 4.8, 14.5), (35.8, r.s, S, -1, "Self-fertilised", 49, 37.2)]
    ):
        h = float(value) * scale
        if art:
            a = shoot(page, x, base, h, col, flip, "a-" + r.id + "-" + name)
            tx, ty = a["tip"]
            sx, sy = a["soil"]
        else:
            tx, ty = x, base - h
            sx, sy = x, base
            page.group("a-ruler-" + name, name)
            page.rect(x - 1.1, ty, 2.2, h, (col if j == 0 else PAPER), col, 1.0, "extent")
        assert abs((sy - ty) / scale - float(value)) < 1e-8
        page.group("a-measure-" + name, f"{name}, {value} cm")
        page.line(bracket, ty, tx, ty, MUTE, 0.55, True, "tip-guide")
        page.line(bracket, sy, sx, sy, MUTE, 0.55, True, "base-guide")
        page.line(bracket, ty, bracket, sy, INK, 0.7, role="dimension")
        for yy in [ty, sy]:
            page.line(bracket - 1.0, yy, bracket + 1, yy, INK, 0.75, role="cap")
        start = center - (6.05 if j == 0 else 10)
        if page.profile == "nature":
            # Use the selected face for the left edge of the label and its key.
            prop = mpl.font_manager.FontProperties(family=page.face, weight="bold", size=7)
            width = TextPath((0, 0), name, prop=prop).get_extents().width * 25.4 / 72
            start = center + 1.0 - width / 2
        page.mark(start - 1.95, ty - 8.5, j == 0)
        page.text(start, ty - 8.5, name, 8.05, bold=True)
        page.text(center, ty - 4.15, fmt(value) + " cm", 8.05, "center")
    page.group("a-annotation", "Illustrated pair and height calibration")
    page.text(26.5, 99.85, f"{fmt(r.c)} − {fmt(r.s)} = {fmt(r.d)} cm", 8.25, "center", True)
    if art:
        page.text(26.5, 105.2, "Plant forms are schematic.", 8, "center", col=MUTE)
        page.text(26.5, 109.25, "Only heights are to scale.", 8, "center", col=MUTE)
    else:
        page.text(26.5, 105.4, "A single pair is shown.", 8, "center", col=MUTE)


def heights(page, s):
    # One row per keyed pair and one summary row per pot.
    xx = lambda v: 91.25 + (float(v) - 30) * 1.16
    dx = lambda v: 149.6 + float(v) * 0.758
    tasks = []
    y = 25.4
    for pot, g in s.group.items():
        for r in g:
            tasks.append((y, pot, r))
            y += 5.82
        tasks.append((y, pot, None))
        y += 7.93
    page.group("bc-bands", "Shaded rows show pot summaries")
    for yy, pot, r in tasks:
        if r is None:
            page.rect(53, yy - 2.80, 127.4, 5.60, BAND, role="summary-band")
    page.group("b-head", "Plant heights, grouped by pot and local pair number")
    page.head(53.35, 5.2, "b", "Paired heights (cm)")
    page.text(53.5, 11, f"Crossed plant taller in {s.taller} of {s.n} pairs", 8.4, col=MUTE)
    page.group("c-head", "Differences between paired heights")
    page.head(130.6, 5.2, "c", "Crossed − self (cm)")
    page.text(130.9, 11, f"{s.positive} of {len(POTS)} pot means above zero", 8.4, col=MUTE)
    page.group("bc-scales", "Heights and signed differences, in centimetres")
    for x, t in [(56.2, "Pot"), (64.2, "Pair")]:
        page.text(x, 17.55, t, 8, "center", True)
    page.mark(72.95, 17.55, True)
    page.mark(83.25, 17.55, False)
    for f, ticks, x0, x1 in [(xx, [30, 40, 50, 60], 30, 60), (dx, [-20, -10, 0, 10, 20], -25, 25)]:
        for tick in ticks:
            x = f(tick)
            page.text(x, 17.55, str(tick).replace("-", "−"), 7.8, "center", tick == 0)
            page.line(x, 19.95, x, 21.35, INK, 0.62, role="tick")
            if f is xx:
                top = 21.35
                for yy, _, r in tasks:
                    if r is None:
                        page.line(x, top, x, yy - 2.8, GRID, 0.50, role="grid")
                        top = yy + 2.8
            else:
                page.line(
                    x,
                    21.35,
                    x,
                    tasks[-1][0] + 2.8,
                    GRID if x != dx(0) else MUTE,
                    0.50 if x != dx(0) else 0.78,
                    role="grid",
                )
        page.line(f(x0), 21.35, f(x1), 21.35, INK, 0.62, role="axis")
    page.text(175.05, 17.55, "cm", 8.0, "center", True)
    for yy, pot, r in tasks:
        if r is not None:
            page.group(
                "pair-" + r.id,
                f"Pot {pot}, pair {r.pair}. Crossed {r.c} cm, self-fertilised {r.s} cm, difference {r.d} cm",
            )
            for x, val in [(56.2, pot), (64.2, r.pair)]:
                page.text(x, yy, val, 8, "center", r.d < 0)
            page.text(76.62, yy, fmt(r.c), 8, "right", role="crossed-cm")
            page.text(86.92, yy, fmt(r.s), 8, "right", role="self-cm")
            xc, xs = xx(r.c), xx(r.s)
            if abs(xc - xs) < 2.1:
                raise ValueError(f"Resolve the two markers at {r.id}")
            page.line(xc, yy, xs, yy, "#818A8E", 1.0, role="pair-link")
            page.mark(xc, yy, True, "crossed")
            page.mark(xs, yy, False, "self")
            page.rect(
                min(dx(0), dx(r.d)),
                yy - 0.659,
                abs(dx(r.d) - dx(0)),
                1.318,
                C if r.d > 0 else S,
                role="difference",
            )
            page.text(179.75, yy, fmt(r.d, True), 8, "right", r.d < 0, role="signed-cm")
        else:
            g = s.group[pot]
            k = sum(r.d > 0 for r in g)
            d = s.means[pot]
            page.group(
                "mean-" + pot,
                f"Pot {pot} mean, {fmt(d, True)} cm. Crossed taller in {k} of {len(g)} pairs",
            )
            page.text(54, yy, f"Pot {pot} mean", 8.0, bold=True)
            page.text(78, yy, f"Crossed taller in {k} of {len(g)} pairs", 7.85)
            page.line(dx(0), yy, dx(d), yy, INK, 0.83, role="mean-stem")
            page.diamond(dx(d), yy)
            page.text(179.75, yy, fmt(d, True), 8.12, "right", True, role="mean-cm")


def weighting(page, s):
    page.group("d-weighting", "Comparison of two descriptive means")
    page.line(2.7, 114.0, 49.8, 114.0, MUTE, 0.6)
    page.head(2.6, 118.8, "d", "Mean difference")
    for i, (txt, v) in enumerate(
        [
            ("Equal pair weights", s.by_pair),
            ("Equal pot weights", s.by_pot),
            ("Pot − pair", s.shift),
        ]
    ):
        y = 125.35 + 6.18 * i
        page.text(2.9, y, txt, 8, "left", i == 2)
        page.text(49.7, y, fmt(v, True) + " cm", 8.1, "right", i == 2)


def build(file, out, art=True, profile="general"):
    study = Study(read(file))
    caption, alt = study.texts(art)
    out.mkdir(parents=True, exist_ok=False)
    study.table(out)
    page = Page(profile)
    illustration(page, study, art)
    heights(page, study)
    weighting(page, study)
    page.export(out, alt)
    (out / "figure.caption.txt").write_text(caption + "\n", encoding="utf-8")
    (out / "figure.alt.txt").write_text(alt + "\n", encoding="utf-8")
    print(
        f"Built {out} | {study.n} pairs | equal pairs {study.by_pair} | equal pots {study.by_pot} | change {study.shift}"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "csv", type=Path, nargs="?", default=Path(__file__).resolve().parent / "brief/maize.csv"
    )
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument(
        "--data-only", action="store_true", help="Replace the schematic with measured heights."
    )
    cli.add_argument(
        "--journal",
        choices=("general", "nature"),
        default="general",
        help="Set type sizes at the 183 mm placement.",
    )
    args = cli.parse_args()
    build(args.csv, args.out, not args.data_only, args.journal)
