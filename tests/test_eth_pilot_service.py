import asyncio
from types import SimpleNamespace

from ctb.eth_pilot_service import EthPilotService
from ctb.eth_pilot_signal import EntryGate, Intent

WATERMARK = 1_000_000
LEVEL, RISK = 750.0, 50.0


class FakeMcp:
    """Records every RPC; refuses nothing unless told to."""

    def __init__(self, *, quote, mode="demo", read_only=False, submit=None):
        self.quote, self.mode, self.read_only = quote, mode, read_only
        self.submit = submit or {"status": "filled", "ticket": 555}
        self.calls = []

    async def call(self, name, args=None):
        self.calls.append((name, args or {}))
        if name == "quote":
            return self.quote
        if name == "account":
            return {"mode": self.mode, "read_only": self.read_only}
        if name == "place_protected_order":
            if isinstance(self.submit, Exception):
                raise self.submit
            return self.submit
        if name == "positions":
            return []
        if name == "close_position":
            return {"status": "submitted"}
        raise AssertionError(f"unexpected RPC {name}")


class OncePlanner:
    def __init__(self, intent):
        self.intent, self.armed = intent, False

    def intents(self, rows, ticks, now_s):
        if self.armed:
            return []
        self.armed = True
        return [self.intent]


def settings(**over):
    base = dict(trading_enabled=True, mt5_commission_bp=0.0)
    return SimpleNamespace(**{**base, **over})


def quote(ms, bid, ask, stale=False):
    return {"symbol": "ETHUSD", "bid": bid, "ask": ask, "time_ms": ms, "stale": stale}


def service(mcp, *, execution=True, intent=None):
    gate = EntryGate(WATERMARK)
    planner = OncePlanner(intent or Intent("scraper-eth:1:1", WATERMARK, 1, LEVEL, RISK, 2.31))
    return EthPilotService(mcp, None, settings(), gate=gate, planner=planner,
                           rows_fn=lambda: {}, execution=execution)


def rpc_names(mcp):
    return [n for n, _ in mcp.calls]


def test_observe_mode_never_touches_the_broker():
    mcp = FakeMcp(quote=quote(1_000_100, 749.0, 750.5))
    result = asyncio.run(service(mcp, execution=False).cycle(1_000_100))
    assert result["mode"] == "observe"
    assert mcp.calls == []


def test_a_stale_quote_is_refused_before_any_order():
    mcp = FakeMcp(quote=quote(1_000_100, 750.2, 750.6, stale=True))
    result = asyncio.run(service(mcp).cycle(1_000_100))
    assert result["mode"] == "data_unavailable"
    assert "place_protected_order" not in rpc_names(mcp)


def test_a_confirmed_signal_submits_one_protected_order_with_its_native_stop():
    mcp = FakeMcp(quote=quote(1_000_100, 749.0, 750.5))
    svc = service(mcp)
    asyncio.run(svc.cycle(1_000_100))                       # ask crosses, bid does not
    mcp.quote = quote(1_000_200, 750.2, 750.6)
    asyncio.run(svc.cycle(1_000_200))                       # both sides confirm
    mcp.quote = quote(1_000_700, 750.3, 750.6)
    result = asyncio.run(svc.cycle(1_000_700))              # 500 ms later: ready
    placed = [a for n, a in mcp.calls if n == "place_protected_order"]
    assert len(placed) == 1
    assert placed[0]["side"] == "long" and placed[0]["volume"] == 2.31
    assert placed[0]["stop_loss"] == 700.0                  # level - 1R
    assert placed[0]["take_profit"] == 1250.0               # level + 10R backup target
    assert placed[0]["request_id"] == "scraper-eth:1:1"
    assert result["applied"][0]["ticket"] == 555


def test_a_lost_reply_is_never_retried():
    mcp = FakeMcp(quote=quote(1_000_100, 749.0, 750.5), submit=RuntimeError("bridge dropped"))
    svc = service(mcp)
    asyncio.run(svc.cycle(1_000_100))
    mcp.quote = quote(1_000_200, 750.2, 750.6)
    asyncio.run(svc.cycle(1_000_200))
    mcp.quote = quote(1_000_700, 750.3, 750.6)
    first = asyncio.run(svc.cycle(1_000_700))
    assert first["applied"][0]["status"] == "uncertain"
    mcp.quote = quote(1_000_800, 750.4, 750.7)
    asyncio.run(svc.cycle(1_000_800))
    assert len([1 for n, _ in mcp.calls if n == "place_protected_order"]) == 1


def test_a_non_demo_account_is_refused():
    mcp = FakeMcp(quote=quote(1_000_100, 749.0, 750.5), mode="real")
    svc = service(mcp)
    asyncio.run(svc.cycle(1_000_100))
    mcp.quote = quote(1_000_200, 750.2, 750.6)
    asyncio.run(svc.cycle(1_000_200))
    mcp.quote = quote(1_000_700, 750.3, 750.6)
    result = asyncio.run(svc.cycle(1_000_700))
    assert result["applied"][0]["status"] == "blocked"
    assert "place_protected_order" not in rpc_names(mcp)


def test_an_old_confirmation_is_never_sent():
    mcp = FakeMcp(quote=quote(1_000_100, 749.0, 750.5))
    svc = service(mcp)
    asyncio.run(svc.cycle(1_000_100))
    mcp.quote = quote(1_000_200, 750.2, 750.6)
    asyncio.run(svc.cycle(1_000_200))                       # confirmed at 1_000_200
    mcp.quote = quote(1_004_000, 750.3, 750.6)
    result = asyncio.run(svc.cycle(1_004_000))              # 3.8 s later: too old
    assert result["applied"] == []
    assert "place_protected_order" not in rpc_names(mcp)


def test_the_tick_buffer_is_trimmed_so_replays_stay_bounded():
    mcp = FakeMcp(quote=quote(9_000_000, 749.0, 750.5))
    svc = service(mcp)
    svc.ticks = [(-1_000_000 + i, 749, 751) for i in range(20_001)]
    asyncio.run(svc.cycle(9_000_000))
    assert len(svc.ticks) == 1                     # only the new tick survives the trim
    assert svc.ticks[0][0] == 9_000_000
