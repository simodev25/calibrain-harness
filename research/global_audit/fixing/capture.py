"""Read-only, native Windows MT5. Output: one immutable gzip member per month."""
import sys, site
from pathlib import Path
site.addsitedir(str(Path(sys.executable).parent/'site-packages'))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import gzip, hashlib, itertools, json
from datetime import datetime, timezone
import MetaTrader5 as mt5
import numpy as np
from calendar_fx import CLOCKS, HERE, PIN, SYMBOLS, anchor, dates, digest, offset, pin

OUT = HERE/'boundaries'

def identity():
    a,t=mt5.account_info(),mt5.terminal_info()
    assert t and t.connected and a and a.trade_mode==mt5.ACCOUNT_TRADE_MODE_DEMO and a.server=='OANDATMS-MT5'
    infos=[mt5.symbol_info(s) for s in SYMBOLS]
    assert all(x and x.visible and x.currency_profit=='USD' and x.digits==5 for x in infos)
    return dict(mode='demo',server=a.server,scope=hashlib.sha256(f'{a.server}:{a.login}'.encode()).hexdigest()[:20],sdk=mt5.__version__,build=t.build,terminal_trade_allowed=t.trade_allowed,symbols=SYMBOLS)

def read(symbol,start,end):
    wall=lambda ms:datetime.fromtimestamp(ms/1000,timezone.utc)
    result=mt5.copy_ticks_range(symbol,wall(start),wall(end),mt5.COPY_TICKS_INFO)
    if result is None: # one identical transport retry; no price inspected
        result=mt5.copy_ticks_range(symbol,wall(start),wall(end),mt5.COPY_TICKS_INFO)
    return result

def point(arr,stamp):
    if arr is None: return ['sdk_error']
    if len(arr)>=100000: return ['sdk_cap']
    if not len(arr): return ['empty']
    ts=arr['time_msc']; lo,hi=ts.searchsorted([stamp-30000,stamp+32001]); a=arr[lo:hi]; t=a['time_msc']
    if not len(t): return ['empty']
    if np.any(t[1:]<t[:-1]): return ['nonmonotone']
    b=a['bid']; k=a['ask']
    if not np.all(np.isfinite(b)&np.isfinite(k)&(b>0)&(k>=b)):return ['invalid_quote']
    # Indices in original order including repeated timestamps. Prices stored losslessly at symbol precision.
    def q(i):
        if not 0<=i<len(a): return None
        bid,ask=float(b[i]),float(k[i]);bi,ai=round(bid*100000),round(ask*100000)
        assert abs(bi/100000-bid)<1e-10 and abs(ai/100000-ask)<1e-10
        return [int(i),int(t[i])-stamp,bi,ai]
    before=int(t.searchsorted(stamp))-1
    j1,j2=map(int,t.searchsorted([stamp+1000,stamp+2000]))
    return ['ticks',len(t),q(before),q(j1-1),q(j1),q(j2-1),q(j2)]

def day(symbol,d):
    utc=[anchor(d,h) for h in CLOCKS];shift=offset(utc[0]);raw=[u+shift for u in utc];assert shift==offset(utc[-1]);
    # One bounded 2h36m request usually avoids nine Wine IPC round-trips. Save only boundary witnesses.
    arr=read(symbol,raw[0]-30000,raw[-1]+33000)
    split=bool(arr is None or len(arr)>=100000 or (len(arr)>1 and np.any(arr['time_msc'][1:]<arr['time_msc'][:-1])))
    obs=[]
    for v in raw:
        x=read(symbol,v-30000,v+33000) if split else arr
        if split and x is not None and np.any(x['time_msc'][1:]<x['time_msc'][:-1]): obs.append(['nonmonotone'])
        else: obs.append(point(x,v))
    return dict(d=str(d),s=symbol,utc0=utc[0],shift=shift,raw0=raw[0],split=split,b=obs)

def main():
    pin();OUT.mkdir(exist_ok=True)
    assert mt5.initialize(r'C:\Program Files\MetaTrader 5\terminal64.exe',timeout=15000),mt5.last_error()
    try:
        acct=identity(); paths={}
        for month, days in itertools.groupby(dates(),lambda d:str(d)[:7]):
            days=list(days);path=OUT/(month+'.jsonl.gz'); assert identity()==acct
            if not path.exists():
                body=b''.join((json.dumps(day(s,d),separators=(',',':'))+'\n').encode() for d in days for s in SYMBOLS)
                payload=gzip.compress(body,compresslevel=6,mtime=0)
                with path.open('xb') as f:f.write(payload)
            paths[path.name]=digest(path)
            if month.endswith(('01','07')): print(month,'capturé',flush=True)
        assert identity()==acct
        m=dict(protocol_sha256=PIN,extractor_sha256=digest(HERE/'capture.py'),calendar_sha256=digest(HERE/'calendar_fx.py'),account=acct,server_zone='Europe/Warsaw',event_zone='Europe/London',same_demo_before_after=True,kind='COPY_TICKS_INFO',columns=CLOCKS,months=paths)
        p=HERE/'capture.json';data=json.dumps(m,indent=2,ensure_ascii=True)+'\n'
        if p.exists(): assert p.read_text()==data
        else:
            with p.open('x',newline='\n') as f:f.write(data)
    finally: mt5.shutdown()

if __name__=='__main__':main()
