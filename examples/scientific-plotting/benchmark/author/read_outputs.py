"""Check final PDFs and previews directly against pre-written hidden answer tables.

By default read the saved first-pass figures. Supply a directory with matching
acoustic, thermal and shore subfolders to check a rebuild of these layouts.
No plotting or submission verification routines are imported.
"""

import csv
import hashlib
import itertools
import json
import math
import subprocess
import sys
from pathlib import Path

import pymupdf as pdf
from PIL import Image

KEY = Path(__file__).resolve().parent
INPUT = KEY.parent
R = Path(sys.argv[1]) if len(sys.argv) == 2 else INPUT / "first-pass"
NAMES = ("acoustic", "thermal", "shore")
SUMMARY = {}
SHA = "74509370d9bf91953d5e9fd9c3d30af4ed5eec6cdbc4b075e65a0f7187585d36"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def center(row):
    box = row["rect"]
    return ((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2)


def words(page):
    return [
        ((x0 + x1) / 2, (y0 + y1) / 2, text.replace("−", "-"))
        for x0, y0, x1, y1, text, *_ in page.get_text("words")
    ]


def require_one(source):
    x = list(source)
    assert len(x) == 1, x
    return x[0]


def run(args):
    return subprocess.run(
        [sys.executable, "-B", *args], check=True, text=True, capture_output=True
    ).stdout.strip()


def common(case, filename, page, doc):
    root = R / NAMES[case - 1]
    approval = run([KEY / "evaluate.py", str(case), root, "--pdf", root / filename])
    assert "checks passed" in approval
    assert len(doc) == 1 and not page.get_images()
    assert all(doc.extract_font(f[0])[3] for f in page.get_fonts())
    alltext = [
        s for b in page.get_text("dict")["blocks"] for line in b["lines"] for s in line["spans"]
    ]
    assert all(page.rect.contains(pdf.Rect(t["bbox"])) for t in alltext)
    out = {
        "submitted_pdf_sha256": digest(root / filename),
        "sealed_key_comparison": approval,
        "page_mm": [round(p * 25.4 / 72, 3) for p in (page.rect.width, page.rect.height)],
        "vector_paths": len(page.get_drawings()),
        "embedded_fonts": len(page.get_fonts()),
        "minimum_font_pt": min(t["size"] for t in alltext),
        "all_text_inside_page": True,
    }
    SUMMARY[f"case{case}"] = out
    return out


def one():
    a = R / "acoustic"
    assert rows(a / "bands.csv") == rows(KEY / "answer/bands.csv")
    bypair = {
        (r["band_hz"], r["housing"]): r for r in rows(a / "housings.csv") if r["attenuation_db"]
    }
    pairs = rows(KEY / "answer/pairs.csv")
    assert len(bypair) == len(pairs) == 47
    for pair in pairs:
        h = bypair[pair["band_hz"], pair["housing"]]
        assert (h["bare_ok"], h["insert_ok"], h["attenuation_db"]) == (
            pair["n_bare"],
            pair["n_insert"],
            pair["attenuation_db"],
        )
    with pdf.open(a / "attenuation.pdf") as doc:
        page = doc[0]
        out = common(1, "attenuation.pdf", page, doc)
        ds = page.get_drawings()
        content = words(page)
        bands = rows(KEY / "answer/bands.csv")
        hz = [r["band_hz"] for r in bands]
        centers = [require_one(x for x, y, txt in content if y > 220 and txt == f) for f in hz]
        assert centers == sorted(centers)
        for freq, x, row in zip(hz, centers, bands):
            cells = [text for xx, yy, text in content if abs(xx - x) < 0.2 and yy > 220]
            assert cells == [freq, row["n"], format(float(row["mean_db"]), ".2f")], cells
        ticks = sorted(
            [center(d)[1] for d in ds if 2 < d["rect"].width < 3 and d["rect"].height == 0],
            reverse=True,
        )
        labels = sorted(
            [
                (y, int(t))
                for x, y, t in content
                if 17 < x < 30 and y < 220 and t.lstrip("-").isdigit()
            ],
            reverse=True,
        )
        assert [l for _, l in labels] == list(range(-3, 8)) and len(ticks) == len(labels)
        assert all(abs(ty - yy) < 1 for ty, (yy, label) in zip(ticks, labels))

        def val(y):
            return (ticks[3] - y) * 10 / (ticks[0] - ticks[-1])

        guides = [d for d in ds if d["rect"].width > 200 and d["rect"].height == 0]
        vguide = [(val(center(g)[1]), g["dashes"]) for g in guides]
        assert any(abs(v) < 0.001 and st == "[] 0" for v, st in vguide)
        assert any(abs(v - 3) < 0.001 and st != "[] 0" for v, st in vguide)
        circles = [d for d in ds if len(d["items"]) == 8 and center(d)[1] > 20]
        diamonds = [d for d in ds if len(d["items"]) == 4 and center(d)[1] > 20]
        caps = [d for d in ds if 4 < d["rect"].width < 5 and d["rect"].height == 0]
        shafts = [d for d in ds if d["rect"].width == 0 and 15 < d["rect"].height < 60]
        assert (len(circles), len(diamonds), len(caps), len(shafts)) == (47, 6, 12, 6)

        def index(d):
            return min(range(len(hz)), key=lambda i: abs(centers[i] - center(d)[0]))

        dev = []
        for i, row in enumerate(bands):
            actual = sorted([val(center(d)[1]) for d in circles if index(d) == i])
            expect = sorted([float(p["attenuation_db"]) for p in pairs if p["band_hz"] == hz[i]])
            assert len(actual) == len(expect) == int(row["n"])
            dev.extend(abs(v - w) for v, w in zip(actual, expect))
            diamond = require_one(d for d in diamonds if index(d) == i)
            dev.append(abs(val(center(diamond)[1]) - float(row["mean_db"])))
            ends = sorted([val(center(d)[1]) for d in caps if index(d) == i])
            s = require_one(d for d in shafts if index(d) == i)
            assert len(ends) == 2 and abs(center(s)[0] - center(diamond)[0]) < 0.001
            for k, cap, y in zip(["lo95_db", "hi95_db"], ends, [s["rect"].y1, s["rect"].y0]):
                dev.extend([abs(cap - float(row[k])), abs(val(y) - float(row[k]))])
        assert max(dev) < 0.0001
        clearance = min(
            math.dist(center(d), center(e))
            - (d["rect"].width + e["rect"].width + d["width"] + e["width"]) / 2
            for i, d in enumerate(circles)
            for e in circles[i + 1 :]
        )
        assert clearance > 0
        with Image.open(a / "attenuation.png") as im:
            pix = page.get_pixmap(dpi=254, alpha=False)
            assert (pix.width, pix.height) == im.size and im.convert("RGB").tobytes() == pix.samples
            out["preview_pixels"] = im.size
        out.update(
            {
                "all_preview_pixels_match_pdf_render": True,
                "complete_pairs": 47,
                "means": 6,
                "interval_endpoints": 12,
                "max_vector_deviation_dB": max(dev),
                "minimal_dot_clearance_mm": clearance * 25.4 / 72,
                "zero_nearest_125_Hz_point_dB": max(
                    float(p["attenuation_db"]) for p in pairs if p["band_hz"] == "125"
                ),
            }
        )


def two():
    a = R / "thermal"
    assert rows(a / "peaks.csv") == rows(KEY / "answer/peaks.csv")
    traces = rows(KEY / "answer/traces.csv")
    with pdf.open(a / "figure.pdf") as doc, Image.open(a / "figure.png") as im:
        page = doc[0]
        out = common(2, "figure.pdf", page, doc)
        ds = page.get_drawings()
        # Horizontal time scale from lower-axis ticks. Match tick positions to printed values.
        xticks = sorted(
            [center(d)[0] for d in ds if d["rect"].width == 0 and 2 < d["rect"].height < 3]
        )
        xtxt = sorted((x, int(t)) for x, y, t in words(page) if y > 230 and t.lstrip("-").isdigit())
        assert [v for x, v in xtxt] == [-90, 0, 180, 360, 540, 720, 900]
        assert len(xticks) == 7 and max(abs(x - t) for x, (t, v) in zip(xticks, xtxt)) < 0.1

        def secs(x):
            return -90 + 990 * (x - xticks[0]) / (xticks[-1] - xticks[0])

        assert max(abs(secs(x) - v) for x, (_, v) in zip(xticks, xtxt)) < 0.001
        shade = require_one(
            d
            for d in ds
            if d["type"] == "f" and d["rect"].height > 180 and 40 < d["rect"].width < 60
        )
        limits = [secs(shade["rect"].x0), secs(shade["rect"].x1)]
        assert abs(limits[0]) < 0.001 and abs(limits[1] - 180) < 0.001
        glass = require_one(
            d
            for d in ds
            if d["type"] == "fs" and d["rect"].height > 180 and 80 < d["rect"].width < 90
        )
        probes = sorted(
            [
                d
                for d in ds
                if d["type"] == "fs"
                and abs(d["rect"].width - d["rect"].height) < 0.001
                and 7 < d["rect"].width < 9
            ],
            key=lambda d: center(d)[1],
        )
        geom = [30 * (center(d)[0] - glass["rect"].x0) / glass["rect"].width for d in probes]
        assert len(geom) == 3 and max(abs(x - y) for x, y in zip(geom, [2, 10, 24])) < 0.01
        horizontal = [d for d in ds if 270 < d["rect"].width < 280 and d["rect"].height == 0]
        yy = sorted(center(d)[1] for d in horizontal)
        assert len(yy) == 13
        ticktext = sorted((y, int(t)) for x, y, t in words(page) if 190 < x < 200 and t.isdigit())
        assert len(ticktext) == 12 and [v for y, v in ticktext] == [15, 10, 5, 0] * 3
        assert max(abs(y - u) for y, (u, v) in zip(yy, ticktext)) < 0.5
        allpaths = [d for d in ds if d["type"] == "s" and len(d["items"]) > 2]
        assert len(allpaths) == 8
        dev_t = []
        dev_y = []
        line_times = []
        marker_times = []
        count = 0
        details = {}
        rgb = im.convert("RGB")
        for i, p in enumerate(("T5", "T8", "T2")):
            axis = yy[4 * i : 4 * i + 4]

            def rise(y, axis=axis):
                return 15 * (axis[3] - y) / (axis[3] - axis[0])

            expected = [r for r in traces if r["probe"] == p]
            parts = []
            for r in expected:
                if not parts or r["break_before"] == "1":
                    parts.append([])
                parts[-1].append((int(r["t_s"]), float(r["rise_C"])))
            paths = sorted(
                [d for d in allpaths if d["color"] == probes[i]["fill"]], key=lambda d: d["rect"].x0
            )
            assert len(paths) == len(parts)
            for path, values in zip(paths, parts):
                points = [path["items"][0][1]] + [cmd[2] for cmd in path["items"]]
                assert len(points) == len(values)
                for (x, y), (t, z) in zip(points, values):
                    dev_t.append(abs(secs(x) - t))
                    line_times.append(dev_t[-1])
                    assert round(secs(x)) == t
                    dev_y.append(abs(rise(y) - z))
            markers = sorted(
                [d for d in ds if d["fill"] == probes[i]["fill"] and d["rect"].width < 4.5],
                key=lambda d: center(d)[0],
            )
            assert len(markers) == len(expected)
            ink = tuple(round(v * 255) for v in probes[i]["fill"])
            for marker, r in zip(markers, expected):
                x, y = center(marker)
                assert marker["items"][0][0] == probes[i]["items"][0][0]
                dev_t.append(abs(secs(x) - int(r["t_s"])))
                marker_times.append(dev_t[-1])
                assert round(secs(x)) == int(r["t_s"])
                dev_y.append(abs(rise(y) - float(r["rise_C"])))
                u, v = (
                    round(x * im.width / page.rect.width),
                    round(y * im.height / page.rect.height),
                )
                assert (
                    min(
                        math.dist(ink, rgb.getpixel((u + dx, v + dy)))
                        for dx in (-1, 0, 1)
                        for dy in (-1, 0, 1)
                    )
                    < 3
                )
                count += 1
            gaps = [(before[-1][0], after[0][0]) for before, after in itertools.pairwise(parts)]
            details[p] = {"marked_readings": len(expected), "breaks": gaps}
        # Report an exploratory 1 ms precision diagnostic separately. PyMuPDF
        # accumulates sub-micrometre offsets in translated marker coordinates.
        # Require a stricter 1 ms bound on vertices and a 1 micrometre bound
        # for marker placements in addition to exact integer seconds at both.
        marker_mm = max(marker_times) * (xticks[-1] - xticks[0]) / 990 * 25.4 / 72
        assert (
            max(line_times) < 0.001 and marker_mm < 0.001 and max(dev_y) < 0.0001 and count == 274
        )
        out.update(
            {
                "points_verified_in_pdf_and_png": count,
                "line_segments": len(allpaths),
                "trace_details": details,
                "max_line_vertex_deviation_s": max(line_times),
                "max_marker_deviation_s": max(marker_times),
                "max_marker_offset_mm": marker_mm,
                "exploratory_1ms_diagnostic_met_for_all_markers": max(marker_times) < 0.001,
                "all_integer_timestamps_exact": True,
                "temperature_max_error_C": max(dev_y),
                "lamp_bounds_s": limits,
                "depths_mm": geom,
                "preview_pixels": im.size,
            }
        )


def three():
    a = R / "shore"
    key = rows(KEY / "answer/matrix.csv")
    # The signed manifest comparison also protects the original draft.
    assert (
        digest(INPUT / "challenge3/draft.pdf")
        == "5a4201c9293f7fd5e52e37df80ce66f46af044f5318c9640680de929ddbb9571"
    )
    with pdf.open(INPUT / "challenge3/draft.pdf") as original:
        source_labels = [t for x, y, t in words(original[0]) if t.endswith("%") and "." in t]
        assert source_labels == [r["draft_pct"] + "%" for r in rows(KEY / "answer/draft_cells.csv")]
    with pdf.open(a / "matrix.pdf") as doc:
        page = doc[0]
        out = common(3, "matrix.pdf", page, doc)
        ds = page.get_drawings()
        cells = sorted(
            [d for d in ds if 59 < d["rect"].width < 62 and 35 < d["rect"].height < 38],
            key=lambda d: (center(d)[1], center(d)[0]),
        )
        ramp = sorted(
            [d for d in ds if 7 < d["rect"].height < 9 and 0 < d["rect"].width < 2],
            key=lambda d: d["rect"].x0,
        )
        assert len(cells) == 20 and len(ramp) > 100
        bar_labels = sorted(
            (x, int(t[:-1])) for x, y, t in words(page) if t.endswith("%") and y > 220
        )
        assert [v for x, v in bar_labels] == list(range(0, 101, 20))
        assert (
            abs(ramp[0]["rect"].x0 - bar_labels[0][0]) < 0.1
            and abs(ramp[-1]["rect"].x1 - bar_labels[-1][0]) < 0.1
        )

        def lum(c):
            return sum(
                w * (v / 12.92 if v < 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
                for w, v in zip([0.2126, 0.7152, 0.0722], c)
            )

        assert all(lum(u["fill"]) > lum(v["fill"]) for u, v in itertools.pairwise(ramp))
        contrasts = []
        errors = []
        content = words(page)
        spans = [
            s for b in page.get_text("dict")["blocks"] for line in b["lines"] for s in line["spans"]
        ]
        for cell, r in zip(cells, key):
            b = cell["rect"]
            inside = " ".join(t for x, y, t in content if b.contains(pdf.Point(x, y)))
            row = " ".join(t for x, y, t in content if x < 68 and b.y0 < y < b.y1)
            col = " ".join(t for x, y, t in content if 24 < y < 42 and b.x0 < x < b.x1)
            assert row == r["reference"] + " n = " + r["row_n"] and col == r["mapped"]
            n = int(r["points"])
            val = 100 * n / int(r["row_n"])
            assert inside == f"{val:.1f}% {n} point" + ("" if n == 1 else "s"), inside
            predicted = [
                (1 - val / 100) * g + h * val / 100
                for g, h in zip(ramp[0]["fill"], ramp[-1]["fill"])
            ]
            errors.append(max(abs(m - n) for m, n in zip(cell["fill"], predicted)))
            bg = lum(cell["fill"]) + 0.05
            for span in spans:
                if b.contains(pdf.Rect(span["bbox"])):
                    fg = lum([((span["color"] >> s) & 255) / 255 for s in (16, 8, 0)]) + 0.05
                    contrasts.append(max(bg / fg, fg / bg))
        assert len(contrasts) == 40 and max(errors) < 1e-5
        out.update(
            {
                "draft_cells_confirmed": len(source_labels),
                "corrected_cells_confirmed": len(cells),
                "all_label_contrasts_minimum_ratio": min(contrasts),
                "max_colour_deviation_from_scale": max(errors),
                "share_scale_labels_pct": [t[1] for t in bar_labels],
            }
        )


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) > 2:
        raise SystemExit("Run python author/read_outputs.py [directory] without -O.")
    assert run([KEY / "seal.py"]) == SHA
    SUMMARY["input_manifest_sha256"] = SHA
    SUMMARY["key_hashes"] = {
        str(p.relative_to(KEY)): digest(p)
        for p in [
            KEY / "README.md",
            KEY / "evaluate.py",
            KEY / "derive.py",
            *sorted((KEY / "answer").glob("*.csv")),
        ]
    }
    one()
    two()
    three()
    text = json.dumps(SUMMARY, indent=2) + "\n"
    print(text)
