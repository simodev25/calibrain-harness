"""One prospective Tokyo decision from an isolated, read-only OANDA demo."""

import argparse
import csv
import json
import math
import os
import tempfile
import time
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

TOKYO = ZoneInfo('Asia/Tokyo')
WARSAW = ZoneInfo('Europe/Warsaw')
START = date(2026, 12, 24)
SYMBOLS = ('USDJPY.pro', 'EURUSD.pro', 'GBPUSD.pro')


@dataclass(frozen=True)
class Quote:
    ms: int
    bid: float
    ask: float

    @property
    def mid(self):
        return (self.bid + self.ask) / 2


@dataclass(frozen=True)
class Times:
    open: int
    signal: int


def server_ms(t):
    """The Windows OANDA API timestamps used by this lab encode Warsaw wall time."""
    if t.utcoffset() is None:
        raise ValueError('timestamp must carry a timezone')
    return int(t.astimezone(WARSAW).replace(tzinfo=timezone.utc).timestamp() * 1000)


def arm_day(now, holidays):
    now = now.astimezone(TOKYO)
    day = now.date()
    if day < START or day.weekday() > 4 or day in holidays or (
            day.month, day.day) in {(1, 1), (1, 2), (1, 3), (12, 31)}:
        raise ValueError('not an eligible prospective Tokyo banking day')
    if now >= now.replace(hour=9, minute=30, second=1, microsecond=0):
        raise ValueError('too late to arm: no historical catch-up')
    return day


def quote_window(rows, lo, hi):
    for ms, bid, ask in rows:
        if lo <= ms < hi and 0 < bid <= ask and math.isfinite(bid + ask):
            yield Quote(int(ms), float(bid), float(ask))


def last_pre(rows, anchor):
    return max(quote_window(rows, anchor-5000, anchor), key=lambda q:q.ms, default=None)


def aligned(a, b):
    return a is not None and b is not None and abs(a.ms-b.ms) <= 2000


def residual(usd, eur, gbp):
    u, e, g = (math.log(b/a) for a,b in (usd, eur, gbp))
    return u+(e+g)/2


def try_observe(t, ticks, minute_bars):
    """Fetch only the bounded windows. Missing quotes never imply a zero move."""
    bars = sorted(minute_bars(t.open, t.signal-60000))
    if (len(bars) != 15 or any(ms != t.open+i*60000 or count <= 0 or
            op <= 0 or cl <= 0 or not math.isfinite(op+cl)
            for i,(ms,op,cl,count) in enumerate(bars))):
        return {'status':'missing_nikkei_bars'}
    start = min(quote_window(ticks(SYMBOLS[0],t.open,t.open+5000),t.open,t.open+5001),
                key=lambda q:q.ms,default=None)
    end = last_pre(ticks(SYMBOLS[0],t.signal-5000,t.signal),t.signal)
    if start is None or end is None:
        return {'status':'missing_usdjpy_anchor'}
    entry = min(quote_window(ticks(SYMBOLS[0],t.signal+1000,t.signal+5000),t.signal+1000,t.signal+5001),
                key=lambda q:q.ms,default=None)
    if entry is None:
        return {'status':'missing_entry_quote'}
    op, cl = bars[0][1], bars[-1][2]
    jp = (cl > op)-(cl < op)
    usd = (end.mid > start.mid)-(end.mid < start.mid)
    side = usd if usd == jp else 0
    result = dict(base_side=side,entry=asdict(entry),usdjpy=[asdict(start),asdict(end)],jp225=[op,cl])
    if not side:
        return dict(result,status='no_base_signal')
    anchors = {s:[last_pre(ticks(s,at-5000,at),at) for at in (t.open,t.signal)] for s in SYMBOLS[1:]}
    e,g = (anchors[s] for s in SYMBOLS[1:])
    result['controls'] = {s:[None if q is None else asdict(q) for q in values] for s,values in anchors.items()}
    if None in (*e,*g):
        return dict(result,status='missing_control_quote')
    if not all(aligned(a,b) for a,b in zip(e,g)):
        return dict(result,status='unsynced_control_quotes')
    value = residual((start.mid,end.mid),(e[0].mid,e[1].mid),(g[0].mid,g[1].mid))
    return dict(result,status='keep' if value*side>0 else 'reject_residual',residual=value)


def read_holidays(path, day):
    with path.open(encoding='cp932',newline='') as h:
        r=csv.reader(h); next(r)
        dates={datetime.strptime(row[0],'%Y/%m/%d').date() for row in r if row}
    if not any(d.year == day.year for d in dates):
        raise ValueError('holiday calendar does not cover this year')
    return dates


