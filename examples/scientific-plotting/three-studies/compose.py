"""Compare three botanical studies. Run inside a checkout with --out NEW_FOLDER."""

import argparse
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parent
SKILL = EXAMPLES.parents[1] / "scientific-plotting"
LEAVES = SKILL / "templates/leaf-series"
MAIZE = EXAMPLES / "benchmark/botany"
for location in (SKILL / "scripts", LEAVES, EXAMPLES, EXAMPLES / "iris", MAIZE.parent):
    sys.path.insert(0, str(location))

import figures as fg
import measure
from art import Frame, component
from botany import figure as maize
from canvas import (
    INK,
    MID,
    RULE,
    Canvas,
    Style,
    lanes,
    palette,
    require,
    scale,
    shade,
    tint,
)
from iris import figure as iris
from plate import silhouette
from series import Box, case_header

BLUE, ROSE, GOLD = palette()
GRAY = "#737c80"


@component
def bloom(p, box):
    """Short botanical key. Omit the fine veins of the large Iris drawing."""
    f = Frame(p, box.x, box.y, box.w)
    f.path(
        [(50, 52), (41, 42), (30, 8), (48, 7), (64, 5), (63, 35), (50, 52)], "#e2e3e3", MID, 0.47
    )
    f.path([(49, 11), (45, 17), (54, 27), (50, 44)], ec=GRAY, lw=0.32)
    for sign in (-1, 1):

        def v(u, h, d=sign):
            return 50 + d * u, h

        f.path(
            [v(1, 52), v(3, 31), v(30, 8), v(35, 22), v(40, 35), v(15, 41), v(1, 52)],
            "#d6d7d8",
            MID,
            0.48,
        )
        f.path([v(2, 48), v(15, 35), v(26, 33), v(31, 22)], ec=GRAY, lw=0.32)
    for side in (-1, 1):

        def q(u, v, d=side):
            return 50 + u * d, v

        f.path(
            [
                q(0, 51),
                q(18, 41),
                q(42, 44),
                q(46, 60),
                q(50, 74),
                q(32, 79),
                q(28, 70),
                q(20, 53),
                q(8, 60),
                q(0, 56),
            ],
            "#bfc1c4",
            MID,
            0.46,
        )
        f.path([q(1, 54), q(20, 48), q(33, 52), q(37, 65)], ec=MID, lw=0.36)
    f.path(
        [(50, 52), (70, 56), (74, 90), (50, 90), (27, 90), (30, 56), (50, 52)], "#d5d6d7", MID, 0.49
    )
    f.path(
        [(50, 55), (44, 64), (46, 75), (50, 81), (54, 75), (56, 64), (50, 55)], "#96989a", MID, 0.35
    )
    return {"center": f.pt(50, 52)}


@component
def seedling(p, x, base, height, color, direction, miniature=False):
    """Adapt the source's Bézier drawing to this canvas. Preserve soil and terminal tip."""

    class Pen:
        def group(self, *args):
            pass  # @component groups these paths on the shared canvas.

        def path(self, points, fill, stroke, width, role, closed):
            if miniature and role in (
                "midrib-light",
                "parallel-vein",
                "sheath-light",
                "blade-fold",
            ):
                return
            p.curve(points, fill, stroke, width * (0.73 if miniature else 1))

    anchors = maize.shoot(Pen(), x, base, height, color, direction, "maize")
    return {k: tuple(pt) for k, pt in anchors.items()}


def sprout(p, box):
    seedling(p, box.x + box.w / 2, box.y + box.h, box.h, GRAY, 1, True)


def header(p, box, title, number, cue):
    body = case_header(p, box, title, number, cue)
    p.rule(body.x, 51, body.x + body.w, 51, RULE, 0.5)
    return body.x


