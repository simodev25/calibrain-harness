"""V1 order lifecycle. The native bridge independently authorizes any write."""
from __future__ import annotations

import hashlib
import math

from .broker.mt5_bridge import MAGIC, owned_comment
from .eth_pilot_journal import position_open_ms
from .eth_pilot_signal import ENTRY_END_MS, POSITION_HOLD_MS, EntryGate


class EthPilotExecutor:
    def __init__(self, mcp, journal, settings, *, symbol="ETHUSD", model="scraper-eth", halted=lambda: False):
        self.mcp, self.journal, self.s = mcp, journal, settings
        self.symbol, self.model, self.halted = symbol, model, halted
        self.scope = f"{model}:{symbol}"

    def blocker(self) -> str | None:
        if self.symbol != "ETHUSD" or self.model != "scraper-eth" or self.journal is None:
            return "ETH V1 exact route and durable journal required"
        kill = getattr(self.s, "kill_file", None)
        if self.halted() or (kill is not None and kill.exists()):
            return "ETH V1 paused by existing safety controls"
        if not self.s.trading_enabled or not self.s.mt5_allow_trading:
            return "Auto-trade is off"
        if self.s.mt5_commission_bp is None:
            return "Broker commission estimate is unknown"
        return None

    async def _account(self) -> dict | None:
        a = await self.mcp.call("account")
        name = a.get("account_id")
        if (a.get("server") != "OANDATMS-MT5" or a.get("mode") != "demo" or a.get("hedging") is not True
                or a.get("read_only") is not False or a.get("can_trade") is not True
                or not isinstance(name, str) or not name):
            return None
        actual = "mt5:" + hashlib.sha256(name.encode()).hexdigest()[:20]
        return a if actual == self.s.market_id else None

    async def submit(self, intent, *, confirmed_ms: int, quote_ms: int, at_ms: int) -> dict:
        def result(status, reason=None, **extra):
            return {"status": status, "ref": intent.ref, "reason": reason, **extra}

        if reason := self.blocker():
            return result("blocked", reason)
        if at_ms >= ENTRY_END_MS or not 0 <= at_ms - quote_ms <= EntryGate.QUOTE_STALE_MS:
            return result("blocked", "ETH V1 entry window or quote expired")
        if intent.side == -1 and not self.s.allow_short:
            return result("blocked", "Short entries disabled")
        expected = self.s.market_id
        if await self._account() is None or self.s.market_id != expected:
            return result("blocked", "Expected writable OANDA hedging demo account")
        if reason := self.blocker():
            return result("blocked", reason)
        claim = self.journal.reserve(expected, self.scope, intent.ref, at_ms)
        if claim != "reserved":
            return result(claim, "ETH request pending reconciliation or already journaled")
        self.journal.note(self.scope, "dispatch", f"{intent.ref} confirm_ms={confirmed_ms} quote_ms={quote_ms}")
        try:
            reply = await self.mcp.call("place_eth_v1_order", {
                "symbol": self.symbol, "side": "long" if intent.side == 1 else "short",
                "volume": intent.volume, "request_id": intent.ref, "market_id": expected,
                "confirmed_ms": confirmed_ms, "ready_quote_ms": quote_ms, "level": intent.level,
                "risk": intent.risk, "risk_pct": self.s.risk_per_trade_pct,
                "portfolio_pct": self.s.max_open_risk_pct, "margin_pct": self.s.mt5_max_margin_pct})
        except Exception as exc:
            reply = {"reason": str(exc)[:200]}
        if not isinstance(reply, dict):
            reply = {"reason": "Unrecognized broker reply"}
        p = reply.get("position")
        ticket = reply.get("ticket")
        if (reply.get("status") == "filled" and isinstance(p, dict) and self._owns(p, intent.ref)
                and type(ticket) is int and ticket > 0 and p.get("ticket") == ticket and position_open_ms(p)):
            status = "filled"
        elif reply.get("status") == "not_submitted" and not any(reply.get(k) for k in ("ticket", "order", "deal")):
            status = "not_submitted"
        else:
            status = "uncertain"
            reply.setdefault("reason", "No confirmed matching position ticket; reconciliation required")
            if not isinstance(p, dict) or not self._owns(p, intent.ref):
                reply.pop("position", None)
        self.journal.finish(expected, self.scope, intent.ref, status, reply)
        return result(status, reply.get("reason"), ticket=ticket,
                      risk_amount=reply.get("risk_amount"), currency=reply.get("currency"))

    def _owns(self, position: dict, ref: str) -> bool:
        return (position.get("symbol") == "ETHUSD" and position.get("owned") is True
                and position.get("comment") == owned_comment(ref))

    @staticmethod
    def _matches(position: dict, current: dict) -> bool:
        """A journaled fill only ever closes the exact native position it recorded.

        Once a field is known, a divergence means the broker object is not the one
        this request opened; it is left untouched and blocks new entries instead.
        """
        return all(
            current[field] is None or position.get(native) == current[field]
            for field, native in (("ticket", "ticket"), ("position_id", "identifier"),
                                  ("position_type", "type"), ("position_volume", "volume")))

    async def _close(self, current: dict, position: dict, market_id: str, *, force: bool) -> str:
        if not self.journal.transition(current, "closing", position=position):
            return "skipped"
        try:
            res = await self.mcp.call("close_eth_v1_position", {
                "ticket": position["ticket"], "request_id": current["ref"], "market_id": market_id,
                "position_id": position["identifier"], "position_type": position["type"],
                "volume": position["volume"], "force": force})
        except Exception as exc:
            res = {"error": str(exc)[:200]}
        if not isinstance(res, dict):
            res = {}
        # Only a proven refusal before order_send may ever be reattempted.
        status = {"submitted": "close_submitted", "not_submitted": "filled"}.get(
            res.get("submission"), "close_uncertain")
        self.journal.transition({**current, "status": "closing"}, status, reason=res.get("error"))
        return status

    async def kill(self, now_ms: int) -> list[int]:
        """Stop-all: close only positions this journal recorded, through the guarded path.

        A foreign ETH ticket is never touched, and a close whose reply was already
        uncertain is never re-sent."""
        if self.symbol != "ETHUSD" or self.model != "scraper-eth" or self.journal is None:
            return []
        market_id = self.s.market_id
        rows = self.journal.active(market_id, self.scope)
        if not rows or await self._account() is None:
            return []
        positions = await self.mcp.call("positions")
        closed = []
        for current in rows:
            if current["status"] != "filled":
                continue
            matching = [p for p in positions if self._owns(p, current["ref"]) and self._matches(p, current)]
            if len(matching) != 1:
                continue
            if await self._close(current, matching[0], market_id, force=False) == "close_submitted":
                closed.append(matching[0]["ticket"])
        return closed

    async def reconcile(self, now_ms: int) -> list[dict]:
        if self.symbol != "ETHUSD" or self.model != "scraper-eth" or self.journal is None:
            return []
        market_id = self.s.market_id
        rows = self.journal.active(market_id, self.scope)
        if not rows:
            return []
        account = await self._account()
        if account is None or self.s.market_id != market_id:
            return []
        positions = await self.mcp.call("positions")
        events = []
        deals = None
        for current in rows:
            ref, status = current["ref"], current["status"]
            matching = [p for p in positions if self._owns(p, ref) and self._matches(p, current)]
            if len(matching) > 1:
                continue
            if not matching:
                if deals is None:
                    deals = await self.mcp.call("deals", {"since": min(r["at_ms"] for r in rows) / 1000 - 60})
                if closed := self._exit_evidence(current, deals):
                    pnl, closed_ms, reason = closed
                    if self.journal.transition(current, "closed", pnl=pnl, closed_ms=closed_ms,
                                               reason=reason, currency=account.get("currency")):
                        events.append({"ref": ref, "status": "closed", "reason": reason, "pnl": pnl,
                                       "currency": account.get("currency")})
                continue
            p = matching[0]
            opened = position_open_ms(p)
            if not opened or not p.get("identifier"):
                continue
            if status in ("sending", "uncertain"):
                if not self.journal.transition(current, "filled", position=p, currency=account.get("currency")):
                    continue
                current = {**current, "status": "filled"}
                events.append({"ref": ref, "status": "fill_recovered", "ticket": p["ticket"]})
            due = now_ms - opened >= POSITION_HOLD_MS
            protected = p.get("sl") and p.get("tp")
            if current["status"] != "filled" or (protected and not due):
                continue
            close_status = await self._close(current, p, market_id, force=False)
            if close_status != "skipped":
                events.append({"ref": ref, "status": close_status, "ticket": p["ticket"],
                               "reason": "time_exit" if protected else "missing_protection"})
        return events

    @staticmethod
    def _exit_evidence(current: dict, deals: list[dict]):
        exact = [d for d in deals if d.get("symbol") == "ETHUSD"]
        refs = {d.get("position_id") for d in exact if d.get("entry") == 0 and d.get("magic") == MAGIC
                and d.get("comment") == owned_comment(current["ref"])}
        if len(refs) != 1 or None in refs or 0 in refs:
            return None
        pos_id, = refs
        if current["position_id"] not in (None, pos_id):
            return None
        items = [d for d in exact if d.get("position_id") == pos_id]
        ins = [d for d in items if d.get("entry") == 0]
        outs = [d for d in items if d.get("entry") in (1, 3)]
        if not ins or not outs or len(ins) + len(outs) != len(items):
            return None
        keys = ("volume", "time", "profit", "commission", "fee", "swap")
        if any(not all(type(d.get(k)) in (int, float) and math.isfinite(d[k]) for k in keys)
               or d["volume"] <= 0 or d["time"] <= 0 for d in items):
            return None
        if not math.isclose(sum(d["volume"] for d in ins), sum(d["volume"] for d in outs), abs_tol=1e-8):
            return None
        pnl = math.fsum(d[k] for d in items for k in ("profit", "commission", "fee", "swap"))
        reasons = {d.get("reason") for d in outs}
        reason = "stop_loss" if reasons == {4} else "take_profit" if reasons == {5} else "broker_exit"
        return pnl, round(max(d["time"] for d in outs) * 1000), reason
