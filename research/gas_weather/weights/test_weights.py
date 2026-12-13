"""Frozen invariants of the X22 CONUS weight file. Reads the checked-in CSV, not the builder."""
import csv
import math
import unittest
from pathlib import Path

CSV = Path(__file__).resolve().parent / "conus_weights.csv"
GRID_LAT = {f"{25.0 + 2.5 * i:.1f}" for i in range(11)}
GRID_LON = {f"{-125.0 + 2.5 * i:.1f}" for i in range(25)}


class Weights(unittest.TestCase):
    def setUp(self):
        self.rows = list(csv.DictReader(CSV.open()))

    def test_grid_is_exactly_the_275_weather_points(self):
        self.assertEqual(len(self.rows), 275)                       # 11 x 25
        self.assertEqual({r["lat"] for r in self.rows}, GRID_LAT)   # 25.0 .. 50.0
        self.assertEqual({r["lon"] for r in self.rows}, GRID_LON)   # -125.0 .. -65.0
        self.assertEqual(len({(r["lat"], r["lon"]) for r in self.rows}), 275)

    def test_weights_are_positive_and_sum_to_one(self):
        weights = [float(r["weight_gas"]) for r in self.rows]
        self.assertTrue(all(w > 0 for w in weights))
        self.assertAlmostEqual(math.fsum(weights), 1.0, places=9)

    def test_every_point_maps_to_a_conus_state(self):
        self.assertTrue(all(len(r["state"]) == 2 for r in self.rows))


if __name__ == "__main__":
    unittest.main()
