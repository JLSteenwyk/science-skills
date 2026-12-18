"""First-pass table and final-size checks. These never award a visual pass."""

import argparse
import csv
import math
import re
from pathlib import Path
from shutil import which
from subprocess import run

from seal import MANIFEST, manifest

ROOT = Path(__file__).resolve().parent
CONFIG = {
    1: (
        "bands.csv",
        ("band_hz",),
        {"mean_db": 0.000501, "lo95_db": 0.000501, "hi95_db": 0.000501},
        88,
        95,
    ),
    2: ("peaks.csv", ("probe",), {"baseline_C": 0.005001, "peak_rise_C": 0.005001}, 174, 100),
    3: ("matrix.csv", ("reference", "mapped"), {"row_pct": 0.050001}, 140, None),
}


def key_component(label, value):
    if label == "band_hz":
        x = float(value)
        if not math.isfinite(x) or not x.is_integer():
            raise ValueError(f"invalid band key {value!r}")
        return str(int(x))
    return " ".join(value.strip().casefold().split())


def read(file, key):
    data = {}
    with file.open("r", encoding="utf-8-sig", newline="") as f:
        rows = csv.DictReader(f)
        cols = rows.fieldnames or []
        if len(set(cols)) != len(cols):
            raise ValueError(f"duplicate column name in {file}")
        for row in rows:
            k = tuple(key_component(col, row[col]) for col in key)
            if k in data:
                raise ValueError(f"duplicate key {k}")
            data[k] = row
    return set(cols), data


def compare(case, folder):
    file, key, tols, _, _ = CONFIG[case]
    columns, expect = read(ROOT / "answer" / file, key)
    submitted, actual = read(folder / file, key)
    problems = []
    if columns - submitted:
        problems.append("Missing columns " + str(sorted(columns - submitted)))
    if submitted - columns:
        print("Additional columns", sorted(submitted - columns))
    if expect.keys() - actual.keys():
        problems.append("Missing rows " + str(sorted(expect.keys() - actual.keys())))
    if actual.keys() - expect.keys():
        problems.append("Additional rows " + str(sorted(actual.keys() - expect.keys())))
    for i in sorted(expect.keys() & actual.keys()):
        for col in sorted((columns & submitted) - set(key)):
            ideal = float(expect[i][col])
            try:
                got = float(actual[i][col])
            except (ValueError, TypeError):
                got = float("nan")
            if not math.isfinite(got) or abs(got - ideal) > tols.get(col, 1e-8):
                problems.append(f"{i} {col}: observed {actual[i][col]!r}, expected {ideal:.9g}")
    return problems


def pdf_size(case, pdf):
    if not pdf.is_file():
        return [f"No PDF at {pdf}"]
    if not which("pdfinfo"):
        print("pdfinfo unavailable. Inspect final PDF geometry manually.")
        return []
    info = run(["pdfinfo", str(pdf.resolve())], capture_output=True, text=True, check=True).stdout
    page = re.search(r"Page size:\s*([.\d]+) x ([.\d]+) pts", info)
    if not page:
        return ["Could not read page size. Inspect manually."]
    w, h = [float(x) * 25.4 / 72 for x in page.groups()]
    target, limit = CONFIG[case][3:]
    print(f"PDF page measures {w:.3f} by {h:.3f} mm")
    problems = []
    if not re.search(r"Pages:\s*1\s", info):
        problems.append("Expected a single page for the figure")
    if abs(w - target) > 0.5:
        problems.append(f"Width is outside {target} +/- 0.5 mm")
    if limit and h > limit + 0.5:
        problems.append(f"Height exceeds {limit} mm")
    if which("pdfimages"):
        o = run(
            ["pdfimages", "-list", str(pdf.resolve())], capture_output=True, text=True, check=True
        ).stdout
        if len(o.strip().splitlines()) > 2:
            print(
                "Embedded images detected. Check that the scientific marks and all labels are vector."
            )
    return problems


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("case", type=int, choices=(1, 2, 3))
    parser.add_argument("outputs", type=Path)
    parser.add_argument("--pdf", type=Path, help="Specific final figure, for geometry checks")
    a = parser.parse_args()
    if MANIFEST.read_bytes() != manifest():
        raise SystemExit("Challenge seal mismatch")
    problems = []
    try:
        problems.extend(compare(a.case, a.outputs))
    except (ValueError, KeyError, FileNotFoundError, AttributeError) as e:
        problems.append(str(e))
    if a.pdf:
        problems.extend(pdf_size(a.case, a.pdf))
    for p in problems:
        print("FLAG:", p)
    if problems:
        raise SystemExit(1)
    print("Automated checks passed. Manual review remains required.")