def flowers(p, box, rows, labels):
    groups, pair = iris.observations()
    data = [f for g in groups for f in g]
    x = header(p, box, "Iris flowers", f"{len(data)} records", bloom)
    s = p.s.small
    for middle, title, val in [(17, "Petal", pair[0].pl), (41.5, "Sepal", pair[0].sl)]:
        p.text(x + middle, 14, f"{title} {val:g} cm", s)
    for f, y in zip(pair, (22, 33), strict=True):
        iris.mark(p, x + 1.3, y, [f.species], radius=0.92)
        p.text(x + 3.5, y, f.id, s, "left", True)
        for organ, start, where, l, w in [
            ("petal", 9, 25.5, f.pl, f.pw),
            ("sepal", 31, 51.8, f.sl, f.sw),
        ]:
            iris.scaled_outline(p, x + start, y, l, w, iris.COLORS[f.species], organ, mm_per_cm=3)
            p.text(x + where, y, f"{w:.1f}", s, "left")
    p.text(x + 28, 41.2, "Lengths above, widths at crossbars (cm)", s)
    for f, shift in zip(pair, (3, 31), strict=True):
        iris.mark(p, x + shift, 46.3, [f.species], radius=0.92)
        p.text(x + shift + 2, 46.3, f.species.replace("Iris ", "I. "), s, "left", italic=True)

    p.text(x + 28, 56, "Widths used with both lengths", bold=True)
    start, end = x + 14.5, x + 54
    at = scale(0, 60, start, end)
    p.rule(start, 59, start, 90, INK)
    totals = []
    for i, (name, dims) in enumerate(
        [("None", ()), ("Petal", ("pw",)), ("Sepal", ("sw",)), ("Both", ("pw", "sw"))]
    ):

        def vector(f, fields=("pl", "sl") + dims):
            return tuple(getattr(f, k) for k in fields)

        counts = Counter(map(vector, data))
        members = sorted(f.id for f in data if counts[vector(f)] > 1)
        n = len(members)
        totals.append(n)
        y = 63 + i * 7.2
        p.text(start - 1.9, y, name, s, "right")
        gid = p.record(name, at(n), y, n, "flowers sharing values", ids=members)
        p.box(start, y - 1.95, at(n) - start, 3.9, tint(BLUE, 0.53), shade(BLUE), 0.47, gid=gid)
        p.text(at(n) + 1.5, y, str(n), s, "left")
        labels[gid] = f"{name} · {n} flowers sharing all selected dimensions · " + ", ".join(
            members
        )
        for f in sorted(data, key=lambda f: f.id):
            rows.append(
                {
                    "panel": "a",
                    "id": f.id,
                    "measure": "records at same values",
                    "comparison": name,
                    "value": counts[vector(f)],
                    "svg_id": gid if f.id in members else "",
                }
            )
    p.axis(start, end, 90, (0, 60), "Flowers with a match", positions=[0, 20, 40, 60])
    require(len(members) == 2, "Revise the worked match and its explanation.")
    return totals, members


