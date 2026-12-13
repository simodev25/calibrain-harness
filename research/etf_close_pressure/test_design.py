"""Examples where look-ahead, inverse leverage or paying the wrong side change the answer."""
import unittest
from datetime import date, timedelta
import core

D = date.fromisoformat


class Design(unittest.TestCase):
    def test_exposure_uses_public_vintage_not_newest_quarter(self):
        rows = [('UPRO', D('2022-08-31'), D('2022-10-31'), 1e9),
                ('UPRO', D('2022-11-30'), D('2023-01-25'), 3e9),
                ('UPRO', D('2022-08-31'), D('2023-01-26'), 9e9)]
        self.assertEqual(core.latest(rows, 'UPRO', D('2023-01-25'))[2], 1e9)
        self.assertEqual(core.latest(rows, 'UPRO', D('2023-01-27'))[2], 3e9)
        self.assertIsNone(core.latest(rows, 'UPRO', D('2024-01-25')))

    def test_inverse_funds_also_buy_after_index_rise(self):
        self.assertEqual(core.demand({'UPRO': 1e9, 'SH': 2e9}, .01), 100_000_000)
        self.assertEqual(core.demand({'SPXU': 1e9}, -.01), -120_000_000)

    def test_denominator_is_last_twenty_full_sessions_never_current(self):
        days = [D('2022-01-01')+timedelta(days=i) for i in range(22)]
        volume = dict(zip(days, list(range(1,21))+[1e9, 0]))
        self.assertIsNone(core.lag_volume(days, volume)[days[19]])
        self.assertEqual(core.lag_volume(days, volume)[days[20]], 10.5)
        volume.pop(days[4]); self.assertIsNone(core.lag_volume(days, volume)[days[20]])

    def test_spread_paid_by_both_sides_and_stress_charged(self):
        p = (99., 101., 99., 101.)
        for s in (-1, 1):
            self.assertEqual(core.net_bp(s,p,0,0), -200)
            self.assertAlmostEqual(core.net_bp(s,p,1,1), -203)
        self.assertAlmostEqual(core.net_bp(1, (99.,101.,102.,104.), 0,0), 100)
        self.assertAlmostEqual(core.net_bp(-1,(99.,101.,102.,104.), 0,0), -500)

    def test_match_excludes_other_sign_and_reuse(self):
        def z(d,r,f): return dict(date=d,r=r,etf=f,rv=.012,v=5e9)
        rows=[z('2023-01-03',.01,True),z('2023-01-04',-.01,False),
              z('2023-01-05',.0101,False),z('2023-02-01',.0102,True),z('2023-09-01',.01,False)]
        self.assertEqual(core.match(rows),[(0,2)])

    def test_broker_clock_excludes_out_of_window_quotes_and_wrong_symbol(self):
        z=dict(symbol='US500.pro',en1_bid='100',en1_ask='101',en1_utc='2024-03-12T19:45:01.250+00:00',en1_status='ok',en1_age_ms='250')
        self.assertEqual(core.boundary(z,D('2024-03-12'),'en1'),(100,101))
        for modified in ({'symbol':'US100.pro'},{'en1_status':'no_tick_in_window'},
                         {'en1_utc':'2024-03-12T20:45:01.250Z'},{'en1_age_ms':'10250'}):
            self.assertIsNone(core.boundary(z|modified,D('2024-03-12'),'en1'))


if __name__ == '__main__': unittest.main()
