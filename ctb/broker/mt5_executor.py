"""Demo-only MT5 execution with account-currency risk and persistent request ownership."""
from __future__ import annotations

import asyncio
import hashlib
import math
import time
import uuid
from datetime import datetime, timezone
from time import monotonic

from ..policy import risk_pct_for
from .mt5_bridge import MAGIC, owned_comment

#: MT5 order type -> readable side/kind (2=buy limit, 4=buy stop, ...).
_ORDER_SIDE = {2: "buy", 3: "sell", 4: "buy", 5: "sell", 6: "buy", 7: "sell"}
_ORDER_KIND = {2: "limit", 3: "limit", 4: "stop", 5: "stop", 6: "stop limit", 7: "stop limit"}


def _slippage_bp(side, price, reference, *, entry):
    """Signed adverse basis points; absent historical references stay unknown."""
    if side not in ("long", "short") or not all(
            isinstance(x, (int, float)) and math.isfinite(x) and x > 0 for x in (price, reference)):
        return None
    sign = 1 if side == "long" else -1
    return sign * (1 if entry else -1) * (price-reference)/reference*10000


class Mt5Executor:
    def __init__(self, settings, db, client, emit):
        self.s, self.db, self.client, self.emit = settings, db, client, emit
        self.wallet, self.account = {}, {}
        self.positions, self.open_orders = [], []
        self._orders_at = 0.
        self.position_revisions: dict[int, int] = {}
        self._position_revision = 0
        self.instruments = {}
        self.sync_error = "MT5 account not synchronized"
        self.halted_reason = None
        self.last_sync = 0.
        self.run_id_fn = lambda: None
        self.corr_fn = lambda *args: []
        self.entry_guard = None  # must be explicitly wired; never assume missing calendar means clear
        self.eth_v1_portfolio = None  # risk-only; never appended to active() or position management
        self._calendar_block_states = {}
        self._entry_lock, self._sync_lock = asyncio.Lock(), asyncio.Lock()
        self._managed = {}  # native broker SL/TP; no synthetic mainnet stop watcher
        self._lev_set = set()  # old API compatibility, never modifies broker leverage
        self._session_started = time.time()  # restart reconciliation is historical, not a new entry

    def _notify_opened(self, trade, ticket):
        """Best-effort live notification, never part of execution certainty."""
        try:
            if (trade.get("opened_ts") or 0) < self._session_started:
                return
            self.emit("trade", {"action": "opened", "id": trade["id"],
                "market_id": trade["market_id"], "broker_ticket": ticket,
                "symbol": trade["symbol"], "side": trade["side"],
                "opened_ts": trade["opened_ts"], "confirmed_ts": time.time()})
        except Exception:
            pass  # a subscriber failure must not turn a confirmed fill into an uncertain order

    def active(self):
        return self.db.query("SELECT * FROM trades WHERE market_id=? AND venue='mt5' "
                             "AND status IN ('open','opening')", (self.s.market_id,))

    def daily_pnl(self):
        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        return sum(r["realized_pnl"] or 0 for r in self.db.query(
            "SELECT realized_pnl FROM trades WHERE market_id=? AND venue='mt5' AND status='closed' AND closed_ts>=?",
            (self.s.market_id, today)))

    def execution_blocker(self):
        if self.sync_error or not self.client.connected:
            return self.sync_error or "MT5 MCP disconnected"
        if self.account.get("mode") != "demo" or not self.account.get("hedging"):
            return "Only demo hedging accounts may execute"
        if not self.s.mt5_allow_trading or not self.account.get("can_trade"):
            return "MT5 MCP read-only; explicit demo execution permission is required"
        if self.account.get("portfolio_risk_at_send") is not True:
            return "Update the MT5 bridge: native portfolio risk check unavailable"
        if self.s.mt5_commission_bp is None:
            return "Broker commission estimate is unknown; configure CTB_MT5_COMMISSION_BP"
        if self.halted_reason:
            return self.halted_reason
        return None

    async def start(self):
        await self.sync()

    async def _position_snapshot(self):
        account = await self.client.call("account")
        market = "mt5:"+hashlib.sha256(account["account_id"].encode()).hexdigest()[:20]
        if market != self.s.market_id:
            raise RuntimeError("MT5 account identity changed; entries halted")
        return account, await self.client.call("positions")

    async def _pending_snapshot(self):
        """Owned pending orders on the Scraper routes, so the UI can show them.

        The bridge reads pending orders per exact symbol; only the Scraper-routed
        symbols are swept (the Jev path owns market positions, not this book)."""
        from .. import symbol_models as symbol_routing
        out = []
        for symbol in self.s.symbols:
            if self.s.model_for(symbol) not in symbol_routing.LIVE_MODELS:
                continue
            try:
                orders = await self.client.call("pending_orders", {"symbol": symbol})
            except Exception:  # noqa: BLE001
                continue
            out += [o for o in orders if str(o.get("comment", "")).startswith("cb:")]
        return out

    @staticmethod
    def _owned_position(trade, positions):
        # A confirmed identifier survives broker ticket changes. Before confirmation,
        # the persisted request comment identifies exactly one native position.
        if trade["side"] not in ("long", "short"):
            return None
        matches = [p for p in positions if p.get("owned") is True and p["symbol"] == trade["symbol"]
                   and p["type"] == (0 if trade["side"] == "long" else 1)
                   and (p["identifier"] == trade["broker_position_id"] if trade["broker_position_id"] is not None
                        else trade["entry_link_id"] and p.get("comment") == trade["entry_link_id"]
                        and trade["broker_ticket"] in (None, p["ticket"]))]
        return matches[0] if len(matches) == 1 else None

    async def sync(self):
        async with self._sync_lock:
            try:
                account, positions = await self._position_snapshot()
                self._track_position_revisions(positions)
                self.account, self.positions = account, positions
                if time.time() - self._orders_at >= 10:
                    self.open_orders, self._orders_at = await self._pending_snapshot(), time.time()
                self.wallet = {"equity": account["equity"], "balance": account["balance"],
                               "available": account["free_margin"], "unrealized_pnl": account["profit"],
                               "margin": account["margin"], "currency": account["currency"]}
                self.sync_error, self.last_sync = None, time.time()
                await self._reconcile()
            except Exception as exc:
                self.position_revisions.clear()
                self.sync_error = str(exc)
                self.s.trading_enabled = False

    def _track_position_revisions(self, positions):
        fields = ("identifier", "symbol", "type", "volume", "price_open", "sl", "tp")
        signature = lambda p: tuple(p.get(k) for k in fields)
        before = {p["ticket"]: signature(p) for p in self.positions if p.get("owned") is True}
        self._position_revision += 1
        self.position_revisions = {
            p["ticket"]: self.position_revisions.get(p["ticket"], self._position_revision)
            if before.get(p["ticket"]) == signature(p) else self._position_revision
            for p in positions if p.get("owned") is True
        }

    async def _emergency_close(self, trade):
        self.halted_reason = "Owned position is missing native protection"
        self.s.trading_enabled = False
        if not trade.get("close_state"):
            await self.close(trade["symbol"], "missing_protection", trade_id=trade["id"])

    async def _reconcile(self):
        rows = self.active()
        if not rows:
            return
        absent = []
        for trade in rows:
            match = self._owned_position(trade, self.positions)
            if not match:
                absent.append(trade)
                continue
            if abs(match["volume"]-(trade["qty"] or 0)) > 1e-8:
                self.halted_reason = "Position volume changed; partial-deal accounting must settle before new entries"
                self.s.trading_enabled = False
            if trade.get("close_state"):
                self.halted_reason = "MT5 close is pending/uncertain; verify at the terminal before any further write"
                self.s.trading_enabled = False
            protected = match.get("sl") and match.get("tp")
            self.db.update("trades", trade["id"], {"status": "open", "broker_ticket": match["ticket"],
                "broker_position_id": match["identifier"], "entry_price": match["price_open"],
                "entry_slip_bp": _slippage_bp(trade["side"], match["price_open"], trade["ref_price"], entry=True),
                "remaining_qty": match["volume"], "protection": "native SL/TP" if protected else "MISSING"})
            if trade["status"] == "opening":
                self._notify_opened(trade, match["ticket"])
            if not protected:
                await self._emergency_close(trade)
            elif not trade.get("close_state") and trade["deadline_ts"] and time.time() >= trade["deadline_ts"]:
                await self.close(trade["symbol"], "time_stop", trade_id=trade["id"])

        # Deal accounting can fail independently. All confirmed positions, including
        # recovered opening intents, have already had their exits checked above.
        if not absent:
            return
        deals = await self.client.call("deals", {"since": min(t["opened_ts"] or time.time() for t in absent)-86400})
        for trade in absent:
            position_id = trade["broker_position_id"]
            if position_id is None:
                identifiers = {d["position_id"] for d in deals
                               if d.get("entry") == 0 and d.get("magic") == MAGIC
                               and d.get("comment") == trade["entry_link_id"] and d.get("symbol") == trade["symbol"]}
                if len(identifiers) == 1:
                    position_id = identifiers.pop()
                    self.db.update("trades", trade["id"], {"broker_position_id": position_id})
            owned_deals = [d for d in deals if position_id is not None and d["position_id"] == position_id]
            entries = [d for d in owned_deals if d["entry"] == 0]
            exits = [d for d in owned_deals if d["entry"] in (1, 3)]
            filled = sum(d["volume"] for d in entries)
            quantity = sum(d["volume"] for d in exits)
            if (not entries or not exits or filled + 1e-8 < (trade["qty"] or 0)
                    or abs(quantity-filled) > 1e-8):
                self.halted_reason = "Unresolved MT5 trade; reconcile broker tickets before new entries"
                self.s.trading_enabled = False
                continue
            # Do not fabricate an exit or a zero P&L when deal accounting is incomplete.
            for d in owned_deals:
                if not all(isinstance(d.get(k), (int, float)) and math.isfinite(d[k])
                           for k in ("profit", "commission", "fee", "swap", "price", "volume", "time")):
                    raise RuntimeError("Incomplete MT5 deal accounting")
            pnl = sum(d["profit"]+d["commission"]+d["fee"]+d["swap"] for d in owned_deals)
            fees = -sum(d["commission"]+d["fee"] for d in owned_deals)
            entry_price = sum(d["price"]*d["volume"] for d in entries)/filled
            exit_price = sum(d["price"]*d["volume"] for d in exits)/quantity
            # Native MT5 DEAL_REASON_SL=4 / DEAL_REASON_TP=5. A mixed exit is not
            # confidently attributable to a single stop/target; never infer it from price.
            reasons = {d.get("reason") for d in exits}
            native_reason = {4: "stop_loss", 5: "take_profit"}.get(next(iter(reasons))) if len(reasons) == 1 else None
            reason = native_reason or trade["close_reason"] or "broker_close"
            trigger = trade["sl_price"] if native_reason == "stop_loss" else trade["tp_price"] if native_reason == "take_profit" else None
            self.db.update("trades", trade["id"], {"status": "closed", "remaining_qty": 0, "qty": filled,
                "entry_price": entry_price,
                "entry_slip_bp": _slippage_bp(trade["side"], entry_price, trade["ref_price"], entry=True),
                "closed_ts": max(d["time"] for d in exits),
                "realized_pnl": pnl, "fees": fees, "exit_price": exit_price, "exit_fills": len(exits),
                "exit_slip_bp": _slippage_bp(trade["side"], exit_price, trigger, entry=False),
                "r_mult": pnl/trade["risk_usd"] if trade["risk_usd"] else None,
                "close_reason": reason})
            self.emit("event", self.db.event("trade", "mt5_closed", f"MT5 ticket {trade['broker_ticket']} reconciled", trade["symbol"]))

    def _entry_guard_reason(self, symbol):
        try:
            risk = self.entry_guard(symbol) if callable(self.entry_guard) else None
            reason = (None if isinstance(risk, dict) and risk.get("blocked") is False else
                      (risk.get("reason") if isinstance(risk, dict) else None) or "economic calendar unavailable")
        except Exception:
            reason = "economic calendar evaluator unavailable"
        if reason and self._calendar_block_states.get(symbol) != reason:
            self.emit("event", self.db.event("warn", "calendar_entry_blocked", str(reason)[:500], symbol))
        self._calendar_block_states[symbol] = reason
        return reason

    async def _portfolio_stop_risk(self, rows):
        # A fresh native snapshot after sizing also detects a new/untracked position
        # or a volume change since sync(). Never fall back to the original risk budget.
        positions = await self.client.call("positions", {"include_stop_risk": True})
        if not isinstance(positions, list):
            raise ValueError("Missing broker positions; open risk unknown")
        if len(positions) != len(rows) or {p["ticket"] for p in positions} != {t["broker_ticket"] for t in rows}:
            raise ValueError("Portfolio changed while sizing; open risk unknown")
        total = 0.
        for trade in rows:
            p = self._owned_position(trade, positions)
            if (not p or not p.get("tp") or not p.get("sl") or p["volume"] != trade["qty"]
                    or (trade.get("eth_v1") and p.get("comment") != trade["entry_link_id"])):
                raise ValueError("Position protection or ownership changed; open risk unknown")
            risk = p.get("stop_risk_amount")
            if (not self.account.get("currency") or p.get("stop_risk_currency") != self.account["currency"]
                    or isinstance(risk, bool) or not isinstance(risk, (int, float)) or not math.isfinite(risk) or risk < 0):
                raise ValueError("Unknown open risk in account currency")
            total += risk
        return total

    def _eth_v1_risk_rows(self, tracked: set) -> list[dict]:
        if self.eth_v1_portfolio is None:
            return []
        claims = self.eth_v1_portfolio.portfolio_owners(self.s.market_id)
        rows = []
        for p in self.positions:
            if p.get("ticket") in tracked or p.get("symbol") != "ETHUSD" or not p.get("owned"):
                continue
            matches = [c for c in claims if c["currency"] == self.account.get("currency")
                       and c["ticket"] == p["ticket"] and c["position_id"] == p.get("identifier")
                       and c["position_type"] == p["type"] and c["position_volume"] == p["volume"]
                       and p.get("comment") == owned_comment(c["ref"]) and c["ref"].startswith("scraper-eth:")]
            if len(matches) == 1 and p.get("sl") and p.get("tp"):
                c = matches[0]
                rows.append({"broker_ticket": c["ticket"], "broker_position_id": c["position_id"],
                             "symbol": "ETHUSD", "side": "long" if p["type"] == 0 else "short",
                             "qty": c["position_volume"], "entry_link_id": p["comment"], "eth_v1": True})
        return rows

    async def open(self, *, symbol, side, sl_bp, tp_bp, decision_id, ev_r, exploration,
                   decision_price, horizon_min, vol_state=None, regime=None, events=None, signal_expires_at=None,
                   native_deadline=False, jev_entry=False):
        async with self._entry_lock:
            if not self.s.trading_enabled:
                return {"ok": False, "reason": "observe-only"}
            if native_deadline and (type(signal_expires_at) not in (int, float) or not math.isfinite(signal_expires_at)):
                return {"ok": False, "reason": "Missing native entry deadline"}
            if reason := self._entry_guard_reason(symbol):
                return {"ok": False, "reason": reason}
            if signal_expires_at is not None and time.time() > signal_expires_at:
                return {"ok": False, "reason": "decision bar expired"}
            await self.sync()
            if reason := self.execution_blocker():
                return {"ok": False, "reason": reason}
            if self.s.kill_file.exists():
                return {"ok": False, "reason": "kill switch"}
            equity = self.wallet["equity"]
            if not math.isfinite(equity) or equity <= 0:
                return {"ok": False, "reason": "invalid equity"}
            if self.daily_pnl()+min(0., self.wallet["unrealized_pnl"]) <= -equity*self.s.daily_loss_limit_pct/100:
                return {"ok": False, "reason": "daily loss limit"}
            rows = self.active()
            if self.eth_v1_portfolio is not None and self.eth_v1_portfolio.unresolved(self.s.market_id):
                return {"ok": False, "reason": "ETH V1 write unresolved; reconcile before new entries"}
            if any(not p["owned"] for p in self.positions):
                return {"ok": False, "reason": "manual exposure exists; aggregate risk cannot be safely sized"}
            tracked = {t["broker_ticket"] for t in rows}
            eth_rows = self._eth_v1_risk_rows(tracked)
            portfolio_rows = rows + eth_rows
            if any(p["ticket"] not in (tracked | {t["broker_ticket"] for t in eth_rows}) for p in self.positions):
                return {"ok": False, "reason": "untracked broker position"}
            if len(portfolio_rows) >= self.s.max_positions:
                return {"ok": False, "reason": "maximum positions"}
            if any(t["symbol"] == symbol for t in portfolio_rows):
                return {"ok": False, "reason": "existing position"}
            if sum(t["side"] == side for t in portfolio_rows) >= self.s.max_same_side:
                return {"ok": False, "reason": "same-direction cap"}
            if side not in ("long", "short") or (side == "short" and not self.s.allow_short):
                return {"ok": False, "reason": "direction unavailable"}
            if not all(isinstance(x, (int, float)) and math.isfinite(x) and x > 0 for x in (sl_bp, tp_bp)):
                return {"ok": False, "reason": "invalid bracket"}
            try:
                quote = await self.client.call("quote", {"symbol": symbol})
                spread = 10000*(quote["ask"]-quote["bid"])/((quote["ask"]+quote["bid"])/2)
                if quote["stale"] or spread > self.s.max_spread_bp:
                    return {"ok": False, "reason": "stale/closed market or spread cap"}
                entry = quote["ask"] if side == "long" else quote["bid"]
                sign = 1 if side == "long" else -1
                sl, tp = entry*(1-sign*sl_bp/10000), entry*(1+sign*tp_bp/10000)
                correlations = self.corr_fn(symbol, [r["symbol"] for r in portfolio_rows if r["side"] == side])
                values = correlations.values() if isinstance(correlations, dict) else correlations
                if any(not isinstance(c, (int, float)) or not math.isfinite(c) or not -1 <= c <= 1 for c in values):
                    raise ValueError("Invalid correlation data")
                pct, sizing = risk_pct_for(self.s, exploration=exploration, ev_r=ev_r, vol_state=vol_state,
                                           same_side_corr=values)
                budget = equity*pct/100
                # Reserve 20% for allowed price movement; bridge checks the worst permitted entry again.
                sized = await self.client.call("size_order", {"symbol": symbol, "side": side, "stop_loss": sl, "risk_amount": budget*.8})
                if sized["risk_amount"] > budget or sized["risk_amount"] <= 0:
                    return {"ok": False, "reason": "unsafe broker risk calculation"}
                open_risk = await self._portfolio_stop_risk(portfolio_rows)
                if open_risk + budget > equity*self.s.max_open_risk_pct/100:
                    return {"ok": False, "reason": "portfolio risk cap"}
                if self.wallet["margin"]+sized["margin"] > equity*self.s.mt5_max_margin_pct/100:
                    return {"ok": False, "reason": "margin allocation cap"}
            except Exception as exc:
                return {"ok": False, "reason": str(exc)}
            if reason := self._entry_guard_reason(symbol):
                return {"ok": False, "reason": reason}
            # No await is allowed between this last control check and submission-intent persistence.
            # KILL sets these flags immediately, then waits for this lock to drain already-started RPCs.
            if (not self.s.trading_enabled or self.halted_reason or self.s.kill_file.exists()
                    or (signal_expires_at is not None and time.time() > signal_expires_at)):
                return {"ok": False, "reason": self.halted_reason or "trading disabled / kill switch"}
            if any(t["close_state"] for t in self.active()):
                return {"ok": False, "reason": "Another position is closing; wait for reconciliation"}
            request_id = uuid.uuid4().hex
            if jev_entry:
                request_id = f"jev:{request_id}"
            comment = owned_comment(request_id)
            now = time.time()
            rid = self.db.insert("trades", {"symbol": symbol, "side": side, "decision_id": decision_id,
                "market_id": self.s.market_id, "venue": "mt5", "currency": self.account["currency"],
                "request_id": request_id, "entry_link_id": comment, "status": "opening", "qty": sized["volume"],
                "requested_qty": sized["volume"], "ref_price": entry,
                "risk_usd": budget, "entry_price": entry, "sl_price": sl, "tp_price": tp,
                "opened_ts": now, "deadline_ts": now+horizon_min*60, "run_id": self.run_id_fn(),
                "entry_mode": "taker", "ev_r": ev_r, "mode": "exploration" if exploration else "strict",
                "decision_price": decision_price, "sizing_json": sizing})
            try:
                rpc_started = monotonic()
                result = await self.client.call("place_protected_order", {"symbol": symbol, "side": side,
                    "volume": sized["volume"], "stop_loss": sl, "take_profit": tp, "request_id": request_id,
                    "max_risk_amount": budget, "max_open_risk_pct": self.s.max_open_risk_pct,
                    "expected_lots": {str(t["broker_ticket"]): t["qty"] for t in portfolio_rows},
                    **({"expected_eth_owners": {str(t["broker_ticket"]): {
                        "comment": t["entry_link_id"], "identifier": t["broker_position_id"]}
                        for t in eth_rows}} if eth_rows else {}),
                    **({"signal_expires_at": signal_expires_at} if native_deadline else {}),
                    "risk_currency": self.account["currency"], "executor_manages_emergency_close": True})
                if result.get("status") == "not_submitted":
                    reason = result.get("reason") or "Broker portfolio risk check refused the entry"
                    self.db.update("trades", rid, {"status": "error", "notes": reason})
                    return {"ok": False, "reason": reason}
                # Client-side RPC confirmation latency, not the broker's actual fill time.
                rpc_latency_ms = (monotonic()-rpc_started)*1000
                position = result.get("position")
                if not position or not result.get("ticket"):
                    raise RuntimeError("MT5 entry submitted but not yet reconciled")
                protected = position.get("sl") and position.get("tp")
                # Reconciliation can see and even settle this fill while its RPC is in flight.
                # A late entry ACK provides latency, but must not overwrite newer broker evidence.
                with self.db.lock:
                    confirmed = self.db.conn.execute(
                        "UPDATE trades SET status='open', broker_ticket=?, broker_position_id=?, entry_price=?, "
                        "entry_slip_bp=?, entry_latency_ms=?, qty=?, remaining_qty=?, sl_price=?, tp_price=?, protection=? "
                        "WHERE id=? AND status='opening'",
                        (result["ticket"], position["identifier"], position["price_open"],
                         _slippage_bp(side, position["price_open"], entry, entry=True), rpc_latency_ms,
                         result.get("volume", position["volume"]), position["volume"], position.get("sl"),
                         position.get("tp"), "native SL/TP" if protected else "MISSING", rid)).rowcount
                trade = self.db.one("SELECT * FROM trades WHERE id=?", (rid,))
                if confirmed:
                    self._notify_opened(trade, result["ticket"])
                else:
                    self.db.update("trades", rid, {"entry_latency_ms": rpc_latency_ms})
                    if trade["protection"] is not None:
                        protected = trade["protection"] == "native SL/TP"
                if not protected:
                    if trade["status"] == "open":
                        await self._emergency_close(trade)
                        await self.sync()
                    return {"ok": False, "trade_id": rid, "ticket": result["ticket"],
                            "reason": "Confirmed MT5 fill without native protection"}
                await self.sync()
                return {"ok": True, "trade_id": rid, "ticket": result["ticket"]}
            except Exception as exc:
                self.halted_reason = f"Uncertain MT5 entry: {exc}"
                self.s.trading_enabled = False
                self.db.update("trades", rid, {"notes": self.halted_reason})
                return {"ok": False, "reason": self.halted_reason}

    async def close(self, symbol, reason, *, trade_id=None):
        # Exits need fresh broker identity/ownership, not other tickets' deal history.
        try:
            account, positions = await self._position_snapshot()
        except Exception as exc:
            self.sync_error = str(exc)
            self.s.trading_enabled = False
            return False
        if not (self.s.mt5_allow_trading and account.get("mode") == "demo" and account.get("hedging")
                and account.get("can_trade")):
            return False
        sent = False
        for trade in self.active():
            if trade["symbol"] != symbol or (trade_id is not None and trade["id"] != trade_id):
                continue
            position = self._owned_position(trade, positions)
            if position is None:
                continue
            try:
                # Claim exactly once, including across simultaneous requests or a restart.
                with self.db.lock:
                    claimed = self.db.conn.execute(
                        "UPDATE trades SET close_state='submitting', close_reason=?, broker_ticket=?, broker_position_id=? "
                        "WHERE id=? AND status IN ('opening','open') AND close_state IS NULL",
                        (reason, position["ticket"], position["identifier"], trade["id"])).rowcount
                if not claimed:
                    continue
                result = await self.client.call("close_position", {"ticket": position["ticket"]})
                if result.get("submission") == "not_submitted":
                    self.db.update("trades", trade["id"], {"close_state": None, "notes": result.get("error")})
                    continue
                if result.get("submission") != "submitted":
                    raise RuntimeError(result.get("error") or "Uncertain close result")
                self.db.update("trades", trade["id"], {"close_state": "submitted"})
                sent = True
            except Exception as exc:
                self.halted_reason = f"MT5 close unresolved: {exc}"
                self.s.trading_enabled = False
        return sent

    async def kill(self, reason):
        self.s.trading_enabled = False
        self.halted_reason = reason
        async with self._entry_lock:
            # Wait for any already-submitted entry to settle before enumerating owned exposure.
            for symbol in {t["symbol"] for t in self.active()}:
                await self.close(symbol, "kill")
            await self.sync()
            unresolved = sorted({t["symbol"] for t in self.active()})
            return {"ok": not unresolved and not self.sync_error, "unresolved": unresolved}

    async def reconcile_loop(self):
        while True:
            if self.s.kill_file.exists():
                await self.kill("kill file")
            else:
                await self.sync()
            await asyncio.sleep(5)

    def position_summary(self, symbol):
        return next(({"side": "long" if p["type"] == 0 else "short", "lots": p["volume"],
                      "entry": p["price_open"], "sl": p["sl"], "tp": p["tp"], "owned": p["owned"]}
                     for p in self.positions if p["symbol"] == symbol), None)

    def account_view(self):
        return {"wallet": self.wallet, "currency": self.account.get("currency"), "unit": "lots",
                "mode": self.account.get("mode"), "hedging": self.account.get("hedging"),
                "read_only": self.account.get("read_only", True), "can_trade": not bool(self.execution_blocker()),
                "positions": [{"ticket": p["ticket"], "symbol": p["symbol"], "side": "long" if p["type"] == 0 else "short",
                               "size": p["volume"], "entry": p["price_open"], "mark": p.get("price_current"),
                               "upnl": p["profit"], "sl": p["sl"], "tp": p["tp"], "owned": p["owned"]}
                              for p in self.positions],
                "opening_intents": sum(t["status"] == "opening" for t in self.active()),
                "pending_orders": len(self.open_orders), "open_orders": [
                    {"ticket": o["ticket"], "symbol": o["symbol"],
                     "side": _ORDER_SIDE.get(o.get("type"), "—"), "kind": _ORDER_KIND.get(o.get("type"), "—"),
                     "volume": o.get("volume_current"), "price": o.get("price_open"),
                     "sl": o.get("sl"), "tp": o.get("tp")} for o in self.open_orders],
                "daily_pnl": self.daily_pnl(), "halted_reason": self.halted_reason,
                "trading_enabled": self.s.trading_enabled, "last_sync": self.last_sync,
                "sync_error": self.sync_error, "private_stream": False, "venue": "mt5", "cost_realism": False}
