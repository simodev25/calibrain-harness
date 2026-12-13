"""Offline integrity checks for the NATGAS.pro X22 quote snapshots. No SDK, no network.

Checks: manifest hashes, demo identity, calendar completeness, key uniqueness, quote-pair
validity, tolerance-bounded timestamps, and pre/plus1/plus2/asof ordering. Also reconciles
the manifest counts against the CSV and prints a per-hour ok/missing summary.
"""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
UTC = timezone.utc
TARGETS = []
for _h in range(13, 24):
    TARGETS.append(f'{_h:02d}:00')
    if _h < 23:
        TARGETS.append(f'{_h:02d}:30')
ROBUST = ('15:00', '16:00', '17:00', '18:00')
KINDS = ('pre', 'plus1', 'plus2', 'asof')
DELAY = dict(pre=0, plus1=1000, plus2=2000, asof=0)
FIELDS = ('bid', 'ask', 'tick_utc', 'age_ms', 'flags')
MISSING = ('no_history', 'no_tick_in_window', 'invalid_quote')


def rows(name):
    with (HERE / name).open(newline='') as f:
        return list(csv.DictReader(f))


def verify():
    manifest = json.loads((HERE / 'capture.json').read_text())
    for name, digest in manifest['sha256'].items():
        assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest, name
    assert manifest['before'] == manifest['after']
    identity = manifest['after']
    assert (identity['server'], identity['mode'], identity['symbol']) == ('OANDATMS-MT5', 'demo', 'NATGAS.pro')
    assert identity['connected'] and identity['visible'] and identity['selected'] and identity['profit_currency'] == 'USD'
    assert manifest['targets_utc'] == TARGETS and list(manifest['robust_asof_utc']) == list(ROBUST)
    assert manifest['tolerance_ms'] == dict(pre=30000, post=10000)
    assert manifest['history']['first_tick_utc'], 'history depth missing'
    assert manifest['history']['first_day_with_ticks'] >= '2018-06-01'
    dates = [r['date'] for r in rows('dates.csv')]
    assert dates == manifest['calendar'] and dates == sorted(set(dates)) and len(dates) == manifest['dates'] == 180
    assert dates[0] == '2020-12-01' and dates[89] == '2021-02-28' and dates[90] == '2022-12-01' and dates[-1] == '2023-02-28'
    data = rows('broker.csv')
    assert len(data) == manifest['rows'] == len(dates) * 67
    seen, kind_counts = set(), defaultdict(Counter)
    byhour, bydayhour = defaultdict(Counter), defaultdict(Counter)
    for r in data:
        key = (r['date'], r['snapshot_utc_target'], r['kind'])
        assert key not in seen, f'duplicate key {key}'
        seen.add(key)
        day, bnd = r['date'], r['snapshot_utc_target']
        assert day in manifest['calendar'] and bnd == f'{day}T{bnd[11:]}'
        hm = bnd[11:16]
        assert hm in TARGETS
        assert r['kind'] in (KINDS if hm in ROBUST else ('pre', 'plus1', 'plus2'))
        target = datetime.fromisoformat(bnd.replace('Z', '+00:00'))
        kind_counts[r['kind']][r['status']] += 1
        byhour[int(bnd[11:13])][r['status']] += 1
        bydayhour[(day, int(bnd[11:13]))][r['status']] += 1
        if r['status'] != 'ok':
            assert r['status'] in MISSING, r['status']
            assert all(not r[k] for k in FIELDS)
            continue
        bid, ask = Decimal(r['bid']), Decimal(r['ask'])
        assert bid.is_finite() and ask.is_finite() and 0 < bid <= ask
        assert int(r['flags']) & 6
        tick = datetime.fromisoformat(r['tick_utc'].replace('Z', '+00:00'))
        age = int(r['age_ms'])
        off = timedelta(milliseconds=DELAY[r['kind']])
        if r['kind'] == 'pre':
            assert tick < target and age == round((target - tick).total_seconds() * 1000)
            assert 1 <= age <= 30000
        else:
            anchor = target + off
            assert tick >= anchor and age == round((tick - anchor).total_seconds() * 1000)
            assert 0 <= age <= 10000
    # Ordering within each (date, boundary) group.
    grouped = defaultdict(dict)
    for r in data:
        if r['status'] == 'ok':
            grouped[(r['date'], r['snapshot_utc_target'])][r['kind']] = r
    reused = 0
    for g in grouped.values():
        one, two = g.get('plus1'), g.get('plus2')
        if one and two:
            assert one['tick_utc'] <= two['tick_utc']
            if int(one['age_ms']) >= 1000:   # +1s and +2s selected the same update
                assert one['tick_utc'] == two['tick_utc'] and one['bid'] == two['bid'] and one['ask'] == two['ask']
                reused += 1
        p = g.get('pre')
        if p and one:
            assert p['tick_utc'] <= one['tick_utc']
    # Reconcile manifest against the CSVs.
    assert {k: dict(v) for k, v in kind_counts.items()} == manifest['kind_counts']
    assert {str(h): dict(byhour[h]) for h in range(13, 24)} == manifest['coverage']
    calls = sum(manifest['calls'].values())
    assert calls == 21 * len(dates) == 3780
    cov = rows('coverage.csv')
    assert len(cov) == len(dates) * 11
    for c in cov:
        ok, missing = int(c['ok']), int(c['missing'])
        h = bydayhour[(c['date'], int(c['hour_utc']))]
        assert ok == h['ok'] and missing == sum(v for s, v in h.items() if s != 'ok')
    print(f'files hashed: {len(manifest["sha256"])}; dates: {len(dates)}; rows: {len(data)}; '
          f'ok: {sum(kind_counts[k]["ok"] for k in KINDS)}; reused +1/+2 pairs: {reused}')
    print('hour  ok  missing')
    for h in range(13, 24):
        miss = sum(v for s, v in byhour[h].items() if s != 'ok')
        print(f'{h:>4}  {byhour[h]["ok"]:>5}  {miss:>7}')
    print(','.join(['kind', *MISSING, 'ok']))
    for k in KINDS:
        c = kind_counts[k]
        print(','.join([k, *[str(c[m]) for m in MISSING], str(c['ok'])]))
    print('OK')


if __name__ == '__main__':
    verify()
