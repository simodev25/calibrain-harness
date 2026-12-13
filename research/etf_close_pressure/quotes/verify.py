"""Offline integrity, schedule, wall-clock, missingness and join checks. No SDK."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
NY, WARSAW = ZoneInfo('America/New_York'), ZoneInfo('Europe/Warsaw')
POINTS = {'pre': ('15:45:00', -1), 'en1': ('15:45:01', 1), 'en2': ('15:45:02', 1),
          'pre1559': ('15:59:00', -1), 'ex1': ('15:59:01', 1), 'ex2': ('15:59:02', 1),
          'close': ('16:00:00', -1)}
FIELDS = ('bid', 'ask', 'utc', 'age_ms', 'flags')


def rows(name):
    with (HERE / name).open(newline='') as f:
        return list(csv.DictReader(f))


def verify():
    manifest = json.loads((HERE / 'capture.json').read_text())
    for name, digest in manifest['sha256'].items():
        assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest, name
    assert manifest['before'] == manifest['after']
    identity = manifest['after']
    assert (identity['server'], identity['mode'], identity['symbol']) == ('OANDATMS-MT5', 'demo', 'US500.pro')
    assert identity['connected'] and identity['visible'] and identity['selected']
    data, sessions = rows('broker.csv'), rows('sessions.csv')
    assert len(data) == len(sessions) == manifest['sessions'] == 1496
    dates = [r['date'] for r in sessions]
    assert dates == sorted(set(dates)) and dates[0] == '2020-01-02' and dates[-1] == '2025-12-31'
    assert '2025-01-09' not in dates and '2025-11-28' not in dates
    counts, years = defaultdict(Counter), defaultdict(Counter)
    previous = {}
    for r, session in zip(data, sessions):
        day = r['date']; year = day[:4]
        assert r['symbol'] == 'US500.pro' and all(r[k] == v for k, v in session.items())
        years[year]['sessions'] += 1
        for key, (clock, sign) in POINTS.items():
            anchor = datetime.fromisoformat(day + 'T' + clock).replace(tzinfo=NY)
            assert anchor.astimezone(WARSAW).utcoffset() == timedelta(seconds=int(r['warsaw_utc_offset_s']))
            status = r[key + '_status']; counts[key][status] += 1
            if status != 'ok':
                assert status in ('empty_range', 'no_tick_in_window', 'sdk_no_history', 'invalid_boundary_tick')
                assert all(not r[f'{key}_{k}'] for k in FIELDS)
                continue
            years[year][key] += 1
            bid, ask = [Decimal(r[f'{key}_{k}']) for k in ['bid', 'ask']]
            assert bid.is_finite() and ask.is_finite() and 0 < bid <= ask
            stamp = datetime.fromisoformat(r[key + '_utc'].replace('Z', '+00:00'))
            age = int(r[key + '_age_ms'])
            assert (stamp-anchor) == timedelta(milliseconds=sign*age)
            assert int(sign == -1 and key != 'close') <= age <= (10000 if sign == 1 else 30000)
            assert int(r[key + '_flags']) & 6
        for a, b in [('en1', 'en2'), ('ex1', 'ex2')]:
            if r[a + '_utc'] and r[b + '_utc']:
                assert r[a + '_utc'] <= r[b + '_utc']
                if int(r[a + '_age_ms']) >= 1000:
                    assert all(r[a+'_'+f] == r[b+'_'+f] for f in ('bid', 'ask', 'flags', 'utc'))
        source = previous.get(r['prior_session_date'])
        counts['prior_close'][r['prior_close_status']] += 1
        if source:
            assert all(r['prior_close_' + k] == source['close_' + k] for k in (*FIELDS, 'status'))
        else:
            assert all(not r['prior_close_' + k] for k in FIELDS)
            assert r['prior_close_status'] == ('prior_out_of_range' if day == dates[0] else 'prior_not_full')
        years[year]['prior_close'] += int(r['prior_close_status'] == 'ok')
        years[year]['all_five'] += int(all(r[k + '_status'] == 'ok' for k in ('pre','en1','en2','ex1','ex2')))
        previous[day] = r
    assert counts == manifest['coverage'] and sum(manifest['calls'].values()) == 3*len(data)
    fields = ['sessions', *POINTS, 'prior_close', 'all_five']
    print(','.join(['year', *fields]))
    for y, c in years.items():
        print(','.join([y, *[str(c[k]) for k in fields]]))
    print(','.join(['total', *[str(sum(c[k] for c in years.values())) for k in fields]]))


if __name__ == '__main__':
    verify()
