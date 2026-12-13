"""Join-level checks with hand-built fixtures (no files, no broker)."""
import unittest
from datetime import date
import score

D = date.fromisoformat


class Window(unittest.TestCase):
    def test_window_sums_days_and_points(self):
        # 2 points, 2 target days. weights .5/.5
        # pA day1 mean 10 -> hdd 8.3 ; day2 mean 20 -> 0
        # pB day1 mean 20 -> 0 ; day2 mean 8.3 -> hdd 10.0
        w = {(25.0, -100.0): 0.5, (40.0, -80.0): 0.5}
        temps = {
            (25.0, -100.0): {1: [9.0, 10.0, 11.0, 10.0], 2: [19.0, 20.0, 21.0, 20.0]},
            (40.0, -80.0): {1: [19.0, 20.0, 21.0, 20.0], 2: [8.0, 8.3, 8.3, 8.6]},
        }
        # day1: .5*8.3 + .5*0 = 4.15 ; day2: .5*0 + .5*10.0 = 5.0 ; total 9.15
        self.assertAlmostEqual(score.window_gwhdd(w, temps), 9.15, places=9)


class Legs(unittest.TestCase):
    def test_long_buys_ask_sells_bid(self):
        entry, exit_, mid = score.leg(1, 100.0, 100.2, 101.0, 101.2)
        self.assertEqual(entry, 100.2)
        self.assertEqual(exit_, 101.0)
        self.assertAlmostEqual(mid, 100.1)

    def test_short_sells_bid_buys_ask(self):
        entry, exit_, mid = score.leg(-1, 100.0, 100.2, 99.0, 99.2)
        self.assertEqual(entry, 100.0)
        self.assertEqual(exit_, 99.2)
        self.assertAlmostEqual(mid, 100.1)

    def test_net_uses_leg_fills(self):
        e, x, m = score.leg(1, 100.0, 100.2, 101.0, 101.2)
        # (101.0 - 100.2)/100.1 * 1e4 = 79.92007...
        self.assertAlmostEqual(score.net_bp(1, e, x, m), 79.9200799200, places=6)


if __name__ == '__main__':
    unittest.main()
