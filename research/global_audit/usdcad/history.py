"""Windows SDK reader. Closed Last bars then quote windows for an already pinned panel."""
from datetime import datetime, timezone
import gzip
import hashlib
import math
import os
from pathlib import Path
import site
import sys

site.addsitedir(str(Path(sys.executable).parent / 'site-packages'))
sys.path[:0] = [os.getcwd(), str(Path(__file__).resolve().parent)]
import MetaTrader5 as mt5
from ctb.broker.mt5_clock import BrokerClock
from common import CACHE, DAY, END, HERE, PROTOCOL, Q, START, SYMBOL, encode, pin, read, save, sha


def main(mode, zone, server, scope):
    pin()
    assert (zone, server) == ('Europe/Warsaw', 'OANDATMS-MT5')
    clock = BrokerClock(zone, server)
    assert mt5.initialize(os.getenv('MT5_TERMINAL_PATH', r'C:\Program Files\MetaTrader 5\terminal64.exe'), timeout=15000), mt5.last_error()

    def verify():
        a = mt5.account_info()
        ti = mt5.terminal_info()
        assert ti and ti.connected and a and a.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO
        assert 'mt5:' + hashlib.sha256(f'{a.server}:{a.login}'.encode()).hexdigest()[:20] == scope
        clock.verify_server(a.server)
        info = mt5.symbol_info(SYMBOL)
        assert info and info.visible and info.point > 0 and info.chart_mode == mt5.SYMBOL_CHART_MODE_LAST
        vis = sorted(x.name for x in mt5.symbols_get() if x.visible)
        return dict(server=a.server, mode='demo', currency=a.currency, scope=scope,
                    symbol=SYMBOL, basis='Last', point=info.point, timezone=zone, terminal_build=ti.build,
                    sdk=mt5.__version__, visible_sha256=hashlib.sha256(encode(vis)).hexdigest(),
                    terminal_trade_allowed=ti.trade_allowed)

    try:
        before = verify()
        shift, = {round(clock.from_utc(t / 1000) * 1000) - t for t in range(START-DAY, END+DAY, DAY)}
        def wall(t):
            return datetime.fromtimestamp((t + shift) / 1000, timezone.utc)
        log = dict(protocol=PROTOCOL, account=before, shift_ms=shift, calls=0)
        if mode == 'bars':
            closes = []
            weeks = []
            for lo in range(START, END, 7*DAY):
                hi = lo + 7*DAY
                raw = mt5.copy_rates_range(SYMBOL, mt5.TIMEFRAME_M15, wall(lo), wall(hi-1000))
                log['calls'] += 1
                err = None if raw is not None else str(mt5.last_error())
                rows = [] if raw is None else [(int(x['time'])*1000-shift+Q, float(x['close'])) for x in raw]
                assert all(lo < t <= hi and t%Q == 0 and math.isfinite(v) and v > 0 for t, v in rows)
                closes.extend(rows)
                weeks.append(dict(lo=lo, bars=len(rows), error=err))
            assert all(a[0]<b[0] for a,b in zip(closes,closes[1:]))
            dest = HERE / 'bars.json.gz'
            blob = gzip.compress(encode(dict(symbol=SYMBOL, basis='Last', closes=closes)), mtime=0)
            # Compare logical input on repeat; different gzip runtimes may vary.
            if dest.exists():
                assert gzip.decompress(dest.read_bytes()) == gzip.decompress(blob)
            else:
                with dest.open('xb') as f: f.write(blob)
            log.update(weeks=weeks, bars=len(closes), bars_sha256=sha(dest))
        else:
            assert mode == 'quotes'
            anchor = read(HERE / 'panel-lock.json')
            assert anchor['protocol'] == PROTOCOL and sha(HERE / 'panel.json') == anchor['panel_sha256']
            dest = CACHE / 'ticks.jsonl.gz'
            temp = dest.with_suffix('.part')
            assert not dest.exists() and not temp.exists(), 'Use a new cache for a fresh capture'
            total = 0
            # Read a window in one call; only split near a possible SDK cap or error.
            def ticks(lo,hi):
                arr = mt5.copy_ticks_range(SYMBOL, wall((lo//1000)*1000), wall(((hi+999)//1000)*1000), mt5.COPY_TICKS_INFO)
                log['calls'] += 1
                if arr is None or len(arr)>=100_000:
                    if hi-lo < 20*60_000:
                        return [], f'failed_or_truncated:{mt5.last_error()}'
                    mid = (hi+lo)//2
                    a,ea=ticks(lo,mid); b,eb=ticks(mid,hi)
                    return a+b, ea or eb
                arr = arr[(arr['time_msc']>=lo+shift) & (arr['time_msc']<hi+shift)]
                return [(int(x)-shift,float(b),float(a)) for x,b,a in zip(arr['time_msc'],arr['bid'],arr['ask'])], None
            with temp.open('xb') as file, gzip.GzipFile(filename='', mode='wb', fileobj=file, mtime=0, compresslevel=3) as out:
                for i,r in enumerate(read(HERE / 'panel.json')['rows'], 1):
                    assert r['symbol']==SYMBOL and START<=r['entry']<r['end']<END
                    seq,err=ticks(r['entry']-3000,r['end']+3001)
                    total+=len(seq)
                    out.write(encode(dict(symbol=SYMBOL,t=r['t'],ticks=seq,error=err)))
                    if i%20==0:print('Captured windows:', i, flush=True)
            log.update(panel_sha256=anchor['panel_sha256'], ticks=total, ticks_sha256=sha(temp))
        assert verify()==before
        if mode=='quotes':temp.rename(dest)
        log['same_account_and_terminal_after'] = True
        save(HERE / ('native-'+mode+'.json'),log)
        print(mode, log.get('bars',log.get('ticks')), 'SDK calls:', log['calls'], flush=True)
    finally:
        mt5.shutdown()


if __name__ == '__main__': main(*sys.argv[1:])
