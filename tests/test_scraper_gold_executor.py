"""Gold intent execution on the verified demo. Fake bridge only: no MT5, no orders."""
import asyncio

import pytest

from ctb.scraper_gold_executor import GoldExecutionBlocked, GoldExecutor, owned_comment


class FakeBridge:
    def __init__(self, *, mode="demo", read_only=False):
        self.mode, self.read_only = mode, read_only
        self.calls, self.orders, self.positions = [], [], []
        self.next_ticket = 501
        self.tick_batches = []
        self.refuse_close = False

    async def call(self, name, args=None):
        args = args or {}
        self.calls.append((name, args))
        if name == "account":
            return {"mode": self.mode, "read_only": self.read_only}
        if name == "pending_orders":
            return [o for o in self.orders if o["symbol"] == args["symbol"]]
        if name == "positions":
            return list(self.positions)
        if name == "scraper_gold_ticks":
            return self.tick_batches.pop(0)
        if name == "place_pending":
            ticket = self.next_ticket
            self.next_ticket += 1
            self.orders.append({"ticket": ticket, "symbol": args["symbol"], "comment": owned_comment(args["request_id"]),
                                "volume": args["volume"], "type": args["side"], "price_open": args["price"],
                                "sl": args["stop_loss"], "tp": args["take_profit"]})
            return {"status": "submitted", "ticket": ticket}
        if name == "cancel_pending":
            self.orders = [o for o in self.orders if o["ticket"] != args["ticket"]]
            return {"removed": True, "ticket": args["ticket"]}
        if name == "modify_position_stop":
            for p in self.positions:
                if p["ticket"] == args["ticket"]:
                    p["sl"] = args["stop_loss"]
            return {"stop_loss": args["stop_loss"], "ticket": args["ticket"]}
        if name == "close_position":
            if self.refuse_close:
                return {"status": "not_submitted", "reason": "refused"}
            self.positions = [p for p in self.positions if p["ticket"] != args["ticket"]]
            return {"closed": True}
        raise AssertionError(name)


class Settings:
    trading_enabled = True
    mt5_commission_bp = 1.0


def place(ref=1, side="sell", price=363328, lot=100, sl=364228, tp=362028):
    return (0, "place_stop", ref, price, lot, "C", side, sl, tp, 380718, 380771)


def run(coro):
    return asyncio.run(coro)


def test_place_cancel_modify_and_close_use_the_owned_ticket():
    async def check():
        bridge = FakeBridge()
        ex = GoldExecutor(bridge, None, Settings())
        await ex.sync()
        assert (await ex.apply(place()))["ticket"] == 501
        request, = [a for n, a in bridge.calls if n == "place_pending"]
        assert request["request_id"] == "scraper-gold:GOLD.pro:1" and request["side"] == "short"
        assert request["price"] == 3633.28 and request["stop_loss"] == 3642.28 and request["take_profit"] == 3620.28
        assert request["volume"] == 0.1
        await ex.apply((0, "cancel", 1, 363328, 100))
        assert bridge.calls[-1] == ("cancel_pending", {"ticket": 501})
        bridge.orders.append({"ticket": 502, "symbol": "GOLD.pro", "comment": owned_comment("scraper-gold:GOLD.pro:2")})
        ex.tickets[2] = 502
        await ex.apply((0, "modify", 2, 375619, 100))
        assert bridge.calls[-1] == ("modify_position_stop", {"ticket": 502, "stop_loss": 3756.19})
        bridge.positions.append({"ticket": 503, "symbol": "GOLD.pro", "owned": True, "comment": owned_comment("scraper-gold:GOLD.pro:3")})
        ex.tickets[3] = 503
        await ex.apply((0, "market_close", 3, 375619, 100))
        assert bridge.calls[-1] == ("close_position", {"ticket": 503})

    run(check())


@pytest.mark.parametrize("field,value,reason", [
    ("trading_enabled", False, "Auto-trade"),
    ("mt5_commission_bp", None, "commission"),
])
def test_gates_block_entries_without_sending(field, value, reason):
    async def check():
        bridge = FakeBridge()
        settings = Settings()
        setattr(settings, field, value)
        ex = GoldExecutor(bridge, None, settings)
        await ex.sync()
        with pytest.raises(GoldExecutionBlocked, match=reason):
            await ex.apply(place())
        assert not [c for c in bridge.calls if c[0] == "place_pending"]

    run(check())


def test_halt_blocks_entries_and_kill_clears_everything_even_when_off():
    async def check():
        bridge = FakeBridge()
        settings = Settings()
        ex = GoldExecutor(bridge, None, settings, halted=lambda: True)
        await ex.sync()
        with pytest.raises(GoldExecutionBlocked, match="halt"):
            await ex.apply(place())
        # KILL must cancel owned pending orders and close owned positions, regardless of Auto-trade.
        bridge.orders = [{"ticket": 501, "symbol": "GOLD.pro", "comment": owned_comment("scraper-gold:GOLD.pro:1")}]
        bridge.positions = [{"ticket": 601, "symbol": "GOLD.pro", "owned": True, "comment": owned_comment("scraper-gold:GOLD.pro:2")}]
        settings.trading_enabled = False
        result = await ex.kill()
        assert result["cancelled"] == [501] and result["closed"] == [601]
        assert bridge.orders == [] and bridge.positions == []

    run(check())


