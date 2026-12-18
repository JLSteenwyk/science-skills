"""Pool the synthetic test points and redraw the shore-type confusion matrix.

Run with the directory containing point_tallies.csv and --out for a new folder.
No random transformations are used.
"""

import argparse
import csv
import os
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ["MPLBACKEND"] = "Agg"
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle
from pypubfigs import friendly_pal, theme_simple

REF = ("Sand", "Gravel", "Mud", "Bedrock")
OUT = REF + ("No call",)
WIDTH, HEIGHT = 140, 86  # millimetres, including margins


def pool(source):
    counts, exclusions = Counter(), Counter()
    keys, tiles = set(), set()
    with source.open(encoding="utf-8-sig", newline="") as f:
        for rec in csv.DictReader(f):
            split, tile, ref, out = key = tuple(
                rec[k] for k in ("split", "tile", "reference", "mapped")
            )
            count = int(rec["points"])
            if key in keys or count < 1 or not tile:
                raise ValueError(f"Duplicate, invalid or empty tally: {rec}")
            keys.add(key)
            if (
                split not in ("development", "test")
                or ref not in (*REF, "Unresolved")
                or out not in OUT
            ):
                raise ValueError(f"Unexpected label: {rec}")
            if split == "development":
                exclusions["development"] += count
            elif ref == "Unresolved":
                exclusions["unresolved test"] += count
            else:
                tiles.add(tile)
                counts[ref, out] += count  # includes all abstentions
    n = {r: sum(counts[r, m] for m in OUT) for r in REF}
    if any(total == 0 for total in n.values()):
        raise ValueError("A reference class has no eligible points. Its recall is undefined.")
    print(
        f"{len(keys)} unique tally rows. Excluded points {dict(exclusions)}. Test tiles {sorted(tiles)}"
    )
    # Counter supplies zeros for combinations absent from the nonempty tallies.
    return {(r, m): (counts[r, m], n[r], 100 * counts[r, m] / n[r]) for r in REF for m in OUT}


def write_outputs(data, folder):
    with (folder / "matrix.csv").open("w", encoding="utf-8", newline="") as f:
        dest = csv.writer(f, lineterminator="\n")
        dest.writerow(["reference", "mapped", "points", "row_n", "row_pct"])
        for (r, m), vals in data.items():
            dest.writerow([r, m, *vals])  # full precision in table, rounded in print only
    n = sum(data[r, r][1] for r in REF)
    correct = sum(data[r, r][0] for r in REF)
    abstain = sum(data[r, "No call"][0] for r in REF)
    good = [f"{r.lower()} ({data[r, r][2]:.1f}%)" for r in REF if data[r, r][2] >= 80]
    other = [f"{r.lower()} ({data[r, r][2]:.1f}%)" for r in REF if data[r, r][2] < 80]
    fraction = f"{correct}/{n} ({100 * correct / n:.1f}%)"

    def words(items):
        return ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else items[0]

    decision = (
        f"{words(good).capitalize()} met the 80% recall criterion."
        if good
        else "No class met the 80% recall criterion."
    )
    if other:
        decision += f" {words(other).capitalize()} fell below 80%."
    caption = (
        f"Shoreline classification on the synthetic test set. The map correctly classified "
        f"{fraction} held-out points with resolved references. Row percentages include "
        f"all {abstain} abstentions (No call). {decision}"
    )
    detail = ", ".join(
        f"{r.lower()} {data[r, r][0]}/{data[r, r][1]} ({data[r, r][2]:.1f}%)" for r in REF
    )
    alt = (
        f"Confusion matrix of synthetic test points. Rows group points by reference shore type, "
        f"columns by map output, including {abstain} no calls. Darker blue indicates a larger share "
        f"of the row. The diagonal gives recall for {detail}. {decision} "
        f"The map classified {fraction} points correctly overall."
    )
    for suffix, text in [("caption", caption), ("alt", alt)]:
        (folder / f"matrix.{suffix}.txt").write_text(text + "\n", encoding="utf-8")
    print(caption)


