"""Native MT5 read-only historical NATGAS.pro quote-snapshot capture. Run in Windows Python.

Run from the repository root, e.g.:
  WINEDEBUG=-all WINEPREFIX="$HOME/Library/Application Support/net.metaquotes.wine.metatrader5" \
    '/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine' \
    ../.runtime/python-windows/python.exe -B -u research/gas_weather/quotes/capture.py

Clock convention (research/global_audit/fixing/capture.py): the real instant is a UTC target,
converted to the server's Europe/Warsaw wall time and encoded as the SDK query datetime; the
returned time_msc is decoded by subtracting that date's Warsaw offset. No constant offset.

No orders. No symbol selection. No configuration change. Refuses to overwrite its outputs and
fails closed (no partial publish) on connection/SDK error.
"""
import csv
import hashlib
import json
import math
import site
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

site.addsitedir(str(Path(sys.executable).parent / 'site-packages'))
import MetaTrader5 as mt5  # noqa: E402
import tzdata  # noqa: E402

HERE = Path(__file__).resolve().parent
SYMBOL = 'NATGAS.pro'
UTC, WAW = timezone.utc, ZoneInfo('Europe/Warsaw')

# 13:00 .. 23:00 UTC inclusive every 30 minutes -> exactly 21 boundary targets.
TARGETS = []
for _h in range(13, 24):
    TARGETS.append(f'{_h:02d}:00')
    if _h < 23:
        TARGETS.append(f'{_h:02d}:30')
assert len(TARGETS) == 21 and TARGETS[0] == '13:00' and TARGETS[-1] == '23:00'
ROBUST = ('15:00', '16:00', '17:00', '18:00')   # extra 'asof' first-at/after snapshot
KINDS = ('pre', 'plus1', 'plus2', 'asof')
PRE_TOL_MS, POST_TOL_MS = 30000, 10000
HEADER = ['date', 'snapshot_utc_target', 'kind', 'bid', 'ask', 'tick_utc', 'age_ms', 'status', 'flags']
FIELDS = ('bid', 'ask', 'tick_utc', 'age_ms', 'flags')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def identity():
    t = mt5.terminal_info()
    if not t or not t.connected:
        raise RuntimeError('Terminal is offline')
    a = mt5.account_info()
    if not a or a.trade_mode != mt5.ACCOUNT_TRADE_MODE_DEMO or a.server != 'OANDATMS-MT5':
        raise RuntimeError('OANDA TMS demo identity unavailable')
    s = mt5.symbol_info(SYMBOL)
    if not s or s.name != SYMBOL or not s.visible or not s.select or s.currency_profit != 'USD':
        raise RuntimeError('Exact selected USD-profit NATGAS.pro unavailable')
    return dict(server=a.server, mode='demo', scope_sha256_20=hashlib.sha256(
        f'{a.server}:{a.login}'.encode()).hexdigest()[:20], connected=t.connected,
        terminal_trade_allowed=t.trade_allowed, terminal_tradeapi_disabled=t.tradeapi_disabled,
        build=t.build, sdk=mt5.__version__, tzdata=tzdata.__version__, symbol=s.name,
        visible=s.visible, selected=s.select, digits=s.digits, profit_currency=s.currency_profit)


def at(ms):
    """Plain wall-clock epoch -> a UTC-labelled datetime (the SDK's own query convention)."""
    return datetime.fromtimestamp(ms / 1000, UTC)


def iso(dt):
    return dt.isoformat(timespec='milliseconds').replace('+00:00', 'Z')


def shifted(day, hm):
    """Real UTC target -> (server wall-clock epoch ms for the query, Warsaw offset ms)."""
    local = datetime.fromisoformat(f'{day}T{hm}').replace(tzinfo=UTC)
    off = int(local.astimezone(WAW).utcoffset().total_seconds()) * 1000
    return round(local.timestamp() * 1000) + off, off


def query(wall_ms):
    return datetime.fromtimestamp(wall_ms / 1000, UTC)


def pick(ticks, target, kind, offset, digits, feed_status):
    if ticks is None or not len(ticks):
        return dict(status=feed_status)
    ts = ticks['time_msc']
    delay = {'pre': 0, 'plus1': 1000, 'plus2': 2000, 'asof': 0}[kind]
    tgt = target + delay
    i = int(ts.searchsorted(tgt, side='left')) - (1 if kind == 'pre' else 0)
    if i < 0 or i >= len(ts):
        return dict(status='no_tick_in_window')
    stamp = int(ts[i])
    age = tgt - stamp if kind == 'pre' else stamp - tgt
    if (kind == 'pre' and not 1 <= age <= PRE_TOL_MS) or (kind != 'pre' and not 0 <= age <= POST_TOL_MS):
        return dict(status='no_tick_in_window')
    q = ticks[i]
    b, a = float(q['bid']), float(q['ask'])
    flags = int(q['flags'])
    if not (math.isfinite(b) and math.isfinite(a) and 0 < b <= a
            and flags & (mt5.TICK_FLAG_BID | mt5.TICK_FLAG_ASK)):
        return dict(status='invalid_quote')
    bstr, astr = f'{b:.{digits}f}', f'{a:.{digits}f}'
    if float(bstr) != b:
        bstr = repr(b)   # historical precision may exceed today's display precision
    if float(astr) != a:
        astr = repr(a)
    return dict(bid=bstr, ask=astr, tick_utc=iso(at(stamp - offset)), age_ms=age, flags=flags, status='ok')


