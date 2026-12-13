"""Audit the persisted results, not only the in-memory replay implementation."""
import numpy as np
import pandas as pd
from acquire import ROOT
from market import FOLDS, RULES
from run import OUT, PERIODS
from tables import make
from ticks import verify_snapshots


def main():
    records=verify_snapshots()
    t=pd.read_csv(OUT/'base_trades.csv.gz'); d=pd.read_csv(OUT/'daily.csv.gz')
    m=pd.read_csv(OUT/'metrics.csv'); b=pd.read_csv(OUT/'bootstrap.csv')
    f=pd.read_csv(OUT/'fits.csv'); v=pd.read_csv(OUT/'coverage.csv')
    keys=['period','scenario','tf','rule']
    if len(m)!=98 or m.duplicated(keys).any() or d.duplicated(keys+['day']).any():
        raise AssertionError('Panel incomplete or duplicated')
    if len(f)!=len(FOLDS)*6 or not (pd.to_datetime(f.train_last_slot,utc=True)<pd.to_datetime(f.test_start,utc=True)).all():
        raise AssertionError('Train crosses fold boundary')
    if len(b)!=24 or not ((b.p_holm>=b.p_one-1e-12)&(b.p_holm<=1)).all():
        raise AssertionError('Family correction')
    if not ((v.signals-v.unavailable-v.occupied)==v.filled).all():
        raise AssertionError('Unreconciled orders')
    t['entry']=pd.to_datetime(t.entry,utc=True,format='mixed'); t['exit']=pd.to_datetime(t.exit,utc=True,format='mixed')
    t['signal_utc']=pd.to_datetime(t.signal_utc,utc=True)
    if not ((t.signal_utc<=t.entry)&(t.entry<t.signal_utc+pd.Timedelta(hours=1))&
            (t.exit>=t.signal_utc+pd.to_timedelta(t.tf,unit='h'))).all():
        raise AssertionError('Trade clock or horizon mismatch')
    # Reconstruct both legs independently from quoted half-spreads, absolute slippage and fees.
    np.testing.assert_allclose(t.en_fill,t.en_mid+t.side*(t.en_sp/2+.00001),atol=1e-10,rtol=0)
    np.testing.assert_allclose(t.ex_fill,t.ex_mid-t.side*(t.ex_sp/2+.00001),atol=1e-10,rtol=0)
    expected=(t.side*(t.ex_fill-t.en_fill)-.000035*(t.en_fill+t.ex_fill))/t.en_mid-.03*t['roll']/365
    np.testing.assert_allclose(t.net,expected,rtol=1e-7,atol=1e-10)
    for key,r in d.groupby(keys):
        sel=m.set_index(keys).loc[key]; x=r.ret.to_numpy(); eq=np.r_[1.,np.cumprod(1+x)]
        np.testing.assert_allclose([x.mean()*1e4,eq[-1]-1,1-(eq/np.maximum.accumulate(eq)).min()],
                                   [sel.exp_day_bp,sel.total,sel.max_dd],atol=1e-10,rtol=1e-9)
        if key[1]=='base' and key[3]!='cash':
            s=t[(t.period==key[0])&(t.tf==key[2])&(t.rule==key[3])]
            assert len(s)==sel.n
            np.testing.assert_allclose(s.pnl_usd.sum(),sel.total,atol=1e-10)
            for _,tr in s.sort_values('entry').groupby('pair'):
                if (tr.entry<tr.exit.shift()).any():
                    raise AssertionError('Overlapping positions on one pair')
    if (OUT/'tables_fr.md').read_text()!=make():
        raise AssertionError('Summary is not current')
    report=ROOT.parents[2]/'BENCHMARK_RESULTS.md'
    if report.exists() and make().strip() not in report.read_text():
        raise AssertionError('Root report and numerical tables diverge')
    print(f'OK: {len(records)} monthly snapshots, {len(d):,} daily rows, {len(t):,} base trades, '
          f'{len(m)} risk records, {len(f)} train-only fits, {len(b)} adjusted tests')


if __name__=='__main__':
    main()
