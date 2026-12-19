import asyncio
import json
import os
import subprocess
from datetime import UTC, datetime, timedelta

import pytest


def fixture(first, count):
    return [[int((first + timedelta(minutes=i * 15)).timestamp()), 1.2, 1.3, 1.1, 1.2, 10]
            for i in range(count)]


def test_clock_and_holdout_never_take_future_bars():
    from ctb.qlib_backtest.dataset import Snapshot, split

    bars = fixture(datetime(2026, 12, 7, tzinfo=UTC), 4 * 96)
    snap = Snapshot('sample', '2026-12-07', '2026-12-10', tuple(map(tuple, bars)))
    window = split(snap, '2026-12-07', '2026-12-10', minimum=(1, 1))
    first = window.train[0]
    assert first.signal == bars[5][0]
    assert first.entry == first.signal + 900
    assert first.exit == first.entry + 900
    assert max(row.exit for row in window.train) < window.test_start
    assert min(row.signal for row in window.test) >= window.test_start
    with pytest.raises(ValueError, match='incomplète'):
        split(Snapshot('sample', snap.start, snap.end, snap.bars[:-2]), snap.start, snap.end, minimum=(1, 1))


def test_snapshot_rejects_missing_weekday_bar_and_accepts_weekend(tmp_path):
    from ctb.qlib_backtest.dataset import load, write_snapshot

    bars = fixture(datetime(2026, 12, 4, 21, 30, tzinfo=UTC), 2)
    bars += fixture(datetime(2026, 12, 6, 22, tzinfo=UTC), 3)
    path = tmp_path / 'candles.json'
    write_snapshot(path, bars)
    assert len(load(path).bars) == 5
    write_snapshot(path, bars[:3] + bars[4:])
    with pytest.raises(ValueError, match='missing'):
        load(path)


def test_api_lists_history_even_without_worker(tmp_path):
    asyncio.run(check_api_lists_history_even_without_worker(tmp_path))


async def check_api_lists_history_even_without_worker(tmp_path):
    from aiohttp import web
    from aiohttp.test_utils import TestClient, TestServer
    from ctb.qlib_backtest.routes import register

    runs = tmp_path / 'runs'
    run = runs / ('1' * 32)
    run.mkdir(parents=True)
    (run / 'state.json').write_text(json.dumps({'id': run.name, 'status': 'failed', 'created': 123}))
    async with TestClient(TestServer(register(web.Application(), tmp_path))) as client:
        res = await client.get('/api/qlib-backtests/catalog')
        assert res.status == 200
        assert (await res.json())['ready'] is False
        res = await client.get('/api/qlib-backtests/runs')
        assert (await res.json()) == [{'id': run.name, 'status': 'failed', 'created': 123}]
        res = await client.post('/api/qlib-backtests/runs', json={'preview_id': 'abc'})
        assert res.status == 503


def test_run_cancelled_before_worker_starts_never_publishes_report(tmp_path):
    from ctb.qlib_backtest.dataset import load, write_snapshot
    from ctb.qlib_backtest.routes import Jobs

    async def check():
        jobs = Jobs(tmp_path)
        first = datetime(2026, 11, 23, tzinfo=UTC)
        bars = []
        for week in range(4):
            bars.extend(fixture(first + timedelta(weeks=week), 5 * 96 - 8))
            if week < 3:
                bars.extend(fixture(first + timedelta(weeks=week, days=6, hours=22), 8))
        for i, row in enumerate(bars):
            row[1] += (i % 2) * .01
        write_snapshot(jobs.snapshot, bars)
        dataset = load(jobs.snapshot)
        p = jobs.preview({'dataset_id': dataset.digest, 'start': dataset.start, 'end': dataset.end, 'cost_bps': 1})
        state = jobs.start(p['id'])
        await jobs.stop()
        got = jobs.state(state['id'], report=True)
        assert got['status'] == 'cancelled'
        assert 'report' not in got
        assert not (jobs.runs / state['id'] / 'worker.log').exists()

    asyncio.run(check())


def test_native_qlib_prices_fills_and_fees(tmp_path):
    python = os.environ.get('CTB_TEST_QLIB_PYTHON')
    upstream = os.environ.get('CTB_TEST_QLIB_UPSTREAM')
    if not (python and upstream):
        pytest.skip('Native Qlib integration uses its own Python and checkout')
    proc = subprocess.run([python, '-B', '-c', '''
from pathlib import Path
from datetime import datetime, UTC
from ctb.qlib_backtest.dataset import Snapshot, Observation
from ctb.qlib_backtest.worker import simulate
import sys, math

at = int(datetime(2026, 12, 7, 9, 0, tzinfo=UTC).timestamp())
bars = [(at + 900*i, op, op * 1.05, op * .95, op*1.02, 10)
        for i, op in enumerate((1., 1.00, 1.25, 1.50, 1.75, 1.))]
shot = Observation(at+900, at+1800, at+2700, (), 1)
result = simulate(Snapshot('sample', '', '', tuple(bars)), [shot], [0.8], 10., Path(sys.argv[1]), Path(sys.argv[2]))
fills = result['fills']
assert [(r['at'], r['side'], r['price']) for r in fills] == [(at+1800, 'buy', 1.25), (at+2700, 'sell', 1.50)], fills
assert math.isclose(fills[0]['fee'], .095, rel_tol=1e-8), fills
assert math.isclose(fills[1]['fee'], .114, rel_tol=1e-8), fills
assert math.isclose(result['net_return_pct'], 18.791, rel_tol=1e-8), result
assert math.isclose(result['gross_return_pct'], 19.0, rel_tol=1e-8), result
assert result['curve'][0]['at'] == shot.signal + 900
empty = simulate(Snapshot('sample', '', '', tuple(bars)), [shot], [0.5], 10., Path(sys.argv[1]), Path(sys.argv[2]), initialized=True)
assert empty['fills'] == [] and empty['trades'] == 0 and empty['cost_points'] == 0
assert all(p['net'] == p['gross'] == 100. for p in empty['curve']), empty
''', upstream, str(tmp_path)], capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_archive_export_does_not_create_sidecars(tmp_path):
    import sqlite3
    from scripts.qlib_export_archive import export

    archive = tmp_path / 'example.backtests.sqlite3'
    db = sqlite3.connect(archive)
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('CREATE TABLE previews (id, data)')
    db.close()
    with pytest.raises(ValueError, match='Preview not found'):
        export(archive, 'missing', tmp_path / 'out.json')
    assert list(tmp_path.iterdir()) == [archive]