def history_depth():
    """Scan daily 2018-06-01..2018-06-30 for the first day with ticks, then its earliest tick."""
    scan, first_day = {}, None
    d = datetime(2018, 6, 1, tzinfo=UTC)
    while d < datetime(2018, 7, 1, tzinfo=UTC):
        target, off = shifted(d.strftime('%Y-%m-%d'), '15:00')
        arr = mt5.copy_ticks_range(SYMBOL, query(target - PRE_TOL_MS), query(target + 3_600_000), mt5.COPY_TICKS_INFO)
        n = 0 if arr is None else len(arr)
        scan[d.strftime('%Y-%m-%d')] = n
        if n and first_day is None:
            first_day = d
        d += timedelta(days=1)
    depth = None
    if first_day is not None:
        lo = datetime(first_day.year, first_day.month, first_day.day, tzinfo=UTC)
        target, off = shifted(first_day.strftime('%Y-%m-%d'), '00:00')
        arr = mt5.copy_ticks_range(SYMBOL, query(target), query(target + 24 * 3_600_000), mt5.COPY_TICKS_INFO)
        if arr is not None and len(arr):
            depth = iso(at(int(arr[0]['time_msc']) - off))
    return dict(first_tick_utc=depth, first_day_with_ticks=None if first_day is None else first_day.strftime('%Y-%m-%d'),
                scan_2018_06=scan)


def main():
    dates = [r['date'] for r in csv.DictReader((HERE / 'dates.csv').open(newline=''))]
    assert len(dates) == len(set(dates)) and dates == sorted(dates)
    csvpath, covpath, metapath = HERE / 'broker.csv', HERE / 'coverage.csv', HERE / 'capture.json'
    for p in (csvpath, covpath, metapath):
        if p.exists():
            raise FileExistsError(f'Refusing to overwrite existing export: {p.name}')
    if not mt5.initialize(r'C:\Program Files\MetaTrader 5\terminal64.exe', timeout=15000):
        raise RuntimeError(f'Could not attach to existing terminal: {mt5.last_error()[0]}')
    try:
        before = identity()

        def guard():
            observed = identity()
            if observed != before:
                raise RuntimeError('Demo identity / terminal or symbol settings changed')
            return observed

        started = datetime.now(UTC).isoformat()
        depth = history_depth()
        rows, calls, kinds = [], Counter(), defaultdict(Counter)
        for n, day in enumerate(dates):
            guard()
            for hm in TARGETS:
                target, offset = shifted(day, hm)
                ticks = mt5.copy_ticks_range(SYMBOL, query(target - PRE_TOL_MS),
                                             query(target + 13000), mt5.COPY_TICKS_INFO)
                err = mt5.last_error()[0]
                if err == getattr(mt5, 'RES_E_NOT_FOUND', -4) and (ticks is None or not len(ticks)):
                    guard(); ticks = []; feed = 'no_history'
                elif ticks is None or err != mt5.RES_S_OK:
                    raise RuntimeError(f'SDK error {err} at {day} {hm}')
                else:
                    if len(ticks) >= 100000 or (len(ticks) > 1 and (ticks['time_msc'][1:] < ticks['time_msc'][:-1]).any()):
                        raise RuntimeError(f'Unreliable SDK window at {day} {hm}')
                    feed = 'no_history' if not len(ticks) else 'ok_feed'
                calls[feed] += 1
                bnd = iso(datetime.fromisoformat(f'{day}T{hm}').replace(tzinfo=UTC))
                for kind in (KINDS if hm in ROBUST else ('pre', 'plus1', 'plus2')):
                    obs = pick(ticks, target, kind, offset, before['digits'], feed)
                    kinds[kind][obs['status']] += 1
                    row = dict(date=day, snapshot_utc_target=bnd, kind=kind, status=obs['status'])
                    row.update({k: obs.get(k, '') for k in FIELDS})
                    rows.append(row)
            if (n + 1) % 25 == 0:
                print(f'{n + 1} dates through {day}', flush=True)
        after = guard()
        # No rows published before the exit identity check. No partial capture on SDK failure.
        with csvpath.open('x', newline='') as f:
            w = csv.DictWriter(f, HEADER, lineterminator='\n'); w.writeheader(); w.writerows(rows)
        hours = defaultdict(Counter)
        for r in rows:
            hour = int(r['snapshot_utc_target'][11:13])
            hours[(r['date'], hour)]['ok' if r['status'] == 'ok' else 'missing'] += 1
        with covpath.open('x', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(['date', 'hour_utc', 'ok', 'missing'])
            for day in dates:
                for hour in range(13, 24):
                    c = hours[(day, hour)]
                    w.writerow([day, hour, c['ok'], c['missing']])
        manifest = dict(
            symbol=SYMBOL, started_utc=started, ended_utc=datetime.now(UTC).isoformat(),
            before=before, after=after, same_demo_verified_before_each_day_and_after=True,
            sdk_method='copy_ticks_range / COPY_TICKS_INFO', server_zone='Europe/Warsaw',
            targets_utc=TARGETS, robust_asof_utc=list(ROBUST), kinds=list(KINDS),
            tolerance_ms=dict(pre=PRE_TOL_MS, post=POST_TOL_MS), calendar=list(dates),
            history=depth, calls=dict(calls), dates=len(dates), rows=len(rows),
            kind_counts={k: dict(v) for k, v in kinds.items()},
            coverage={str(h): dict(Counter(r['status'] for r in rows if int(r['snapshot_utc_target'][11:13]) == h))
                      for h in range(13, 24)},
            sha256={p: digest(HERE / p) for p in ('broker.csv', 'coverage.csv', 'dates.csv', 'capture.py', 'calendar_us.py')})
        with metapath.open('x', newline='\n') as f:
            json.dump(manifest, f, indent=2); f.write('\n')
        print('Exported', len(dates), 'dates,', len(rows), 'rows;', dict(calls), flush=True)
    finally:
        mt5.shutdown()


if __name__ == '__main__':
    main()
