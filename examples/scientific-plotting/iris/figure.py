"""Rebuild the Iris plate. Run from a science-skills checkout with --out NEW_FOLDER."""

import argparse
import csv
import math
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scientific-plotting" / "scripts"))
import figures as fg
from art import component
from canvas import INK, MID, PT, RULE, Canvas, Style, palette, require, shade, tint
from flower import iris

SPECIES = ("Iris setosa", "Iris versicolor", "Iris virginica")
BLUE, ROSE, GOLD = palette()
COLORS = dict(zip(SPECIES, (BLUE, ROSE, GOLD), strict=True))
SCALE = 5  # printed mm per measured cm in panel c


@dataclass(frozen=True)
class Flower:
    id: str
    species: str
    sl: float
    sw: float
    pl: float
    pw: float

    @property
    def position(self):
        return 58 + (self.pl - 0.8) * 19.5, 93 - (self.sl - 4) * 20.5


def observations():
    with (HERE / "iris.csv").open(encoding="ascii", newline="") as stream:
        flowers = [
            Flower(
                r["id"],
                r["species"],
                *(
                    float(r[f"{name}_cm"])
                    for name in ("sepal_length", "sepal_width", "petal_length", "petal_width")
                ),
            )
            for r in csv.DictReader(stream)
        ]
    require([f.id for f in flowers] == [f"{i:03}" for i in range(1, 151)], "Check UCI row IDs.")
    require(
        Counter(f.species for f in flowers) == dict.fromkeys(SPECIES, 50), "Check species counts."
    )
    groups = defaultdict(list)
    for f in flowers:
        groups[f.pl, f.sl].append(f)
    shared = [group for group in groups.values() if len({f.species for f in group}) > 1]
    require(
        len(shared) == 1 and [f.id for f in shared[0]] == ["073", "124"],
        "Review cross-species ties.",
    )
    require(
        Counter(map(len, groups.values())) == {1: 99, 2: 21, 3: 3}, "Review length multiplicities."
    )
    return [groups[k] for k in sorted(groups)], shared[0]


def anatomy(p):
    p.heading(1, 3.4, "Floral anatomy", 48)
    anchors = iris(p, 1, 17, 46)
    for label, key, y in (("Petal", "petal", 20), ("Sepal", "sepal", 65)):
        p.text(2, y, label, align="left")
        tip = anchors[key]
        p.line(
            [
                (6, y + (2.3 if key == "petal" else -2.3)),
                (6, tip[1] - 5 if key == "petal" else tip[1] + 6),
                tip,
            ],
            MID,
            0.5,
        )
        p.oval(*tip, 0.88, 0.88, INK, "white", 0.35)
    p.text(24, 98, "Schematic iris flower", p.s.small, c=MID)


def shape(species):
    # An outline in units of one marker radius, centered at the measured lengths.
    if species == SPECIES[0]:
        return [(math.cos(i * math.pi / 24), math.sin(i * math.pi / 24)) for i in range(48)]
    if species == SPECIES[1]:
        return [(-1.09, 0), (0, -1.09), (1.09, 0), (0, 1.09)]
    return [(-0.90, -0.90), (0.90, -0.90), (0.90, 0.90), (-0.90, 0.90)]


def cut(poly, axis, edge, side):
    """Clip a convex mark to one side of a horizontal or vertical line."""
    out = []
    for a, b in zip(poly[-1:] + poly[:-1], poly, strict=True):
        before, after = (side * (point[axis] - edge) >= 0 for point in (a, b))
        if before != after:
            t = (edge - a[axis]) / (b[axis] - a[axis])
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
        if after:
            out.append(b)
    return out


def mark(p, x, y, species, radius=0.78, ids=None, neutral=False):
    """One original vector polygon per flower, with a narrow gap between neighbors."""
    n = len(species)
    axis = 0 if len(set(species)) > 1 else 1
    for k, s in enumerate(species):
        c = MID if neutral else COLORS[s]
        pts = shape(s)
        if k:
            pts = cut(pts, axis, 2 * k / n - 1 + 0.17, 1)
        if k < n - 1:
            pts = cut(pts, axis, 2 * (k + 1) / n - 1 - 0.17, -1)
        p.poly(
            [(x + radius * dx, y + radius * dy) for dx, dy in pts],
            c,
            shade(c, 0.62),
            0.25,
            gid=f"flower-{ids[k]}" if ids else None,
        )