def corn(p, box, rows, labels):
    study = maize.Study(maize.read(MAIZE / "brief/maize.csv"))
    x = header(p, box, "Maize seedlings", f"{study.n} pairs", sprout)
    s = p.s.small
    r = study.example
    require(r.d == min(t.d for t in study.rows.values()), "Review the pair used in the drawing.")
    p.text(x + 17, 14, "Crossed", s)
    p.text(x + 38.5, 14, "Self-fertilised", s)
    p.poly(
        [(x + 9.8, 39), (x + 12.3, 43.3), (x + 43.7, 43.3), (x + 46.2, 39)], "#eeeff0", MID, 0.48
    )
    p.box(x + 9.4, 39, 37.2, 1.55, "#dadee0", MID, 0.48)
    for dx, height, direction, color, edge in [
        (17, r.c, -1, BLUE, 6.5),
        (38.5, r.s, 1, ROSE, 49.5),
    ]:
        anchors = seedling(p, x + dx, 39, 0.42 * float(height), color, direction)
        xx, y = anchors["tip"]
        p.rule(xx, y, x + edge, y, MID, 0.44, True)
        p.rule(x + edge, 39, x + edge, y, MID, 0.44)
        for yy in (39, y):
            p.rule(x + edge - 0.75, yy, x + edge + 0.75, yy, MID, 0.55)
        p.text(x + edge + direction * 2.25, (39 + y) / 2, maize.fmt(height) + " cm", s, rotation=90)
    p.text(
        x + 28,
        47.1,
        f"Pair {r.id}     {maize.fmt(r.c)} − {maize.fmt(r.s)} = {maize.fmt(r.d)} cm",
        s,
    )
    p.text(x + 28, 56, "Height difference by pot", bold=True)
    left, right = x + 8, x + 53
    at = scale(-25, 25, left, right)
    p.rule(at(0), 59, at(0), 90, GRAY, 0.55)
    for i, (pot, group) in enumerate(study.group.items()):
        center = 63 + i * 7.2
        p.text(x + 3.3, center, pot, s, "right")
        locs = [at(float(r.d)) for r in group]
        levels, n = lanes(locs, 2.35, [r.id for r in group])
        require(n <= 3, "Separate crowded pairs before export.")
        for point, level, r in zip(locs, levels, group, strict=True):
            y = center + 2.22 * (level - (n - 1) / 2)
            gid = p.record(
                r.id,
                point,
                y,
                float(r.d),
                "paired difference",
                crossed_cm=float(r.c),
                self_cm=float(r.s),
            )
            p.dot(
                point,
                y,
                2.18 if r.d < 0 else 1.72,
                ROSE if r.d < 0 else BLUE,
                "diamond" if r.d < 0 else "circle",
                gid=gid,
            )
            if r.d < 0:
                p.text(point + 2.45, y, r.id, s, "left")
            labels[gid] = f"{r.id} · {r.c} − {r.s} = {r.d} cm"
            rows.append(
                {
                    "panel": "b",
                    "id": r.id,
                    "measure": "height difference (cm)",
                    "comparison": "crossed minus self",
                    "value": r.d,
                    "svg_id": gid,
                }
            )
    p.axis(
        left,
        right,
        90,
        (-25, 25),
        "Crossed − self-fertilised (cm)",
        positions=[-25, -12.5, 0, 12.5, 25],
    )
    return study


def oaks(p, box, rows, labels):
    groups, _ = measure.load(LEAVES / "input")
    [group] = [g for g in groups if g[0].species == "Quercus robur"]
    left, right = (measure.ranks(group, field) for field in ("filled", "reference"))
    moved = sorted((f for f in group if left[f.key] != right[f.key]), key=lambda f: left[f.key])
    require(len(moved) == 2 and len(group) == 12, "Review changed ranks and label spacing.")

    def cue(p, slot):
        silhouette(
            p, moved[0], slot.x + slot.w / 2, slot.y + slot.h / 2, slot.w, slot.h * 0.94, "icon"
        )

    x = header(p, box, "Oak leaves", f"{len(group)} specimens", cue)
    s = p.s.small
    for f, offset in zip(moved, (23, 45), strict=True):
        mid = x + offset
        p.text(mid, 13.7, f.key, s, bold=True)
        silhouette(p, f, mid, 24.65, 18, 17.2)
        p.text(mid, 36.7, f"{float(f.filled) * 100:.3f}", s)
        p.text(mid, 41.1, f"{float(f.reference) * 100:.3f}", s)
    p.text(x + 2, 36.7, "Mask", s, "left")
    p.text(x + 2, 41.1, "Table", s, "left")
    p.text(x + 28, 47.1, "Leaf area / hull area (%) · leaves resized", s)
    p.text(x + 28, 56, "Hull coverage, lowest first", bold=True)
    first, second = x + 17.5, x + 44
    p.text(first, 61, "Mask", s)
    p.text(second, 61, "Table", s)
    at = scale(1, len(group), 65, 93)
    p.text(x + 2.65, 61, "Rank", s)
    for level in range(1, len(group) + 1):
        p.text(x + 2.65, at(level), str(level), s, c=MID)
    for f in group:
        a, b = left[f.key], right[f.key]
        ink = ROSE if a != b else "#a6afb3"
        gid = p.record(f.key, first, at(a), [a, b], "oak ranks", end_mm=[second, at(b)])
        p.rule(first, at(a), second, at(b), ink, 0.88 if a != b else 0.58, gid=gid)
        for loc, y, sign in [(first, at(a), -1), (second, at(b), 1)]:
            p.dot(loc, y, 1.02, ink)
            if a != b:
                p.text(loc + sign * 2.2, y, f.key, s, "right" if sign < 0 else "left")
        labels[gid] = (
            f"{f.key} · mask {float(f.filled) * 100:.5f}% (rank {a:g}) · table {float(f.reference) * 100:.3f}% (rank {b:g})"
        )
        for method, rank in [("mask", a), ("table", b)]:
            rows.append(
                {
                    "panel": "c",
                    "id": f.key,
                    "measure": "rank",
                    "comparison": method,
                    "value": rank,
                    "svg_id": gid,
                }
            )
    for item in p.evidence:
        if item["kind"] == "outline":
            labels[item["svg_id"]] = next(
                labels[i["svg_id"]]
                for i in p.evidence
                if i["key"] == item["key"] and i["kind"] == "oak ranks"
            )
    p.text(x + 28, 98.4, f"{len(moved)} of {len(group)} change rank")
    return moved, left


