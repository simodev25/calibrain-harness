import asyncio
import re
from types import SimpleNamespace

import pytest

from ctb.smc.journal import SmcJournal


def test_duplicate_and_uncertain_reservations_survive_restart(tmp_path):
    from ctb.smc.execution import ExunuIntent

    path = tmp_path / "smc.db"
    intent = ExunuIntent("mt5:demo", "EURUSD", 1_800_000_000_000, "BUY", 1.10, 1.09, 1.12)
    journal = SmcJournal(path)
    assert journal.reserve_exunu(intent)
    assert not journal.reserve_exunu(intent)
    assert journal.update_exunu(intent.request_id, "uncertain", reason="lost acknowledgement")
    journal.close()

    journal = SmcJournal(path)
    try:
        assert not journal.reserve_exunu(intent)
        row, = journal.exunu_unresolved("mt5:demo")
        assert row["status"] == "uncertain" and row["intent"] == intent
        assert re.fullmatch(r"cb:EXUNU SMC:[0-9a-f]{16}", intent.comment)
        assert journal.exunu_unresolved("mt5:other") == []
    finally:
        journal.close()


class Venue:
    def __init__(self, path):
        self.settings = SimpleNamespace(
            trading_enabled=True, mt5_allow_trading=True, market_id="mt5:demo", symbols=["EURUSD"],
            kill_file=path / "KILL", risk_per_trade_pct=.5, max_open_risk_pct=2., mt5_max_margin_pct=20.,
            max_spread_bp=10., mt5_commission_bp=0., daily_loss_limit_pct=3., max_positions=3, max_same_side=2, allow_short=True)
        self.account = {"mode": "demo", "hedging": True, "can_trade": True}
        self._entry_lock = asyncio.Lock()
        self.client = self
        self.healthy, self.calls, self.halted = True, [], False
        self.sync_hook = lambda: None
        self.response = None

    def execution_blocker(self):
        return None if self.healthy and self.account["mode"] == "demo" else "not a verified demo"

    def _entry_guard_reason(self, _symbol):
        return "calendar veto" if self.halted else None

    async def sync(self):
        self.sync_hook()

    async def call(self, tool, args, *, before_send=None):
        if before_send and (reason := before_send()):
            return {"status": "not_submitted", "reason": reason}
        self.calls.append((tool, args))
        if self.response is not None:
            return self.response
        from ctb.smc.execution import ExunuIntent
        i = ExunuIntent(**{k: v for k, v in args.items() if k != "limits"})
        return {"status": "submitted", "ticket": 71, "request_comment": i.comment}


def test_exunu_rechecks_auto_trade_after_broker_sync(tmp_path):
    from ctb.smc.execution import ExunuExecutor, ExunuIntent

    async def run():
        broker = Venue(tmp_path)
        journal = SmcJournal(tmp_path / "smc.db")
        executor = ExunuExecutor(broker, journal, broker.settings, current=lambda _: True, clock=lambda: 1800000001)
        i = ExunuIntent("mt5:demo", "EURUSD", 1800000000000, "BUY", 1.10, 1.09, 1.12)
        broker.sync_hook = lambda: setattr(broker.settings, "trading_enabled", False)
        try:
            assert (await executor.submit(i))["status"] == "blocked"
            assert broker.calls == []
        finally:
            journal.close()
    asyncio.run(run())


@pytest.mark.parametrize("reply,expected", [
    ("matching", "submitted"), ("refused", "not_submitted"),
    ("wrong_ticket", "uncertain"), ("wrong_comment", "uncertain"),
    ("notification_error", "submitted"),
])
def test_exunu_notifies_only_a_new_journaled_confirmation(tmp_path, reply, expected):
    from ctb.smc.execution import ExunuExecutor, ExunuIntent

    async def run():
        broker = Venue(tmp_path)
        journal = SmcJournal(tmp_path / "smc.db")
        intent = ExunuIntent("mt5:demo", "EURUSD", 1800000000000, "BUY", 1.10, 1.09, 1.12)
        seen = []

        def on_submitted(i, ticket):
            seen.append((i, ticket, journal.exunu_status(i)))
            if reply == "notification_error":
                raise RuntimeError("sound publisher unavailable")

        broker.response = {"status": "submitted", "ticket": 88, "request_comment": intent.comment}
        if reply == "refused":
            broker.response = {"status": "not_submitted", "reason": "margin cap"}
        elif reply == "wrong_ticket":
            broker.response["ticket"] = 0
        elif reply == "wrong_comment":
            broker.response["request_comment"] = "unrelated"
        executor = ExunuExecutor(broker, journal, broker.settings, current=lambda _: True,
                                 on_submitted=on_submitted, clock=lambda: 1800000001)
        try:
            assert (await executor.submit(intent))["status"] == expected
            assert (await executor.submit(intent))["status"] == "blocked"
            broker.response = {"status": "submitted", "ticket": 88, "request_comment": intent.comment}
            assert await executor.reconcile() == []
            assert seen == ([(intent, 88, {"status": "submitted", "ticket": 88, "reason": None})]
                            if expected == "submitted" else [])
            assert sum(tool == "place_exunu_pending" for tool, _ in broker.calls) == 1
        finally:
            journal.close()
    asyncio.run(run())


