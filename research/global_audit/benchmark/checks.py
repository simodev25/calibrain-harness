"""Deterministic causal, execution and risk invariants independent of strategy scores."""
import unittest
import io
from unittest.mock import patch
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from tempfile import TemporaryDirectory
from pathlib import Path
from acquire import PAIRS
import ticks
from ledger import fills, offers, portfolio, rollover
from market import features
from risk import boot, block_indices, holm


class Checks(unittest.TestCase):
    def setUp(self):
        ix = pd.date_range('2024-01-01', periods=72, freq='h', tz='UTC')
        m = 1.10 + np.arange(len(ix))*.001
        self.d = pd.DataFrame(dict(history=True, quote=True, oA=m+.0001, oB=m-.0001,
                                   cm=m+.0002, om=m, cs=.0002/m, at=ix), index=ix)
        self.slot = ix[32]   # Tue 08 UTC

    def test_last_three_h4_closes_not_same_bar(self):
        books = {p:self.d.copy() for p in PAIRS}
        x = features(books, 4)['EURUSD'].loc[self.slot]
        expected = np.log(self.d.cm.iloc[31]/self.d.om.iloc[20])
        self.assertAlmostEqual(x.m, expected)
        for d in books.values():
            d.loc[self.slot:, ['cm','om','cs']] *= .2
            d.loc[self.slot:, 'history'] = False
        np.testing.assert_equal(x.to_numpy(), features(books,4)['EURUSD'].loc[self.slot].to_numpy())
        books['EURUSD'].iloc[25, books['EURUSD'].columns.get_loc('history')] = False
        self.assertTrue(np.isnan(features(books,4)['EURUSD'].loc[self.slot,'m']))

    def test_quote_sides_fees_and_missing_exit(self):
        d, t = self.d.copy(), self.slot
        d['om'] = 1.; d['oA'] = 1.0001; d['oB'] = .9999
        d.loc[t, 'history'] = False   # future close quality must not remove an entry
        d.loc[t + pd.Timedelta(hours=1), 'quote'] = False
        ix = pd.DatetimeIndex([t])
        q = offers(d, ix, 1, 'base')
        self.assertTrue(q.late.iat[0])
        self.assertEqual(q.exit.iat[0], t+pd.Timedelta(hours=2))
        for sign in (-1,1):
            tr = fills(q, pd.Series([sign],index=ix), 'EURUSD','base')
            self.assertAlmostEqual(tr.net.iat[0], -.00029)  # 2 pip spread + .2 pip slip + .7 bp fee
            daily, ledger = portfolio(tr, {'EURUSD':d}, pd.bdate_range(t.normalize(),periods=2))
            np.testing.assert_allclose(daily,[-.00029/3,0.])

    def test_gap_marks_daily_before_realization(self):
        d, t = self.d.copy(), self.slot
        d.loc[(d.index>t)&(d.index<t+pd.Timedelta(hours=24)), 'quote'] = False
        d['history'] = d.quote
        ix = pd.DatetimeIndex([t])
        q = offers(d, ix, 4,'base')
        tr = fills(q, pd.Series([1],index=ix),'EURUSD','base')
        self.assertEqual(tr['roll'].iat[0],1)
        r, _ = portfolio(tr, {'EURUSD':d}, pd.bdate_range(t.normalize(),periods=2))
        exp = ((d.at[t,'cm']-tr.en_fill.iat[0])/d.at[t,'om']-tr.en_fee.iat[0]-.03/365)/3
        self.assertAlmostEqual(r.iat[0], exp)
        self.assertAlmostEqual((1+r).prod()-1, tr.net.iat[0]/3)
        self.assertEqual(rollover(pd.Timestamp('2024-07-03 20:00Z'),pd.Timestamp('2024-07-03 21:00Z')),3)

    def test_same_quote_reversal_has_two_spreads(self):
        ix = pd.DatetimeIndex([self.slot]); q = offers(self.d,ix,4,'base')
        for s in [-1,1]:
            base = fills(q,pd.Series([s],index=ix),'EURUSD','base').iloc[0]
            stress = fills(q,pd.Series([s],index=ix),'EURUSD','stress').iloc[0]
            self.assertLess(stress.net,base.net)
            self.assertLess(base.net,base.gross)
        a,b = (fills(q,pd.Series([s],index=ix),'EURUSD','mid').gross.iat[0] for s in [-1,1])
        self.assertAlmostEqual(a,-b)

    def test_risk_with_deterministic_loss(self):
        x = np.full(24,-.001)
        b = boot(x,block_indices(24,24),block_indices(24,252))
        self.assertEqual(b['ruin_prob'],1)
        self.assertAlmostEqual(b['dd_mc_p95'],1-.999**252)
        self.assertEqual(b['p_one'],1)
        p = np.array([.1]*10+[.002,.001]); adj=holm(p)
        self.assertAlmostEqual(adj[-1],.012); self.assertAlmostEqual(adj[-2],.022)

    def test_tick_units_resorting_and_synchronous_execution(self):
        time=pd.to_datetime(['2024-01-02 08:01:00','2024-01-02 08:00:00.123',
                             '2024-01-02 08:02:00','2024-01-02 09:00:00.045'],format='mixed')
        table=pa.table({'timestamp':time,'bid':[1.1,1.,1.5,.98],'ask':[1.12,1.03,1.4,1.01]})
        stream=io.BytesIO(); pq.write_table(table,stream); binary=stream.getvalue()
        with TemporaryDirectory(dir=ticks.ROOT) as temp, patch.object(ticks,'ROOT',Path(temp)), patch.object(ticks,'fetch',return_value=binary):
            row=dict(url='unit://fixture',bytes=len(binary),sha256=ticks.sha(binary),local='quotes/mock.csv.gz',month='2024_01')
            meta=ticks.reduce(row); h=pd.read_csv(Path(temp)/row['local'])
            self.assertEqual(meta['invalid_quote'],1); self.assertEqual(meta['reversals'],1)
            self.assertEqual(h.n_ticks.tolist(),[2,1]); self.assertEqual(h.oA.tolist(),[1.03,1.01])
            self.assertEqual(h.cB.tolist(),[1.1,.98]); self.assertEqual(h.first_us[0]%1_000_000,123000)


if __name__ == '__main__':
    unittest.main()
