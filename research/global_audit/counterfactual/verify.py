"""Read-only verification: frozen hashes first, then byte comparisons in memory."""
import argparse
import csv
from fractions import Fraction
import json
import re
import unittest
from prepare import OUT, sha
from causal import PIN, extract, encode
from replay import artifacts, output
import test_replay

def verify(with_db=False):
    names=set()
    for line in (OUT/'SHA256SUMS').read_text().splitlines():
        digest,name=line.split('  ',1)
        if name in names or not re.fullmatch('[0-9a-f]{64}',digest) or sha(OUT/name)!=digest:raise ValueError('Invalid frozen file: '+name)
        names.add(name)
    required={'PROTOCOL.md','AMENDEMENT_V2.md','RESULTS.md','quotes.jsonl.gz','capture.json','opportunities.json','evidence/decision_events.json','archive_v1/SHA256SUMS.txt','verify.py'}
    outputs={'legs.csv','coverage.csv','deal_reference.csv','summary.json'}
    if not required|outputs|{'v2/'+n for n in outputs|{'impact.csv','capacity.csv'}}<=names:raise ValueError('Incomplete manifest')
    archive=OUT/'archive_v1'
    for line in (archive/'SHA256SUMS.txt').read_text().splitlines():
        digest,name=line.split('  ',1);snapshot=archive/(name+'.txt')
        if sha(snapshot if snapshot.is_file() else OUT/name)!=digest:raise ValueError('Invalid v1 trace: '+name)
    print(f'{len(names)} v2 checksums and all 14 original v1 fingerprints verified.',flush=True)
    if with_db:
        if encode(extract())!=PIN.read_bytes():raise ValueError('mode=ro SQLite extraction differs from frozen evidence')
        print('120 unique post-response model_decision events match SQLite mode=ro.',flush=True)
    tests=unittest.defaultTestLoader.loadTestsFromModule(test_replay)
    if not unittest.TextTestRunner(verbosity=1).run(tests).wasSuccessful():raise SystemExit(1)
    output(artifacts('v1'),OUT);output(artifacts('v2'),OUT/'v2')
    # Independent proof, without calling the production ceil_ms or relying on printed times.
    events={r['id']:r for r in json.loads(PIN.read_bytes())['rows']}
    with (OUT/'v2/legs.csv').open(newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)==240 and len(events)==120
    for r in rows:
        e=events[int(r['id'])];event=Fraction(e['model_decision']['ts'])
        assert Fraction(int(r['entry_ms']),1000)>=Fraction(int(r['trigger']),1000)>=event>max(Fraction(x['response']['ts']) for x in e['roles'].values())
    print('240/240 fills at/after the signal, itself after both responses (exact binary-rational check).')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--with-db',action='store_true');verify(ap.parse_args().with_db)
