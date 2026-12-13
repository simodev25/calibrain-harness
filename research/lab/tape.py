"""G05 execution tape: a bounded, read-only collector of *received-time* quotes.

This is the data plane the remaining hypotheses need (adverse-fill prediction,
selective execution). MT5 historical ticks carry a broker timestamp but not the
moment this process observed them; recording receive time is what lets a later
study separate information from arrival latency. It never trades and stops on a
hard duration/row bound. Run with Windows/Wine Python to reach the MT5 SDK.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import statistics
import sys
import time

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from research.lab.market import ZONE, at  # noqa: F401  (at imported for parity with other lab modules)
from research.lab.capture import manifest_account

OUTPUT = Path(__file__).resolve().parents[2] / 'data' / 'research-lab'


def tape_row(symbol, quote, recv_ms, recv_utc_ms=None):
    bid, ask = quote.get('bid'), quote.get('ask')
    if not (isinstance(bid, (int, float)) and isinstance(ask, (int, float))
            and math.isfinite(bid) and math.isfinite(ask) and 0 < bid <= ask):
        raise ValueError(f'Invalid or crossed quote for {symbol}: bid={bid} ask={ask}')
    broker = quote.get('time_ms')
    if type(broker) is not int:
        raise ValueError(f'Missing broker timestamp for {symbol}')
    return dict(symbol=symbol, recv_ms=int(recv_ms), recv_utc_ms=recv_utc_ms, broker_ms=int(broker),
                bid=float(bid), ask=float(ask), age_s=float(quote.get('age_s', 0.0)),
                stale=bool(quote.get('stale', False)))


def collect(source, symbol, *, seconds, max_rows, poll_s, now, sleep, guard=None, wall=None):
    """Poll `source()` for a bounded time. `guard()` (if given) must be constant."""
    identity = guard() if guard else None
    started = now()
    rows = []
    while len(rows) < max_rows and now() - started < seconds:
        rows.append(tape_row(symbol, source(), round(now() * 1000),
                             round(wall() * 1000) if wall else None))
        sleep(poll_s)
    if guard is not None and guard() != identity:
        raise RuntimeError('MT5 account identity changed during tape capture')
    return rows


def validate_tape(rows):
    previous = -1
    for row in rows:
        if row['recv_ms'] < previous:
            raise ValueError('Tape rows are not in receive-time order')
        previous = row['recv_ms']
        tape_row(row['symbol'], dict(bid=row['bid'], ask=row['ask'], time_ms=row['broker_ms'],
                                     age_s=row['age_s'], stale=row['stale']), row['recv_ms'], row.get('recv_utc_ms'))
    return True


def tape_report(rows):
    if not rows:
        return dict(rows=0, stale_rows=0, distinct_broker_ts=0, median_interarrival_ms=None, median_spread_bp=None)
    inter = [b['recv_ms'] - a['recv_ms'] for a, b in zip(rows, rows[1:])]
    spread_bp = [(r['ask'] - r['bid']) / ((r['ask'] + r['bid']) / 2) * 10000 for r in rows]
    return dict(rows=len(rows), stale_rows=sum(r['stale'] for r in rows),
                distinct_broker_ts=len({r['broker_ms'] for r in rows}),
                median_interarrival_ms=statistics.median(inter) if inter else None,
                median_spread_bp=round(statistics.median(spread_bp), 4),
                market_open_hint=len({r['broker_ms'] for r in rows}) > 1)


def capture_tape(bridge, symbol, *, seconds, max_rows):
    guard = lambda: f"{bridge.account()['account_id']}:{bridge.account()['mode']}"
    rows = collect(lambda: bridge.quote(symbol), symbol, seconds=seconds, max_rows=max_rows,
                   poll_s=0.2, now=time.monotonic, sleep=time.sleep, guard=guard, wall=time.time)
    validate_tape(rows)
    return rows


def write_tape(output, symbol, rows):
    output.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    path = output / f'tape-{symbol.replace(".", "_")}-{stamp}.jsonl'
    payload = ''.join(json.dumps(r, sort_keys=True, separators=(',', ':')) + '\n' for r in rows)
    path.write_text(payload)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--symbol', default='EURUSD.pro')
    parser.add_argument('--seconds', type=float, default=45.0)
    parser.add_argument('--max-rows', type=int, default=5000)
    parser.add_argument('--out', type=Path, default=OUTPUT / 'tape')
    args = parser.parse_args()
    import site
    site.addsitedir(str(Path(sys.executable).parent / 'site-packages'))
    import MetaTrader5 as mt5
    from ctb.broker.mt5_bridge import Mt5Bridge
    if not mt5.initialize(r'C:\Program Files\MetaTrader 5\terminal64.exe', timeout=15000):
        raise RuntimeError(f'Cannot attach to existing MT5 terminal: error {mt5.last_error()[0]}')
    try:
        bridge = Mt5Bridge(mt5, allow_trading=False, timezone_name=ZONE, timezone_server='OANDATMS-MT5')
        manifest_account(bridge.account())
        rows = capture_tape(bridge, args.symbol, seconds=args.seconds, max_rows=args.max_rows)
        path = write_tape(args.out, args.symbol, rows)
        report = tape_report(rows)
        print(json.dumps({'tape': str(path.name), 'account_mode': bridge.account()['mode'], **report}, indent=2))
    finally:
        mt5.shutdown()


if __name__ == '__main__':
    main()