def lengths(p, groups, pair):
    p.heading(49, 3.4, "Petal and sepal lengths", 96)
    p.text(181, 3.4, "150 flowers, 50 per species", align="right")
    p.axis(58, 58 + 19.5 * 6.3, 93, (0.8, 7.1), "Petal length (cm)", list(range(1, 8)))
    p.rule(58, 93, 58, 9, INK, 0.65)
    for sl in range(4, 9):
        y = 93 - (sl - 4) * 20.5
        p.rule(57, y, 58, y, INK)
        p.text(55.8, y, sl, p.s.small, "right")
    p.text(50.8, 51, "Sepal length (cm)", rotation=90)

    for i, s in enumerate(SPECIES):
        y = 14 + i * 6
        mark(p, 65, y, [s], radius=1)
        p.text(68.5, y, s, align="left", italic=True)
    p.text(143, 77, "Flowers at one position", align="left", bold=True)
    for i in range(1, 4):
        x = 144 + 11 * (i - 1)
        mark(p, x, 83, [SPECIES[0]] * i, radius=1.18, neutral=True)
        p.text(x + 3, 83, i, align="left")

    x, y = pair[0].position
    p.line([(121.5, 26), (124.45, 26), (x - 0.76, y - 1.12)], INK, 0.5)
    mark(p, 98, 26, [f.species for f in pair], radius=2.2)
    p.text(102, 24, "073 and 124", align="left", bold=True)
    p.text(102, 28, "Same lengths", align="left", size=p.s.small)
    p.oval(x, y, 2.1, 2.76, "none", INK, 0.47)
    for group in groups:
        mark(
            p,
            *group[0].position,
            [f.species for f in group],
            radius=0.695 if group == pair else 0.78,
            ids=[f.id for f in group],
        )


@component
def scaled_outline(p, x, y, length, width, color, organ, mm_per_cm=SCALE):
    """Bézier tangents at the widest points fix the bounding box to the two measurements."""
    require(mm_per_cm > 0, "Choose a positive physical scale for both dimensions.")
    l = length * mm_per_cm
    h = width * mm_per_cm / 2
    a = 0.61 if organ == "petal" else 0.68

    def pt(u, v):
        return x + l * u, y + h * v

    boundary = [
        (0, 0),
        (0.16, 0),
        (0.32, -1),
        (a, -1),
        (0.85, -1),
        (1, -0.45),
        (1, 0),
        (1, 0.45),
        (0.85, 1),
        (a, 1),
        (0.32, 1),
        (0.16, 0),
        (0, 0),
    ]
    edge = shade(color, 0.68)
    p.curve([pt(*v) for v in boundary], tint(color, 0.3), edge, 0.58)
    p.line([pt(0, 0), pt(1, 0)], edge, 0.42)
    for sign in (-1, 1):
        p.curve(
            [pt(0.05, 0), pt(0.42, 0), pt(0.47, sign * 0.82), pt(0.91, sign * 0.4)],
            ec=edge,
            lw=0.32,
        )
    p.line([pt(a, -1), pt(a, 1)], INK, 0.55)
    for sign in (-1, 1):
        xx, yy = pt(a, sign)
        p.rule(xx - 0.9, yy, xx + 0.9, yy, INK, 0.55)
    return {"base": pt(0, 0), "tip": pt(1, 0), "width_top": pt(a, -1), "width_bottom": pt(a, 1)}


def widths(p, pair):
    p.rule(1, 106, 182, 106, RULE, 0.65)
    p.heading(1, 111.5, "Widths of the two flowers", 47)
    for x, length, title, value_x in (
        (51, pair[0].pl, "Petal", 92),
        (113, pair[0].sl, "Sepal", 165),
    ):
        p.text(x, 111.5, f"{title} length {length:.1f} cm", align="left", bold=True)
        p.text(value_x, 111.5, "Width (cm)", bold=True)
    for f, y in zip(pair, (123, 140), strict=True):
        mark(p, 7, y, [f.species], radius=1.14)
        p.text(11, y, f.id, align="left", bold=True)
        p.text(19, y, f.species, align="left", italic=True)
        for x, length, width, part, value_x in (
            (51, f.pl, f.pw, "petal", 92),
            (113, f.sl, f.sw, "sepal", 165),
        ):
            scaled_outline(p, x, y, length, width, COLORS[f.species], part)
            p.text(value_x, y, f"{width:.1f}", bold=True)


