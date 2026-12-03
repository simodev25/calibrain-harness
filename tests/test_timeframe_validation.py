"""A bar cannot start a decision with another timeframe's skill or drift state."""
import asyncio
import threading
import time
from contextlib import suppress
from types import SimpleNamespace

import pytest

from ctb import config, engine as engine_mod, server
from ctb.market.store import Bar
from test_openrouter_api import serve


def offline(tmp_path, monkeypatch, check):
    monkeypatch.setattr(server, 'save_env', lambda updates: config.save_env(updates, tmp_path / '.env'))
    asyncio.run(serve(tmp_path, monkeypatch, check))


def report(tf):
    old = tf == '15'
    return {'validated': {'EURUSD.pro': {'ok': old}},
            'drift': {'alarm': old, 'questions': ['long_bracket', 'short_bracket'] if old else []}}


def test_switch_waits_for_current_validation_and_matching_bracket_weights(tmp_path, monkeypatch):
    async def check(client, e):
        e.s.apply_tf_profile('15')
        e.s.exploration_mode = e.s.trading_enabled = True
        e.mcp = SimpleNamespace(connected=True)
        e.store.ws_connected = True
        sym = 'EURUSD.pro'
        e.store[sym].ticker = {'quote_stale': False}
        e.store[sym].bars['5'] = [Bar((int(time.time()) - 301)*1000, 1, 1, 1, 1, 1, None)]
        monkeypatch.setattr(engine_mod.validation, 'compute', lambda *a, decision_tf, **kw: report(decision_tf))
        worker = asyncio.create_task(e._validation_loop())
        try:
            async with asyncio.timeout(3):
                while not e.validation:
                    await asyncio.sleep(.005)
            assert e.validated[sym]['ok'] and e.calibrator.weights['long_bracket'] == {'model': 0.}
            calls = []
            def unavailable(*a, decision_tf, **kw):
                calls.append(decision_tf)
                raise RuntimeError('history unavailable')
            monkeypatch.setattr(engine_mod.validation, 'compute', unavailable)
            response = await client.post('/api/decision-tf', json={'tf': '5'})
            assert response.status == 200 and e.s.trading_enabled
            assert not e._analysis_ready(sym), 'M5 open to Explore while only M15 validation exists'
            assert not e.validated and not e.drift_state and not e.calibrator.overrides
            assert await e.decide(sym) is None and not e.budget.used()
            async with asyncio.timeout(3):
                while not calls:
                    await asyncio.sleep(.005)
            assert calls == ['5'] and not e._analysis_ready(sym)
            monkeypatch.setattr(engine_mod.validation, 'compute', lambda *a, decision_tf, **kw: report(decision_tf))
            with monkeypatch.context() as patch:
                def unavailable_fit(self):
                    raise RuntimeError('calibration unavailable')
                patch.setattr(engine_mod.Calibrator, 'refit', unavailable_fit)
                with pytest.raises(RuntimeError, match='calibration unavailable'):
                    await e._refresh_validation()
                assert not e._analysis_ready(sym) and not e.validation
            await e._refresh_validation()
            assert e._analysis_ready(sym) and e.validated == report('5')['validated']
            assert not e.drift_state['alarm'] and e.calibrator.weights['long_bracket'] == {'model': .5}
        finally:
            worker.cancel()
            with suppress(asyncio.CancelledError):
                await worker
    offline(tmp_path, monkeypatch, check)


@pytest.mark.parametrize('busy', ['decision', 'probe'])
def test_timeframe_change_does_not_relabel_inflight_work(tmp_path, monkeypatch, busy):
    async def check(client, e):
        e.s.apply_tf_profile('15')
        done = asyncio.get_running_loop().create_future()
        if busy == 'decision':
            e.inflight.add('EURUSD.pro')
        else:
            e.probe_tasks.add(done)
        try:
            response = await client.post('/api/decision-tf', json={'tf': '5'})
            assert response.status == 409 and e.s.decision_tf == '15'
            assert not (tmp_path / '.env').exists()
        finally:
            done.cancel()
    offline(tmp_path, monkeypatch, check)


def test_pre_switch_refresh_cannot_reopen_after_switching_away_and_back(tmp_path, monkeypatch):
    async def check(client, e):
        e.s.apply_tf_profile('15')
        entered, release = threading.Event(), threading.Event()
        def delayed(*a, decision_tf, **kw):
            entered.set()
            assert release.wait(5)
            return report(decision_tf)
        monkeypatch.setattr(engine_mod.validation, 'compute', delayed)
        task = asyncio.create_task(e._refresh_validation())
        try:
            assert await asyncio.to_thread(entered.wait, 2)
            for tf in ('5', '15'):
                assert (await client.post('/api/decision-tf', json={'tf':tf})).status == 200
        finally:
            release.set()
            await task
        assert not e.validation and not e.validated and not e.calibrator.overrides
        await e._refresh_validation()
        assert e.validated == report('15')['validated'] and e.calibrator.overrides
    offline(tmp_path, monkeypatch, check)


def test_bar_settling_during_switch_cannot_trigger_a_decision_in_the_new_profile(tmp_path, monkeypatch):
    async def check(client, e):
        e.s.apply_tf_profile('15')
        e.s.bar_settle_s = 0
        calls = []
        async def decide(symbol):
            calls.append((symbol, e.s.decision_tf))
        monkeypatch.setattr(e, 'decide', decide)
        old_bar = asyncio.create_task(e.on_bar_close('EURUSD.pro', '15'))
        await asyncio.sleep(0)  # let the old callback reach its settle await
        e.change_decision_tf('5')
        await old_bar
        await e.on_bar_close('EURUSD.pro', '5')
        assert calls == [('EURUSD.pro', '5')]
    offline(tmp_path, monkeypatch, check)
