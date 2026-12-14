"""Scraper Gold as a Backtest model: scope, wiring and the event journal."""
import asyncio
from dataclasses import replace
from datetime import datetime, timezone

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
import pytest

from ctb.backtest import scraper_gold
from ctb.backtest.history import Candle, Period
from ctb.backtest.journal import BacktestJournal, Budget, JobError
from ctb.backtest.playback import playback_page
from ctb.backtest.routes import register_backtest_routes
from ctb.backtest.runtime import runtime_manifest
from ctb.backtest.service import BacktestService
from ctb.config import Settings
from test_backtest_jobs import dataset


class Ready(scraper_gold.ScraperGoldProvider):
    available = True


def test_scraper_gold_manifest_scope_is_the_listed_symbols_on_m15(tmp_path):
    s = Settings(db_path=tmp_path / 'live.db')
    d = dataset()
    for symbol in ('GOLD.pro', 'SILVER.pro', 'OILWTI.pro'):
        gold = replace(d.request, symbol=symbol, timeframe='15')
        m = runtime_manifest(s, gold, None, model='scraper-gold', calendar_mode='disabled')
        assert m['model'] == 'scraper-gold'
        assert ('Approximation' in ' '.join(m['context'])) is (symbol != 'GOLD.pro')
    gold = replace(d.request, symbol='GOLD.pro', timeframe='15')
    assert 'policy_version' not in runtime_manifest(s, gold, None, model='scraper-gold', calendar_mode='disabled')
    for bad in (replace(gold, symbol='EURUSD.pro'), replace(gold, timeframe='5')):
        with pytest.raises(ValueError, match='Scraper Gold'):
            runtime_manifest(s, bad, None, model='scraper-gold', calendar_mode='disabled')


def test_scraper_clone_models_are_scoped_to_their_symbol(tmp_path):
    from ctb.backtest import scraper_clone
    s = Settings(db_path=tmp_path / 'live.db')
    d = dataset()
    start = int(datetime(2026, 6, 1, tzinfo=timezone.utc).timestamp()) * 1000
    for model, symbol in scraper_clone.CLONES.items():
        req = replace(d.request, symbol=symbol, timeframe='15', period=Period(start, start + 86_400_000))
        assert scraper_clone.PARAMS[model]['offsets'] == scraper_gold_module_offsets()
        assert runtime_manifest(s, req, None, model=model, calendar_mode='disabled')['model'] == model
        with pytest.raises(ValueError, match='supports only'):
            runtime_manifest(s, replace(req, symbol='GOLD.pro'), None, model=model, calendar_mode='disabled')


def scraper_gold_module_offsets():
    from research.ea_analysis.scraper_gold import engine
    return engine.OFFSETS


def test_scraper_gold_blocks_a_period_before_the_symbol_warmup(tmp_path):
    from ctb.backtest.runtime import _history_first_ms
    first = _history_first_ms('OILWTI.pro')
    if first is None:
        pytest.skip('Requires local tester history')
    s = Settings(db_path=tmp_path / 'live.db')
    d = dataset()
    early = replace(d.request, symbol='OILWTI.pro', timeframe='15', period=Period(first, first + 86_400_000))
    with pytest.raises(ValueError, match='warm-up'):
        runtime_manifest(s, early, None, model='scraper-gold', calendar_mode='disabled')
    late = replace(early, period=Period(first + 60 * 86_400_000, first + 61 * 86_400_000))
    assert runtime_manifest(s, late, None, model='scraper-gold', calendar_mode='disabled')['model'] == 'scraper-gold'


def test_scraper_gold_scales_other_symbols_to_the_gold_volatility():
    rows = {0: (0, 2900, 3000, 2800, 3000, 20, 1), 60: (60, 3000, 3100, 2900, 3050, 22, 1)}
    assert scraper_gold.scale_factor(rows, 'GOLD.pro') == 1.0
    assert scraper_gold.scaled_rows(rows, 1.0) is rows
    factor = scraper_gold.scale_factor(rows, 'OILWTI.pro')
    assert factor == pytest.approx(scraper_gold.GOLD_REF_RANGE_CENTS / 300)  # slot range 3100-2800
    scaled = scraper_gold.scaled_rows(rows, factor)
    assert (max(scaled[0][2], scaled[60][2]) - min(scaled[0][3], scaled[60][3])) == pytest.approx(scraper_gold.GOLD_REF_RANGE_CENTS)
    assert scaled[0][5] == pytest.approx(20 * factor)                                         # spread scales too
    assert scraper_gold.event_rows([], {}, None, factor=factor) == []