def interactive_svg(path, art, alt, groups):
    """Keep the print artwork intact. A standalone SVG can expose every underlying row."""
    tree = fg.group_art(path, art, alt)
    root = tree.getroot()
    root.set("role", "group")
    ns = "{http://www.w3.org/2000/svg}"
    axis = root.find(".//*[@id='axes_1']")
    layer = ET.SubElement(axis, ns + "g", id="flowers")
    style = ET.SubElement(root.find(ns + "defs"), ns + "style")
    style.text = """
      .position {outline:none; cursor:crosshair}
      .detail, .hint {pointer-events:none; font:6.3px 'DejaVu Sans', Arial, sans-serif; fill:#202020}
      @media screen {
        .hint, .position:hover .detail, .position:focus .detail {display:inline}
        #flowers:hover .hint, #flowers:focus-within .hint,
        #flowers:hover .position:focus:not(:hover) .detail {display:none}
      }
    """
    ET.SubElement(
        layer,
        ns + "text",
        {"class": "hint", "display": "none", "x": str(64 * PT), "y": str(34 * PT)},
    ).text = "Hover or tab for lengths × widths"
    for group in groups:
        x, y = group[0].position
        ids = "-".join(f.id for f in group)
        description = " ".join(
            f"{f.id}, {f.species}. Petal {f.pl:.1f} by {f.pw:.1f} cm. "
            f"Sepal {f.sl:.1f} by {f.sw:.1f} cm."
            for f in group
        )
        loc = ET.SubElement(
            layer,
            ns + "g",
            {
                "id": f"position-{ids}",
                "class": "position",
                "tabindex": "0",
                "role": "img",
                "aria-label": description,
            },
        )
        for f in group:
            obj = axis.find(f"./*[@id='flower-{f.id}']")
            axis.remove(obj)
            loc.append(obj)
        box = {
            "x": f"{(x - 0.96) * PT:.4f}",
            "y": f"{(y - 0.96) * PT:.4f}",
            "width": f"{1.92 * PT:.4f}",
            "height": f"{1.92 * PT:.4f}",
        }
        ET.SubElement(loc, ns + "rect", {**box, "fill": "transparent", "pointer-events": "all"})
        info = ET.SubElement(
            loc, ns + "g", {"class": "detail", "display": "none", "aria-hidden": "true"}
        )
        if len({f.species for f in group}) > 1:
            ET.SubElement(
                info,
                ns + "ellipse",
                cx=str(x * PT),
                cy=str(y * PT),
                rx=str(1.05 * PT),
                ry=str(1.38 * PT),
                fill="none",
                stroke=INK,
                **{"stroke-width": "0.9"},
            )
        else:
            ET.SubElement(
                info, ns + "rect", {**box, "fill": "none", "stroke": INK, "stroke-width": "0.58"}
            )
        rows = [("ID", "Species", "Petal (cm)", "Sepal (cm)")] + [
            (
                f.id,
                f.species.replace("Iris ", "I. "),
                f"{f.pl:.1f} × {f.pw:.1f}",
                f"{f.sl:.1f} × {f.sw:.1f}",
            )
            for f in group
        ]
        for i, row in enumerate(rows):
            for col, (left, value) in enumerate(zip((64, 71, 89, 104), row, strict=True)):
                text = ET.SubElement(
                    info, ns + "text", x=f"{left * PT:.3f}", y=f"{(34 + 5 * i) * PT:.3f}"
                )
                if i == 0:
                    text.set("font-weight", "bold")
                elif col == 1:
                    text.set("font-style", "italic")
                text.text = value
    tree.write(path, encoding="utf-8", xml_declaration=True)


def build(out):
    groups, pair = observations()
    p = Canvas(Style("nature", 183, {"font": "DejaVu Sans"}), 150)
    anatomy(p)
    lengths(p, groups, pair)
    widths(p, pair)
    p.check()
    caption = (
        "Petal and sepal dimensions of 150 iris flowers. "
        "(a) An original schematic locates a petal and a sepal. "
        "(b) Each position encodes the recorded petal and sepal lengths. "
        "Circles represent Iris setosa, diamonds I. versicolor and squares I. virginica "
        "(50 records each). A single shape or two or three separated pieces count the flowers "
        "at each position. The ring marks the only position shared across species. "
        "(c) Widths of the two flowers at that position. Each outline scales to the measured "
        "length and width. The contour and veins are schematic. IDs count data rows from one. "
        "Source: R. Fisher (1936), Iris, UCI Machine Learning Repository, "
        "doi:10.24432/C56C76, CC BY 4.0. The corrected table was reformatted for this figure."
    )
    alt = (
        "An iris drawing locates the upright petal and spreading sepal. "
        "The 150 flowers occupy 123 length pairs. Only records 073 (Iris versicolor) and "
        "124 (Iris virginica) share lengths across species. Both petals measure 4.9 cm and "
        "both sepals 6.3 cm. Their petal widths are 1.5 and 1.8 cm, and sepal widths "
        "2.5 and 2.7 cm, respectively."
    )
    for label, text in (("caption", caption), ("alt", alt)):
        (out / f"figure.{label}.txt").write_text(text + "\n", encoding="utf-8")
    credit = "Data adapted from R. Fisher (1936), UCI Iris, https://doi.org/10.24432/C56C76 (https://creativecommons.org/licenses/by/4.0/)."
    for ext in ("png", "pdf", "svg"):
        meta = {
            "Title": "Petal and sepal dimensions of 150 iris flowers",
            "Creator": "scientific-plotting",
        }
        if ext == "png":
            meta.update({"Description": alt + " " + credit})
        if ext == "pdf":
            meta.update({"Subject": alt + " " + credit, "CreationDate": None})
        if ext == "svg":
            meta.update({"Description": alt + " " + credit, "Date": None})
        p.fig.savefig(out / f"figure.{ext}", dpi=300, metadata=meta)
    interactive_svg(out / "figure.svg", p.art, alt, groups)
    fg.plt.close(p.fig)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True, help="New directory for the proof")
    fg.transaction(cli.parse_args().out, build)