def compose(out):
    p = Canvas(Style("nature", 183), 102)
    try:
        a, b, c = Box(1.5, 1, 180, 100).split([1, 1, 1], 6)
        rows, labels = [], {}
        counts, ids = flowers(p, a, rows, labels)
        study = corn(p, b, rows, labels)
        moved, ranks = oaks(p, c, rows, labels)
        p.check()
        caption = (
            "Three ways to follow an observation through a comparison. "
            "(a) The two flowers from different species with the same petal and sepal lengths. "
            "Both dimensions use 3 mm per cm. Contours are schematic. Bars count records with at least "
            "one other exact match on the two lengths and the indicated widths, at the recorded precision. "
            "(b) The most negative of 15 paired differences, crossed minus self-fertilised. Only tip heights are to scale (0.42 mm per cm). "
            "One pair is shown in a shared pot. Points show all pairs by pot, diamonds for negative values "
            "and dots for positive. Vertical offsets separate close points. (c) Solidity of the two oak leaves "
            "that exchange ranks. Blue shows the recorded mask, gold the remainder of the convex hull. "
            "Ranks use unrounded values. Each line connects the same leaf. "
            "Header drawings are identification keys. Sources are Fisher, UCI Iris (CC BY 4.0), "
            "Darwin (1876), Table XCVII and Silva and Marçal, UCI Leaf (CC BY 4.0)."
        )
        alt = (
            f"Of 150 iris flowers, {counts[0]} share both lengths with another flower. "
            f"With petal width, {counts[1]} flowers still have a match. With sepal width instead, {counts[2]} do. "
            f"Both widths leave just flowers {ids[0]} and {ids[1]} with a match. "
            f"Crossed maize seedlings are taller in {study.taller} of {study.n} pairs. The exceptions are "
            + " and ".join(f"{r.id} ({maize.fmt(r.d)} cm)" for r in study.rows.values() if r.d < 0)
            + f". Oak leaves {moved[0].key} and {moved[1].key} switch ranks {ranks[moved[0].key]:g} and {ranks[moved[1].key]:g} "
            "between the mask calculation and the published table. The other ten retain their ranks."
        )
        sources = [
            HERE / "compose.py",
            EXAMPLES / "iris/iris.csv",
            EXAMPLES / "iris/figure.py",
            MAIZE / "brief/maize.csv",
            MAIZE / "figure.py",
            LEAVES / "measure.py",
            LEAVES / "plate.py",
            LEAVES / "input/specimens.csv",
            LEAVES / "input/masks.zip",
        ]
        assets = {
            "tables": {},
            "inputs": {str(f.relative_to(SKILL.parent)): fg.sha(f) for f in sources},
            "notes": ["Source geometry and table credits are in the three supporting studies."],
            "mark_labels": labels,
        }
        spec = {
            "family": "series",
            "journal": "nature",
            "width_mm": p.w,
            "design": "three-studies",
            "simulated": False,
        }
        report = fg.save((p, rows, caption, alt, assets, spec), out)
        require(not report["fixes"], str(report["fixes"]))
        print("Verified layout", report["placed_mm"], report["review"])
    finally:
        fg.plt.close(p.fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    fg.transaction(parser.parse_args().out, compose)
