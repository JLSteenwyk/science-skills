"""Exercise preflight on actual PDF files, including deliberately damaged figures."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf as pdf
from matplotlib import font_manager
from matplotlib.figure import Figure

SKILL = Path(__file__).resolve().parents[3] / "scientific-plotting"
CHECK = SKILL / "scripts" / "preflight.py"


class PreflightTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "figure.pdf"
        self.doc = pdf.open()
        self.addCleanup(self.doc.close)
        self.page = self.doc.new_page(width=89 * 72 / 25.4, height=120)
        self.page.insert_font(fontname="basis", fontfile=str(font_manager.findfont("DejaVu Sans")))

    def run_check(self, status, *args):
        if not self.file.exists():
            self.doc.save(self.file)
        result = subprocess.run(
            [sys.executable, str(CHECK), str(self.file), *args], text=True, capture_output=True
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return json.loads(result.stdout) if status != 2 else None

    def text(self, size=7):
        self.page.insert_text((15, 22), "Mass (mg)", fontsize=size, fontname="basis")

    def test_reduction_scales_type_lines_and_increases_effective_ppi(self):
        self.text()
        self.page.draw_line((40, 60), (100, 60), width=0.6)
        image = pdf.Pixmap(pdf.csRGB, pdf.IRect(0, 0, 300, 150), False)
        image.clear_with(112)
        ref = self.page.insert_image((30, 30, 102, 66), pixmap=image)
        self.page.insert_image((120, 10, 156, 82), xref=ref, rotate=90)
        before = self.run_check(0, "--journal", "nature", "--out", str(self.root))
        self.assertEqual(before["raster_ppi"], [300, 300])
        self.assertEqual(before, json.loads((self.root / "report.json").read_text()))
        for key in ["color", "gray"]:
            self.assertGreater(pdf.Pixmap(str(self.root / f"{key}.png")).width, 600)
        after = self.run_check(1, "--at-width-mm", "44.5")
        self.assertEqual(after["body_pt"], [3.5, 3.5])
        self.assertEqual(after["min_stroke_pt"], 0.3)
        self.assertEqual(after["raster_ppi"], [600, 600])
        self.run_check(1, "--min-ppi", "600")
        enlarged = self.run_check(1, "--at-width-mm", "178")
        self.assertEqual(enlarged["raster_ppi"], [150, 150])

    def test_panel_label_and_legend(self):
        self.text()
        bold = font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold"))
        self.page.insert_text((3, 12), "a", fontname="tag", fontfile=str(bold), fontsize=8)
        args = ("--journal", "nature", "--panels", "a")
        self.assertEqual(self.run_check(0, *args)["panel_pt"], {"a": 8})
        self.run_check(1, "--journal", "nature", "--panels", "ab")
        caption = self.root / "legend.txt"
        caption.write_text("word " * 300)
        self.assertEqual(self.run_check(1, *args, "--caption", str(caption))["caption_words"], 300)

    def test_single_panel_nature_type(self):
        self.text(size=10)
        self.run_check(0)
        self.run_check(1, "--journal", "nature")

    def test_overprint_requests_review(self):
        self.text()
        normal = self.run_check(0)
        self.file.unlink()
        self.page.insert_text((16, 23), "Time (s)", fontsize=7, fontname="basis")
        self.assertGreater(len(self.run_check(0)["review"]), len(normal["review"]))

    def test_thin_rule_at_science_width(self):
        self.text()
        self.page.draw_line((60, 60), (100, 60), width=0.3)
        self.run_check(0)
        self.run_check(1, "--journal", "science-art", "--at-width-mm", "90")

    def test_hidden_or_off_page_letters(self):
        self.text()
        self.page.insert_text((4, 15), "a", fontname="basis", fontsize=8, render_mode=3)
        self.assertEqual(self.run_check(1, "--panels", "a")["panel_pt"], {})

    def test_clipped_text(self):
        self.page.insert_text((-5, 15), "Clipped", fontname="basis", fontsize=8)
        self.run_check(1)

    def test_unembedded_text(self):
        self.page.insert_text((10, 20), "System font", fontname="helv", fontsize=9)
        self.run_check(1)

    def test_visible_type3(self):
        import matplotlib

        with matplotlib.rc_context({"pdf.fonttype": 3}):
            fig = Figure(figsize=(2, 1))
            fig.text(0.2, 0.5, "Type three", fontsize=10)
            fig.savefig(self.file)
        self.run_check(1)

    def test_blank_page_and_invalid_inputs(self):
        self.run_check(1)
        for value in ["nan", "inf", "0", "-5"]:
            self.run_check(2, "--at-width-mm", value)
        self.file.unlink()
        self.doc.new_page()
        self.run_check(2)
        self.file.write_bytes(b"not a PDF")
        self.run_check(2)


if __name__ == "__main__":
    unittest.main()
