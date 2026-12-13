import pytest


def test_g04_calendar_and_basket():
    from research.lab.g04 import g04_days, SYMBOLS

    days = g04_days()
    assert days[0] == '2023-01-02' and days[-1] == '2024-12-31'
    assert all(d[:4] in ('2023', '2024') for d in days)
    assert len(SYMBOLS) == 6 and SYMBOLS[0] == 'EURUSD.pro'


def test_cross_sectional_signal_ranks_extremes():
    from research.lab.g04 import cross_sectional_signal

    returns = {'A': .02, 'B': .01, 'C': 0.0, 'D': -.01, 'E': -.02, 'F': .005}
    long, short = cross_sectional_signal(returns, 2)
    assert long == ('A', 'B') and short == ('D', 'E')
    long, short = cross_sectional_signal(returns, 1)
    assert long == ('A',) and short == ('E',)
    assert cross_sectional_signal({'A': .01, 'B': .02}, 2) is None      # not enough breadth
    assert cross_sectional_signal({}, 1) is None


def test_random_control_is_deterministic_and_matched():
    from research.lab.g04 import random_signal

    returns = {'A': .02, 'B': .01, 'C': 0.0, 'D': -.01, 'E': -.02, 'F': .005}
    first = random_signal(returns, 2, seed=7)
    assert first == random_signal(returns, 2, seed=7)
    long, short = first
    assert len(long) == 2 and len(short) == 2 and not (set(long) & set(short))


def test_g04_score_builds_panel_portfolio_with_controls():
    from research.lab.g04 import g04_days, score_g04, SYMBOLS
    from research.lab.market import at

    rows = []
    for day in g04_days():
        start = at(day, 9)
        pairs = {}
        for j, sym in enumerate(SYMBOLS):
            drift = 0.0001 * (j + 1)
            bars = [[start + i * 900000, 1.0 + drift * i, 1.0 + drift * i + 0.0002,
                     1.0 + drift * i - 0.0002, 1.0 + drift * i] for i in range(16)]
            tail = bars[-4:]
            h1 = [tail[0][0], tail[0][1], max(b[2] for b in tail), min(b[3] for b in tail), tail[-1][4]]
            pairs[sym] = dict(path=bars, h1=h1,
                              entry=[[at(day, 13) + 1000, 1.0, 1.0001], [at(day, 13) + 2000, 1.0, 1.0001]],
                              exit=[[at(day, 15) + 1000, 1.0, 1.0001], [at(day, 15) + 2000, 1.0, 1.0001]])
        rows.append(dict(day=day, pairs=pairs))
    report, detail = score_g04(dict(rows=rows, specs={}, calls={'x': 1}, elapsed_seconds=0.0), 'deadbeef', 'run-g04',
                               [dict(id='G04-XS-2', title='xs momentum', decision='SELECT', score=80.0,
                                     ratings=[4, 4, 5, 5, 4, 5], datasets='x')])
    assert report['generation'] == 'G04'
    ids = {e['id'] for e in report['experiments']}
    assert {'G04-XS-2', 'G04-RAND', 'G04-CASH'} <= ids
    assert next(e for e in report['experiments'] if e['id'] == 'G04-CASH')['metrics']['net_usd'] == 0.0
    assert detail['replay'] and 'capacity' in report


def test_g04_snapshot_denied_before_read(tmp_path):
    from research.lab.g04 import input_g04_snapshot

    with pytest.raises(ValueError, match='registered G04 snapshot'):
        input_g04_snapshot(tmp_path / 'never-open.json')
