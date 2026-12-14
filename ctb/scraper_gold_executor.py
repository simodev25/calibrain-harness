"""Execute validated Scraper Gold intents on the verified MT5 demo, with gates.

This is the execution boundary only: it turns the engine's ordered intents
(place / cancel / modify / close) into broker calls, keeps the local ref ->
ticket map reconciled with the broker, and refuses any entry a gate blocks.
It never decides what to trade and never falls back to Jev.
"""
from __future__ import annotations

import hashlib
import uuid

from .broker.mt5_bridge import owned_comment
from .instrument import below_minimum, volume_for
from .symbol_models import GOLD_MODEL, GOLD_SYMBOL


class GoldExecutionBlocked(PermissionError):
    """A gate refused the action; nothing was sent."""


class GoldExecutor:
    def __init__(self, mcp, journal, settings, *, symbol=GOLD_SYMBOL, model=GOLD_MODEL, halted=lambda: False,
                 factor=lambda: 1.0, replay_session=False):
        self.mcp, self.journal, self.s, self.halted = mcp, journal, settings, halted
        self.symbol, self.model = symbol, model
        self.factor = factor                       # un-scales the engine lot to this symbol's contract
        self.scope = f'{model}:{symbol}'          # route identity; keeps refs/tickets separate
        self.replay_session = replay_session
        self.account_id = None
        if replay_session:
            self.new_replay()
        self.tickets: dict[int, int] = {}      # engine ref -> broker ticket
        self.comments: dict[int, str] = journal.comments(self.scope) if journal else {}  # ref -> owned comment
        self.synced = False

    def blocker(self) -> str | None:
        if self.halted():
            return "KILL or halt is active"
        if not self.s.trading_enabled:
            return "Auto-trade is off"
        if self.s.mt5_commission_bp is None:
            return "Broker commission estimate is unknown"
        return None

    def request_id(self, ref: int) -> str:
        return f"{self.model}:{self.symbol}:{ref}"

    def new_replay(self) -> None:
        self.scope = f"{self.model}:{self.symbol}:{uuid.uuid4().hex}"
        self.tickets = {}
        self.comments = {}
        self.synced = False

    async def _verified_account(self):
        account = await self.mcp.call("account")
        if account.get("mode") != "demo" or account.get("read_only"):
            raise GoldExecutionBlocked("A verified writable demo account is required")
        identity = account.get("account_id")
        market = getattr(self.s, "market_id", None)
        if market and market.startswith("mt5:") and (
            not identity or "mt5:" + hashlib.sha256(identity.encode()).hexdigest()[:20] != market
        ):
            raise GoldExecutionBlocked("MT5 account identity changed")
        if self.account_id is not None and identity != self.account_id:
            raise GoldExecutionBlocked("MT5 account identity changed")
        self.account_id = identity

    async def route_is_flat(self) -> bool:
        """A new replay cannot adopt any pre-existing bot exposure on its symbol."""
        await self._verified_account()
        orders = await self.mcp.call("pending_orders", {"symbol": self.symbol})
        positions = await self.mcp.call("positions")
        await self._verified_account()
        return not any(o.get("symbol") == self.symbol and str(o.get("comment", "")).startswith("cb:")
                       for o in orders) and not any(
            p.get("symbol") == self.symbol and p.get("owned") for p in positions)

    async def sync(self) -> dict:
        if self.replay_session:
            if not await self.route_is_flat():
                raise GoldExecutionBlocked("Existing broker exposure requires reconciliation")
            self.synced = True
            return {"orders": 0, "owned": 0}
        await self._verified_account()
        orders = await self.mcp.call("pending_orders", {"symbol": self.symbol})
        positions = await self.mcp.call("positions")
        by_comment = {comment: ref for ref, comment in self.comments.items()}
        owned = [p for p in positions if p.get("owned") and p.get("symbol") == self.symbol]
        for item in [*orders, *owned]:
            ref = by_comment.get(item.get("comment"))
            if ref is not None:
                self.tickets[ref] = item["ticket"]
                if self.journal:
                    self.journal.ticket(self.scope, ref, item["ticket"])
        self.synced = True
        return {"orders": len(orders), "owned": len(self.tickets)}

    async def apply(self, event: dict | tuple) -> dict:
        kind, ref = event[1], event[2]
        if self.replay_session:
            if not self.synced:
                raise GoldExecutionBlocked("Replay has not been reconciled")
            await self._verified_account()
            if kind in {"cancel", "modify", "market_close"} and ref in self.tickets:
                comment = self.comments.get(ref)
                items = await (self.mcp.call("pending_orders", {"symbol": self.symbol})
                               if kind == "cancel" else self.mcp.call("positions"))
                matches = [item["ticket"] for item in items if comment and item.get("comment") == comment
                           and item.get("symbol") == self.symbol and (kind == "cancel" or item.get("owned"))]
                if len(matches) != 1:
                    return {"kind": kind, "ref": ref, "noop": True}
                self.tickets[ref] = matches[0]
                await self._verified_account()
        if kind == "place_stop":
            return await self._place(event)
        if kind == "cancel":
            return await self._cancel(ref)
        if kind == "modify":
            return await self._modify(ref, event[3])
        if kind == "market_close":
            return await self._close(ref)
        return {"kind": kind, "ref": ref, "noop": True}

    async def _place(self, event) -> dict:
        _, _, ref, price, lot, _engine, side, sl, tp = event[:9]
        if ref in self.tickets:
            return {"kind": "place_stop", "ref": ref, "ticket": self.tickets[ref], "duplicate": True}
        blocker = self.blocker()
        if blocker:
            raise GoldExecutionBlocked(blocker)
        volume = volume_for(self.symbol, lot, self.factor())
        if below_minimum(self.symbol, volume):
            raise GoldExecutionBlocked(
                f"{self.symbol} volume {volume} is below the broker minimum; refusing rather than over-risk")
        request_id = f"{self.scope}:{ref}" if self.replay_session else self.request_id(ref)
        result = await self.mcp.call("place_pending", {
            "symbol": self.symbol, "side": "long" if side == "buy" else "short",
            "volume": volume, "price": price / 100,
            "stop_loss": sl / 100, "take_profit": tp / 100, "request_id": request_id})
        ticket = result.get("ticket")
        if ticket:
            self.tickets[ref] = ticket
            self.comments[ref] = owned_comment(request_id)
            if self.journal:
                self.journal.remember(self.scope, ref, self.comments[ref])
                self.journal.ticket(self.scope, ref, ticket)
        return {"kind": "place_stop", "ref": ref, "ticket": ticket}

    async def _cancel(self, ref: int) -> dict:
        ticket = self.tickets.pop(ref, None)
        self.comments.pop(ref, None)
        if self.journal:
            self.journal.forget(self.scope, ref)
        if ticket is None:
            return {"kind": "cancel", "ref": ref, "noop": True}
        await self.mcp.call("cancel_pending", {"ticket": ticket})
        return {"kind": "cancel", "ref": ref, "ticket": ticket}

    async def _modify(self, ref: int, stop: int) -> dict:
        ticket = self.tickets.get(ref)
        if ticket is None:
            return {"kind": "modify", "ref": ref, "noop": True}
        await self.mcp.call("modify_position_stop", {"ticket": ticket, "stop_loss": stop / 100})
        return {"kind": "modify", "ref": ref, "ticket": ticket}

    async def _close(self, ref: int) -> dict:
        ticket = self.tickets.pop(ref, None)
        self.comments.pop(ref, None)
        if self.journal:
            self.journal.forget(self.scope, ref)
        if ticket is None:
            return {"kind": "market_close", "ref": ref, "noop": True}
        await self.mcp.call("close_position", {"ticket": ticket})
        return {"kind": "market_close", "ref": ref, "ticket": ticket}

    async def cancel_pending_all(self) -> list[int]:
        """Cancel every owned pending order; never touches a foreign order."""
        orders = await self.mcp.call("pending_orders", {"symbol": self.symbol})
        cancelled = []
        for order in orders:
            if str(order.get("comment", "")).startswith("cb:"):
                await self.mcp.call("cancel_pending", {"ticket": order["ticket"]})
                cancelled.append(order["ticket"])
        return cancelled

    async def kill(self) -> dict:
        """Cancel owned pending orders and close owned positions; report what did not close."""
        cancelled = await self.cancel_pending_all()
        still_pending = {o["ticket"] for o in await self.mcp.call("pending_orders", {"symbol": self.symbol})
                         if str(o.get("comment", "")).startswith("cb:")}
        positions = await self.mcp.call("positions")
        targets = [p["ticket"] for p in positions if p.get("symbol") == self.symbol and p.get("owned")]
        for ticket in targets:
            await self.mcp.call("close_position", {"ticket": ticket})
        left = {p["ticket"] for p in await self.mcp.call("positions")
                if p.get("symbol") == self.symbol and p.get("owned")}
        self.tickets.clear()
        self.comments.clear()
        if self.journal:
            for ref in list(self.journal.comments(self.scope)):
                self.journal.forget(self.scope, ref)
        return {"cancelled": cancelled, "closed": [t for t in targets if t not in left],
                "unresolved": sorted(set(t for t in targets if t in left) | still_pending)}