def test_exunu_passes_live_calibrain_settings_and_does_not_repeat_uncertain_send(tmp_path):
    from ctb.smc.execution import ExunuExecutor, ExunuIntent

    async def run():
        broker = Venue(tmp_path)
        broker.response = {"status": "uncertain", "reason": "timeout"}
        i = ExunuIntent("mt5:demo", "EURUSD", 1800000000000, "BUY", 1.10, 1.09, 1.12)
        with_journal = tmp_path / "smc.db"
        broker.settings.max_open_risk_pct = 1.25
        for expected in ["uncertain", "blocked"]:
            journal = SmcJournal(with_journal)
            try:
                executor = ExunuExecutor(broker, journal, broker.settings, current=lambda _: True,
                                         clock=lambda: 1800000001)
                assert (await executor.submit(i))["status"] == expected
            finally:
                journal.close()
        (tool, args), = broker.calls
        assert tool == "place_exunu_pending" and args["entry"] == 1.10
        assert args["limits"] == {"risk_pct": .5, "portfolio_pct": 1.25, "margin_pct": 20., "spread_bp": 10., "commission_bp": 0.,
                                  "daily_loss_pct": 3., "max_positions": 3, "max_same_side": 2, "allow_short": True}
    asyncio.run(run())


def test_exunu_reconciles_fill_without_closing_it_on_auto_trade_off(tmp_path):
    from ctb.smc.execution import ExunuExecutor, ExunuIntent

    async def run():
        broker = Venue(tmp_path)
        i = ExunuIntent("mt5:demo", "EURUSD", 1800000000000, "BUY", 1.10, 1.09, 1.12)
        path = tmp_path / "smc.db"
        journal = SmcJournal(path)
        assert journal.reserve_exunu(i)
        journal.close()  # crash/stop before acknowledgement
        journal = SmcJournal(path)
        try:
            executor = ExunuExecutor(broker, journal, broker.settings, current=lambda _: True,
                                     clock=lambda: 1800000001)
            broker.response = {"status": "filled", "ticket": 88, "request_comment": i.comment}
            broker.settings.trading_enabled = False
            assert await executor.cancel_pending("Auto-trade OFF") == []
            result, = journal.exunu_unresolved(i.market_id)
            assert result["status"] == "filled" and result["ticket"] == 88
            (tool, args), = broker.calls
            assert tool == "exunu_order_state" and args["action"] == "cancel"
            broker.response = {"status": "closed", "request_comment": i.comment}
            assert await executor.cancel_pending("KILL", force=True) == []
            assert broker.calls[-1][1]["action"] == "kill"
            assert journal.exunu_unresolved(i.market_id) == []
        finally:
            journal.close()
    asyncio.run(run())


def test_exunu_missing_fill_evidence_blocks_other_entries_until_reconciled(tmp_path):
    from ctb.smc.execution import ExunuExecutor, ExunuIntent

    async def run():
        broker = Venue(tmp_path)
        journal = SmcJournal(tmp_path / "smc.db")
        i = ExunuIntent("mt5:demo", "EURUSD", 1800000000000, "BUY", 1.10, 1.09, 1.12)
        try:
            assert journal.reserve_exunu(i)
            assert journal.update_exunu(i.request_id, "filled", ticket=88)
            broker.response = {"status": "uncertain", "request_comment": i.comment}
            executor = ExunuExecutor(broker, journal, broker.settings, current=lambda _: True)
            assert await executor.reconcile() == ["EURUSD"]
            assert executor.legacy_blocker()
        finally:
            journal.close()
    asyncio.run(run())


def test_exunu_keeps_trying_an_unconfirmed_cancel_after_restart(tmp_path):
    from ctb.smc.execution import ExunuExecutor, ExunuIntent

    async def run():
        broker = Venue(tmp_path)
        i = ExunuIntent("mt5:demo", "EURUSD", 1800000000000, "BUY", 1.10, 1.09, 1.12)
        path = tmp_path / "smc.db"
        journal = SmcJournal(path)
        assert journal.reserve_exunu(i)
        assert journal.update_exunu(i.request_id, "submitted", ticket=88)
        broker.response = {"status": "uncertain", "request_comment": i.comment}
        ex = ExunuExecutor(broker, journal, broker.settings, current=lambda _: False)
        assert await ex.reconcile() == ["EURUSD"]
        journal.close()

        journal = SmcJournal(path)
        try:
            broker.response = {"status": "cancelled", "ticket": 88, "request_comment": i.comment}
            ex = ExunuExecutor(broker, journal, broker.settings, current=lambda _: True)
            assert await ex.reconcile() == []
            assert [args["action"] for _, args in broker.calls] == ["cancel", "cancel"]
            assert journal.exunu_unresolved(i.market_id) == []
        finally:
            journal.close()
    asyncio.run(run())
