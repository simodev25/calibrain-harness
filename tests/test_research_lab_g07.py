import pytest


def test_reversal_positions_are_the_inverse_of_trend():
    from research.lab.g07 import reversal_positions

    closes = [1.0, 1.1, 1.2, 1.1, 1.0, 1.1]
    # lookback=1: long when yesterday fell
    assert reversal_positions(closes, 1, 'long_short') == [0, -1, -1, 1, 1, -1]
    assert reversal_positions(closes, 1, 'long_flat') == [0, 0, 0, 1, 1, 0]
    assert reversal_positions([1.0, 2.0, 3.0], 2, 'long_short') == [0, 0, -1]


def test_best_weekday_is_fitted_on_development_only():
    from research.lab.g07 import best_weekday

    dates = ['2024-01-01', '2024-01-02', '2024-01-08', '2024-01-09']  # Mon, Tue, Mon, Tue
    returns = [0.01, -0.01, 0.02, -0.02]
    assert best_weekday(dates, returns) == 0  # Monday mean positive, Tuesday negative
    assert best_weekday(dates[:2], returns[:2]) == 0


def test_study_g07_builds_reversal_and_dow_and_controls():
    from research.lab.g07 import study_g07

    bars = {}
    for j, sym in enumerate(('EURUSD.pro', 'GBPUSD.pro', 'USDJPY.pro', 'AUDUSD.pro', 'USDCAD.pro', 'NZDUSD.pro')):
        bars[sym] = [[i * 86_400_000 + 1_100_000_000_000, 1.0 + 0.01 * (i % 5), 1.0 + 0.01 * (i % 5),
                      1.0 + 0.01 * (i % 5), 1.0 + 0.01 * (i % 5), 100, 5, 0] for i in range(1200)]
    report, detail = study_g07(dict(schema=1, bars=bars, calls={'x': 1}, elapsed_seconds=0.0), 'deadbeef', 'run-g07',
                               [dict(id='G07-MR-5', title='reversal', decision='SELECT', score=80.0,
                                     ratings=[4, 3, 5, 5, 2, 5], datasets='x')])
    assert report['generation'] == 'G07'
    ids = {e['id'] for e in report['experiments']}
    assert {'G07-MR-5', 'G07-DOW', 'G07-BH', 'G07-CASH'} <= ids
    assert next(e for e in report['experiments'] if e['id'] == 'G07-CASH')['metrics']['net_return'] == 0.0
    assert 'dow_weekday' in report and detail['series']
