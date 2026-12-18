"""Re-run seeded packing trials. Independently compute all pairwise clearances."""

import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(
    0, str(Path(__file__).resolve().parents[3] / "scientific-plotting/templates/plates")
)
import distribution as d
from canvas import PT, Style


class Densities(unittest.TestCase):
    def test_packing(self):
        for n in (20, 30, 50, 100):
            for seed in range(1, 201):
                with self.subTest(seed=seed, n=n):
                    rng = np.random.default_rng(seed)
                    values = [rng.normal(m, 2, n) for m in (10, 13, 8)]
                    groups = [list(enumerate(v)) for v in values]
                    rng_range = np.ptp(values)
                    dot = math.sqrt(13) / PT
                    h, plan, compressed = d.pack(
                        groups,
                        (
                            min(map(min, values)) - 0.075 * rng_range,
                            max(map(max, values)) + 0.075 * rng_range,
                        ),
                        73,
                        dot,
                        [10] * 3,
                    )
                    self.assertFalse(compressed)
                    self.assertLessEqual(sum(k[0] for k in plan), 73)
                    for v, (width, step, slots, items) in zip(values, plan):
                        self.assertLessEqual(step * (max(slots) + 1) + 8.7, width + 1e-6)
                        self.assertEqual(
                            {item[0][0]: item[1] for item in items}, dict(enumerate(v))
                        )
                        a, b = np.triu_indices(n, 1)
                        dx = np.subtract.outer(slots, slots)[a, b] * step
                        dy = np.subtract.outer(sorted(v), sorted(v))[a, b] * h / (rng_range * 1.15)
                        self.assertGreaterEqual(float(np.min(np.hypot(dx, dy))), dot + 0.59 / PT)

    def test_exact_ties(self):
        rows = d.demo()
        for r in rows:
            r["value"] = "1"
        p, _caption, _alt = d.render(Style("nature", 89), rows, {}, None)
        p.check()
        self.assertEqual([len(point["members"]) for point in p.evidence], [20] * 3)
        self.assertEqual({k for obj in p.evidence for k in obj["members"]}, {r["id"] for r in rows})


if __name__ == "__main__":
    unittest.main()
