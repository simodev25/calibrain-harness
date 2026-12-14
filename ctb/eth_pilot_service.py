"""ETHUSD demo pilot: one confirmed signal becomes one protected market order.

This is the only place in the pilot that can write to the broker. It is kept
apart from Jev's executor and from Scraper Gold's route: its own scope, its own
request ids, and a market order that carries its native stop and a far backup
target so the portfolio protection checks stay untouched. It never retries an
uncertain submission and never adopts a position it did not submit.
"""
from __future__ import annotations

from .eth_pilot_signal import Quote

#: A far target keeps the broker's protected-order contract (SL *and* TP) while
#: leaving the time exit as the real exit. It is logged whenever it fills.
BACKUP_TP_R = 10.0


class EthPilotExecutor:
    def __init__(self, mcp, journal, settings, *, symbol="ETHUSD", model="scraper-eth", scope=None):
        self.mcp, self.journal, self.s = mcp, journal, settings
        self.symbol, self.model = symbol, model
        self.scope = scope or f"{model}:{symbol}"
        self.submitted: dict[str, dict] = {}          # ref -> {"ticket", "at_ms"}
        self.uncertain: set[str] = set()

    def blocker(self) -> str | None:
        if not self.s.trading_enabled:
            return "Auto-trade is off"
        if self.s.mt5_commission_bp is None:
            return "Broker commission estimate is unknown"
        return None

    async def submit(self, intent, *, stop_loss: float, take_profit: float, at_ms: int) -> dict:
        """Submit one protected order. A ref is submitted at most once, ever."""
        if intent.ref in self.submitted:
            return {"status": "duplicate", **self.submitted[intent.ref]}
        if intent.ref in self.uncertain:
            return {"status": "uncertain", "ref": intent.ref}
        if (reason := self.blocker()) is not None:
            return {"status": "blocked", "reason": reason}
        account = await self.mcp.call("account")
        if account.get("mode") != "demo" or account.get("read_only"):
            return {"status": "blocked", "reason": "A verified writable demo account is required"}
        try:
            result = await self.mcp.call("place_protected_order", {
                "symbol": self.symbol, "side": "long" if intent.side == 1 else "short",
                "volume": intent.volume, "stop_loss": stop_loss, "take_profit": take_profit,
                "request_id": intent.ref})
        except Exception as exc:  # noqa: BLE001  a lost reply is never a retry
            self.uncertain.add(intent.ref)
            return {"status": "uncertain", "ref": intent.ref, "reason": str(exc)[:200]}
        ticket = result.get("ticket")
        if ticket:
            self.submitted[intent.ref] = {"ticket": ticket, "at_ms": at_ms}
            if self.journal:
                self.journal.remember(self.scope, intent.ref, intent.ref)
                self.journal.ticket(self.scope, intent.ref, ticket)
        return {"status": result.get("status", "submitted"), "ref": intent.ref, "ticket": ticket}

    async def open_pilot_positions(self) -> list[dict]:
        positions = await self.mcp.call("positions")
        return [p for p in positions if p.get("symbol") == self.symbol and p.get("owned")]

    async def close_due(self, now_ms: int, hold_ms: int) -> list[int]:
        """Close only this pilot's own positions once their time exit is due."""
        closed = []
        for ticket, info in list(self.submitted.items()):
            if now_ms - info["at_ms"] < hold_ms:
                continue
            mine = [p for p in await self.open_pilot_positions() if p["ticket"] == info["ticket"]]
            if mine:
                await self.mcp.call("close_position", {"ticket": info["ticket"]})
                closed.append(info["ticket"])
        return closed


class EthPilotService:
    """One pilot loop: fresh quotes -> gate -> (confirmed) protected order."""

    HOLD_MS = 15 * 60_000
    SUBMIT_MAX_AGE_MS = 2_000

    def __init__(self, mcp, journal, settings, *, gate, planner, rows_fn, symbol="ETHUSD",
                 model="scraper-eth", execution=False, executor=None):
        self.mcp, self.s, self.gate, self.planner, self.rows_fn = mcp, settings, gate, planner, rows_fn
        self.symbol, self.model, self.execution = symbol, model, execution
        self.executor = executor or EthPilotExecutor(mcp, journal, settings, symbol=symbol, model=model)
        self.ticks: list[tuple[int, int, int]] = []
        self.last_mode: str | None = None
        self.journal = journal

    def _record(self, kind: str, detail: str) -> None:
        if self.journal and hasattr(self.journal, "note"):
            self.journal.note(self.executor.scope, kind, detail)

    async def cycle(self, now_ms: int) -> dict:
        if not self.execution:
            self.last_mode = "observe"
            return {"mode": "observe"}
        quote = await self.mcp.call("quote", {"symbol": self.symbol})
        if quote.get("stale"):
            self.last_mode = "data_unavailable"
            return {"mode": "data_unavailable", "reason": "stale quote"}
        q = Quote(int(quote["time_ms"]), float(quote["bid"]), float(quote["ask"]))
        self.ticks.append((q.ms, round(q.bid * 100), round(q.ask * 100)))
        # Keep the buffer bounded: the engine only needs the ticks since the
        # last decision slot, and an unbounded list would slow every replay.
        if len(self.ticks) > 20_000:
            floor = q.ms - 2 * 3_600_000
            self.ticks = [tick for tick in self.ticks if tick[0] >= floor]
        # Arm any new clone placement before consuming the quote, so a level is
        # never armed retroactively from a price that already crossed it.
        for intent in self.planner.intents(self.rows_fn(), self.ticks, now_ms // 1000):
            if not self.gate.arm(intent):
                self._record("arm_rejected", intent.ref)
        decisions = self.gate.on_quote(q, now_ms)
        applied = []
        for decision in decisions:
            if decision.kind != "ready":
                self._record(decision.kind, getattr(decision.intent, "ref", ""))
                continue
            if now_ms - decision.confirmed_at_ms > self.SUBMIT_MAX_AGE_MS:
                self._record("stale_dropped", decision.intent.ref)
                continue
            intent = decision.intent
            stop_loss = intent.level - intent.side * intent.risk
            take_profit = intent.level + intent.side * BACKUP_TP_R * intent.risk
            outcome = await self.executor.submit(intent, stop_loss=stop_loss,
                                                 take_profit=take_profit, at_ms=now_ms)
            applied.append(outcome)
        closed = await self.executor.close_due(now_ms, self.HOLD_MS)
        self.last_mode = "execute"
        return {"mode": "execute", "ticks": len(self.ticks), "applied": applied, "closed": closed}
