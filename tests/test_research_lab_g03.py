import pytest


def test_g03_calendar_is_a_fresh_unused_window_before_the_holdout():
    from research.lab.g03 import g03_days

    days = g03_days()
    assert days[0] == '2026-01-02' and days[-1] == '2026-11-30'
    for holiday in ('2026-01-01', '2026-04-03'):
        assert holiday not in days
    assert all(d[:4] == '2026' for d in days)
    assert days[-1] < '2026-12-07'  # never enters the reserved prospective holdout


def test_g03_rules_are_frozen_from_g02_not_refit():
    import json
    from pathlib import Path
    from research.lab import g03

    g02 = json.loads(Path('data/research-lab/runs/G02.json').read_bytes())['report']
    assert g03.REGIME_CUT == g02['regime_training_threshold']
    assert g03.LEAD_THRESHOLDS == g02['lead_thresholds']
    assert [p for f, p in g03.ARMS.values() if f == 'efficiency'] == [.5, .4, .6]


def test_g03_score_is_causal_frozen_rule_with_controls():
    from research.lab.g03 import g03_days, score_g03
    from research.lab.market import at

    rows = []
    for day in g03_days():
        start = at(day, 9)

        def bars(base):
            return [[start + i * 900000, base + 0.0001 * i, base + 0.0001 * i + 0.0002,
                     base + 0.0001 * i - 0.0002, base + 0.0001 * i] for i in range(16)]

        def h1(series):
            tail = series[-4:]
            return [tail[0][0], tail[0][1], max(b[2] for b in tail), min(b[3] for b in tail), tail[-1][4]]

        eurusd, gbpusd = bars(1.0), bars(1.2)
        rows.append(dict(day=day, eurusd=eurusd, eurusd_h1=h1(eurusd), gbpusd=gbpusd, gbpusd_h1=h1(gbpusd),
                         entry=[[at(day, 13) + 1000, 1.0, 1.0001], [at(day, 13) + 2000, 1.0, 1.0001]],
                         exit=[[at(day, 15) + 1000, 1.0, 1.0001], [at(day, 15) + 2000, 1.0, 1.0001]]))
    report, detail = score_g03(dict(rows=rows, specs={}, calls={'x': 1}, elapsed_seconds=0.0), 'deadbeef', 'run-g03',
                               [dict(id='G03-H04', title='frozen efficiency', decision='CONFIRM', score=80.0,
                                     ratings=[4, 4, 5, 5, 4, 5], datasets='x')])
    assert report['generation'] == 'G03'
    assert {'G03-H04', 'G03-MOM', 'G03-CASH'} <= {e['id'] for e in report['experiments']}
    momentum = next(e for e in report['experiments'] if e['id'] == 'G03-MOM')
    assert momentum['metrics']['net_usd'] is not None and momentum['metrics']['net_usd'] < 0
    assert 'capacity_bound' in report and detail['replay']


def test_g03_snapshot_denied_before_read(tmp_path):
    from research.lab.g03 import input_g03_snapshot

    with pytest.raises(ValueError, match='registered G03 snapshot'):
        input_g03_snapshot(tmp_path / 'never-open.json')