def draw(data, folder):
    theme_simple()
    mpl.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "pdf.fonttype": 42,
            "savefig.bbox": None,
            "figure.autolayout": False,
            "figure.constrained_layout.use": False,
        }
    )
    fig = plt.figure(figsize=(WIDTH / 25.4, HEIGHT / 25.4), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, WIDTH), ylim=(HEIGHT, 0))
    ax.set_axis_off()
    ink, muted = "#101b25", "#3c5061"
    navy = to_rgb(friendly_pal("contrast_three")[0])
    pale = tuple(0.93 + 0.07 * c for c in navy)

    def color(pct):
        return tuple(a + (b - a) * pct / 100 for a, b in zip(pale, navy))

    def lightness(rgb):
        def linear(c):
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

        return sum(w * linear(c) for w, c in zip((0.2126, 0.7152, 0.0722), rgb))

    def label(x, y, s, size=9, bold=False, align="center", fg=ink):
        ax.text(
            x,
            y,
            s,
            ha=align,
            va="center",
            fontsize=size,
            fontweight="bold" if bold else "normal",
            color=fg,
        )

    def block(x, y, w, h, shade):
        ax.add_patch(
            Rectangle(
                (x, y), w, h, facecolor=shade, linewidth=0, edgecolor="none", antialiased=False
            )
        )

    left, right, top = 26, 136, 15.5
    step, row = (right - left) / len(OUT), 13.5
    total = sum(data[r, r][1] for r in REF)
    label((left + right) / 2, 4.6, f"Map output for {total} held-out shoreline points", 10, True)
    ax.plot([left + 0.3, right - 0.3], [8, 8], color="#778896", lw=0.55, solid_capstyle="butt")
    label(3.8, 11.9, "Reference", 9.5, True, "left")
    for j, m in enumerate(OUT):
        label(left + (j + 0.5) * step, 11.9, m, 9.5)
    for i, r in enumerate(REF):
        yc = top + row * (i + 0.5)
        label(3.8, yc - 2.05, r, 9.5, True, "left")
        label(3.8, yc + 2.15, f"n = {data[r, r][1]}", 8.5, False, "left", muted)
        for j, m in enumerate(OUT):
            xc = left + step * (j + 0.5)
            points, _, pct = data[r, m]
            bg = color(pct)
            block(xc - step / 2 + 0.3, yc - row / 2 + 0.3, step - 0.6, row - 0.6, bg)
            lum = lightness(bg)
            black = (lum + 0.05) / (lightness(to_rgb(ink)) + 0.05)
            white = 1.05 / (lum + 0.05)
            fg = ink if black > white else "white"
            label(xc, yc - 2.05, f"{pct:.1f}%", 10, r == m, fg=fg)
            label(xc, yc + 2.15, f"{points} point" + ("" if points == 1 else "s"), 8, fg=fg)

    # Overlap adjacent vector rectangles to prevent hairline seams in PDF viewers.
    bar_l, bar_r, y = 27, 132, 73.7
    label(3.8, y + 0.7, "Share of", 8.5, False, "left")
    label(3.8, y + 4.8, "each row", 8.5, False, "left")
    steps = 320
    step_bar = (bar_r - bar_l) / steps
    for k in range(steps):
        block(
            bar_l + k * step_bar, y, min(steps - k, 2) * step_bar, 2.8, color(100 * k / (steps - 1))
        )
    for p in range(0, 101, 20):
        x = bar_l + (bar_r - bar_l) * p / 100
        ax.plot([x, x], [y + 2.8, y + 3.9], color=muted, lw=0.5, solid_capstyle="butt")
        label(x, y + 6.65, f"{p}%", 8.5)
    fig.savefig(
        folder / "matrix.pdf",
        metadata={
            "Title": "Shoreline classification on held-out points",
            "CreationDate": None,
            "ModDate": None,
        },
    )
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", type=Path, default=HERE.parent / "challenge3")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data = pool(args.source / "point_tallies.csv")
    args.out.mkdir(exist_ok=False, parents=True)
    write_outputs(data, args.out)
    draw(data, args.out)
