"""Read-only probe (Wine/Windows Python): NATGAS.pro identity, real history depth, clock check.

Run from the repository root, e.g.:
  WINEDEBUG=-all WINEPREFIX="$HOME/Library/Application Support/net.metaquotes.wine.metatrader5" \
    '/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine' \
    ../.runtime/python-windows/python.exe -B -u research/gas_weather/quotes/probe.py

Prints one JSON object on stdout. No orders. No symbol selection. No configuration change.
"""
import json
import site
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

site.addsitedir(str(Path(sys.executable).parent / 'site-packages'))
import MetaTrader5 as mt5  # noqa: E402
import tzdata  # noqa: E402

SYMBOL = 'NATGAS.pro'
WAW = ZoneInfo('Europe/Warsaw')


def wall(utc_dt):
    """Encode a real UTC instant as the SDK query datetime (server wall time labelled UTC)."""
    return utc_dt.astimezone(WAW).replace(tzinfo=timezone.utc)


def real(ms):
    """Decode an SDK epoch (server wall time) to the real UTC instant."""
    return datetime.fromtimestamp(ms / 1000, timezone.utc).replace(tzinfo=WAW).astimezone(timezone.utc)


def tick_count(lo_utc, hi_utc):
    arr = mt5.copy_ticks_range(SYMBOL, wall(lo_utc), wall(hi_utc), mt5.COPY_TICKS_INFO)
    err = mt5.last_error()
    n = 0 if arr is None else len(arr)
    first = last = None
    if n:
        first = real(int(arr[0]['time_msc'])).isoformat().replace('+00:00', 'Z')
        last = real(int(arr[-1]['time_msc'])).isoformat().replace('+00:00', 'Z')
    return n, first, last, [err[0], err[1]]


def main():
    if not mt5.initialize(r'C:\Program Files\MetaTrader 5\terminal64.exe', timeout=15000):
        raise RuntimeError(f'Could not attach to terminal: {mt5.last_error()}')
    try:
        t = mt5.terminal_info()
        a = mt5.account_info()
        s = mt5.symbol_info(SYMBOL)
        out = dict(sdk=mt5.__version__, tzdata=tzdata.__version__, build=getattr(t, 'build', None),
                   connected=getattr(t, 'connected', None), server=getattr(a, 'server', None),
                   account_mode=getattr(a, 'trade_mode', None), trade_allowed=getattr(t, 'trade_allowed', None),
                   symbol_present=s is not None)
        if s is not None:
            out['symbol_info'] = dict(name=s.name, visible=s.visible, select=s.select, digits=s.digits,
                                      point=s.point, spread=s.spread, currency_base=s.currency_base,
                                      currency_profit=s.currency_profit, trade_tick_size=s.trade_tick_size,
                                      volume_min=s.volume_min, volume_step=s.volume_step, trade_mode=s.trade_mode)
        # Daily bars: cheapest depth indicator. Bar 'time' is server wall epoch in seconds.
        bars = mt5.copy_rates_range(SYMBOL, mt5.TIMEFRAME_D1, datetime(2014, 1, 1, tzinfo=timezone.utc),
                                    datetime(2026, 12, 31, tzinfo=timezone.utc))
        if bars is None:
            out['bars_error'] = list(mt5.last_error())
        else:
            out['bars'] = dict(count=len(bars),
                               first_utc=real(int(bars[0]['time']) * 1000).isoformat() if len(bars) else None,
                               last_utc=real(int(bars[-1]['time']) * 1000).isoformat() if len(bars) else None)
        # Clock end-to-end check: ticks requested at 15:00-15:30 UTC must decode into that UTC window.
        n, first, last, err = tick_count(datetime(2020, 12, 15, 15, 0, tzinfo=timezone.utc),
                                         datetime(2020, 12, 15, 15, 30, tzinfo=timezone.utc))
        out['clock_check_2020-12-15_1500utc'] = dict(ticks=n, first_utc=first, last_utc=last, err=err)
        # Depth scan: find the earliest date with ticks, daily 2018-05-20 .. 2018-07-10.
        scan = {}
        d = datetime(2018, 5, 20, tzinfo=timezone.utc)
        while d < datetime(2018, 7, 11, tzinfo=timezone.utc):
            n, _, _, _ = tick_count(d.replace(hour=15), d.replace(hour=16))
            scan[d.strftime('%Y-%m-%d')] = n
            d += timedelta(days=1)
        out['depth_scan_15to16utc'] = scan
        # Ruling out a session-hours artifact: sample a known-zero weekday at other UTC hours.
        alt = {}
        for hh in (13, 18, 21):
            lo = datetime(2018, 6, 5, hh, tzinfo=timezone.utc)
            alt[f'2018-06-05T{hh:02d}Z'] = tick_count(lo, lo + timedelta(hours=1))[0]
        out['depth_scan_alt_hours_2018-06-05'] = alt
        print(json.dumps(out, indent=2, default=str), flush=True)
    finally:
        mt5.shutdown()


if __name__ == '__main__':
    main()
