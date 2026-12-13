"""Native MT5 read-only historical X21 boundary capture. Run in Windows Python."""
import csv
import hashlib
import json
import math
import site
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

site.addsitedir(str(Path(sys.executable).parent / 'site-packages'))
import MetaTrader5 as mt5
import tzdata

HERE = Path(__file__).resolve().parent
SYMBOL = 'US500.pro'
NY, WAW, UTC = ZoneInfo('America/New_York'), ZoneInfo('Europe/Warsaw'), timezone.utc
CAL_HASH = '0d9259da6fb57b4e54b55025fd5c5ca7d8b3438cd333fbdaa78efe5b5bbe7e69'
# Seconds relative to each HH:MM, and selector relative to that target.
WINDOWS = [('15:45', [('pre', 0, 'before'), ('en1', 1, 'after'), ('en2', 2, 'after')]),
           ('15:59', [('pre1559', 0, 'before'), ('ex1', 1, 'after'), ('ex2', 2, 'after')]),
           ('16:00', [('close', 0, 'asof')])]
SUFFIX = ['bid', 'ask', 'utc', 'age_ms', 'flags', 'status']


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
        raise RuntimeError('Exact selected USD-profit symbol unavailable')
    return dict(server=a.server, mode='demo', scope_sha256_20=hashlib.sha256(
        f'{a.server}:{a.login}'.encode()).hexdigest()[:20], connected=t.connected,
        terminal_trade_allowed=t.trade_allowed, terminal_tradeapi_disabled=t.tradeapi_disabled,
        build=t.build, sdk=mt5.__version__, tzdata=tzdata.__version__, symbol=s.name,
        visible=s.visible, selected=s.select, digits=s.digits, profit_currency=s.currency_profit)


def at(ms):
    return datetime.fromtimestamp(ms / 1000, UTC)


def shifted(day, hm):
    local = datetime.fromisoformat(f'{day}T{hm}').replace(tzinfo=NY)
    offset = int(local.astimezone(WAW).utcoffset().total_seconds()) * 1000
    return round(local.timestamp() * 1000) + offset, offset


def pick(ticks, target, mode, offset, digits, feed_status):
    def missing(reason):
        return dict(status=reason)
    if not len(ticks):
        return missing(feed_status)
    ts = ticks['time_msc']
    if mode == 'after':
        i = ts.searchsorted(target, side='left')
    else:
        i = ts.searchsorted(target, side='right' if mode == 'asof' else 'left') - 1
    if i < 0 or i >= len(ts):
        return missing('no_tick_in_window')
    stamp = int(ts[i]); age = stamp - target if mode == 'after' else target - stamp
    if age < int(mode == 'before') or age > (10000 if mode == 'after' else 30000):
        return missing('no_tick_in_window')
    q = ticks[i]; b, a = float(q['bid']), float(q['ask'])
    flags = int(q['flags'])
    if not (math.isfinite(b) and math.isfinite(a) and 0 < b <= a
            and flags & (mt5.TICK_FLAG_BID | mt5.TICK_FLAG_ASK)):
        return missing('invalid_boundary_tick')
    bstr, astr = f'{b:.{digits}f}', f'{a:.{digits}f}'
    if float(bstr) != b:
        bstr = repr(b)  # historical precision may exceed today's display precision
    if float(astr) != a:
        astr = repr(a)
    return dict(bid=bstr, ask=astr, utc=at(stamp - offset).isoformat(timespec='milliseconds').replace('+00:00', 'Z'),
                age_ms=age, flags=flags, status='ok')


def collect():
    if digest(HERE / 'sessions.csv') != CAL_HASH:
        raise RuntimeError('Calendar hash changed')
    csvpath, meta = HERE / 'broker.csv', HERE / 'capture.json'
    if csvpath.exists() or meta.exists():
        raise FileExistsError('Refusing to overwrite existing export')
    before = identity()
    def guard():
        observed = identity()
        if observed != before:
            raise RuntimeError('Demo identity / terminal or symbol settings changed')
        return observed
    prefixes = [k for _, windows in WINDOWS for k, _, _ in windows] + ['prior_close']
    header = ['date', 'symbol', 'warsaw_utc_offset_s', 'prior_session_date', 'prior_session_full']
    header += [f'{k}_{s}' for k in prefixes for s in SUFFIX]
    days, closes, calls = [], {}, Counter()
    started = datetime.now(UTC).isoformat()
    with (HERE / 'sessions.csv').open(newline='') as f:
        for session in csv.DictReader(f):
            guard()
            d = session['date']; row = dict(session, symbol=SYMBOL)
            for hm, windows in WINDOWS:
                stamp, shift = shifted(d, hm)
                row['warsaw_utc_offset_s'] = shift // 1000
                # Upper bound rounded outward to whole SDK seconds; selectors enforce exact ms.
                ticks = mt5.copy_ticks_range(SYMBOL, at(stamp - 30000),
                           at(stamp + (1000 if hm == '16:00' else 13000)), mt5.COPY_TICKS_INFO)
                err = mt5.last_error()[0]
                if err == getattr(mt5, 'RES_E_NOT_FOUND', -4) and (ticks is None or not len(ticks)):
                    guard(); ticks = []; status = 'sdk_no_history'
                elif ticks is None or err != mt5.RES_S_OK:
                    raise RuntimeError(f'SDK error {err} at {d} {hm}')
                else:
                    status = 'empty_range' if not len(ticks) else 'ticks'
                calls[status] += 1
                if len(ticks) >= 100000 or (len(ticks) > 1 and (ticks['time_msc'][1:] < ticks['time_msc'][:-1]).any()):
                    raise RuntimeError(f'Unreliable SDK window at {d} {hm}')
                for k, delay, mode in windows:
                    obs = pick(ticks, stamp + 1000*delay, mode, shift, before['digits'], status)
                    row.update({f'{k}_{s}': v for s, v in obs.items()})
                    if k == 'close':
                        closes[d] = obs
            prior = session['prior_session_date']
            obs = closes.get(prior, dict(status='prior_not_full' if session['prior_session_full'] == '0' else 'prior_out_of_range'))
            row.update({f'prior_close_{s}': v for s, v in obs.items()})
            days.append(row)
            if len(days) % 250 == 0:
                print(f'{len(days)} sessions through {d}', flush=True)
    after = guard()
    # No published rows before the exit identity check. No partial capture on SDK failure.
    with csvpath.open('x', newline='') as f:
        writer = csv.DictWriter(f, header, lineterminator='\n'); writer.writeheader(); writer.writerows(days)
    manifest = dict(symbol=SYMBOL, started_utc=started, ended_utc=datetime.now(UTC).isoformat(),
        before=before, after=after, same_demo_verified_before_each_day_and_after=True,
        sdk_method='copy_ticks_range / COPY_TICKS_INFO', calls=dict(calls), sessions=len(days),
        coverage={k: dict(Counter(r[f'{k}_status'] for r in days)) for k in prefixes},
        sha256={p: digest(HERE / p) for p in ('broker.csv', 'sessions.csv', 'capture.py', 'calendar_xnys.py')})
    with meta.open('x', newline='\n') as f:
        json.dump(manifest, f, indent=2); f.write('\n')
    print('Exported', len(days), dict(calls), flush=True)


if __name__ == '__main__':
    if not mt5.initialize(r'C:\Program Files\MetaTrader 5\terminal64.exe', timeout=15000):
        raise RuntimeError(f'Could not attach to existing terminal: {mt5.last_error()[0]}')
    try:
        collect()
    finally:
        mt5.shutdown()
