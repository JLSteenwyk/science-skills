"""End-to-end review checks with and without a baseline."""

import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf as pdf
from evidence import checks

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scientific-plotting/scripts"))
import compare_proofs as compare  # noqa: E402
import preflight  # noqa: E402
import reader_test  # noqa: E402


class ReviewTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.out = Path(scratch.name)
        self.before = self.out / "earlier.pdf"
        self.after = self.out / "later.pdf"

    def inspect(self, path, source):
        key = self.out / "key.json"
        key.write_text(json.dumps(checks(HERE)))
        args = argparse.Namespace(
            pdf=path,
            caption=source.with_suffix(".caption.txt"),
            alt=source.with_suffix(".alt.txt"),
            checks=key,
            panels="abc",
            journal="general",
            at_width_mm=178.0,
            min_ppi=None,
        )
        with pdf.open(path) as doc:
            return preflight.inspect(doc[0], args)

    def test_matched_panels_and_every_record(self):
        for version in ["text", "illustrated"]:
            path = HERE / f"{version}.pdf"
            report = self.inspect(path, path)
            self.assertFalse(report["fixes"], report["fixes"])
            self.assertFalse(report["mark_visibility"]["flat_centers_mm"])

    def test_hidden_pair(self):
        source = HERE / "illustrated.pdf"
        with pdf.open(source) as doc:
            doc[0].draw_rect(
                pdf.Rect(87.5, 20.7, 97.5, 25.5) * (72 / 25.4), fill=(0.92,) * 3, color=None
            )
            doc.save(self.after)
        report = self.inspect(self.after, source)
        self.assertEqual(len(report["mark_visibility"]["flat_centers_mm"]), 2)
        self.assertEqual(len(report["fixes"]), 3)  # Two circle edges and the triangle.
        self.assertTrue(all("F02" in f for f in report["fixes"]))

    def proof(self, path, *, font=8, width=270, author="name", spot=False):
        with pdf.open() as doc:
            page = doc.new_page(width=width, height=118)
            page.insert_text((14, 20), "Title", fontsize=font)
            if spot:
                page.draw_circle((211, 80), 3, fill=(0.1, 0.2, 0.3))
            doc.set_metadata({"author": author})
            doc.save(path)

    def test_regional_and_type_changes(self):
        self.proof(self.before)
        self.proof(self.after, font=9, spot=True)
        diff, images, text = compare.summarize(self.before, self.after)
        self.assertTrue(diff["review_changes"])
        self.assertIn("Title", diff["unique_label_type_changes"])
        self.assertEqual(len(diff["changed_regions"]), 2)
        self.assertEqual(diff["changed_pixels"], sum(r["pixels"] for r in diff["changed_regions"]))
        self.assertIn("data:image/png", compare.review_html(diff, images, text))

    def test_geometry(self):
        self.proof(self.before)
        self.proof(self.after, width=250)
        diff, _, _ = compare.summarize(self.before, self.after)
        self.assertTrue(diff["page_size_changed"])
        self.assertIsNone(diff["changed_pixels"])
        with self.assertRaises(ValueError):
            reader_test.prepare(self.before, self.after, "Shared.", ["Read?"], self.out / "sheets")

    def test_text_only_and_metadata(self):
        self.proof(self.before)
        self.proof(self.after, author="other")
        self.before.with_suffix(".alt.txt").write_text("Median  +2")
        alt = self.after.with_suffix(".alt.txt")
        alt.write_text("Median\n+2")
        self.assertFalse(compare.summarize(self.before, self.after)[0]["review_changes"])
        alt.write_text("Median −2 <script>", encoding="utf-8")
        diff, images, text = compare.summarize(self.before, self.after)
        self.assertEqual(diff["changed_pixels"], 0)
        self.assertTrue(diff["review_changes"])
        self.assertNotIn("<script>", compare.review_html(diff, images, text))
        alt.unlink()
        self.assertEqual(
            compare.summarize(self.before, self.after)[0]["companion_text"][".alt.txt"], "removed"
        )

    def test_editable_companion(self):
        self.proof(self.before)
        self.proof(self.after)
        for f in [self.before, self.after]:
            f.with_suffix(".svg").write_text("<svg/>")
        self.assertFalse(compare.summarize(self.before, self.after)[0]["review_changes"])
        self.after.with_suffix(".svg").write_text("<svg><title>Updated</title></svg>")
        diff, _, _ = compare.summarize(self.before, self.after)
        self.assertTrue(diff["review_changes"])
        self.assertEqual(diff["companion_svg_bytes"], "changed")

    def test_reader_sheets(self):
        self.proof(self.before, author="private_author")
        self.proof(self.after, spot=True)
        out = self.out / "sheets"
        args = self.before, self.after, "Shared <caption>.", ["Which mark?"], out
        reader_test.prepare(*args)
        self.assertEqual(len(list(out.glob("*.html"))), 2)
        for sheet in out.glob("*.html"):
            data = sheet.read_text(encoding="utf-8")
            self.assertNotIn("private_author", data)
            self.assertNotIn("earlier.pdf", data)
            self.assertIn("Shared &lt;caption&gt;.", data)
        self.assertIn("earlier.pdf", (out / "key.txt").read_text())
        with self.assertRaises(FileExistsError):
            reader_test.prepare(*args)
        with self.assertRaises(ValueError):
            reader_test.prepare(self.before, self.before, "Same", ["Read?"], self.out / "same")


if __name__ == "__main__":
    unittest.main()
