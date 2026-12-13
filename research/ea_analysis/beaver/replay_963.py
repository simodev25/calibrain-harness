"""Reconstruct 963 first requests and protection lifecycle, without modeling retries."""
import argparse
from bisect import bisect_left
from collections import Counter
import json
from pathlib import Path

from . import short_audit as au
from .day_breakout import long_requests
from .levels import digest, rate_rows
from .market_pivot_lifecycle import model
from .market_transfer import FOMC, NFP, calendar_filter, causal_signals
from .passage_source import read_period
from .passages import Market, stamp
from .replay_962 import AGENT_LOG, PERIODS, Trade962, compare, native_trades


def replay(market, start: int, end: int, *, excluded_dates=()) -> tuple[Trade962, ...]:
    """Apply frozen 8+6 H4/next-M1 and $5.30 lock rules to hypothetical instant fills."""
    if start >= end:
        raise ValueError('Start must precede end')
    signals = causal_signals(market, start, end)[6, 'projected']
    times, ticks = market.times, market.ticks
    allowed = calendar_filter(signals, frozenset(excluded_dates))
    out = []
    for key in sorted(allowed):
        s = signals[key]
        tape = ticks[bisect_left(times, s.time):bisect_left(times, min(s.time+3600, end))]
        exit_, edits = model(s, tape, 1360, 'next_open', False, profit_lock='cash_530')
        out.append(Trade962((s.time, s.side, s.fill, s.stop, 0), tuple(edits), exit_))
    return tuple(out)


def request_score(predicted, native):
    def rows(counts):
        return [(stamp(t), s, sl, n) for (t, s, sl), n in sorted(counts.items())]
    return dict(matched=(predicted & native).total(), predicted=predicted.total(), native=native.total(),
                extra=rows(predicted-native), missing=rows(native-predicted))


def study(history=au.PINNED, agent_log=AGENT_LOG):
    warm, start, end = map(au._ts, ('2026.08.01 00:00:00', '2026.09.07 00:00:00', '2026.12.05 00:00:00'))
    m = Market([row for row in rate_rows(history) if warm <= row[0] < end and row[-1]])
    dates = (*FOMC, *NFP)
    signal_map = causal_signals(m, start, end)[6, 'projected']
    projections = {'without_calendar': Counter(signal_map.keys()),
                   'exploratory_NFP_FOMC': Counter(calendar_filter(signal_map, dates))}
    titan = {}
    for period in PERIODS:
        label, _, first, last, *_ = period
        a, b = (au._ts(d+' 00:00:00') for d in (first, last))
        predictions = {'without_calendar': replay(m, a, b),
                       'exploratory_NFP_FOMC': replay(m, a, b, excluded_dates=dates)}
        native = native_trades(agent_log, period, magic=963)
        titan[label] = {key:compare(trades, native, magic=963) for key, trades in predictions.items()}
    archived = long_requests({t:(bid,ask) for t,bid,ask in m.ticks}, '2026.09.07', '2026.12.05', include_no_tp=True)
    if archived['missing_synthetic_tick']:
        raise ValueError('Archive contains requests outside the synthetic tape')
    native = Counter((r['t'], r['s'], r['sl']) for r in archived['requests'] if r['kind']=='no_tp')
    for _, port, first, last in au.PERIODS:
        _, pos, _, _ = read_period(au.DEFAULT_MT5, port, first, last)
        # Max over observations of separate runs: do not add the same request twice.
        native |= Counter((q['t'], q['s'], q['sl']) for q in pos.values() if q['magic']==963 and start<=q['t']<end)
    return dict(titan=titan, combo_requests={k:request_score(v,native) for k,v in projections.items()},
                sources=dict(history=digest(history)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--history', type=Path, default=au.PINNED)
    parser.add_argument('--agent-log', type=Path, default=AGENT_LOG)
    args = parser.parse_args()
    print(json.dumps(study(args.history, args.agent_log), indent=2, sort_keys=True))
