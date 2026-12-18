"""Read the native R distribution marks from actual PDFs, including Cairo curves."""

import argparse
import csv
import itertools
import math
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf

S = Path(__file__).resolve().parents[3] / "scientific-plotting"
sys.path.insert(0, str(S / "scripts"))
import preflight


def center_and_diameter(mark):
    """Measure cubic arcs on the curve. Control points can lie outside the circle."""
    if (
        mark["type"] != "f"
        or len(mark["items"]) not in (2, 4)
        or not all(item[0] == "c" for item in mark["items"])
    ):
        return None
    coords = []
    for _, start, c1, c2, end in mark["items"]:
        for step in range(9):
            t = step / 8
            coords.append(
                tuple(
                    a * (1 - t) ** 3 + 3 * b * t * (1 - t) ** 2 + 3 * c * t * t * (1 - t) + d * t**3
                    for a, b, c, d in zip(start, c1, c2, end, strict=True)
                )
            )
    xs, ys = zip(*coords, strict=True)
    dx, dy = max(xs) - min(xs), max(ys) - min(ys)
    if abs(dx - dy) > 0.08 or dx < 1:
        return None
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2), max(dx, dy)


@unittest.skipUnless(shutil.which("Rscript"), "Requires R, ggplot2 and ggpubfigs")
class Native(unittest.TestCase):
    def check(self, journal, mm, case):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            args = ["Rscript", str(S / "templates/plot_template.R"), "--journal", journal]
            if case != "demo":
                rng = random.Random(80)
                with (root / "test.csv").open("w", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["group", "id", "value"])
                    for k, mean in enumerate([10, 13, 8]):
                        for j in range(100):
                            value = mean if case == "ties" else rng.gauss(mean, 2)
                            writer.writerow([f"G{k + 1}", f"{j:03}", value])
                args += ["--data", "test.csv"]
            subprocess.run(args, cwd=root, check=True, stdout=subprocess.PIPE)
            f = root / "figure.pdf"
            with pymupdf.open(f) as doc:
                page = doc[0]
                self.assertLessEqual(abs(page.rect.width - mm * 72 / 25.4), 0.501)
                cli = argparse.Namespace(
                    pdf=f,
                    journal=journal,
                    panels="",
                    at_width_mm=mm,
                    caption=None,
                    alt=None,
                    min_ppi=None,
                    checks=None,
                )
                proof = preflight.inspect(page, cli)
                self.assertFalse(proof["fixes"])
                if case == "ties":
                    self.assertEqual(page.get_text().count("×100"), 3)
                    return
                marks = [d for obj in page.get_cdrawings() if (d := center_and_diameter(obj))]
                self.assertEqual(len(marks), 300 if case == "dense" else 60)
                if journal.startswith("science"):
                    self.assertGreaterEqual(min(d for p, d in marks) * proof["scale"], 6)
                self.assertTrue(
                    all(
                        math.dist(a, b) > (u + v) / 2
                        for (a, u), (b, v) in itertools.combinations(marks, 2)
                    )
                )

    def test_pdf(self):
        for journal, mm in [
            ("general", 89),
            ("nature", 89),
            ("cell", 85),
            ("science", 121),
            ("science-art", 90),
        ]:
            with self.subTest(journal=journal):
                self.check(journal, mm, "demo")
        for case in ("ties", "dense"):
            with self.subTest(case=case):
                self.check("nature", 89, case)


if __name__ == "__main__":
    unittest.main()
