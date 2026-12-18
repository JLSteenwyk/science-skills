"""Exercise source checks, adaptive layouts, proof bundles and the manuscript audit."""

import copy
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scientific-plotting/scripts"))
import compose
import figures as fg
import paper


class Atlas(unittest.TestCase):
    def setUp(self):
        f = tempfile.TemporaryDirectory()
        self.addCleanup(f.cleanup)
        self.root = Path(f.name)
        self.addCleanup(fg.plt.close, "all")

    def data(self, family, edit):
        with (fg.INPUT / f"{family}.csv").open() as f:
            rows = list(csv.DictReader(f))
        edit(rows)
        filename = self.root / f"{family}.csv"
        fg.save_rows(filename, rows)
        return {"data": filename, "settings": fg.sample(family)}

    def test_joins_and_structure(self):
        cases = [
            ("paired", lambda v: v.append(v[0]), "Duplicate"),
            ("time", lambda v: v[0].update(time="2.00"), "Repeated time"),
            ("time", lambda v: v[2].update(value="nan"), "finite"),
            ("mechanism", lambda v: v[2].update(prediction_a=0), "Conflicting predictions"),
            ("quartet", lambda v: v[0].update(split="II|KL"), "taxon"),
            ("quartet", lambda v: v[0].update(sites=34.1), "integer"),
            ("traits", lambda v: v[2].update(parent="typo"), "Missing parent"),
            ("traits", lambda v: v[8].update(features="0122"), "feature"),
            ("genome", lambda v: v[1].update(start=1300, end=1500), "window"),
            ("genome", lambda v: v[2].update(role="first"), "same role"),
            ("genome", lambda v: v[14].update(strand="-"), "unstranded"),
        ]
        for family, edit, message in cases:
            with self.subTest(family=family, message=message):
                new = self.root / "unwritten"
                with self.assertRaisesRegex(ValueError, message):
                    fg.render(new, family, **self.data(family, edit))
                self.assertFalse(new.exists())

    def test_protecting_originals_and_simulation_status(self):
        with self.assertRaisesRegex(ValueError, "already exists"):
            fg.render(self.root, "traits")
        with self.assertRaisesRegex(ValueError, "simulated"):
            fg.build("traits", {"simulated": False})
        with self.assertRaisesRegex(ValueError, "Unknown options"):
            fg.build("traits", {"options": {"featuresX": []}})
        cfg = self.root / "duplicate.json"
        cfg.write_text('{"unit":"mm","unit":"cm"}')
        with self.assertRaisesRegex(ValueError, "Repeated"):
            fg.json_file(cfg)

    def test_ambiguous_and_mapped_input(self):
        source = self.root / "records.tsv"
        source.write_text("subject\tclass\tval\n0001\tfirst\t1\n0002\tfirst\t3\n", encoding="utf-8")
        settings = {"columns": {"id": "subject", "group": "class", "value": "val"}}
        p, rows, _cap, _alt, _, spec = fg.build("distribution", settings, data=source, width=89)
        self.assertEqual(rows[0]["id"], "0001")
        self.assertFalse(spec["simulated"])
        self.assertEqual(len(p.evidence), 2)
        source.write_text("id\tid\tgroup\tvalue\nA\tB\tC\t2\n")
        with self.assertRaisesRegex(ValueError, "Repeated column"):
            fg.build("distribution", data=source)

    def test_equal_unit_estimate_and_guardrail(self):
        cfg = fg.sample("paired")
        cfg["options"]["independent_units"] = False
        with self.assertRaisesRegex(ValueError, "independent units"):
            fg.build("paired", cfg)
        cfg["options"].update(interval="none")
        p, *_ = fg.build("paired", cfg)
        (est,) = [m for m in p.evidence if m["kind"] == "estimate"]
        self.assertAlmostEqual(est["value"], 59 / 21)
        self.assertIsNone(est["interval"])
        p2, *_ = fg.build("paired", fg.sample("paired"))
        p3, *_ = fg.build("paired", **self.data("paired", lambda v: v.reverse()))
        self.assertEqual(p2.evidence, p3.evidence)

    def test_schedule_with_lost_visit(self):
        cfg = fg.sample("time")
        cfg["options"]["schedule"] = [0, 2, 4, 5, 7, 9, 10, 12]
        p, _, _, _, assets, _ = fg.build("time", cfg, width=183)
        self.assertEqual(sum(1 for m in p.evidence if m["time"] == 9 and m["value"] is None), 5)
        self.assertEqual(len(assets["tables"]["gaps"]), 5)
        self.assertEqual(assets["tables"]["times"][5]["n"], 0)
        cfg["options"]["schedule"] = [0, 2, 7, 12]
        with self.assertRaisesRegex(ValueError, "distinct times"):
            fg.build("time", cfg, width=183)

    def test_calibration(self):
        for key, val, message in [
            ("pixel_size", [0, 1], "positive"),
            ("bar", [0, 25], "positive"),
            ("detail", [300, 300, 490, 500], "outside"),
            ("detail", [0, -1, 2500, 1300], "proper crop"),
            ("roi_side_px", 4, "odd"),
        ]:
            cfg = fg.sample("spatial")
            cfg["options"][key] = val
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, message):
                fg.build("spatial", cfg)
        cfg = fg.sample("spatial")
        cfg["options"]["pixel_size"] = [0.16, 0.10]
        report = fg.render(self.root / "asymmetric", "spatial", cfg, width=89, journal="nature")
        self.assertFalse(report["fixes"])
        self.assertEqual(len(report["pixel_checks"]), 4)
        cfg["options"]["image"] = "../outside.png"
        with self.assertRaisesRegex(ValueError, "relative image path"):
            fg.build("spatial", cfg, data=fg.INPUT / "spatial.csv")

    def test_separate_residue_scale(self):
        src = fg.INPUT / "protein.csv"
        settings = fg.sample("protein")
        for width in (89, 183):
            p, *_ = fg.build("genome", settings, data=src, width=width, journal="nature")
            intervals = [r for r in p.evidence if r["kind"] == "domain"]
            self.assertEqual(len(intervals), 5)
            self.assertTrue(all(r["unit"] == "aa" for r in intervals))
        settings["options"]["protein_lengths"]["Isoform X"] = 110
        with self.assertRaisesRegex(ValueError, "domain"):
            fg.build("genome", settings, data=src)

    def test_art_groups_and_landmarks(self):
        root = self.root / "art"
        fg.render(root, "library", journal="nature", width=183)
        nodes = ET.parse(root / "figure.svg")
        drawings = json.loads((root / "art.json").read_text())
        ids = {o.get("id") for o in nodes.iter()}
        self.assertTrue(all(d["svg_id"] in ids for d in drawings))
        self.assertGreaterEqual(len({d["component"] for d in drawings}), 12)
        for d in drawings:
            if d["component"] == "shoot":
                self.assertIn("base", d["landmarks_mm"])
                self.assertTrue(nodes.find(f".//*[@id='{d['svg_id']}']/*[@id]") is not None)

    def test_manuscript(self):
        src = self.root / "example"
        target = self.root / "proof"
        paper.start(src)
        recipe = src / "paper.json"
        self.assertEqual(paper.build(recipe, target), [])
        self.assertEqual(paper.audit(target, recipe), [])
        reg = fg.json_file(target / "paper-lock.json")["shared"]
        self.assertEqual(len(reg["measures/span"]["figures"]), 3)
        for filename in (
            src / "paired.csv",
            src / "style.json",
            target / "fig2-paired/figure.caption.txt",
            target / "fig3-time/figure.svg",
            target / "fig1-traits/manifest.json",
            target / "index.html",
        ):
            with self.subTest(file=filename.name):
                before = filename.read_bytes()
                filename.write_bytes(before + b"\n")
                with self.assertRaises(ValueError):
                    paper.audit(target, recipe)
                filename.write_bytes(before)
        self.assertEqual(paper.audit(target, recipe), [])
        style = fg.json_file(src / "style.json")
        style["measures"]["span"]["unit"] = "cm"
        with self.assertRaisesRegex(ValueError, "Unit conflict"):
            fg.build("paired", style=style)
        style["measures"]["span"].update(unit="mm", limits=[9, 15])
        with self.assertRaisesRegex(ValueError, "hide evidence"):
            fg.build("paired", style=style)
        obj = fg.json_file(target / "fig2-paired/manifest.json")
        for k in ("terms", "identities", "measures", "roles"):
            another = copy.deepcopy(obj)
            it = another["style"][k]
            key = next(iter(it))
            if k == "terms":
                it[key] = "different"
            elif k == "measures":
                it[key]["limits"][0] += 5
            else:
                it[key]["color"] = "#000000"
            with self.assertRaisesRegex(ValueError, "conflicts across"):
                paper.consistency({"a": obj, "b": another})

    def test_reader_material(self):
        root = self.root / "concepts"
        self.assertEqual(compose.compare(root, journal="nature", width=89, readers=True), [])
        sealed = root / "private-study"
        self.assertEqual(len(list(sealed.glob("*.html"))), 3)
        for page in sealed.glob("*.html"):
            html = page.read_text()
            self.assertNotIn("integrated.pdf", html)
            self.assertNotIn("SHA-256", html)
            self.assertNotIn("@WIDTH@", html)
        self.assertEqual(len({fg.sha(root / k / "figure.pdf") for k in fg.DESIGNS}), 3)
        self.assertEqual(len({fg.sha(root / k / "records.csv") for k in fg.DESIGNS}), 1)


if __name__ == "__main__":
    unittest.main()
