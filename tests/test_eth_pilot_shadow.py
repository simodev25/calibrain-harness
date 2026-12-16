import asyncio

import pytest

from ctb.eth_pilot_service import EthPilotService
from ctb.eth_pilot_signal import Intent, Quote
from test_eth_pilot_service import FakeMcp, OncePlanner, quote, rpc_names, settings


SLOT = 7200


def bars():
    return {t: (t, 10_000 + i, 10_020 + i, 9_980 + i, 10_000 + i, 1, 2)
            for i, t in enumerate(range(SLOT - 3660, SLOT, 60))}


def test_range_uses_only_closed_minutes_and_eth_volatility():
    from ctb.eth_pilot_shadow import EthRangePlanner

    q = Quote(SLOT * 1000 + 100, 100.59, 100.61)
    m1 = bars()
    m1[SLOT] = (SLOT, 100, 1_000_000, 1, 900_000, 1, 20)
    long, short = EthRangePlanner().live_intents(m1, q)
    assert (long.side, short.side) == (1, -1)
    assert long.risk == pytest.approx(0.038729833)
    assert long.level == pytest.approx(100.803872983)
    assert short.level == pytest.approx(99.806127017)
    assert long.armed_ms == q.ms


def test_range_skips_missing_history_and_never_arms_a_slot_late_or_twice():
    from ctb.eth_pilot_shadow import EthRangePlanner

    m1 = bars()
    del m1[SLOT - 300]
    q = Quote(SLOT * 1000 + 100, 100.59, 100.61)
    assert not EthRangePlanner().live_intents(m1, q)
    assert not EthRangePlanner().live_intents(bars(), Quote(SLOT * 1000 + 10_001, 100.59, 100.61))
    p = EthRangePlanner()
    assert [i.side for i in p.live_intents(bars(), Quote(q.ms, 100.81, 100.82))] == [-1]
    assert not p.live_intents(bars(), Quote(q.ms + 500, 100.59, 100.61))


@pytest.mark.parametrize(("side", "level", "confirmation", "entry", "exitq"), [
    (1, 100, (100.10, 100.15), 100.15, (98.95, 99.00)),
    (-1, 100, (99.84, 99.89), 99.84, (101.00, 101.05)),
])
def test_shadow_book_prices_its_stop_at_executable_quotes(side, level, confirmation, entry, exitq):
    from ctb.eth_pilot_shadow import EthShadowBook

    book = EthShadowBook("range")
    t = 13 * 3_600_000
    ready = Intent("fixture", t, side, level, 1.0, 1.0)
    book.on_quote(Quote(t, 99.99, 100.01), t, [ready])
    assert not book.on_quote(Quote(t + 100, *confirmation), t + 100, [])
    filled, = book.on_quote(Quote(t + 600, *confirmation), t + 600, [])
    assert filled["kind"] == "entry" and filled["price"] == entry
    out, = book.on_quote(Quote(t + 700, *exitq), t + 700, [])
    price = exitq[0 if side == 1 else 1]
    assert out["kind"] == "stop" and out["session"] == "13–21"
    assert out["net_r"] == pytest.approx(side * (price - entry) - (price + entry) / 20_000)


def test_shadow_refuses_bid_only_or_wide_spread_then_marks_gap_without_a_fill():
    from ctb.eth_pilot_shadow import EthShadowBook

    book = EthShadowBook("range")
    t = 1_000_000
    i = Intent("fixture", t, 1, 100, 1.0, 1.0)
    book.on_quote(Quote(t, 99.90, 99.97), t, [i])
    assert not book.on_quote(Quote(t + 100, 99.99, 100.02), t + 100, [])
    assert not book.on_quote(Quote(t + 800, 100.01, 100.20), t + 800, [])
    missing, = book.on_quote(Quote(t + 31_000, 100.02, 100.04), t + 31_000, [])
    assert missing["kind"] == "unmeasured_signal"
    assert "net_r" not in missing


def test_v1_shadow_only_never_calls_the_executor_even_when_a_signal_confirms():
    from ctb.eth_pilot_shadow import EthV1Shadow
    from ctb.eth_pilot_signal import EntryGate

    t = SLOT * 1000
    mcp = FakeMcp(quote=quote(t + 100, 100.10, 100.11))
    pilot = EthPilotService(
        mcp, None, settings(), gate=EntryGate(t), rows_fn=bars, execution=False,
        planner=OncePlanner(Intent("pivot-fixture", t + 100, 1, 100.5, 2, 1)),
        shadow=EthV1Shadow())
    first = asyncio.run(pilot.cycle(t + 100))
    assert first["mode"] == "shadow"
    assert {e["arm"] for e in first["shadow"]} == {"range", "pivot"}
    mcp.quote = quote(t + 200, 100.60, 100.61)
    asyncio.run(pilot.cycle(t + 200))
    mcp.quote = quote(t + 700, 100.60, 100.61)
    out = asyncio.run(pilot.cycle(t + 700))
    assert any(e["arm"] == "pivot" and e["kind"] == "entry" for e in out["shadow"])
    assert rpc_names(mcp) == ["quote", "quote", "quote"]


def test_engine_wires_shadow_flag_to_eth_and_keeps_execution_off(tmp_path, monkeypatch):
    from ctb import engine as engine_mod
    from test_openrouter_api import serve

    monkeypatch.setenv("CTB_ETH_PILOT_SHADOW", "1")
    t = SLOT * 1000

    async def check(client, engine):
        assert engine.s.eth_pilot_shadow is True
        engine.s.eth_pilot_execution = False
        engine.s.symbols = ["ETHUSD"]
        engine.s.symbol_models = {"ETHUSD": "scraper-eth"}
        mcp = FakeMcp(quote=quote(t + 100, 100.59, 100.61))
        mcp.connected = True
        engine.mcp = mcp
        monkeypatch.setattr(engine_mod.time, "time_ns", lambda: (t + 100) * 1_000_000)

        async def rows(symbol, now):
            m1 = bars()
            engine._gold_rows_cache = {symbol: (now, m1)}
            return m1

        engine._gold_rows = rows
        result = await engine._eth_pilot_cycle("ETHUSD", "scraper-eth", t)
        assert result["mode"] == "shadow"
        assert [e["arm"] for e in result["shadow"]] == ["range", "range"]
        assert engine.scraper_status("ETHUSD")["state"] == "observation"
        assert len(engine.db.query("SELECT id FROM events WHERE kind='eth_v1_shadow'")) == 2
        assert rpc_names(mcp) == ["quote"]

    asyncio.run(serve(tmp_path, monkeypatch, check))
