import pytest


def test_tsmom_positions_are_causal_long_flat():
    from research.lab.daily import tsmom_positions

    closes = [1.0, 1.1, 1.2, 1.1, 1.0, 1.1]
    # lookback=1: position at i depends only on close[i] vs close[i-1]
    assert tsmom_positions(closes, 1, 'long_flat') == [0, 1, 1, 0, 0, 1]
    assert tsmom_positions(closes, 1, 'long_short') == [0, 1, 1, -1, -1, 1]


def test_tsmom_positions_respect_lookback_warmup():
    from research.lab.daily import tsmom_positions

    closes = [1.0, 2.0, 3.0, 4.0]
    # lookback=2: first usable index is 2
    assert tsmom_positions(closes, 2, 'long_flat') == [0, 0, 1, 1]


def test_strategy_returns_apply_previous_position_and_cost():
    from research.lab.daily import strategy_returns

    closes = [100.0, 110.0, 99.0, 108.9]
    pos = [0, 1, 1, -1]  # previous position applied to today's return
    gross, net, turnover = strategy_returns(closes, pos, cost_bp=0.0)
    # day1: pos0=0 -> 0 ; day2: pos1=1 * (99/110-1) ; day3: pos2=1 * (108.9/99-1)
    assert gross[1] == pytest.approx(0.0)
    assert gross[2] == pytest.approx(99.0 / 110.0 - 1)
    assert gross[3] == pytest.approx(108.9 / 99.0 - 1)
    assert turnover == pytest.approx((abs(1 - 0) + abs(1 - 1) + abs(-1 - 1)) / 3)
    gross2, net2, _ = strategy_returns(closes, pos, cost_bp=10.0)
    assert net2[2] == pytest.approx(gross2[2] - 10.0 / 10000)   # a flip at day3 charges one cost


def test_daily_metrics_reports_annualized_sharpe_and_drawdown():
    from research.lab.daily import daily_metrics

    m = daily_metrics([0.001] * 252, periods=252)
    assert m['net_return'] > 0 and m['ann_vol'] == 0 and m['sharpe'] is None  # constant -> no vol
    m2 = daily_metrics([0.002, -0.001] * 126, periods=252)
    assert m2['n'] == 252 and m2['max_dd'] <= 0 and m2['hit'] == pytest.approx(0.5)


def test_study_smoke_builds_variants_and_controls():
    from research.lab.daily import study_daily

    data = dict(schema=1, bars={'EURUSD.pro': [[i * 86_400_000 + 1_100_000_000_000, 1.0 + 0.001 * i, 1.0 + 0.001 * i,
                                                1.0 + 0.001 * i, 1.0 + 0.001 * i, 100, 5, 0] for i in range(900)]},
                calls={'x': 1}, elapsed_seconds=0.0)
    report, detail = study_daily(data, 'deadbeef', 'run-g06',
                                 [dict(id='G06-TSMOM-252-LF', title='tsmom', decision='SELECT', score=80.0,
                                       ratings=[4, 3, 5, 5, 3, 5], datasets='x')])
    assert report['generation'] == 'G06'
    ids = {e['id'] for e in report['experiments']}
    assert {'G06-TSMOM-252-LF', 'G06-BH', 'G06-CASH'} <= ids
    assert next(e for e in report['experiments'] if e['id'] == 'G06-CASH')['metrics']['net_return'] == 0.0
    assert detail['series']
