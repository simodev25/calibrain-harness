"""Independent streaming clock scan, rank reconstruction and date-level CI check."""
from collections import Counter
from datetime import date, datetime, timedelta
from decimal import Decimal
import gzip
import json
from random import Random
from statistics import median

from shared import HERE, NY, load, pin


def main():
    pin();cal=load('calendar.json')['events'];events=load('events.json');table={r['event']:r for r in events}
    clean=[e['control'] for e in cal if e['control']];official={e['event'] for e in cal}
    assert len(clean)==len(set(clean)) and not set(clean)&official
    for e in cal:
        local=datetime.fromisoformat(e['utc']).astimezone(NY)
        assert str(local.date())==e['event'] and (local.hour,local.minute)==(8,30)
        if e['control']:
            ctrl=datetime.fromisoformat(e['control_utc']).astimezone(NY)
            assert str(ctrl.date())==e['control'] and ctrl.weekday()==local.weekday() and ctrl.time()==local.time()
    valid_grids=0;fast=Counter()
    for line in gzip.decompress((HERE/'quotes.jsonl.gz').read_bytes()).splitlines():
        r=json.loads(line,parse_float=Decimal);assert not r['error']
        target=r['t'];ticks=r['ticks'];i=0;last=None
        assert all(b[0]>=a[0] for a,b in zip(ticks,ticks[1:])) and all(a>=b>0 for _,b,a in ticks)
        snapshot=table[r['event']][r['leg']+'_path'];assert len(ticks)==snapshot['ticks']
        for label,start in zip('BAPL',(-600,-300,0,300)):
            values=[]
            for sec in range(start,start+300):
                t=target+sec*1000
                while i<len(ticks) and ticks[i][0]<=t:last=ticks[i];i+=1
                if last and last[0]>=t-10000:values.append(float((last[2]-last[1])*10000))
            vals=sorted(values);n=len(vals);z=snapshot['windows'][label]
            assert n==z['n']
            if n>=270:
                # Native IEEE double prices sometimes serialize a 0.4-pip spread as
                # 0.399999999999; compare far below the 0.1-pip instrument increment.
                assert abs(vals[(95*n-1)//100]-z['p95'])<1e-10 and abs(median(vals)-z['median'])<1e-10
                valid_grids+=1
            fast[label]+=n
    ss=load('scores.json');g=[r for r in events if r['contrasts'] is not None];n=len(g)
    primary=[round(r['event_path']['windows']['P']['p95']-r['control_path']['windows']['P']['p95'],8) for r in g]
    assert median(primary)==ss['comparisons']['primary']['median']
    gen=Random(7301);sim=sorted(median(primary[int(gen.random()*n)] for _ in range(n)) for _ in range(20_000))
    assert ss['comparisons']['primary']['ci95']==[sim[500],sim[19499]]
    assert len(cal)==22 and valid_grids==4*(len(cal)+len(clean)) and n==len(clean)
    print(f'{len(cal)} releases; {n} distinct clean controls; {valid_grids} window distributions checked, {sum(fast.values())} fresh grid points; matched CI checked.')


if __name__=='__main__':main()