@pytest.mark.parametrize('day', ['2024-06-12', '2025-04-07'])
def test_scraper_gold_replays_levels_and_realized_pnl_on_custom_dates(tmp_path, monkeypatch, day):
    async def go():
        db = BacktestJournal(tmp_path / 'sim.db')
        s = Settings(db_path=tmp_path / 'live.db')
        # The synthetic MT5 wall clock is 2 hours ahead of the chart's UTC.
        t = int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())
        wall = t + 7200
        events = [
            (wall + 300, 'place_stop', 1, 200_000, 100, 'A', 'buy', 199_000, 202_000, 199_860, 199_880),
            (wall + 300, 'place_stop', 2, 199_800, 100, 'C', 'sell', 200_800, 197_800, 199_860, 199_880),
            (wall + 300, 'place_stop', 3, 200_300, 100, 'D', 'buy', 199_400, 202_000, 199_860, 199_880),
            (wall + 320, 'deal_in', 1, 200_000, 100),
            (wall + 380, 'deal_in', 2, 199_800, 100),
            (wall + 400, 'deal_in', 3, 200_300, 100),
            (wall + 420, 'modify', 1, 200_500, 100),
            (wall + 480, 'sl_trigger', 2, 200_800, 100),
            (wall + 480, 'deal_out', 2, 200_800, 100),
            (wall + 480, 'sl_trigger', 1, 200_500, 100),
            (wall + 480, 'deal_out', 1, 200_500, 100),
        ]

        def fixture_period(start, end, **kw):
            assert (start, end) == (wall * 1000, (wall + 86400) * 1000)
            return events, 994_900, {1: 4900, 2: -10000}, 1.0

        monkeypatch.setattr(scraper_gold, 'run_period', fixture_period)

        async def importer(request):
            return replace(dataset(), request=request, broker='fixture', timezone='Etc/GMT-2',
                           bars={'15': (Candle(t * 1000, (t + 900) * 1000, 1998, 2010, 1995, 2005, 100, 2),)},
                           candidates=((t + 900) * 1000,)).sealed()

        svc = BacktestService(db, importer, None, worker=scraper_gold.run,
                              provider_for=lambda m: Ready())
        app = web.Application()
        register_backtest_routes(app, lambda: svc, catalogue=lambda: ['GOLD.pro', 'EURUSD.pro'],
                                 manifest=lambda r, c, **kw: runtime_manifest(s, r, c, **kw),
                                 clock=lambda: 1_796_342_400)
        body = {'symbol': 'GOLD.pro', 'timeframe': '15', 'start': day, 'end': day,
                'calendar_mode': 'disabled', 'model': 'scraper-gold'}
        async with TestClient(TestServer(app)) as c:
            assert (await c.post('/api/backtests/preview', json={**body, 'symbol': 'EURUSD.pro'})).status == 400
            p = await (await c.post('/api/backtests/preview', json=body)).json()
            assert p['model'] == 'scraper-gold' and p['launchable'] and p['estimate_max_microusd'] == 0
            r = await c.post('/api/backtests/runs', json={'preview_id': p['id'], 'idempotency_key': 'sg',
                                                          'max_calls': 1, 'max_cost_microusd': 0})
            assert r.status == 202
            run = await r.json()
            await svc.task
            response = await c.get(f"/api/backtests/runs/{run['id']}")
            result = await response.json()
            assert result['status'] == 'completed'
            assert result['usage']['attempts'] == 0
            assert result['processed'] == result['total'] == 6
            assert result['report']['balance_cents'] == 994_900
            response = await c.get(f"/api/backtests/runs/{run['id']}/replay?limit=4")
            page = await response.json()
            assert page['available_to_ms'] == (t + 86400) * 1000
            early = [event for frame in page['frames'] for event in frame['events']]
            assert [(e['kind'], e['at_ms'], e['position_id']) for e in early] == [
                ('entry', (t + 320) * 1000, 1), ('entry', (t + 380) * 1000, 2),
                ('entry', (t + 400) * 1000, 3), ('stop_update', (t + 420) * 1000, 1),
            ]
            assert (early[0]['price'], early[0]['sl'], early[0]['tp']) == (2000, 1990, 2020)
            assert early[-1]['sl'] == 2005
            assert all('pnl_cents' not in e for e in early)
            response = await c.get(f"/api/backtests/runs/{run['id']}/replay?after_ms={page['next_after_ms']}")
            late = [event for frame in (await response.json())['frames'] for event in frame['events']]
            assert [(e['kind'], e['at_ms'], e['position_id'], e['pnl_cents']) for e in late] == [
                ('exit', (t + 480) * 1000, 2, -10000), ('exit', (t + 480) * 1000, 1, 4900),
            ]
        await svc.close()

    asyncio.run(go())


