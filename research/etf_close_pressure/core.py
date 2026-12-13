"""Causal primitives for the frozen ETF pressure study."""
import math
from datetime import datetime,time,timedelta,timezone
from statistics import median
from zoneinfo import ZoneInfo

LEV = {'UPRO':3, 'SSO':2, 'SH':-1, 'SDS':-2, 'SPXU':-3}


def latest(rows, ticker, day):
    candidates = [(a, p, v) for key, a, p, v in rows if key == ticker and a <= p < day and
                  (day - a).days <= 180 and math.isfinite(v) and v > 0]
    if not candidates:
        return None
    a, p, v = max(candidates)
    if any((a,p) == (b,q) and w != v for b,q,w in candidates):
        raise ValueError('conflicting net assets in same vintage')
    return a, p, v


def demand(assets,r):
    return sum(v*LEV[k]*(LEV[k]-1) for k,v in assets.items()) * r


def lag_volume(days, volume):
    out = {}
    for i,d in enumerate(days):
        prev = [volume.get(k) for k in days[max(0,i-20):i]]
        out[d] = median(prev) if len(prev)==20 and all(x and math.isfinite(x) and x>0 for x in prev) else None
    return out


def net_bp(side, quotes, slip, rt_fee):
    b0,a0,b1,a1 = quotes
    assert 0 < b0 <= a0 and 0 < b1 <= a1 and side in (-1,1)
    entry,exit_ = (a0,b1) if side==1 else (b0,a1)
    # Notional normalized to mid at entry; spread in sides, fee quoted per round trip.
    return (side*(exit_-entry)*10000-slip*(exit_+entry))/((a0+b0)/2)-rt_fee


def boundary(row,day,leg):
    if row.get('symbol')!='US500.pro' or row.get(leg+'_status')!='ok': return None
    minute=45 if leg[:2]=='en' else 59
    target=datetime.combine(day,time(15,minute,int(leg[-1])),tzinfo=ZoneInfo('America/New_York')).astimezone(timezone.utc)
    t=datetime.fromisoformat(row[leg+'_utc'].replace('Z','+00:00'))
    if t.utcoffset() is None: return None
    diff=t-target;age=diff//timedelta(milliseconds=1)
    if not 0<=diff.total_seconds()<=10 or int(row[leg+'_age_ms'])!=age: return None
    b,a=float(row[leg+'_bid']),float(row[leg+'_ask'])
    return (b,a) if 0<b<=a and math.isfinite(a) else None


def match(rows):
    def sem(d): return (d[:4], int(d[5:7])>6)
    pool = {j for j,b in enumerate(rows) if not b['etf']}
    pairs=[]
    for i,a in enumerate(rows):
        if not a['etf']: continue
        choices=[]
        for j in pool:
            b=rows[j]
            if sem(a['date'])!=sem(b['date']) or a['r']*b['r']<=0 or abs(abs(a['r'])-abs(b['r']))>.0025: continue
            vals=[abs(a['r']/b['r']),a['rv']/b['rv'],a['v']/b['v']]
            if all(2/3<=v<=1.5 for v in vals):
                choices.append((sum(abs(math.log(v)) for v in vals),b['date'],j))
        if choices:
            j=min(choices)[-1];pool.remove(j);pairs.append((i,j))
    return pairs
