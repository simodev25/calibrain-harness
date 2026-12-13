"""Project outcomes out of the two original CSVs. Only the deal timestamp is used."""
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
SRC = ROOT/'data/analyses/2026-12-05-jev-semaine'
INPUTS = {'signaux-directionnels.csv':'4b6b96646421781417785143354f650b900d3cc90f57f6d556357f151e410945',
          'entrees-verifiees.csv':'4f6b7fe584d58cf11ddac22f976f474a7feb5095790c4e02c179d04c4e742e7e',
          'dossiers-primaires.jsonl.gz':'7c7a2b2a29fd6369225ed30bb877c35acd22c6050d75b8e9313369c5475a733c'}

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def csvrows(name):
    with (SRC/name).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))

def ms(t): return round(datetime.fromisoformat(t).timestamp()*1000)

def day(t): return datetime.fromtimestamp(t/1000,timezone.utc).date().isoformat()

def prepare():
    assert all(sha(SRC/k)==v for k,v in INPUTS.items())
    signals=csvrows('signaux-directionnels.csv'); entries={x['id']:x['entry_utc'] for x in csvrows('entrees-verifiees.csv')}
    ids={int(s['id']) for s in signals}; assert len(ids)==120 and len(entries)==46
    with gzip.open(SRC/'dossiers-primaires.jsonl.gz','rt') as f:
        plans={x['decision_id']:x['state']['trade_plan'] for l in f if (x:=json.loads(l))['decision_id'] in ids}
    opp=[]
    for x in signals:
        i=int(x['id']); plan=plans[i]; entered=x['id'] in entries
        assert entered==(x['statut']=='execute') and int(x['horizon_min'])==plan['max_holding_minutes']
        assert 0<plan['long_stop_pct_below_entry']==plan['short_stop_pct_above_entry']
        assert 0<plan['long_target_pct_above_entry']==plan['short_target_pct_below_entry']
        t=ms(entries[x['id']] if entered else x['utc'])
        opp.append(dict(id=i,symbol=x['instrument'],family=x['famille'],tf=x['tf'],side=x['action'],entered=entered,
                        refused=x['refus_execution'],decision=ms(x['utc']),trigger=t,date=day(t),h=int(x['horizon_min']),
                        stop_pct=plan['long_stop_pct_below_entry'],target_pct=plan['long_target_pct_above_entry'],
                        ev=float(x['ev_cote_r']),ev_inv=float(x['ev_autre_r'])))
    return sorted(opp,key=lambda x:(x['trigger'],x['id']))

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--new-dir',type=Path);a=ap.parse_args()
    data=prepare(); body=(json.dumps(data,indent=1,ensure_ascii=False)+'\n').encode()
    if a.new_dir is None:
        if (OUT/'opportunities.json').read_bytes()!=body:raise ValueError('Frozen opportunities differ')
    else:
        a.new_dir.mkdir()
        with (a.new_dir/'opportunities.json').open('xb') as f:f.write(body)
    print('opportunities:',len(data),'protocole SHA-256:',sha(OUT/'PROTOCOL.md'))
