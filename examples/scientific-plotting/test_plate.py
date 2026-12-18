"""Read both gallery PDFs and confirm that selective edits break the expected checks."""

import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parents[1] / "scientific-plotting/templates/spores"
sys.path.insert(0, str(TEMPLATE))

import plate  # noqa: E402
from check_plate import read_plate  # noqa: E402


class PlateTests(unittest.TestCase):
    def test_same_source_for_r_and_python(self):
        for language in ["r", "python"]:
            with self.subTest(language=language):
                self.assertEqual(read_plate(HERE / f"spores_{language}.pdf"), 39)

    def test_independent_edits(self):
        data = plate.records(TEMPLATE / "simulated.csv")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.pdf"
            for edit, reason in [
                ("original", ""),
                ("bar", "Scaled dimensions"),
                ("ellipse", "Scaled dimensions disagree for G1 spore 3"),
                ("highlight", "highlight for G3 spore 2"),
                ("median", "median for P3"),
                ("inset", "Distorted enlargement"),
                ("ratio", "Wrong ratio for P4 spore 3"),
                ("missing", "missing width for P3 spore 4"),
            ]:
                with self.subTest(edit=edit):
                    fig = plate.plate(data)
                    ax = fig.axes[0]
                    marks = {m.get_gid(): m for m in [*ax.patches, *ax.texts] if m.get_gid()}
                    if edit == "bar":
                        (bar,) = [line for line in ax.lines if line.get_linewidth() == 2]
                        a, b = bar.get_xdata()
                        bar.set_xdata([a, b + 1])
                    if edit == "ellipse":
                        marks["shape-G1-3"].width *= 1.08
                    if edit == "highlight":
                        (ring,) = [
                            m for m in ax.patches if m.get_linewidth() == 1.5 and m.center[1] > 286
                        ]
                        x, y = ring.center
                        ring.center = (x - 12, y)
                    if edit == "median":
                        (label,) = [t for t in ax.texts if t.get_text() == "2.71"]
                        label.set_text("2.17")
                    if edit == "inset":
                        marks["enlargement"].height *= 1.05
                    if edit == "ratio":
                        dot = marks["ratio-P4-3"]
                        x, y = dot.center
                        dot.center = (x + 3, y)
                        marks["label-P4-3"].set_x(x + 3)
                    if edit == "missing":
                        marks["missing-P3-4"].set_text("10.5 × 0")
                    fig.savefig(path)
                    plate.plt.close(fig)
                    if reason:
                        with self.assertRaisesRegex(ValueError, reason):
                            read_plate(path)
                    else:
                        self.assertEqual(read_plate(path), 39)


if __name__ == "__main__":
    unittest.main()
