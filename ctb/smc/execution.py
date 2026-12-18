"""Identity and execution boundary for EXUNU M15 orders."""
from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
import hashlib
import json
import logging
import time
from typing import Callable


@dataclass(frozen=True)
class ExunuIntent:
    market_id: str
    symbol: str
    close_ms: int
    direction: str
    entry: float
    stop_loss: float
    take_profit: float

    @property
    def request_id(self) -> str:
        key = json.dumps([self.market_id, self.symbol, self.close_ms], separators=(",", ":"))
        return hashlib.sha256(key.encode()).hexdigest()

    @property
    def comment(self) -> str:
        return "cb:EXUNU SMC:" + self.request_id[:16]


class ExunuExecutor:
    """Reserve durably before calling the venue; never retry an uncertain order."""

    def __init__(self, executor, journal, settings, *, current, halted=lambda: False,
                 notify=lambda *_: None, clock=time.time,
                 on_submitted: Callable[[ExunuIntent, int], None] | None = None):
        self.executor, self.journal, self.settings = executor, journal, settings
        self.current, self.halted, self.notify, self.clock = current, halted, notify, clock
        self.on_submitted = on_submitted
        self.disarm_generation = 0

    def _blocker(self, intent: ExunuIntent, generation: int) -> str | None:
        s = self.settings
        if not s.trading_enabled or generation != self.disarm_generation:
            return "Auto-trade is off or was toggled since confirmation"
        if not s.mt5_allow_trading or s.kill_file.exists() or self.halted():
            return "Calibrain execution halted"
        if s.market_id != intent.market_id or intent.symbol not in s.symbols:
            return "MT5 account or watchlist changed"
        if not 0 <= self.clock() - intent.close_ms / 1000 <= 30 or not self.current(intent):
            return "EXUNU confirmation expired or withdrawn"
        if intent.direction == "SELL" and not s.allow_short:
            return "Short entries disabled"
        return self.executor.execution_blocker() or self.executor._entry_guard_reason(intent.symbol)

    def _limits(self) -> dict:
        s = self.settings
        return {"risk_pct": s.risk_per_trade_pct, "portfolio_pct": s.max_open_risk_pct,
                "margin_pct": s.mt5_max_margin_pct, "spread_bp": s.max_spread_bp, "commission_bp": s.mt5_commission_bp,
                "daily_loss_pct": s.daily_loss_limit_pct, "max_positions": s.max_positions,
                "max_same_side": s.max_same_side, "allow_short": s.allow_short}

    def legacy_blocker(self) -> str | None:
        if any(row["status"] in {"reserved", "uncertain"}
               for row in self.journal.exunu_unresolved(self.settings.market_id)):
            return "An unconfirmed EXUNU order reserves Calibrain's portfolio risk"
        return None

    async def submit(self, intent: ExunuIntent) -> dict:
        def finish(status, reason=None, ticket=None):
            self.notify(intent.symbol, status, reason, ticket)
            return {"status": status, "reason": reason, "ticket": ticket}

        generation = self.disarm_generation
        if reason := self._blocker(intent, generation):
            return finish("blocked", reason)
        async with self.executor._entry_lock:
            await self.executor.sync()
            if reason := self._blocker(intent, generation):
                return finish("blocked", reason)
            entries = self.journal.exunu_unresolved(intent.market_id)
            if any(row["status"] in ("reserved", "uncertain") for row in entries):
                return finish("blocked", "Earlier EXUNU order must be reconciled")
            if not self.journal.reserve_exunu(intent):
                return finish("blocked", "This M15 confirmation was already journaled")
            params = {**asdict(intent), "limits": self._limits()}

            def recheck_dispatch():
                # The MCP worker can be queued behind other calls. Re-read
                # Settings and Auto-trade in the worker immediately before send.
                if reason := self._blocker(intent, generation):
                    return reason
                params["limits"] = self._limits()
                return None

            try:
                ack = await self.executor.client.call("place_exunu_pending", params, before_send=recheck_dispatch)
            except Exception as exc:
                ack = {"reason": str(exc)[:300]}
            if not isinstance(ack, dict):
                ack = {}
            ticket, reason = ack.get("ticket"), ack.get("reason")
            if (ack.get("status") == "submitted" and type(ticket) is int and ticket > 0
                    and ack.get("request_comment") == intent.comment):
                status = "submitted"
            elif ack.get("status") == "not_submitted" and not any(ack.get(k) for k in ("ticket", "order", "deal")):
                status, ticket = "not_submitted", None
            else:
                status, ticket = "uncertain", None
                reason = reason or "No confirmed matching MT5 order ticket"
            saved = self.journal.update_exunu(intent.request_id, status, reason=reason, ticket=ticket)
            if saved and status == "submitted" and self.on_submitted is not None:
                # Direct confirmation only: reconciliation never replays old tickets.
                try:
                    self.on_submitted(intent, ticket)
                except Exception:
                    logging.getLogger(__name__).exception("EXUNU submission notification failed")
            return finish(status, reason, ticket)

    async def cancel_pending(self, reason: str, *, force: bool = False) -> list[str]:
        self.disarm_generation += 1
        return await self.reconcile(action="kill" if force else "cancel", reason=reason)

    async def reconcile(self, *, action: str | None = None, reason: str | None = None) -> list[str]:
        unresolved = []
        market_id = self.settings.market_id
        if not self.journal.exunu_unresolved(market_id):
            return unresolved
        async with self.executor._entry_lock:
            for row in self.journal.exunu_unresolved(market_id):
                i = row["intent"]
                if self.settings.market_id != market_id:
                    unresolved.append(i.symbol)
                    continue
                command = action
                if command is None:
                    if self.settings.kill_file.exists():
                        command = "kill"
                    elif (row["cancel_requested"] or not self.settings.trading_enabled
                          or self.halted() or not self.current(i)):
                        command = "cancel"
                    else:
                        command = "read"
                if row["status"] == "filled" and command == "cancel":
                    command = "read"
                elif command in {"cancel", "kill"} and row["status"] != "filled":
                    # Do not re-arm if the quote or Auto-trade changes again before acknowledgement.
                    self.journal.request_exunu_cancel(i.request_id)
                try:
                    ack = await self.executor.client.call("exunu_order_state", {
                        "market_id": market_id, "symbol": i.symbol, "close_ms": i.close_ms,
                        "direction": i.direction, "action": command})
                except Exception as exc:
                    ack = {"reason": str(exc)[:300]}
                status = ack.get("status") if isinstance(ack, dict) and ack.get("request_comment") == i.comment else None
                if status not in {"submitted", "filled", "cancelled", "expired", "closed"}:
                    status = "uncertain"
                ticket = ack.get("ticket") if isinstance(ack, dict) else None
                detail = (ack.get("reason") if isinstance(ack, dict) else None) or reason
                if status != row["status"] and self.journal.update_exunu(
                        i.request_id, status, ticket=ticket if type(ticket) is int and ticket > 0 else None, reason=detail):
                    self.notify(i.symbol, status, detail, ticket)
                if status == "uncertain" or (command == "kill" and status in {"submitted", "filled"}) \
                        or (command == "cancel" and status == "submitted"):
                    unresolved.append(i.symbol)
        return unresolved

    async def run(self) -> None:
        while True:
            try:
                await self.reconcile()
            except Exception:
                logging.getLogger(__name__).exception("EXUNU reconciliation failed")
            await asyncio.sleep(1)
