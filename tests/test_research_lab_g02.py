import pytest


def test_g02_calendar_covers_unseen_years_only():
    from research.lab.g02 import g02_days

    days = g02_days()
    assert days[0] == '2022-01-03' and days[-1] == '2023-12-29'
    for holiday in ('2022-01-01', '2022-04-15', '2022-12-25', '2022-12-26', '2023-04-07'):
        assert holiday not in days
    assert all(d[:4] in ('2022', '2023') for d in days)


def test_path_efficiency_is_hand_derived():
    from research.lab.g02 import path_efficiency

    assert path_efficiency((1.0, 1.1, 1.05, 1.2)) == pytest.approx(0.2 / 0.3)
    assert path_efficiency((1.0, 1.1, 1.2)) == pytest.approx(1.0)
    assert path_efficiency((1.0, 1.0, 1.0)) == 0.0
    assert path_efficiency(None) is None


def test_efficiency_signal_follows_only_trending_paths():
    from research.lab.g02 import efficiency_signal

    assert efficiency_signal((1.0, 1.1, 1.2), 0.5) == 1
    assert efficiency_signal((1.1, 1.0), 0.5) == -1
    assert efficiency_signal((1.0, 1.1, 1.0), 0.5) == 0      # zero net move
    assert efficiency_signal((1.0, 1.1, 1.05, 1.2), 0.5) == 1  # 0.667 >= 0.5
    assert efficiency_signal((1.0, 1.1, 1.05, 1.2), 0.8) == 0  # 0.667 < 0.8
    assert efficiency_signal((1.0, 1.1, 1.2), 1.0) == 1


def test_lead_signal_transfers_other_pair_direction():
    from research.lab.g02 import lead_signal

    assert lead_signal((1.0, 1.05, 1.2)) == 1
    assert lead_signal((1.2, 1.05, 1.0)) == -1
    assert lead_signal((1.0, 1.05, 1.0)) == 0
    assert lead_signal((1.0, 1.05, 1.2), strength=0.15) == 1
    assert lead_signal((1.0, 1.05, 1.2), strength=0.25) == 0
    assert lead_signal(None) is None


def test_g02_score_is_causal_and_reports_missingness():
    from research.lab.g02 import g02_days, score_g02
    from research.lab.market import at

    rows = []
    for day in g02_days():
        start = at(day, 9)

        def bars(base):
            return [[start + i * 900000, base + 0.0001 * i, base + 0.0001 * i + 0.0002,
                     base + 0.0001 * i - 0.0002, base + 0.0001 * i] for i in range(16)]

        def h1(series):
            tail = series[-4:]
            return [tail[0][0], tail[0][1], max(b[2] for b in tail), min(b[3] for b in tail), tail[-1][4]]

        eurusd, gbpusd = bars(1.0), bars(1.2)
        rows.append(dict(
            day=day, eurusd=eurusd, eurusd_h1=h1(eurusd), gbpusd=gbpusd, gbpusd_h1=h1(gbpusd),
            entry=[[at(day, 13) + 1000, 1.0, 1.0001], [at(day, 13) + 2000, 1.0, 1.0001]],
            exit=[[at(day, 15) + 1000, 1.0, 1.0001], [at(day, 15) + 2000, 1.0, 1.0001]]))
    report, detail = score_g02(dict(rows=rows, specs={}, calls={'candles': 1}, elapsed_seconds=0.0),
                                'deadbeef', 'run-x', [dict(id='G02-H04', title='efficiency trend', decision='SELECTED',
                                                           score=80.0, ratings=[4, 4, 5, 5, 4, 5], datasets='x')])
    assert report['generation'] == 'G02'
    ids = {e['id'] for e in report['experiments']}
    assert {'G02-H04', 'G02-H08', 'G02-MOM', 'G02-CASH'} <= ids
    momentum = next(e for e in report['experiments'] if e['id'] == 'G02-MOM')
    # A flat market pays only costs: the momentum control must be negative.
    assert momentum['metrics']['net_usd'] is not None and momentum['metrics']['net_usd'] < 0
    assert detail['replay']


def test_g02_snapshot_denied_before_read(tmp_path):
    from research.lab.g02 import input_g02_snapshot

    with pytest.raises(ValueError, match='registered G02 snapshot'):
        input_g02_snapshot(tmp_path / 'never-open.json')


def test_capacity_bound_is_the_best_ex_post_side_and_non_tradable():
    from research.lab.g02 import capacity_bound

    rows = [
        dict(day='2023-01-03', entry=[[1000, 1.0, 1.0001], [1000, 1.0, 1.0001]],
             exit=[[7200000, 1.01, 1.0101], [7200000, 1.01, 1.0101]]),   # long gains
        dict(day='2023-01-04', entry=[[1000, 1.01, 1.0101], [1000, 1.01, 1.0101]],
             exit=[[7200000, 1.0, 1.0001], [7200000, 1.0, 1.0001]]),      # short gains
    ]
    bound = capacity_bound(rows, 10000, 30)
    assert bound['base_usd'] > 0 and bound['stress_usd'] > 0
    long_only = capacity_bound(rows[:1], 10000, 30)['base_usd']
    assert bound['base_usd'] >= long_only > 0
