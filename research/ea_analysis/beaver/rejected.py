"""Descriptive 2026 check: separate accepted tickets from explicitly rejected attempts."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re

from .levels import DEFAULT_MT5, HERE, START_LINE, digest, load_orders, rate_rows
from .run import save
from .timing import END, YEAR26, generate, opportunities
from itertools import takewhile

FAIL = re.compile(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d):\d\d\s+failed (buy|sell) stop [\d.]+ GOLD\.pro at ([\d.]+) sl: ([\d.]+) tp: ([\d.]+) \[Volume limit reached\]')


def categorize(pred,accepted,rejected):
    hit=pred&accepted
    denied=((pred-hit)&rejected).total()
    return dict(predictions=pred.total(),accepted=hit.total(),rejected_only_remaining=denied,
                unexplained=pred.total()-hit.total()-denied)


def failed_run(log):
    target=START_LINE.replace('2018.01.01','2026.01.01').replace('2025.12.31','2026.12.05');active=False;found=[]
    with log.open(encoding='utf-16') as f:
        for line in f:
            parts=line.rstrip().split('\t',4)
            if len(parts)!=5:continue
            src,msg=parts[-2:]
            if src=='Tester' and ' started with inputs:' in msg:
                active=msg==target; errs=Counter(); total=0
            elif active and src=='Trades' and (m:=FAIL.fullmatch(msg)):
                total+=1; p,sl,tp=(round(float(m[i])*100) for i in (3,4,5));side=1 if m[2]=='buy' else -1
                if (side*(p-sl),side*(tp-p))==(300,1000):
                    t=int(datetime.strptime(m[1],'%Y.%m.%d %H:%M').replace(tzinfo=timezone.utc).timestamp())
                    errs[t//60,side,p]+=1
            elif active and src=='Gold Beaver (GOLD.pro,M15)' and 'GBSTATS net=1505625.34 ' in msg:
                found.append((total,errs));active=False
            elif src=='Tester' and 'thread finished' in msg:active=False
    if len(found)!=1:raise ValueError('Expected one completed 2026 run')
    return found[0]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mt5',type=Path,default=DEFAULT_MT5)
    p.add_argument('--log',type=Path);p.add_argument('--current-year-cache',type=Path,default=HERE.parents[2]/'data/research-lab/beaver_pending/2026.hcc')
    p.add_argument('--out',type=Path,default=HERE/'rejected_volume.json');p.add_argument('--verify',action='store_true');a=p.parse_args()
    log=a.log or a.mt5/'Tester/Agent-127.0.0.1-3000/logs/20261206.log'; n,errs=failed_run(log)
    actual=Counter((o.t//60,o.side,o.price) for o in load_orders(log,True) if (o.sl,o.tp)==(300,1000))
    # Carry 96 closed quarters into 2026, as in V3; do not carry the V3 armer state.
    def prices():
        for row in rate_rows(a.mt5/'Bases/OANDATMS-MT5/history/GOLD.pro/2025.hcc'):
            if row[0]>=YEAR26-14*86400: yield row
        yield from takewhile(lambda r:r[0]<END,rate_rows(a.current_year_cache))
    pred=generate((s for s in opportunities(prices()) if s[0]>=YEAR26),2000)
    results=categorize(pred,actual,errs);baseline=json.loads((HERE/'results_timing.json').read_bytes())['segments']['2026']['primary']
    if (results['accepted'],results['predictions'])!=(baseline['matched'],baseline['predicted']):raise ValueError('Wrong baseline')
    out=dict(all_failed_stop_messages_volume_limit=n,branch_3_10_messages=errs.total(),unique_minute_side_price=len(errs),
             first_reject_broker=datetime.fromtimestamp(min(errs)[0]*60,timezone.utc).isoformat()[:16],
             v3_overlap=results,code_sha256=digest(Path(__file__)))
    save(a.out,(json.dumps(out,indent=2,sort_keys=True)+'\n').encode(),a.verify); print(out)


if __name__=='__main__': main()
