import csv
import math
import unittest
from pathlib import Path

from simulate import load_inputs, simulate

HERE = Path(__file__).resolve().parent


class ModelTests(unittest.TestCase):
    def test_inputs(self):
        estimates, history = load_inputs(HERE.parent)
        self.assertEqual(len(estimates), 10)
        self.assertEqual(len(history), 8)
        self.assertEqual(sum(r[1] for r in history), 38.25)
        self.assertEqual(sum(r[2] for r in history), 22)
        self.assertEqual(sum(r[3] for r in history), 0)
        self.assertTrue(math.isclose(sum(sum(e) / 3 for e in estimates), 19.166666666666668))

    def test_constant(self):
        rows, summary = simulate([(2, 2, 2)], [1], 100, 42)
        self.assertEqual(summary, (2, 2, 2, 2, 2))
        self.assertEqual(rows[-1], (2, 100, 1, 1))

    def test_invalid_history(self):
        for hours in ([], [0, 0], [-1, 2], [float("nan"), 1]):
            with self.subTest(hours=hours), self.assertRaises(ValueError):
                simulate([(1, 2, 3)], hours, 10)

    def test_distribution(self):
        with (HERE / "distribution.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        for scenario in ("complete_weeks", "include_partial_week"):
            subset = [r for r in rows if r["scenario"] == scenario]
            self.assertEqual(sum(int(r["count"]) for r in subset), 100000)
            cdf = [float(r["cumulative_probability"]) for r in subset]
            self.assertEqual(cdf, sorted(cdf))
            self.assertEqual(cdf[-1], 1)
            self.assertEqual(next(int(r["weeks"]) for r in subset if float(r["cumulative_probability"]) >= .8), 6)


if __name__ == "__main__":
    unittest.main()
