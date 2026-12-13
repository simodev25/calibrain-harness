"""Decode verified BI5 files and construct historical features strictly before the decision."""
import numpy as np
import pandas as pd
from acquire import PAIRS, ROOT
from ticks import verify_snapshots

HOUR = pd.Timedelta(hours=1)
RULES = ('long', 'momentum', 'inverse', 'cost_gate', 'session', 'relative_fade')
FOLDS = [(pd.Timestamp(y, m, 1, tz='UTC'), pd.Timestamp(y + int(m == 7), 7 if m == 1 else 1, 1, tz='UTC'))
         for y in range(2021, 2024) for m in (1, 7)] + [
         (pd.Timestamp('2024-01-01', tz='UTC'), pd.Timestamp('2026-01-01', tz='UTC'))]


def load():
    manifest = verify_snapshots()
    chunks = {p: [] for p in PAIRS}
    for row in manifest:
        a = pd.read_csv(ROOT/row['local'],float_precision='round_trip')
        a.index = pd.to_datetime(a.hour_epoch*3600,unit='s',utc=True)
        a['at'] = pd.to_datetime(a.first_us,unit='us',utc=True)
        a['last_at'] = pd.to_datetime(a.last_us,unit='us',utc=True)
        if (len(a)!=row['hours'] or not a.index.is_monotonic_increasing or a.index.has_duplicates or
                not (a['at'].dt.floor('h')==a.index).all() or not (a.last_at.dt.floor('h')==a.index).all() or
                not (a['at']<=a.last_at).all() or (a.n_ticks<1).any()):
            raise ValueError(row['local'])
        chunks[row['pair']].append(a)
    times = pd.date_range('2020-04-01', '2026-01-01', freq='h', inclusive='left', tz='UTC')
    books, qc = {}, []
    for p in PAIRS:
        d = pd.concat(chunks[p]).reindex(times)
        present = d.notna().all(axis=1)
        active = d.n_ticks.ge(1)
        # Activity only detects existence of a first quote, never a volume threshold. Entry
        # validity MUST NOT use end-of-hour OHLC, spread-at-close, or the target exit.
        d['quote'] = active & (d.oA >= d.oB) & (d.oB > 0)
        ohlc = np.ones(len(d), dtype=bool)
        for c in 'AB':
            lo, hi, op, cl = [d[k+c] for k in 'lhoc']
            ohlc &= (lo > 0) & (lo <= op) & (lo <= cl) & (op <= hi) & (cl <= hi)
        d['history'] = d.quote & ohlc & (d.cA >= d.cB)
        d['om'] = (d.oA+d.oB)/2
        d['cm'] = (d.cA+d.cB)/2
        d['cs'] = (d.cA-d.cB)/d.cm
        for y in range(2020, 2026):
            take = d.index.year == y
            valid = take & d.quote
            sp = (d.oA[valid]-d.oB[valid])*10000
            qc.append(dict(pair=p, year=y, calendar_hours=int(take.sum()), missing=int((take&~present).sum()),
                           no_activity=int((take&present&~active).sum()),
                           open_cross=int((take&active&(d.oA<d.oB)).sum()),
                           close_cross=int((take&active&(d.cA<d.cB)).sum()),
                           bad_ohlc=int((take&active&~ohlc).sum()), valid_open=int(valid.sum()),
                           valid_history=int((take&d.history).sum()), median_open_spread_pip=sp.median(),
                           p95_open_spread_pip=sp.quantile(.95)))
        books[p] = d
    return books, pd.DataFrame(qc)


def features(books, hours):
    fs = {}
    for p, d in books.items():
        ok = d.history.astype(int).rolling(3*hours, min_periods=3*hours).min().shift(1).eq(1)
        last = d.cm.shift(1)
        x = pd.DataFrame(dict(m=np.log(last/d.om.shift(3*hours)), a=np.abs(np.log(last/d.om.shift(hours))),
                              cost=d.cs.shift(1)+2*(.00001/last+.000035)), index=d.index)
        select = (d.index.dayofweek < 5) & d.index.hour.isin([8, 12])
        fs[p] = x.where(ok).loc[select].copy()
    for p, x in fs.items():
        a, b = [fs[q].m for q in PAIRS if q != p]
        x['r'] = x.m - (a+b)/2
    return fs


def signals(fs, hours):
    grouped, fits = {}, []
    for p, x in fs.items():
        parts = []
        for start, end in FOLDS:
            train = x[x.index < start]
            if train.index.max() >= start:
                raise AssertionError('Forward observation in train')
            m65, typical, r80 = train.m.abs().quantile(.65), train.a.median(), train.r.abs().quantile(.80)
            fits.append(dict(tf=hours, pair=p, test_start=start.date(), test_end_exclusive=end.date(),
                             train_start=train.index.min(), train_last_slot=train.index.max(),
                             n_m=train.m.count(), n_r=train.r.count(), m65=m65, median_amp=typical, r80=r80))
            z = x.loc[(x.index >= start) & (x.index < end)]
            s = np.sign(z.m).fillna(0).astype(int)
            gate = s.where((z.m.abs() >= m65) & (typical >= 3*z.cost), 0)
            parts.append(pd.DataFrame(dict(long=z.m.notna().astype(int), momentum=s, inverse=-s, cost_gate=gate,
                                           session=gate.where(z.index.hour == 8, 0), relative_fade=(
                                               -np.sign(z.r)).where(z.r.abs() >= r80, 0).astype(int)), index=z.index))
        grouped[p] = pd.concat(parts)
    return grouped, fits
