"""Freeze unambiguous post-response model_decision evidence or compare it to SQLite, read-only."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from prepare import OUT, ROOT, prepare, day, sha
from scope_pin import SCOPE, SERVER, ZONE, check_scope

PIN=OUT/'evidence'/'decision_events.json'
MODEL='typesafe/jev-1.14'

def ceil_ms(ts):
    # SQLite REAL is binary64. Multiplying first in float may round into the previous ms.
    n,d=ts.as_integer_ratio();return -((-n*1000)//d)

def only(items):
    row,=items;return row

def encode(obj): return (json.dumps(obj,indent=1,ensure_ascii=False,allow_nan=False)+'\n').encode()

def extract():
    items=[]
    with closing(sqlite3.connect((ROOT/'data/ctb.db').as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row;db.execute('pragma query_only=on');db.execute('begin')
        for r in prepare():
            d=only(db.execute('select id,ts,symbol,action,market_id,model_id,decision_json,run_id,decision_tf from decisions where id=? and probe is null',(r['id'],)))
            assert (d['symbol'],d['action'],d['market_id'],d['model_id'],d['decision_tf'])==(r['symbol'],r['side'],SCOPE,MODEL,r['tf'])
            assert abs(d['ts']*1000-r['decision'])<1.001
            dj=json.loads(d['decision_json']);assert dj['symmetrized'] and not dj['members']
            sig={k:dj[k] for k in ('reason','ev_long_r','ev_short_r')}
            assert {r['side']:r['ev'],('short' if r['side']=='long' else 'long'):r['ev_inv']}=={'long':sig['ev_long_r'],'short':sig['ev_short_r']}
            expected=f"Jev 1.14 {d['action'].upper()}: {sig['reason']}; EV long={sig['ev_long_r']}R, short={sig['ev_short_r']}R"[:1000]
            nx=db.execute('select min(ts) from decisions where symbol=? and probe is null and ts>?',(r['symbol'],d['ts'])).fetchone()[0]
            hi=min(d['ts']+120,nx or d['ts']+120)
            ev=[dict(x) for x in db.execute("select id,ts,kind,message from events where symbol=? and ts>=? and ts<? and kind in ('model_request','model_response','model_decision','signal_not_traded') order by id",(r['symbol'],d['ts'],hi))]
            result=only(x for x in ev if x['kind']=='model_decision'); assert result['message']==expected
            pre=[x for x in ev if x['id']<result['id']];assert len(pre)==4
            roles={}
            for role in ('primary','mirror'):
                req=only(x for x in pre if x['kind']=='model_request' and x['message'].startswith(f'Jev 1.14: sending {role} analysis ('))
                resp=only(x for x in pre if x['kind']=='model_response' and x['message'].startswith(f'Jev 1.14: {role} response in '))
                roles[role]=dict(request=req,response=resp)
            mirror=only(db.execute("select id from decisions where probe_of=? and probe='mirror_pair' and symbol=? and run_id=? and model_id=? and market_id=?",(d['id'],d['symbol'],d['run_id'],MODEL,SCOPE)))[0]
            refused=[x for x in ev if x['kind']=='signal_not_traded'];assert len(refused)==int(not r['entered'])
            if refused: assert refused[0]['message']==f"{r['side']} signal not traded: {r['refused']}"
            items.append(dict(id=r['id'],symbol=r['symbol'],side=r['side'],run_id=d['run_id'],primary_ts=d['ts'],mirror_id=mirror,
                              until_exclusive=hi,roles=roles,model_decision=result,refusal=refused[0] if refused else None,
                              event_ceil_ms=ceil_ms(result['ts'])))
    evidence=dict(scope=SCOPE,server=SERVER,timezone=ZONE,model=MODEL,opportunities_sha256=sha(OUT/'opportunities.json'),rows=items)
    apply(prepare(),evidence);return evidence

def apply(panel,evidence):
    check_scope(evidence['scope'],evidence['server'],evidence['timezone']);assert evidence['model']==MODEL
    assert evidence['opportunities_sha256']==sha(OUT/'opportunities.json')
    keyed={x['id']:x for x in evidence['rows']}; assert len(panel)==len(keyed)==len(evidence['rows'])==120
    out=[]; seen=set()
    for p in panel:
        e=keyed[p['id']];assert (e['symbol'],e['side'])==(p['symbol'],p['side']);m=e['model_decision'];boundary=ceil_ms(m['ts'])
        assert boundary==e['event_ceil_ms'] and m['ts']<e['until_exclusive'] and m['kind']=='model_decision'
        ids=[m['id']]; assert set(e['roles'])=={'primary','mirror'}
        for role in e['roles'].values():
            req,resp=role['request'],role['response'];ids.extend((req['id'],resp['id']))
            assert req['id']<resp['id']<m['id'] and e['primary_ts']<=req['ts']<=resp['ts']<m['ts']
        if p['entered']:
            assert p['trigger']>=boundary and e['refusal'] is None;t=p['trigger']
        else:
            ref=e['refusal'];ids.append(ref['id']);assert m['id']<ref['id'] and m['ts']<=ref['ts']<e['until_exclusive'];t=boundary
        assert len(set(ids))==len(ids) and not seen.intersection(ids);seen.update(ids)
        out.append({**p,'trigger':t,'date':day(t),'model_event_id':m['id'],'model_event_ceil_ms':boundary})
    return sorted(out,key=lambda x:(x['trigger'],x['id']))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--new-dir',type=Path,help='write only under this non-existing directory; default: compare without writing');a=ap.parse_args()
    data=encode(extract())
    if a.new_dir is None:
        if data!=PIN.read_bytes():raise ValueError('SQLite evidence differs from frozen bytes')
        print('120 post-response events match mode=ro source exactly.')
    else:
        a.new_dir.mkdir()
        with (a.new_dir/'decision_events.json').open('xb') as f:f.write(data)