def test_scraper_gold_without_trades_still_replays_the_selected_period(tmp_path, monkeypatch):
    async def go():
        db = BacktestJournal(tmp_path / 'sim.db')
        try:
            d = dataset()
            request = replace(d.request, symbol='GOLD.pro', timeframe='15')
            t, end = request.period.start_ms, request.period.end_ms
            mf = runtime_manifest(Settings(), request, None, model='scraper-gold', calendar_mode='disabled')
            d = replace(d, request=request, bars={'15': (Candle(t, t + 900_000, 2000, 2010, 1990, 2005, 100, 2),)}).sealed()
            monkeypatch.setattr(scraper_gold, 'run_period', lambda *args, **kwargs: ([], 1_000_000, {}, 1.0))
            p = db.save_preview(d, 0, manifest=mf)
            run = db.admit(p['id'], 'quiet', Budget(1, 0))
            await scraper_gold.run(BacktestService(db, None, None), run)
            assert db.get(run['id'])['status'] == 'completed'
            assert db.get(run['id'])['processed'] == 0
            page = playback_page(db, run_id=run['id'])
            assert page['available_to_ms'] == end
            assert page['frames'][-1] == {'at_ms': end, 'events': []}
        finally:
            db.close()

    asyncio.run(go())


def test_scraper_gold_rejects_missing_tester_history_where_chart_has_prices(tmp_path, monkeypatch):
    from research.ea_analysis.scraper_gold import engine

    s = 1_719_792_000  # 2024-07-01 00:00 UTC
    rows = {s: (s, 200000, 201000, 199000, 200500, 2, 50)}
    monkeypatch.setattr(engine, 'load_rows', lambda *args, **kwargs: rows)
    with pytest.raises(JobError, match='insufficient_history'):
        scraper_gold.run_period(s * 1000, (s + 86400) * 1000, history=tmp_path,
                                required_bars={s + 900: (200000, 201000, 199000, 200500)})
    with pytest.raises(JobError, match='historical_price_mismatch'):
        scraper_gold.run_period(s * 1000, (s + 86400) * 1000, history=tmp_path,
                                required_bars={s: (100000, 101000, 99000, 100500)})


def test_scraper_gold_runs_when_a_utc_boundary_falls_in_repeated_wall_time(tmp_path, monkeypatch):
    end = int(datetime(2026, 10, 25, tzinfo=timezone.utc).timestamp()) * 1000
    start = end - 2 * 86400_000

    async def go():
        db = BacktestJournal(tmp_path / 'sim.db')
        try:
            d = dataset()
            request = replace(d.request, symbol='GOLD.pro', timeframe='15', period=Period(start, end))
            d = replace(d, request=request, broker='fixture', timezone='Europe/Warsaw', candidates=(start + 900_000,)).sealed()
            mf = runtime_manifest(Settings(), request, None, model='scraper-gold', calendar_mode='disabled')

            def fixture(a, b, **kw):
                assert (a, b) == (start + 7200_000, end + 7200_000)
                return [], 1_000_000, {}, 1.0

            monkeypatch.setattr(scraper_gold, 'run_period', fixture)
            p = db.save_preview(d, 0, manifest=mf)
            run = db.admit(p['id'], 'dst', Budget(1, 0))
            await scraper_gold.run(BacktestService(db, None, None), run)
            assert db.get(run['id'])['status'] == 'completed'
        finally:
            db.close()

    asyncio.run(go())


def test_scraper_gold_loads_only_the_years_needed_for_the_selected_period(tmp_path, monkeypatch):
    from research.ea_analysis.scraper_gold import engine

    path = tmp_path / '2026.hcc'
    path.touch()
    end = int(datetime(2026, 9, 1, tzinfo=timezone.utc).timestamp())
    start = end - 86400
    row = (start, 200000, 201000, 199000, 200500, 2, 50)

    def fixture(file, until):
        if file != path:
            raise FileNotFoundError(file)
        yield row

    monkeypatch.setattr(engine, 'rates_until', fixture)
    trace, balance, cash, factor = scraper_gold.run_period(start * 1000, end * 1000, history=tmp_path)
    assert trace == [] and balance == 1_000_000 and cash == {}


