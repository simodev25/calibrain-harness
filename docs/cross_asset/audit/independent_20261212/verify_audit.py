"""Validate report links, stored proof counts and score arithmetic without external access."""
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent
ROOT = HERE.parents[3]

DOCS = ["AUDIT_EXECUTIVE_SUMMARY", "REQUIREMENTS_TRACEABILITY", "ARCHITECTURE_REVIEW",
        "DATA_QUALITY_REPORT", "SCIENTIFIC_VALIDATION_REPORT", "RESEARCH_AGENT_REVIEW", "BACKTEST_AUDIT",
        "MODEL_COMPARISON_REPORT", "SECURITY_REVIEW", "PERFORMANCE_REPORT", "DASHBOARD_REVIEW",
        "REMEDIATION_PLAN", "BEFORE_AFTER_COMPARISON", "FINAL_AUDIT_REPORT", "independent_20261212/alternatives",
        "independent_20261212/ASSUMPTIONS"]


def read(file):
    def reject_constant(value):
        raise ValueError(value)
    return json.loads(file.read_text(), parse_constant=reject_constant)


for name in DOCS:
    path = AUDIT / (name + ".md")
    body = path.read_text()
    assert len(body) > 800 and body.endswith("\n"), name
    for link in re.findall(r"\]\(([^ )]+)\)", body):
        if not link.startswith(("https://", "http://", "#")):
            assert (path.parent / link.split("#", 1)[0]).exists(), (name, link)

register = read(AUDIT / "FINDINGS_REGISTER.json")["findings"]
assert len(register) == len({row["id"] for row in register}) == 24
fields = {"id", "severity", "component", "description", "location", "evidence", "reproduction",
          "impact", "root_cause", "recommendation", "regression_test", "status"}
assert all(set(row) == fields and all(row.values()) for row in register)
assert sum(row["status"] == "FIXED_LOCAL_VERIFIED" for row in register) == 11
assert [row["id"] for row in register if row["severity"] == "P0" and row["status"] != "FIXED_LOCAL_VERIFIED"] == ["XA-09", "XA-10"]

weights = (10, 10, 10, 20, 15, 15, 5, 5, 5, 5)
rubric = (('5', '6', '5', '4', '5', '4', '7', '6', '5', '5'),
          ('5.5', '6', '5.5', '5', '5.5', '5', '8', '6', '5', '6'))
scores = tuple((sum(w * Decimal(n) for w, n in zip(weights, notes, strict=True)) / 100).quantize(
    Decimal('.00'), rounding=ROUND_HALF_UP) for notes in rubric)
assert sum(weights) == 100 and scores == (Decimal('4.90'), Decimal('5.53'))
for notes, declared in re.findall(r'\| ([0-5](?:/[0-5]){5}) \| ([0-9]+) \|', (HERE / 'ASSUMPTIONS.md').read_text()):
    assert sum(w * int(note) for w, note in zip((25, 25, 20, 15, 10, 5), notes.split('/'), strict=True)) / 5 == int(declared)

data = read(HERE / "data_after.json")
assert data['verified_demo_read_only'] and "mt5_error" not in data
assert [sum(i['inserted'] for i in p['instruments'].values()) for p in data['passes']] == [2236, 0]
assert data['sample']['common_closes'] == {'5': 275}
archives = [v for k, v in data.items() if k.endswith('.sqlite3')]
streams = [row for a in archives for row in a['streams']]
assert sum(x['n'] for x in streams) == 120406
assert all(x['n'] == x['distinct_keys'] and not x['invalid'] and not x['timely'] and not any(x['nulls'].values()) for x in streams)
assert sum(x['zero_real_volume'] for x in streams) == 102317
assert all(not a['duplicate_streams'] and not a['foreign_key_errors'] for a in archives)
assert data['treasury']['published_at'] is None and data['treasury']['scope'] == 'OBSERVATION_ONLY'

model = read(HERE / 'model_results.json')
before = read(HERE / 'before/model_results.json')
assert {k:v for k,v in before.items() if k != 'hashes'} == {k:v for k,v in model.items() if k != 'hashes'}
for minutes, expected in [('5', -.319), ('15', -.059)]:
    p = model['horizons'][minutes]['pooled']
    assert p['n'] == 1599 and sum(p['class_counts']) == p['n']
    assert round(100*(1-p['models']['cross']['brier']/p['models']['target']['brier']),3) == expected
assert len(model['exploratory_multiplicity']) == 16 and all(v['q_BY'] > .05 for v in model['exploratory_multiplicity'].values())

qa = read(HERE / 'quant_summary.json')
assert (qa['pearson']['n'],qa['spearman']['n'],qa['timing']['n'],qa['screen']['n'],qa['plans'],qa['candidates']) == (97,97,582,776,72,0)
assert read(HERE / 'ui_results.json')['completed']
assert not read(HERE / 'ui_results.json')['page_errors']
for path in ('perf_results.json', 'perf_after.json'):
    cases=read(HERE / path)['cases']
    assert [c['instruments'] for c in cases] == [10,16,50,100,250]
    assert sum(c['kernels']['shadow_one']['issued_intervals_scored'] +
               c.get('mission',{}).get('shadow_all',{}).get('issued_intervals_scored',0) for c in cases) == 620
assert read(HERE / 'npm_prod.json')['metadata']['vulnerabilities']['total'] == 0
assert read(HERE / 'npm_all.json')['metadata']['vulnerabilities']['critical'] == 1
v = read(HERE / 'challenge_after.json')
assert v['coffre']['reservations_meme_run'] == 1 and not v['coffre']['champs_vue_research_rejet']
assert not v['coffre']['politique_marche'] and v['shadow']['source_fermee'] == 'MARKET_SCHEDULE_BLOCKED'
assert len(v['coffre']['scores']) == 1 and v['coffre']['scores'][0]['state'] == 'REJECTED'
assert v['nul_persistant']['valides'] == 6 and v['shadow']['suivi']['missing'] == 31

before = read(HERE / 'services_before.json')
after = read(HERE / 'services_after.json')
for port in ('8800', '8801', '8812', '8813'):
    assert before[port]['/api/health']['pid'] == after[port]['pid']
assert after['8813']['predictions'] == 'NOT_QUALIFIED'

assert '1320 passed, 2 skipped' in (HERE/'pytest_before.txt').read_text()
assert '1340 passed, 2 skipped' in (HERE/'pytest_after.txt').read_text()
assert 'pass 107' in (HERE/'node_before.txt').read_text() and 'pass 108' in (HERE/'node_after.txt').read_text()
lines = (HERE/'final.sha256').read_text().splitlines()
for line in lines:
    digest, name = line.split('  ', 1)
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == digest, name
print(f"{len(DOCS)} rapports/notes et liens ; {len(lines)} empreintes de sources ; {len(register)} anomalies")
print(dict(Counter(row['status'] for row in register)))
print(f"Pondération {scores[0]} → {scores[1]} ; données, scores appariés, preuves du coffre, états UI et PID confirmés par artefacts.")
