"""Try to break the interpretations, without changing the original study files."""

import csv
import shutil
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import acoustic
import shore
import thermal

INPUT = Path(__file__).resolve().parents[1]


class RevisionTests(unittest.TestCase):
    def setUp(self):
        case = tempfile.TemporaryDirectory()
        self.addCleanup(case.cleanup)
        self.root = Path(case.name)

    def change(self, file, edit):
        with file.open(newline="", encoding="utf-8") as f:
            source = list(csv.DictReader(f))
        changed = self.root / file.name
        with changed.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, list(source[0]))
            writer.writeheader()
            for row in reversed(source):
                edit(row)
                writer.writerow(row)
        return changed

    def texts(self, required, excluded=()):
        files = list(self.root.glob("*.txt"))
        self.assertEqual(len(files), 2)
        for file in files:
            text = file.read_text(encoding="utf-8")
            for phrase in required:
                self.assertIn(phrase, text, file.name)
            for phrase in excluded:
                self.assertNotIn(phrase, text, file.name)

    def test_three_decibels_is_inclusive_for_means_and_strict_for_intervals(self):
        source = INPUT / "challenge1/sweeps.csv"
        clean, _ = acoustic.analyze(source)
        shuffled, _ = acoustic.analyze(self.change(source, lambda _: None))
        self.assertEqual([a.hz for a in clean], [a.hz for a in shuffled])
        for a, b in zip(clean, shuffled, strict=True):
            self.assertAlmostEqual(a.mean, b.mean, places=10)
        # Deliberately place an endpoint exactly on the rule.
        acoustic.describe(
            self.root,
            [
                replace(clean[0], mean=3.0, low=2.0, high=4.0),
                replace(clean[1], mean=4.0, low=3.0, high=5.0),
                replace(clean[2], mean=4.5, low=3.001, high=5.999),
            ],
        )
        self.texts(["125, 250, 500", "above target (Hz) include 500."])

    def test_temperature_ranking_can_reverse(self):
        source = INPUT / "challenge2"

        def exchange(row):
            row["T2_degC"], row["T5_degC"] = row["T5_degC"], row["T2_degC"]

        self.change(source / "logger.csv", exchange)
        shutil.copyfile(source / "switches.csv", self.root / "switches.csv")
        seconds, data = thermal.analyse(self.root)
        thermal.write_results(self.root, data, seconds)
        self.texts(
            [
                "increased with depth",
                "earlier at greater depths",
                "T5 (5.00 °C at 483 s)",
                "T2 (15.30 °C at 178 s)",
            ],
            ["later at greater depths", "decreased with depth"],
        )
        data[1] = replace(data[1], peak=data[0].peak)
        thermal.write_results(self.root, data, seconds)
        self.texts(["did not follow a strictly monotonic pattern"], ["increased with depth"])

    def test_class_names_can_change(self):
        def swap(row):
            for k in ("reference", "mapped"):
                row[k] = {"Mud": "Sand", "Sand": "Mud"}.get(row[k], row[k])

        changed = self.change(INPUT / "challenge3/point_tallies.csv", swap)
        shore.write_outputs(shore.pool(changed), self.root)
        self.texts(
            ["Gravel (82.6%) and mud (92.5%) met", "Sand (77.3%) and bedrock (54.5%) fell"],
            ["sand and gravel reached"],
        )

    def test_none_one_or_all_classes(self):
        for count in (0, 1, 4):
            values = {}
            for i, ref in enumerate(shore.REF):
                for out in shore.OUT:
                    hits = 8 if i < count else 7
                    n = hits if ref == out else (10 - hits if out == "No call" else 0)
                    values[ref, out] = (n, 10, 10 * n)
            shore.write_outputs(values, self.root)
            if count == 0:
                self.texts(["No class met"])
            elif count == 1:
                self.texts(["Sand (80.0%) met"])
            else:
                self.texts(["bedrock (80.0%) met"], ["fell below"])


if __name__ == "__main__":
    unittest.main()