def test_scraper_gold_real_engine_replay_books_swap_on_exit_only():
    from ctb.broker.mt5_clock import BrokerClock

    if not (scraper_gold.HISTORY / '2024.hcc').is_file():
        pytest.skip('Requires local tester history; does not start MT5')
    start, end = (int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()) * 1000
                  for d in ('2024-06-05', '2024-06-07'))
    trace, balance, cash, factor = scraper_gold.run_period(start, end)
    rows = scraper_gold.event_rows(trace, cash, BrokerClock())
    position = [r['replay_event'] for r in rows if r['replay_event']['position_id'] == 5]
    assert position[0]['kind'] == 'entry' and position[0]['price'] == 2356.93
    assert all('pnl_cents' not in e for e in position[:-1])
    assert position[-1]['kind'] == 'exit' and position[-1]['price'] == 2358.71
    # Gross $17.80; overnight swap -$13.60; closed cash +$4.20.
    assert position[-1]['pnl_cents'] == 420
    assert sum(r['replay_event'].get('pnl_cents', 0) for r in rows) == balance - 1_000_000


def test_scraper_clone_run_refuses_after_params_changed(tmp_path, monkeypatch):
    from ctb.backtest import scraper_clone
    from ctb.backtest.journal import BacktestJournal, Budget, JobError
    from ctb.backtest.service import BacktestService

    async def go():
        db = BacktestJournal(tmp_path / 'sim.db')
        try:
            d = dataset()
            start = int(datetime(2026, 6, 1, tzinfo=timezone.utc).timestamp()) * 1000
            request = replace(d.request, symbol='ETHUSD', timeframe='15', period=Period(start, start + 86_400_000))
            mf = runtime_manifest(Settings(), request, None, model='scraper-eth', calendar_mode='disabled')
            d = replace(d, request=request).sealed()
            p = db.save_preview(d, 0, manifest=mf)
            run = db.admit(p['id'], 'eth', Budget(1, 0))
            edited = dict(scraper_clone.PARAMS['scraper-eth'])
            edited['c_spread'] = 12
            monkeypatch.setitem(scraper_clone.PARAMS, 'scraper-eth', edited)
            with pytest.raises(JobError, match='scraper_params_changed'):
                await scraper_clone.run(BacktestService(db, None, None), run)
        finally:
            db.close()

    asyncio.run(go())


def test_scraper_report_flags_a_trade_straddling_the_control_boundary():
    control = 1_000_000
    entry = lambda at, px: {'at_ms': at, 'action': 'entry',
                            'outcomes': {'original': {'status': 'filled', 'entry': {'price': px, 'at_ms': at}}}}
    exit_ = lambda at, opened, px, r: {'at_ms': at, 'action': 'exit',
        'outcomes': {'original': {'status': 'closed', 'net_r': r, 'pnl_cents': r * 10, 'exit_ms': at,
                                  'entry': {'price': px, 'at_ms': opened}}}}
    rows = [entry(control - 800, 3999.0), exit_(control - 600, control - 800, 3999.0, 0.5),
            entry(control - 500, 4000.0), exit_(control + 500, control - 500, 4000.0, 1.0),
            entry(control + 100, 4001.0), exit_(control + 900, control + 100, 4001.0, -1.0)]
    report = scraper_gold._report(rows, {}, control)
    assert report['segments']['control']['straddling'] == 1
    assert report['segments']['tuning']['straddling'] == 0   # fully inside tuning, not straddling
    assert scraper_gold._report(rows, {}, None)['segments']['all']['straddling'] == 0  # no split


