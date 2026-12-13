"""Quote-side fills, pair occupancy, commissions, roll and marked USD equity."""
import numpy as np
import pandas as pd
from market import HOUR

# Spread factor, absolute slippage per unit (USD), commission per USD, delay in hours.
ENV = {'mid': (0., 0., 0., 0), 'base': (1., .00001, .000035, 0),
       'stress': (2., .00003, .00007, 0), 'delay': (1., .00001, .000035, 1)}


def rollover(enter, leave):
    """Number of financing day-units for cuts in (entry, exit], 17:00 New York."""
    a, b = enter.tz_convert('America/New_York'), leave.tz_convert('America/New_York')
    cuts = pd.date_range(a.date(), b.date(), freq='B') + pd.Timedelta(hours=17)
    cuts = cuts.tz_localize('America/New_York')
    return sum((3 if t.dayofweek == 2 else 1) for t in cuts if a < t <= b)


def offers(d, slots, tf, scenario):
    _, _, _, delay = ENV[scenario]
    times = d.index[d.quote]
    enter = slots + delay*HOUR
    # Market order good for the first actual open of the indicated H1 bucket only.
    ok = times.get_indexer(enter) >= 0
    target = enter[ok] + tf*HOUR
    at = times.searchsorted(target)
    if np.any(at >= len(times)):
        raise ValueError('Unresolved exit at sample end: extend quote coverage')
    leave = times[at]
    a, b = d.loc[enter[ok]], d.loc[leave]
    r = pd.DataFrame(dict(entry=a['at'].array, exit=b['at'].array, en_mid=a.om.to_numpy(),
                          ex_mid=b.om.to_numpy(), en_sp=(a.oA-a.oB).to_numpy(),
                          ex_sp=(b.oA-b.oB).to_numpy(), late=(leave != target), roll=0), index=slots[ok])
    # Normal slots end by 17 UTC; only delayed liquidations can reach 17h New York.
    for t in r.index[r.late]:
        r.at[t, 'roll'] = rollover(r.at[t, 'entry'], r.at[t, 'exit'])
    return r


def fills(candidates, side, pair, scenario):
    f, slip, fee, _ = ENV[scenario]
    r = candidates.join(side.rename('side'), how='inner')
    r = r[r.side != 0].copy()
    # State-based suppression; do not use whether the *current* trade exits on time.
    if r.entry.lt(r.exit.shift()).any():
        keep, busy = [], None
        for z in r.itertuples():
            if busy is None or z.entry >= busy:
                keep.append(z.Index)
                busy = z.exit
        r = r.loc[keep].copy()
    r['pair'] = pair
    r['en_fill'] = r.en_mid + r.side*(f*r.en_sp/2+slip)
    r['ex_fill'] = r.ex_mid - r.side*(f*r.ex_sp/2+slip)
    r['en_fee'] = fee*r.en_fill/r.en_mid
    r['ex_fee'] = fee*r.ex_fill/r.en_mid
    r['finance'] = (0 if scenario == 'mid' else .03/365)*r['roll']
    r['net'] = r.side*(r.ex_fill-r.en_fill)/r.en_mid - r.en_fee-r.ex_fee-r.finance
    r['gross'] = r.side*(r.ex_mid-r.en_mid)/r.en_mid
    return r


def portfolio(trades, books, days):
    """Size each trade using entry day's starting NAV; preserve it over unexpected gaps."""
    r = trades.sort_values(['entry', 'pair']).copy()
    n = len(days)
    ent = days.get_indexer(pd.DatetimeIndex(r.entry).normalize())
    end = days.searchsorted(pd.DatetimeIndex(r.exit).normalize())
    if np.any(ent < 0) or np.any(end >= n):
        raise ValueError('Position crosses reporting period')
    net = r.net.to_numpy()
    same = ent == end
    coeff = np.bincount(ent[same], weights=net[same]/3, minlength=n)
    carry = {}
    # Midnight snapshots on business days. On open trades mark to last observed mid
    # close; charge entry commission immediately and financing at each applicable cut.
    for j in np.flatnonzero(~same):
        z = r.iloc[j]
        hist = books[z.pair]
        mark = hist.loc[hist.history, 'cm']
        accumulated = 0.
        for day in range(ent[j], end[j]+1):
            if day < end[j]:
                boundary = days[day]+pd.Timedelta(days=1)
                px = mark.iloc[mark.index.searchsorted(boundary)-1]
                accrued = (0. if not z['roll'] else z.finance*rollover(z.entry, boundary)/z['roll'])
                total = z.side*(px-z.en_fill)/z.en_mid-z.en_fee-accrued
            else:
                total = net[j]
            carry.setdefault(day, []).append((ent[j], (total-accumulated)/3))
            accumulated = total
    begin, daily = np.empty(n), np.empty(n)
    nav = 1.
    for i, c in enumerate(coeff):
        begin[i] = nav
        pnl = nav*c+sum(begin[k]*v for k, v in carry.get(i, ()))
        daily[i] = pnl/nav
        nav += pnl
        if not nav > 0:
            raise ValueError('Portfolio insolvent')
    r['notional_usd'] = begin[ent]/3
    r['pnl_usd'] = r.notional_usd*r.net
    if not np.isclose(nav, 1+r.pnl_usd.sum(), atol=1e-12, rtol=1e-12):
        raise AssertionError('Cash flow ledger does not reconcile')
    return pd.Series(daily, index=days, name='ret'), r
