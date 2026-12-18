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

    def test_independent_marks_labels_and_companions(self):
        self.text()
        self.page.draw_rect((30, 52, 48, 62), fill=(0, 68 / 255, 136 / 255))
        caption, alt, checks = [self.root / name for name in ("c.txt", "a.txt", "key.json")]
        caption.write_text("Of 12 records, 10 were eligible.\n", encoding="utf-8")
        alt.write_text("Mean change −2.5 mg.", encoding="utf-8")
        items = [
            {
                "id": "axis",
                "target": "pdf",
                "expect": "Mass (mg)",
                "box_mm": [3, 3, 25, 10],
                "count": 1,
            },
            {"id": "mark", "target": "mark", "expect": "#004488", "box_mm": [9, 17, 18, 23]},
            {
                "id": "missing",
                "target": "mark",
                "expect": "#004488",
                "box_mm": [19, 17, 31, 23],
                "count": 0,
            },
            {"id": "count", "target": "caption", "expect": "10 were eligible"},
            {"id": "sign", "target": "alt", "expect": "-2.5 mg"},
        ]
        checks.write_text(json.dumps(items))
        args = ("--checks", str(checks), "--caption", str(caption), "--alt", str(alt))
        self.assertEqual(len(self.run_check(0, *args)["evidence_checked"]), 5)
        # Changing page placement must not move regions within the source PDF.
        self.run_check(0, *args, "--at-width-mm", "178")
        alt.write_text("Mean change +2.5 mg.")
        caption.write_text("Of 12 records, 110 were eligible.")
        items[0]["box_mm"] = [35, 3, 55, 10]
        items[1]["expect"] = "#bb5566"
        items[2]["box_mm"] = [9, 17, 18, 23]
        checks.write_text(json.dumps(items))
        self.assertEqual(len(self.run_check(1, *args)["fixes"]), 5)

    def test_uncheckable_is_not_clean(self):
        self.text()
        key = self.root / "key.json"
        missing = {"id": "a", "target": "alt", "expect": "1"}
        for case in [
            [],
            [missing],
            [missing, missing],
            [{"id": "x", "target": "mark", "expect": "contrast", "box_mm": [0, 0, 100, 100]}],
            [{"id": "x", "target": "mark", "expect": "#bb5566"}],
            [{"id": "x", "target": "pdf", "expect": "1", "box_mm": [0, 0, float("nan"), 1]}],
        ]:
            with self.subTest(case=case):
                key.write_text(json.dumps(case))
                self.run_check(2, "--checks", str(key))

    def test_covered_minus_survives_extraction(self):
        self.page.insert_text((23, 25), "−2.4", fontsize=10, fontname="basis")
        key = self.root / "signed.json"
        key.write_text(json.dumps([{"id": "effect", "target": "pdf", "expect": "-2.4"}]))
        self.run_check(0, "--checks", str(key))
        self.file.unlink()
        glyph = self.page.get_text("rawdict")["blocks"][0]["lines"][0]["spans"][0]["chars"][0]
        box = pdf.Rect(glyph["bbox"])
        self.page.draw_rect(box + (-0.2, -0.2, 0.2, 0.2), color=None, fill=(1, 1, 1))
        self.assertIn("−2.4", self.page.get_text())
        self.assertIn("effect", self.run_check(1, "--checks", str(key))["fixes"][0])

    def test_rotation_uses_the_displayed_page(self):
        self.text()
        self.page.draw_rect((30, 52, 48, 62), fill=(0, 68 / 255, 136 / 255))
        self.page.set_rotation(90)
        key = self.root / "rotated.json"
        key.write_text(
            json.dumps(
                [
                    {"id": "color", "target": "mark", "expect": "#004488", "box_mm": [19, 10, 25, 18]},
                    {"id": "unit", "target": "pdf", "expect": "Mass (mg)", "box_mm": [32, 4, 40, 27]},
                ]
            )
        )
        self.run_check(0, "--checks", str(key))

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