def test_duplicate_place_is_not_resent_and_recovery_matches_owned_comments():
    async def check():
        bridge = FakeBridge()
        ex = GoldExecutor(bridge, None, Settings())
        await ex.sync()
        await ex.apply(place())
        assert len([c for c in bridge.calls if c[0] == "place_pending"]) == 1
        await ex.apply(place())  # same ref already tracked
        assert len([c for c in bridge.calls if c[0] == "place_pending"]) == 1
        # a fresh executor recovers the ref -> ticket from the broker's owned comment
        recovered = GoldExecutor(bridge, None, Settings())
        recovered.comments = {1: owned_comment("scraper-gold:GOLD.pro:1")}
        await recovered.sync()
        assert recovered.tickets == {1: 501}

    run(check())


def test_sync_refuses_a_real_or_read_only_account():
    async def check():
        for bridge in (FakeBridge(mode="real"), FakeBridge(read_only=True)):
            with pytest.raises(GoldExecutionBlocked, match="demo"):
                await GoldExecutor(bridge, None, Settings()).sync()

    run(check())


def test_cancel_pending_all_removes_only_owned_orders():
    async def check():
        bridge = FakeBridge()
        ex = GoldExecutor(bridge, None, Settings())
        await ex.sync()
        bridge.orders = [{"ticket": 1, "symbol": "GOLD.pro", "comment": owned_comment("scraper-gold:GOLD.pro:1")},
                         {"ticket": 2, "symbol": "GOLD.pro", "comment": "manual"}]
        assert await ex.cancel_pending_all() == [1]
        assert [o["ticket"] for o in bridge.orders] == [2]

    run(check())


def test_journal_survives_a_restart_and_recovers_tickets(tmp_path):
    from ctb.db import DB
    from ctb.scraper_gold_journal import GoldJournal

    async def check():
        bridge = FakeBridge()
        executor = GoldExecutor(bridge, GoldJournal(DB(tmp_path / "gold.db")), Settings())
        await executor.sync()
        await executor.apply(place())
        # a restart: a fresh executor + a fresh journal on the same database recovers the mapping
        recovered = GoldExecutor(bridge, GoldJournal(DB(tmp_path / "gold.db")), Settings())
        await recovered.sync()
        assert recovered.tickets == {1: 501} and recovered.comments == {1: owned_comment("scraper-gold:GOLD.pro:1")}

    run(check())


def test_executor_never_adopts_another_routes_ticket(tmp_path):
    from ctb.db import DB
    from ctb.scraper_gold_journal import GoldJournal

    async def check():
        db = DB(tmp_path / 'g.db')
        journal = GoldJournal(db)
        journal.remember('scraper-gold:GOLD.pro', 1, owned_comment('scraper-gold:GOLD.pro:1'))
        bridge = FakeBridge()
        bridge.positions = [{"ticket": 531, "symbol": "GOLD.pro", "owned": True,
                             "comment": owned_comment('scraper-gold:GOLD.pro:1')}]
        eth = GoldExecutor(bridge, journal, Settings(), symbol='ETHUSD', model='scraper-eth')
        await eth.sync()
        assert eth.tickets == {}, "an ETH route must not adopt a GOLD ticket"
        assert journal.comments('scraper-eth:ETHUSD') == {}
        assert journal.comments('scraper-gold:GOLD.pro') == {1: owned_comment('scraper-gold:GOLD.pro:1')}

    run(check())


def test_request_id_is_namespaced_by_route(tmp_path):
    from ctb.db import DB
    from ctb.scraper_gold_journal import GoldJournal

    async def check():
        bridge = FakeBridge()
        ex = GoldExecutor(bridge, GoldJournal(DB(tmp_path / 'g.db')), Settings(), symbol='ETHUSD', model='scraper-eth')
        await ex.sync()
        await ex.apply(place())
        request, = [a for n, a in bridge.calls if n == "place_pending"]
        assert request["request_id"] == "scraper-eth:ETHUSD:1"

    run(check())


def test_kill_reports_unresolved_positions_it_could_not_close():
    async def check():
        bridge = FakeBridge()
        ex = GoldExecutor(bridge, None, Settings())
        await ex.sync()
        bridge.refuse_close = True
        bridge.positions = [{"ticket": 601, "symbol": "GOLD.pro", "owned": True}]
        result = await ex.kill()
        assert result["closed"] == [] and result["unresolved"] == [601]

    run(check())


def test_place_sizes_the_volume_for_the_symbol_contract():
    async def check():
        bridge = FakeBridge()
        ex = GoldExecutor(bridge, None, Settings(), symbol="SOLUSD", model="scraper-sol",
                          factor=lambda: 24.7)
        await ex.sync()
        await ex.apply(place(ref=1, price=20000, sl=21000, tp=19000))
        request, = [a for n, a in bridge.calls if n == "place_pending"]
        assert request["volume"] == 248.0, request["volume"]   # valid SOL grid, gold-risk-equivalent

    run(check())


def test_place_refuses_a_volume_below_the_broker_minimum():
    async def check():
        bridge = FakeBridge()
        ex = GoldExecutor(bridge, None, Settings(), symbol="SOLUSD", model="scraper-sol",
                          factor=lambda: 1.0)
        await ex.sync()
        # lot 1 with factor 1 -> 0.1 raw, rounds to 0 on the SOL 2.0 grid: refuse, never send.
        with pytest.raises(GoldExecutionBlocked, match="below"):
            await ex.apply(place(ref=1, lot=1, price=20000, sl=21000, tp=19000))
        assert not [c for c in bridge.calls if c[0] == "place_pending"]

    run(check())


def test_only_validated_models_may_execute_live():
    from ctb import symbol_models as routing

    assert routing.validated("scraper-gold") is True
    for model in ("scraper-eth", "scraper-btc", "scraper-sol", "scraper-us100", "scraper-us500"):
        assert routing.validated(model) is False, model
