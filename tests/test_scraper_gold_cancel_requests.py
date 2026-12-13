"""Request outcomes do not release an order or its reservation."""
import os
from pathlib import Path

import pytest

from research.ea_analysis.scraper_gold import engine
from research.ea_analysis.scraper_gold.request_audit import reference
from research.ea_analysis.scraper_gold.rank_audit import ts


def test_closed_session_keeps_due_orders_for_retries_and_monday_cancel():
    # Quiet tape around a single H1 high. No B or C buy stop can fill.
    friday = ts('2024.03.08 21:00:00')
    sunday = ts('2024.03.10 23:05:00')
    monday = ts('2024.03.11 00:05:00')
    rows = {}
    for i in range(31):
        t = friday - (30-i)*3600
        o = 4100 if i == 30 else 4000
        high = 5500 if i == 16 else max(o, 4010)
        # 20h closes at 4011, above the quiet highs, but is not a new H1 pivot.
        if i in (27, 28, 29):
            high = 4030 - i + 27
        close = 4011 if i == 29 else o
        rows[t] = t, o, high, 3990, close, 10, 10
    rows[sunday] = sunday, 4100, 4110, 4090, 4100, 10, 3
    rows[monday] = monday, 4100, 4110, 4090, 4100, 10, 5
    kwargs = dict(start=friday, end=monday+60, engines='BC', details=True)
    market, balance = engine.replay(rows, **kwargs)
    ordered, extended_balance = engine.replay(rows, **kwargs, cancel_requests=True)
    assert extended_balance == balance
    assert [r for r in ordered if r[1] != 'cancel_failed'] == market
    failures = [r for r in ordered if r[1] == 'cancel_failed']
    # A closed bar's first tick repeats the first two due orders inside the
    # native's six-request budget (E168 03.10/03.17/03.24, E183 03.09/03.16/03.23).
    assert [(r[0] - sunday, r[5]) for r in failures] == [(0,'B'), (0,'C'), (0,'B'), (0,'C'), (30,'B'), (59,'B')]
    assert failures[0][2:] == (1, 5050, 100, 'B', 'buy', 4150, 7550, 'Market closed')
    assert all(any(e[0:3] == (monday, 'cancel', r[2]) for e in market) for r in failures)


def test_sgv2_through_early_b_fill_including_closed_market_requests():
    root = Path(os.environ.get('SG_REF_DIR', '/private/var/folders/jr/d08_yqr53x3297nzbj5c_ccw0000gn/T/opencode'))
    folder = root / 'sg-e168.HOLDOUT/sealed'
    history = Path.home() / 'Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/MT5-sg/bases/OANDATMS-MT5/history/GOLD.pro'
    if not (folder / 'sha256.json').is_file() or not (history / '2024.hcc').is_file():
        pytest.skip('Requires the sealed E168 archive and dedicated tester history')
    start, end = ts('2024.03.04 00:00:00'), ts('2024.03.12 18:59:41')
    native, _ = reference(folder, 'sgv2a')
    expected = [r for r in native if r[0] < end]
    assert len(expected) == 847 and sum(r[1] == 'cancel_failed' for r in expected) == 456
    got, _ = engine.replay(engine.load_rows(history, start, end), start=start, end=end,
                           details=True, cancel_requests=True)
    # This prefix run has its own synthetic end-of-test sweep; the native run continues.
    assert [r for r in got if r[1] != 'cancel_eot'] == expected


def test_sgv2_full_window_matches_the_native_projection():
    """The whole E168 window, refusals and Sunday retries included."""
    root = Path(os.environ.get('SG_REF_DIR', '/private/var/folders/jr/d08_yqr53x3297nzbj5c_ccw0000gn/T/opencode'))
    folder = root / 'sg-e168.HOLDOUT/sealed'
    history = Path.home() / 'Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/MT5-sg/bases/OANDATMS-MT5/history/GOLD.pro'
    if not (folder / 'sha256.json').is_file() or not (history / '2024.hcc').is_file():
        pytest.skip('Requires the sealed E168 archive and dedicated tester history')
    start, end = ts('2024.03.04 00:00:00'), ts('2024.06.04 00:00:00')
    native, native_balance = reference(folder, 'sgv2a')
    got, balance = engine.replay(engine.load_rows(history, start, end), start=start, end=end,
                                 details=True, cancel_requests=True, refusals=True)
    assert len(native) == 2591 and sum(r[1] == 'cancel_failed' for r in native) == 1151
    assert got == native
    assert balance == native_balance


def test_e183_a_sell_filled_inside_the_spread_closes_at_market():
    """A trail the broker would reject stays virtual and closes at market."""
    root = Path(os.environ.get('SG_REF_DIR', '/private/var/folders/jr/d08_yqr53x3297nzbj5c_ccw0000gn/T/opencode'))
    stages = sorted(root.glob('sg-e183.HOLDOUT.*'))
    history = Path.home() / 'Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/MT5-sg/bases/OANDATMS-MT5/history/GOLD.pro'
    if not stages or not (stages[0] / 'proof/sha256.json').is_file() or not (history / '2025.hcc').is_file():
        pytest.skip('Requires the sealed E183 archive and dedicated tester history')
    start, end = ts('2025.03.02 00:00:00'), ts('2025.06.02 00:00:00')
    got, _ = engine.replay(engine.load_rows(history, start, end), start=start, end=end,
                           details=True, cancel_requests=True, refusals=True)
    at = [r for r in got if r[0] == ts('2025.04.07 00:07:00')]
    assert [(r[1], r[3]) for r in at] == [('market_close', 301712), ('deal_out', 301712)]