def test_scraper_clone_history_digest_seals_m1_spreads(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from ctb.backtest import scraper_clone
    rows = {0: (0, 200000, 200100, 199900, 200050, 17, 5)}
    monkeypatch.setattr(scraper_clone.base, 'engine_module',
                        lambda: SimpleNamespace(load_rows=lambda *a, **k: dict(rows)))
    monkeypatch.setattr(scraper_clone.base, 'history_dir', lambda symbol: tmp_path)
    first = scraper_clone.history_digest('scraper-eth', 0, 86_400_000)
    rows[0] = (0, 200000, 200100, 199900, 200050, 25, 5)   # same OHLC, different spread
    assert scraper_clone.history_digest('scraper-eth', 0, 86_400_000) != first


def test_scraper_clone_manifest_seals_params_and_not_the_frozen_tester_history(tmp_path):
    from ctb.backtest import scraper_clone
    s = Settings(db_path=tmp_path / 'live.db')
    d = dataset()
    start = int(datetime(2026, 6, 1, tzinfo=timezone.utc).timestamp()) * 1000
    request = replace(d.request, symbol='ETHUSD', timeframe='15', period=Period(start, start + 86_400_000))
    mf = runtime_manifest(s, request, None, model='scraper-eth', calendar_mode='disabled')
    assert mf['params_sha256'] == scraper_clone.params_digest('scraper-eth')
    # The clone replays the freshly imported dataset M1; it no longer depends on the
    # frozen tester .hcc, so no tester-history digest is sealed into the manifest.
    assert 'history_sha256' not in mf
    assert 'freshly imported' in mf['context'][0]


def test_only_the_crypto_clones_disable_the_weekend_rule():
    from ctb.backtest import scraper_clone
    for model in ('scraper-eth', 'scraper-btc', 'scraper-sol'):
        assert scraper_clone.PARAMS[model]['weekend_block'] is False, model
    for model in ('scraper-us100', 'scraper-us500'):
        assert scraper_clone.PARAMS[model]['weekend_block'] is True, model
    # Gold is the frozen reference: the shared base runner never overrides the rule.
    import inspect
    assert 'weekend_block' not in inspect.signature(scraper_gold.run_period).parameters


def test_clone_replays_the_fresh_dataset_m1_not_the_frozen_tester_history(tmp_path, monkeypatch):
    from ctb.backtest import scraper_clone
    from ctb.backtest.journal import BacktestJournal, Budget
    from ctb.backtest.service import BacktestService

    captured = {}

    async def go():
        db = BacktestJournal(tmp_path / 'sim.db')
        try:
            d = dataset()
            start = int(datetime(2026, 6, 1, tzinfo=timezone.utc).timestamp()) * 1000
            request = replace(d.request, symbol='ETHUSD', timeframe='15', period=Period(start, start + 86_400_000))
            mf = runtime_manifest(Settings(), request, None, model='scraper-eth', calendar_mode='disabled')
            day = 86_400_000
            minutes = tuple(Candle(at, at + 60_000, 2000, 2001, 1999, 2000.5, 5, 10)
                            for at in range(start - 45 * day, start + day, day))
            m15 = tuple(replace(b, end_ms=b.start_ms + 900_000) for b in minutes)
            d = replace(d, request=request, bars={'1': minutes, '15': m15}).sealed()
            p = db.save_preview(d, 0, manifest=mf)
            run = db.admit(p['id'], 'eth', Budget(1, 0))

            def fake_run_period(model, s, e, **kw):
                captured['rows'] = kw.get('rows')
                return [], 1_000_000, {}, 1.0

            monkeypatch.setattr(scraper_clone, 'run_period', fake_run_period)
            await scraper_clone.run(BacktestService(db, None, None), run)
            assert captured['rows'], "the freshly imported dataset M1 must reach the replay"
            assert 200000 in [r[1] for r in captured['rows'].values()]   # 2000.00 -> 200000 cents
        finally:
            db.close()

    asyncio.run(go())


@pytest.mark.parametrize("spreads,frames,expected", [
    (None, (), "insufficient_scraper_m1"),
    (None, ("1", "15"), "missing_scraper_spread"),
    (10, ("1", "15"), "insufficient_scraper_warmup"),
])
def test_clone_preview_blocks_unusable_m1_before_launch(tmp_path, spreads, frames, expected):
    from ctb.backtest import scraper_clone

    async def go():
        db = BacktestJournal(tmp_path / 'sim.db')
        try:
            data = dataset()
            spec = replace(data.request, symbol="ETHUSD", timeframe="15")
            t = spec.period.start_ms
            bars = {tf: (Candle(t, t + int(tf) * 60_000, 100, 105, 99, 101, 5, spreads),) for tf in frames}
            sealed = replace(data, request=spec, bars=bars).sealed()
            manifest = runtime_manifest(Settings(), spec, None, model="scraper-eth")

            async def imported(request, **options):
                return sealed

            svc = BacktestService(db, imported, scraper_clone.ScraperCloneProvider("scraper-eth"))
            preview = await svc.preview(spec, manifest=manifest)
            assert not preview["launchable"]
            assert expected in preview["blockers"]
        finally:
            db.close()

    asyncio.run(go())


def test_clone_provider_does_not_require_tester_files(tmp_path, monkeypatch):
    from ctb.backtest import scraper_clone

    monkeypatch.setattr(scraper_gold, "HISTORY_ROOT", tmp_path)
    assert scraper_clone.ScraperCloneProvider("scraper-eth").available


def test_clone_rejects_missing_interior_minutes_even_when_m15_ohlc_matches():
    from ctb.backtest import scraper_clone

    data = dataset()
    start = data.request.period.start_ms
    day = 86_400_000
    minutes = tuple(Candle(at, at + 60_000, 100, 105, 99, 101, 5, 10)
                    for at in range(start - 45 * day, start + day, day))
    quarters = tuple(replace(b, end_ms=b.start_ms + 900_000) for b in minutes)
    quarters = (*quarters[:-1], replace(quarters[-1], tick_volume=6))
    data = replace(data, bars={"1": minutes, "15": quarters})
    with pytest.raises(JobError, match="scraper_m1_coverage_mismatch"):
        scraper_clone.validate_m1(data)


def test_clone_params_carry_per_instrument_financing():
    from ctb.backtest import scraper_clone
    for model in ('scraper-eth', 'scraper-btc', 'scraper-sol'):
        assert scraper_clone.PARAMS[model]['swap_long'] == -33.93
        assert scraper_clone.PARAMS[model]['swap_short'] == -26.07
    for model in ('scraper-us100', 'scraper-us500'):
        assert scraper_clone.PARAMS[model]['swap_long'] == 0.0


def test_crypto_clones_charge_swap_every_day():
    from ctb.backtest import scraper_clone
    for model in ('scraper-eth', 'scraper-btc', 'scraper-sol'):
        assert scraper_clone.PARAMS[model]['swap_weekday'] == (1, 1, 1, 1, 1, 1, 1), model
    # Gold and the indices keep the broker's triple-Wednesday / no-weekend schedule.
    assert scraper_clone.PARAMS['scraper-us500']['swap_weekday'] == (1, 1, 3, 1, 1, 0, 0)


def test_clone_replays_imported_ticks_when_available(monkeypatch):
    from ctb.backtest import scraper_clone
    captured = {}

    class FakeEngine:
        @staticmethod
        def replay(rows, **kw):
            captured['observed'] = kw.get('observed_ticks')
            return [], 1_000_000

    monkeypatch.setattr(scraper_clone.base, 'engine_module', lambda: FakeEngine)
    day = 86_400_000
    start = 1_796_000_000_000
    rows = {t // 1000: (t // 1000, 200000, 200100, 199900, 200000, 10, 5)
            for t in range(start - 45 * day, start + day, day)}
    ticks = ((start + 1000, 2000.0, 2001.0), (start + 2000, 2000.5, 2001.5))
    scraper_clone.run_period('scraper-eth', start, start + day, symbol='ETHUSD', rows=rows, ticks=ticks)
    assert captured['observed'], "imported ticks must drive the replay"
    assert [t[0] for t in captured['observed']] == [start + 1000, start + 2000]
    # Float prices become scaled cents, like the live driver's tick buffer.
    factor = scraper_clone.base.scale_factor(rows, 'ETHUSD', before=start // 1000)
    assert captured['observed'][0][1:] == (round(2000.0 * 100 * factor), round(2001.0 * 100 * factor))


def test_clone_falls_back_to_m1_without_ticks(monkeypatch):
    from ctb.backtest import scraper_clone
    captured = {}

    class FakeEngine:
        @staticmethod
        def replay(rows, **kw):
            captured['observed'] = kw.get('observed_ticks')
            return [], 1_000_000

    monkeypatch.setattr(scraper_clone.base, 'engine_module', lambda: FakeEngine)
    day = 86_400_000
    start = 1_796_000_000_000
    rows = {t // 1000: (t // 1000, 200000, 200100, 199900, 200000, 10, 5)
            for t in range(start - 45 * day, start + day, day)}
    scraper_clone.run_period('scraper-eth', start, start + day, symbol='ETHUSD', rows=rows)
    assert captured['observed'] is None
