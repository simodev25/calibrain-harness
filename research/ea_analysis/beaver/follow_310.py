"""Replay 3/10 exits from native entry only, checking amendments as well as fills."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter,defaultdict
import json
from pathlib import Path

from . import short_audit as au
from .levels import HERE,digest,rate_rows
from .passage_source import read_period
from .passages import stamp
from .run import save


def simulate(order, ticks, trail, mode='since_fill', quiet='fill_hour0', remember=True, begin=0, activation=None):
    s,t,entry = order['s'],order['t'],order['s']*order['px']
    stop,tp = s*order['sl'],s*order['tp']
    peak=previous=minute_peak=entry
    virtual=stop
    threshold=trail if activation is None else activation
    minute=None;edits=[]
    for i in range(begin,len(ticks)):
        now,bid,ask=ticks[i]
        if now<t:continue
        quote=s*(bid if s==1 else ask)
        if now!=t:
            if quote<=stop:return (now,s*stop,'sl'),edits
            if quote>=tp:return (now,s*tp,'tp'),edits
        peak=max(peak,quote)
        if minute!=now//60:
            minute=now//60;minute_peak=quote
        else:minute_peak=max(minute_peak,quote)
        ref={'since_fill':peak,'current':quote,'previous':previous,'two_ticks':max(quote,previous),'minute':minute_peak}[mode]
        previous=quote
        if (quiet=='fill_hour0' and t%86400<3600) or (quiet=='through_0100' and now%86400<3660):continue
        if now==t:proposal=quote-300
        else:
            if remember and virtual>stop and quote<=virtual:return (now,s*quote,'market'),edits
            if ref-entry<threshold:continue
            proposal=ref-trail
        virtual=max(virtual,proposal)
        if proposal-stop<30:continue
        if quote<=proposal:return (now,s*quote,'market'),edits
        stop=proposal;edits.append((now,s*stop))
    return None,edits


def previous_ranges(bars):
    envelopes={}
    for t,_,h,l,*_ in bars:
        d=t//86400
        hi,lo=envelopes.get(d,(h,l));envelopes[d]=max(hi,h),min(lo,l)
    days=sorted(envelopes)
    return {b:envelopes[a][0]-envelopes[a][1] for a,b in zip(days,days[1:])}


def observed_gaps(positions, times, ticks):
    by_day=defaultdict(Counter); witnesses=[]
    for pid, q in sorted(positions.items()):
        if q['magic'] not in (987,988,989):continue
        t0=q['t'];s=q['s'];i=bisect_left(times,t0);peak=s*q['px']
        for t,sl in q['edits']:
            while i<len(ticks) and ticks[i][0]<=t:
                peak=max(peak,s*ticks[i][1 if s==1 else 2]);i+=1
            if not i or ticks[i-1][0]!=t:raise ValueError(f'Native edit {pid} has no corresponding quote')
            distance=peak-s*sl
            by_day[t0//86400,q['magic']]['fill' if t==t0 else distance]+=1
            witnesses.append(dict(id=pid,magic=q['magic'],fill=t0,t=t,sl=sl,distance=distance))
    return by_day,witnesses


def audit(positions,orders,times,ticks,range_by_day):
    seen,observed = observed_gaps(positions,times,ticks)
    by_day=defaultdict(set)
    for (day,magic),hist in seen.items():
        if magic in (987,988):by_day[day].update(d for d in hist if d!='fill')
    # This arm intentionally knows the native day's gap and is not predictive. If
    # there was no edit to measure it from, use the unseeded D1 proxy as fallback.
    oracle={day:next(iter(ds)) for day,ds in by_day.items() if len(ds)==1}
    arms={};daily=[]
    for mode in ('fixed','prior_daily_range','prior_range_at_place','oracle_daily',
                 'current','previous','two_ticks','minute','no_midnight_exception','until_0101','no_virtual_memory',
                 'prior_range_activation80','oracle_daily_activation80','prior_range_activation0','oracle_daily_activation0'):
        figures=defaultdict(Counter);probes=[]
        for pid,q in sorted(positions.items()):
            magic=q['magic']
            if magic not in (987,988,989):continue
            day=q['t']//86400
            d=(range_by_day[day]+50)//100
            fixed=80 if magic==989 else 135
            base=80 if magic==989 else d
            distances={'fixed':fixed,'prior_range_at_place':80 if magic==989 else (range_by_day[orders[pid]['t']//86400]+50)//100,
                       'oracle_daily':80 if magic==989 else oracle.get(day,base)}
            rule=mode if mode in ('current','previous','two_ticks','minute') else 'since_fill'
            quiet={'no_midnight_exception':'none','until_0101':'through_0100'}.get(mode,'fill_hour0')
            activation=80 if mode.endswith('_activation80') else 0 if mode.endswith('_activation0') else None
            trail=distances['oracle_daily'] if mode.startswith('oracle_daily') else distances.get(mode,base)
            guess,ed=simulate(q,ticks,trail,mode=rule,quiet=quiet,remember=mode!='no_virtual_memory',begin=bisect_left(times,q['t']),activation=activation)
            actual=(q['xt'],q['xp'],q['why']);edits_match=(Counter(ed)&Counter(q['edits'])).total(); c=figures[magic]
            c['positions']+=1;c['exit_exact']+=guess==actual;c['edit_actual']+=len(q['edits']);c['edit_proposed']+=len(ed);c['edits_exact']+=edits_match
            c['market_actual']+=q['why']=='market';c['market_exact']+=q['why']=='market' and guess==actual
            if (mode in ('prior_daily_range','prior_range_activation80') or mode.startswith('oracle_daily')) and (guess!=actual or ed!=q['edits']):
                probes.append(dict(id=pid,magic=magic,fill=stamp(q['t']),prediction=guess,actual=actual,edits=ed,actual_edits=q['edits']))
        arms[mode]=dict(by_magic=dict(figures),differences=probes)
    for day,ds in sorted(by_day.items()):
        daily.append(dict(day=stamp(day*86400)[:10],native_gap=sorted(ds),prior_range=range_by_day[day],
                          one_pct=(range_by_day[day]+50)//100))
    return dict(variants=arms,day_gaps=daily,modifications=observed)


def study():
    a,b=(au._ts(s) for s in ('2026.10.01 00:00:00','2026.12.06 00:00:00'))
    bars=[r for r in rate_rows(au.PINNED) if a<=r[0]<b and r[-1]]
    ranges=previous_ranges(bars);out={}
    for label,port,a,b in au.PERIODS:
        orders,pos,_,_=read_period(au.DEFAULT_MT5,port,a,b)
        start,end=(au._ts(x+' 00:00:00') for x in (a,b))
        times,ticks=au.tape([r for r in bars if start<=r[0]<end],'bull_low_first')
        out[label]=audit(pos,{o['id']:o for o in orders},times,ticks,ranges)
    return dict(periods=out,sources=dict(history=digest(au.PINNED),protocol=digest(HERE/'SUIVI_3_10_PROTOCOLE.md'),
                                       activation_protocol=digest(HERE/'SUIVI_ACTIVATION_PROTOCOLE.md'),code=digest(Path(__file__))))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verify',action='store_true');a=p.parse_args();r=study()
    save(HERE/'results_follow_310_activation.json',(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n').encode(),a.verify)
    for k,v in r['periods'].items():
        print(k,{name:{m:(c['exit_exact'],c['positions'],c['edits_exact'],c['edit_proposed'],c['edit_actual']) for m,c in mode['by_magic'].items()} for name,mode in v['variants'].items()})
