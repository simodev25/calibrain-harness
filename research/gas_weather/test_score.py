"""Hand-derived checks for the X22 join math. Values computed by hand, not by the code under test."""
import unittest
from datetime import date, timedelta
import score

D = date.fromisoformat


class Weather(unittest.TestCase):
    def test_hdd_nonnegative_and_base_18_3(self):
        self.assertAlmostEqual(score.hdd(18.3), 0.0)
        self.assertAlmostEqual(score.hdd(20.0), 0.0)
        self.assertAlmostEqual(score.hdd(-1.7), 20.0)   # 18.3 - (-1.7)
        self.assertAlmostEqual(score.hdd(10.3), 8.0)

    def test_gwhdd_weights_and_daily_mean(self):
        # 2 points, weights 0.75 / 0.25. Point A: 4 synoptic temps mean 10 C -> HDD 8.3
        # Point B: 4 temps mean 20 C -> HDD 0. GWHDD = 0.75*8.3 + 0.25*0 = 6.225
        w = {(25.0, -100.0): 0.75, (50.0, -70.0): 0.25}
        temps = {
            (25.0, -100.0): [8.0, 10.0, 12.0, 10.0],
            (50.0, -70.0): [18.0, 20.0, 22.0, 20.0],
        }
        self.assertAlmostEqual(score.gwhdd(w, temps), 6.225, places=9)

    def test_gwhdd_is_linear_in_weights_not_in_temp(self):
        w = {(25.0, -100.0): 1.0}
        # mean 10.1 -> 8.2 ; doubling weights must double GWHDD
        self.assertAlmostEqual(score.gwhdd(w, {(25.0, -100.0): [9.0, 10.0, 11.0, 10.4]}), 8.2, places=9)
        w2 = {(25.0, -100.0): 2.0}
        self.assertAlmostEqual(score.gwhdd(w2, {(25.0, -100.0): [9.0, 10.0, 11.0, 10.4]}), 16.4, places=9)


class Signal(unittest.TestCase):
    def test_revision_is_same_window_difference(self):
        series = {D('2023-01-05'): 100.0, D('2023-01-04'): 90.0, D('2023-01-03'): 95.0}
        self.assertAlmostEqual(score.revision(series, D('2023-01-05')), 10.0)  # 100-90
        with self.assertRaises(KeyError):
            score.revision(series, D('2023-01-03'))  # no previous cycle

    def test_threshold_is_quantile_of_abs_revision_training_only(self):
        # |delta| = 1,2,3,4,5 -> 0.8 quantile (inclusive linear) = 4.2
        revs = {D('2020-12-01')+timedelta(days=i): v for i, v in enumerate([1.0, -2.0, 3.0, -4.0, 5.0])}
        self.assertAlmostEqual(score.abs_threshold(revs, 0.8), 4.2, places=9)

    def test_side_uses_strict_bands(self):
        q = 4.0
        self.assertEqual(score.side(4.0001, q), 1)
        self.assertEqual(score.side(-4.0001, q), -1)
        self.assertEqual(score.side(4.0, q), 0)     # equality is not an event
        self.assertEqual(score.side(0.0, q), 0)


class Execution(unittest.TestCase):
    def test_net_bp_long_short_pay_the_right_side(self):
        # long: buy ask 100.10, sell bid 101.10 ; mid at entry 100.00
        # (101.10 - 100.10)/100.00 *1e4 = 100.0 bp
        self.assertAlmostEqual(score.net_bp(1, 100.10, 101.10, (100.00)), 100.0, places=6)
        # short: sell bid 99.90, buy back ask 98.90 ; (99.90-98.90)/100 = +100 bp
        self.assertAlmostEqual(score.net_bp(-1, 99.90, 98.90, (100.00)), 100.0, places=6)

    def test_slippage_and_fee_reduce_both_sides(self):
        # Same fills on purpose: only the cost terms vary, so the drag is exactly 2*slip + fee.
        base = score.net_bp(1, 100.10, 101.10, 100.00)
        stressed = score.net_bp(1, 100.10, 101.10, 100.00, slip_bp=1.0, fee_bp=1.0)
        self.assertAlmostEqual(base - stressed, 3.0, places=4)


class Bootstrap(unittest.TestCase):
    def test_block_bootstrap_ci_brackets_constant_path(self):
        # all-positive constant series -> lower bound must be > 0
        days = [D('2023-01-02')+timedelta(days=i) for i in range(70)]
        vals = {d: 5.0 for d in days}
        lo, hi = score.block_ci(vals, seed=2145)
        self.assertGreater(lo, 0.0)
        self.assertAlmostEqual(lo, 5.0, places=9)
        self.assertAlmostEqual(hi, 5.0, places=9)


if __name__ == '__main__':
    unittest.main()
