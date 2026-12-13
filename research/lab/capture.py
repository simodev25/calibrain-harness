"""Read-only MT5 capture. Invoke with Windows/Wine Python; no orders or login."""
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from research.lab.market import SERVER, SYMBOLS, ZONE, MINUTE, at, boundary, opportunity_days, position_units

SPEC_FIELDS = ('name', 'digits', 'point', 'trade_mode', 'chart_mode', 'trade_calc_mode', 'currency_base',
               'currency_profit', 'trade_contract_size', 'margin_initial', 'volume_min', 'volume_max', 'volume_step')


def manifest_account(account):
    if (account['mode'] != 'demo' or not account['read_only'] or account['server'] != SERVER or
            account['time_basis'] != {'timezone': ZONE, 'server': SERVER}):
        raise ValueError('Requires verified read-only OANDA TMS demo and pinned Warsaw clock')
    return {k: account[k] for k in ('mode', 'read_only', 'server', 'time_basis', 'leverage')}


def signal_quote(read, decision):
    return boundary(read(decision - 5000, decision - 1), decision, before=True)


def execution_quotes(read, target):
    ticks = read(target + 1000, target + 12000)
    return [boundary(ticks, target + delay) for delay in (1000, 2000)]


def native_ticks(bridge, symbol, start_ms, end_ms):
    """Request native second boundaries; trim rounding strictly in UTC before selection."""
    manifest_account(bridge.account())
    sdk, clock = bridge.sdk, bridge.clock
    fmt = lambda ms: datetime.fromtimestamp(clock.from_utc(ms / 1000), timezone.utc)
    start = start_ms // 1000 * 1000
    end = (end_ms + 999) // 1000 * 1000
    rows = sdk.copy_ticks_range(symbol, fmt(start), fmt(end), sdk.COPY_TICKS_INFO)
    code = sdk.last_error()[0]
    if code == getattr(sdk, 'RES_E_NOT_FOUND', -4) and (rows is None or not len(rows)):
        return []
    if rows is None or code != sdk.RES_S_OK or len(rows) >= 100_000:
        raise RuntimeError(f'Unreliable native tick query for {symbol}: SDK code {code}')
    result = []
    for row in rows:
        stamp = round(clock.to_utc(int(row['time_msc']) / 1000) * 1000)
        if start_ms <= stamp <= end_ms:
            result.append([stamp, float(row['bid']), float(row['ask'])])
    return result


def capture(bridge):
    started = time.monotonic()
    counts = Counter()
    account = manifest_account(bridge.account())
    catalogue = {s['symbol'] for s in bridge.symbols()}
    if not set(SYMBOLS) <= catalogue:
        raise ValueError('Frozen exact symbol absent from demo catalogue')
    specs = {s: {k: v for k, v in bridge.symbol_info(s).items() if k in SPEC_FIELDS} for s in SYMBOLS}
    position_units(specs[SYMBOLS[0]], account['leverage'])

    def budget(name):
        if sum(counts.values()) >= 3200 or time.monotonic() - started > 420:
            raise RuntimeError('Capture budget exhausted before obtaining the full selected panel')
        counts[name] += 1

    days = opportunity_days()
    months = defaultdict(list)
    for day in days:
        months[day[:7]].append(day)
    rows = []
    for month in months.values():
        by_tf = {}
        for tf in ('15', '60'):
            budget('candles_' + tf)
            bars = bridge.candles(SYMBOLS[0], tf, start_ms=at(month[0], 9), end_ms=at(month[-1], 13) - 1)
            index = {}
            for b in bars:
                stamp = b['time'] * 1000
                if b['close_time'] * 1000 == stamp + int(tf) * MINUTE:
                    if stamp in index:
                        raise ValueError('Duplicate normalized bar timestamp')
                    index[stamp] = [stamp, *(b[key] for key in ('open', 'high', 'low', 'close'))]
            by_tf[tf] = index
        for day in month:
            def query(sym, start_ms, end_ms):
                budget('quote_history')
                return native_ticks(bridge, sym, start_ms, end_ms)

            start, decision, exit_ms = (at(day, hour) for hour in (9, 13, 15))
            signal = [signal_quote(lambda lo, hi: query(s, lo, hi), decision) for s in SYMBOLS]
            direct = lambda lo, hi: query(SYMBOLS[0], lo, hi)
            entry = execution_quotes(direct, decision)
            exit_rows = execution_quotes(direct, exit_ms)
            rows.append(dict(day=day, m15=[by_tf['15'].get(start + i * 15 * MINUTE) for i in range(16)],
                             h1=by_tf['60'].get(at(day, 12)), signal=signal, entry=entry, exit=exit_rows))
        print(f'Captured through {month[-1]} ({len(rows)} sessions; P&L not scored)', flush=True)
    if manifest_account(bridge.account()) != account:
        raise ValueError('Demo account metadata changed')
    return dict(schema=1, account=account, specs=specs, calls=dict(counts), rows=rows,
                captured_utc=datetime.now(timezone.utc).isoformat(), elapsed_seconds=round(time.monotonic() - started, 3))


def main():
    import site
    site.addsitedir(str(Path(sys.executable).parent / 'site-packages'))
    import MetaTrader5 as mt5
    import tzdata
    from ctb.broker.mt5_bridge import Mt5Bridge

    if len(sys.argv) != 2:
        raise SystemExit('Usage: capture.py <new-directory>')
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=True)
    if not mt5.initialize(r'C:\Program Files\MetaTrader 5\terminal64.exe', timeout=15000):
        raise RuntimeError(f'Cannot attach to existing MT5 terminal: error {mt5.last_error()[0]}')
    try:
        result = capture(Mt5Bridge(mt5, allow_trading=False, timezone_name=ZONE, timezone_server=SERVER))
        result.update(sdk=mt5.__version__, tzdata=tzdata.__version__, hashes={
            p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in
            ('ctb/broker/mt5_bridge.py', 'ctb/broker/mt5_clock.py', 'research/lab/capture.py', 'research/lab/market.py')})
        payload = (json.dumps(result, separators=(',', ':'), sort_keys=True, allow_nan=False) + '\n').encode()
        digest = hashlib.sha256(payload).hexdigest()
        path = output / f'{digest}.json'
        with path.open('xb') as f:
            f.write(payload)
        print(f'Verified demo archive: {path.name}', flush=True)
    finally:
        mt5.shutdown()


if __name__ == '__main__':
    main()
