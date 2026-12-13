"""Wine side: use the repository's actual demo-only quote_history bridge method."""
from collections import defaultdict
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import site
import sys

site.addsitedir(str(Path(sys.executable).parent/'site-packages'))
sys.path.insert(0,os.getcwd())
import MetaTrader5 as mt5
from ctb.broker.mt5_bridge import Mt5Bridge
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope_pin import check_scope, SERVER, ZONE

OUT=Path(__file__).resolve().parent
def now(): return datetime.now(timezone.utc).isoformat()

def main():
    zone,server,scope,protocol_sha,panel_sha,destination=sys.argv[1:];check_scope(scope,server,zone)
    dest=Path(destination);dest.mkdir()
    panel=json.loads((OUT/'opportunities.json').read_bytes()); by=defaultdict(list)
    for r in panel: by[r['symbol']].append((r['trigger'],r['trigger']+r['h']*60_000+60_000))
    assert mt5.initialize(os.environ.get('MT5_TERMINAL_PATH',r'C:\Program Files\MetaTrader 5\terminal64.exe'),timeout=15_000)
    started=now()
    try:
        b=Mt5Bridge(mt5,allow_trading=False,timezone_name=zone,timezone_server=server)
        def verify():
            a=b.account(); assert a['mode']=='demo' and a['read_only'] is True and a['currency']=='EUR' and a['server']==SERVER
            assert a['time_basis']=={'timezone':ZONE,'server':SERVER}
            assert scope=='mt5:'+hashlib.sha256(a['account_id'].encode()).hexdigest()[:20]
            cat=mt5.symbols_get(); assert cat is not None
            return {x.name for x in cat if x.visible}
        visible=verify(); points={}; stats={}
        with gzip.open(dest/'quotes.jsonl.gz','xt',compresslevel=3,encoding='utf-8',newline='\n') as out:
            for sym,windows in sorted(by.items()):
                info=mt5.symbol_info(sym); canread=bool(info and sym in visible and info.trade_tick_size>0)
                if canread: points[sym]=info.trade_tick_size
                intervals=[]
                for lo,hi in sorted(windows):
                    if intervals and lo<=intervals[-1][1]: intervals[-1][1]=max(hi,intervals[-1][1])
                    else: intervals.append([lo,hi])
                n=cert=ticks=0
                def get(lo,hi):
                    nonlocal n,cert,ticks
                    error=None
                    if canread:
                        try: data=b.quote_history(sym,lo,hi)
                        except (RuntimeError,ValueError) as e: data={'covered':False,'ticks':[]};error=str(e)
                    else: data={'covered':False,'ticks':[]};error='symbol invisible/unknown or missing tick size'
                    if not data['covered'] and data['ticks'] and hi-lo>60_000:
                        for start in range(lo,hi,60_000): get(start,min(start+60_000,hi))
                        return
                    # Blocks describe half-open intervals. The bridge returns inclusive ends.
                    q=[x for x in data['ticks'] if x[0]<hi]; n+=1;cert+=int(data['covered']);ticks+=len(q)
                    out.write(json.dumps(dict(s=sym,lo=lo,hi=hi,covered=data['covered'],error=error,ticks=q),allow_nan=False,separators=(',',':'))+'\n')
                for lo,hi in intervals:
                    for a in range(lo,hi+1,600_000): get(a,min(a+600_000,hi+1))
                stats[sym]={'chunks':n,'certified':cert,'ticks':ticks};print(sym,stats[sym],flush=True)
        assert visible==verify()
        with (dest/'capture.json').open('x',encoding='utf-8') as f:
            json.dump(dict(started=started,finished=now(),scope=scope,demo=True,read_only=True,currency='EUR',server=server,
                           timezone=zone,clock='BrokerClock',method='Mt5Bridge.quote_history/COPY_TICKS_INFO',tick_size=points,
                           stats=stats,protocol_sha256=protocol_sha,opportunities_sha256=panel_sha),f,indent=2)
    finally: mt5.shutdown()

if __name__=='__main__': main()
