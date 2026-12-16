"""Identity and execution boundary for EXUNU M15 orders."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import time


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
                 notify=lambda *_: None, clock=time.time):
        self.executor, self.journal, self.settings = executor, journal, settings
        self.current, self.halted, self.notify, self.clock = current, halted, notify, clock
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
            s = self.settings
            limits = {"risk_pct": s.risk_per_trade_pct, "portfolio_pct": s.max_open_risk_pct,
                      "margin_pct": s.mt5_max_margin_pct, "spread_bp": s.max_spread_bp,
                      "daily_loss_pct": s.daily_loss_limit_pct, "max_positions": s.max_positions,
                      "max_same_side": s.max_same_side, "allow_short": s.allow_short}
            if not self.journal.reserve_exunu(intent):
                return finish("blocked", "This M15 confirmation was already journaled")
            # Last gate and reservation are synchronous. OFF and KILL drain the
            # entry lock before ending already-transmitted pending exposure.
            try:
                ack = await self.executor.client.call("place_exunu_pending", {**asdict(intent), "limits": limits})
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
            self.journal.update_exunu(intent.request_id, status, reason=reason, ticket=ticket)
            return finish(status, reason, ticket)