def commit_decision(out, packet, deadline, clock=time.time):
    # Stage but do not expose a decision until after checking the actual write.
    def late(p):
        info = {k:p[k] for k in ('day','observed_jst','server','lab_only','no_orders') if k in p}
        return dict(info,status='missed_decision_deadline',last_status=p.get('last_status',p['status']))

    if clock() >= deadline:
        packet = late(packet)
    fd, scratch = tempfile.mkstemp(prefix='.signal-',dir=out.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump(packet,f,ensure_ascii=False,indent=2)
            f.flush()
            os.fsync(f.fileno())
        if packet['status']!='missed_decision_deadline' and clock() >= deadline:
            packet = late(packet)
            with open(scratch,'w',encoding='utf-8') as f:
                json.dump(packet,f,ensure_ascii=False,indent=2)
        os.link(scratch,out)  # Atomic, exclusive publication: never replace an observation.
        return packet
    finally:
        Path(scratch).unlink(missing_ok=True)


def watch(mt,out,holiday_file):
    import MetaTrader5 as api  # Windows Python inside the dedicated Wine lab only.

    assert mt.name=='mt5' and mt.parent.name=='us500-tick-proof-caq7c80g'
    now=datetime.now(TOKYO); holidays=read_holidays(holiday_file,now.date());day=arm_day(now,holidays)
    target=now.replace(hour=9,minute=30,second=0,microsecond=0)
    if target.timestamp()-now.timestamp()>120:
        raise ValueError('arm the one-shot observer within two minutes of Tokyo 09:30')
    ini=mt/'terminal64.exe'
    def wall(ms): return datetime.fromtimestamp(ms/1000,timezone.utc)
    api.order_send=None
    if not api.initialize(str(ini),timeout=35000,portable=True):raise RuntimeError(api.last_error())
    try:
        a,t=api.account_info(),api.terminal_info()
        if not (a and t and a.login==62644067 and a.server=='OANDATMS-MT5' and
                a.trade_mode==api.ACCOUNT_TRADE_MODE_DEMO and t.connected and not t.trade_allowed and
                os.path.normcase(os.path.normpath(t.data_path))==os.path.normcase(os.path.normpath(str(mt)))):
            raise RuntimeError('not the isolated, trading-disabled OANDA demo lab')
        for symbol in (*SYMBOLS,'JP225.pro'):
            if not api.symbol_select(symbol,True):raise RuntimeError(f'unavailable market: {symbol}')
            s=api.symbol_info(symbol)
            if not s:raise RuntimeError(f'missing market information: {symbol}')
            if symbol in SYMBOLS and (s.currency_base,s.currency_profit)!=(symbol[:3],symbol[3:6]):
                raise RuntimeError(f'unexpected currency pair: {symbol}')
            if symbol=='JP225.pro' and (s.custom or not s.description.startswith('Japan 225 Futures')):
                raise RuntimeError('unexpected Nikkei feed')
        arm_day(datetime.now(TOKYO),holidays)
        t=Times(server_ms(target-timedelta(minutes=15)),server_ms(target))

        def ticks(symbol,lo,hi):
            rows=api.copy_ticks_range(symbol,wall(lo),wall(hi),api.COPY_TICKS_INFO)
            return () if rows is None else ((r['time_msc'],r['bid'],r['ask']) for r in rows)

        def bars(lo,hi):
            rows=api.copy_rates_range('JP225.pro',api.TIMEFRAME_M1,wall(lo),wall(hi))
            return () if rows is None else ((int(r['time'])*1000,r['open'],r['close'],r['tick_volume']) for r in rows)

        earliest=target.timestamp()+1; deadline=target.timestamp()+5
        while time.time()<earliest:time.sleep(min(0.10,max(0,earliest-time.time())))
        result={'status':'missed_decision_deadline'}
        while time.time()<deadline:
            complete=try_observe(t,ticks,bars)
            if complete['status'] in {'keep','reject_residual','no_base_signal'} and time.time()<deadline:
                result=complete;break
            if time.time()<deadline:result=complete
            time.sleep(.025)
        observed=datetime.now(TOKYO)
        if observed.timestamp()>=deadline:
            result={'status':'missed_decision_deadline','last_status':result['status']}
        packet=dict(day=day.isoformat(),observed_jst=observed.isoformat(timespec='milliseconds'),
                    server=a.server,lab_only=True,no_orders=True,**result)
        print(json.dumps(commit_decision(out,packet,deadline),ensure_ascii=False))
    finally:
        api.shutdown()


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--lab-terminal',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--holidays',type=Path,required=True)
    args=ap.parse_args()
    watch(args.lab_terminal,args.out,args.holidays)
