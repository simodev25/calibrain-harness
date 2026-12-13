"""Acquire only small locked windows; host launcher + native Windows SDK reader."""
from datetime import datetime, timezone
import gzip
import json
import os
from pathlib import Path
import site
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(HERE),str(ROOT)]
if os.name=='nt':site.addsitedir(str(Path(sys.executable).parent/'site-packages'))
from shared import PIN, digest, enc, load, pin, save, sha, write


def launch():
    import sqlite3
    import subprocess
    from ctb.config import load_settings
    s=load_settings();assert (s.mt5_timezone,s.mt5_timezone_server)==('Europe/Warsaw','OANDATMS-MT5')
    with sqlite3.connect((ROOT/'data/ctb.db').as_uri()+'?mode=ro',uri=True) as db:
        (scope,),=db.execute("SELECT DISTINCT market_id FROM trades WHERE venue='mt5'")
    runtime=Path(os.getenv('MT5_RUNTIME_ROOT',ROOT.parent))
    env=dict(os.environ,WINEDEBUG='-all',PYTHONDONTWRITEBYTECODE='1',WINEPREFIX=os.getenv('MT5_WINEPREFIX',str(
        Path.home()/'Library/Application Support/net.metaquotes.wine.metatrader5')))
    subprocess.run(['/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine',
        str(runtime/'.runtime/python-windows/python.exe'),'-u',str(HERE/'capture.py'),scope,s.mt5_timezone,s.mt5_timezone_server,
        sha('calendar.json')],env=env,cwd=ROOT,check=True,timeout=350)


def native(scope,zone,server,expected):
    import MetaTrader5 as mt5
    from ctb.broker.mt5_clock import BrokerClock
    assert os.name=='nt' and server=='OANDATMS-MT5' and zone=='Europe/Warsaw'
    cal=load('calendar.json');assert cal['protocol_sha256']==PIN and sha('calendar.json')==expected
    assert sha('secondary-calendar.json')==cal['secondary_sha256'] and sha('bls-index-extract.md')==cal['official_index_sha256']
    symbol='EURUSD.pro';clock=BrokerClock(zone,server)
    assert mt5.initialize(os.getenv('MT5_TERMINAL_PATH',r'C:\Program Files\MetaTrader 5\terminal64.exe'),timeout=15000),mt5.last_error()
    def check():
        a=mt5.account_info();ti=mt5.terminal_info();info=mt5.symbol_info(symbol)
        assert ti.connected and a.trade_mode==mt5.ACCOUNT_TRADE_MODE_DEMO and a.server==server
        assert 'mt5:'+digest(f'{a.server}:{a.login}'.encode())[:20]==scope
        clock.verify_server(a.server)
        assert info.visible and info.currency_base=='EUR' and info.currency_profit=='USD' and info.digits==5
        visible=sorted(x.name for x in mt5.symbols_get() if x.visible)
        return dict(server=server,mode='demo',scope=scope,timezone=zone,symbol=symbol,point=info.point,
                    digits=info.digits,build=ti.build,sdk=mt5.__version__,trade_allowed=ti.trade_allowed,
                    visible_digest=digest(enc(visible)))
    try:
        before=check();paths=[];reused=0
        initial=HERE/'initial'
        cached={}
        if initial.exists():
            evidence=json.loads((initial/'native.json').read_bytes())
            assert before==evidence['account'] and evidence['protocol_sha256']==PIN and evidence['before_after_identical']
            raw_content=gzip.decompress((initial/'quotes.jsonl.gz').read_bytes())
            assert digest(raw_content)==evidence['raw_sha256'] and sha('initial/calendar.json')==evidence['calendar_sha256']
            cached={z['t']:z for z in map(json.loads,raw_content.splitlines())}
        for e in cal['events']:
            for leg,iso in [('event',e['utc']),('control',e['control_utc'])]:
                if iso is None:continue
                t=int(datetime.fromisoformat(iso).timestamp()*1000);lo,hi=t-610_000,t+600_000
                shift,={round(clock.from_utc(x/1000)*1000)-x for x in (lo,t,hi)}
                if t in cached:
                    assert cached[t]['shift_ms']==shift
                    paths.append({**cached[t],'event':e['event'],'leg':leg});reused+=1;continue
                def wall(ms):return datetime.fromtimestamp((ms+shift)/1000,timezone.utc)
                raw=mt5.copy_ticks_range(symbol,wall(lo),wall(hi),mt5.COPY_TICKS_INFO)
                error=str(mt5.last_error()) if raw is None or len(raw)>=100000 else None
                ticks=[]
                if error is None:
                    arr=raw[(raw['time_msc']>=lo+shift)&(raw['time_msc']<hi+shift)]
                    ticks=[[int(ms)-shift,float(b),float(a)] for ms,b,a in zip(arr['time_msc'],arr['bid'],arr['ask'])]
                paths.append(dict(event=e['event'],leg=leg,t=t,shift_ms=shift,error=error,ticks=ticks))
        assert check()==before
        content=b''.join(map(enc,paths));fn='quotes.jsonl.gz'
        if (HERE/fn).exists():assert gzip.decompress((HERE/fn).read_bytes())==content
        else:write(fn,gzip.compress(content,compresslevel=6,mtime=0))
        save('native.json',dict(protocol_sha256=PIN,calendar_sha256=expected,before_after_identical=True,account=before,
             calls=len(paths)-reused,reused=reused,windows=len(paths),ticks=sum(len(x['ticks']) for x in paths),raw_sha256=digest(content),archive_sha256=sha(fn)))
        print(len(paths),'windows;',reused,'reused;',len(paths)-reused,'new SDK calls;',sum(len(x['ticks']) for x in paths),'quotes')
    finally:mt5.shutdown()


if __name__=='__main__':
    pin()
    if os.name=='nt':native(*sys.argv[1:])
    else:launch()
