from __future__ import annotations

import asyncio
import copy
import logging
import math
import time
import uuid
from dataclasses import asdict, dataclass
from typing import Awaitable, Callable

from ctb.market.mt5 import close_is_recent, quote_display
from ctb.smc import tracker
from ctb.smc.engine import InsufficientBars, analyze as run_engine
from ctb.smc.execution import ExunuIntent
from ctb.smc.forex import ForexCosts, is_fx_instrument, quote_spread
from ctb.smc.inputs import SUPPORTED_TF, candles_from_bars, pip_size
from ctb.smc.journal import SmcJournal
from ctb.smc.merge import merge_previous
from ctb.smc.narrate import NarrationUnavailable, STATUS_KEYS, SmcNarrator, TEXT_KEYS

log = logging.getLogger(__name__)
PERSIST_EVERY_S = 30
M15_MS = 15 * 60 * 1000
LIVE = {"pending", "running", "tp1"}
LABEL_TO_TF = {v: k for k, v in SUPPORTED_TF.items()}


def _positive_number(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and value > 0


@dataclass(frozen=True)
class EntrySetup:
    key: str
    direction: str
    entry: float
    stop_loss: float
    take_profit: float

    def intent(self, market: str, symbol: str, close_ms: int) -> ExunuIntent:
        return ExunuIntent(market, symbol, close_ms, self.direction, self.entry, self.stop_loss, self.take_profit)


def _entry_zone_key(record: dict) -> str | None:
    """Remember a displayed zone even before its risk geometry qualifies."""
    if record.get("timeframe") != "15m":
        return None
    status = record.get("marketStatus") or {}
    stage, side = status.get("stage"), status.get("direction")
    source = {"awaiting_retrace": "pendingZone", "ready": "entryZone"}.get(stage)
    zone = (record.get(source) or {}) if source else {}
    if side not in ("BUY", "SELL") or zone.get("type") not in ("ob", "fvg") or type(zone.get("time")) is not int:
        return None
    return f"{side}:{zone['type']}:{zone['time']}"


def _entry_setup(record: dict, key: str) -> EntrySetup | None:
    status = record["marketStatus"]
    stage, side = status["stage"], status["direction"]
    if (status.get("structureShift") or {}).get("confirmed") is not True:
        return None
    if stage == "awaiting_retrace" and not record.get("plan"):
        prices = record.get("plannedLevels")
    elif stage == "ready" and (record.get("plan") or {}).get("state") in LIVE:
        prices = record  # original stop, not the simulated breakeven
    else:
        return None
    if not prices:
        return None
    entry, stop, target = (prices.get(k) for k in ("entry", "stopLoss", "takeProfit1"))
    if not all(_positive_number(x) for x in (entry, stop, target)):
        return None
    if not (stop < entry < target if side == "BUY" else target < entry < stop):
        return None
    return EntrySetup(key, side, entry, stop, target)


def _plan_alert(record: dict) -> dict | None:
    plan = record.get("plan") or {}
    state, direction = plan.get("state"), plan.get("direction")
    if state not in LIVE or direction not in ("BUY", "SELL"):
        return None
    entry, stop, issued_at = (plan.get(k) for k in ("entry", "stopLoss", "issuedAt"))
    if not all(_positive_number(x) for x in (entry, stop, issued_at)):
        return None
    sign = 1 if direction == "BUY" else -1
    # TP1 moves the managed stop to breakeven; only TP2 is still ahead.
    stop_distance = sign * (entry - stop)
    if stop_distance < 0 or (stop_distance == 0 and state != "tp1"):
        return None
    targets = ("takeProfit2",) if state == "tp1" else ("takeProfit1", "takeProfit2")
    for key in targets:
        target = plan.get(key)
        if _positive_number(target) and sign * (target - entry) > 0:
            return {"direction": direction, "issuedAt": issued_at, "entry": entry, "target": target}
    return None


class UnknownSymbol(Exception):
    pass


class Unsupported(Exception):
    pass


class ActivePlanConflict(Exception):
    pass


def _digits_point(st) -> tuple[int, float]:
    info = st.instrument or {}
    digits, point = info.get("digits"), info.get("point")
    if digits is None:
        text = repr(float((st.ticker or {}).get("lastPrice") or 0))
        digits = len(text.split(".")[1].rstrip("0")) if "." in text else 0
    digits = int(digits)
    return digits, float(point) if point else 10.0 ** -digits


class SmcService:
    def __init__(self, store, journal: SmcJournal, narrator: SmcNarrator | None,
                 clock: Callable[[], float] = time.time, *,
                 trade_market: Callable[[], str | None] = lambda: None,
                 on_trade_intent: Callable[[ExunuIntent], Awaitable[None]] | None = None,
                 commission_bp: Callable[[], float | None] = lambda: None):
        self.store, self.journal, self.narrator, self.clock = store, journal, narrator, clock
        self.trade_market, self.on_trade_intent = trade_market, on_trade_intent
        self.commission_bp = commission_bp
        self._active: dict[str, dict] = {r["symbol"]: r for r in journal.all_active()}
        self._last_scan_close = {symbol: r.get("_autoCloseMs", 0) for symbol, r in self._active.items()}
        for record in self._active.values():
            if key := _entry_zone_key(record):
                journal.observe_exunu_setup(record["symbol"], key)
            record.pop("_narrationId", None)
            record.pop("_autoNarrationId", None)
            if record.get("narration") == "pending":
                record["narration"] = "fallback"  # the previous process no longer owns that job
        self._auto_narration_slots = asyncio.Semaphore(2)
        self._persisted: dict[str, tuple[str, float]] = {
            s: ((r.get("plan") or {}).get("state", ""), clock()) for s, r in self._active.items()}
        self._tasks: set[asyncio.Task] = set()
        self._ticker: asyncio.Task | None = None
        self._closed = False

    def get(self, symbol: str) -> dict | None:
        return self._active.get(symbol)

    def alert(self, symbol: str) -> dict | None:
        return _plan_alert(self._active.get(symbol) or {})

    def execution_status(self, record: dict, market_id: str | None) -> dict | None:
        if linked := record.get("_entryOrder"):
            intent = ExunuIntent(**linked["intent"])
            return self.journal.exunu_status(intent) if market_id == intent.market_id else None
        if "_entryOrder" in record:
            return None  # a new result explicitly has no associated broker request
        plan = record.get("plan") or {}
        issued_at = plan.get("issuedAt")
        if not market_id or record.get("timeframe") != "15m" or type(issued_at) is not int:
            return None
        symbol = record["symbol"]
        close_ms = (record["_planCloseMs"] if "_planCloseMs" in record
                    else self.journal.legacy_plan_close(symbol, issued_at))
        if type(close_ms) is not int or not 0 <= issued_at - close_ms <= 30_000:
            return None
        # The analysis levels keep the original SL even after the tracker moves
        # its own stop to breakeven. Match the complete original native intent.
        return self.journal.exunu_status(ExunuIntent(
            market_id, symbol, close_ms, plan["direction"], plan["entry"],
            record.get("stopLoss") or plan["stopLoss"], plan["takeProfit1"]))

    def current_intent(self, intent: ExunuIntent) -> bool:
        record = self._active.get(intent.symbol) or {}
        if self._closed:
            return False
        if linked := record.get("_entryOrder"):
            key = _entry_zone_key(record)
            setup = _entry_setup(record, key) if key else None
            return (ExunuIntent(**linked["intent"]) == intent and setup is not None and setup.key == linked["setup"]
                    and setup.intent(intent.market_id, intent.symbol, intent.close_ms) == intent
                    and 0 <= self.clock() * 1000 - intent.close_ms < M15_MS
                    and self._entry_quote_valid(intent, require_untouched=False))
        if "_entryOrder" in record:
            return False
        plan = record.get("plan") or {}
        if plan.get("state") != "pending" or type(plan.get("issuedAt")) is not int:
            return False
        close_ms = (record["_planCloseMs"] if "_planCloseMs" in record
                    else self.journal.legacy_plan_close(intent.symbol, plan["issuedAt"]))
        return (record.get("timeframe") == "15m" and close_ms == intent.close_ms
                and record.get("_autoCloseMs") == intent.close_ms
                and (plan.get("direction"), plan.get("entry"), plan.get("stopLoss"), plan.get("takeProfit1"))
                == (intent.direction, intent.entry, intent.stop_loss, intent.take_profit))

    def _entry_quote_valid(self, intent: ExunuIntent, *, require_untouched: bool) -> bool:
        if intent.symbol not in self.store.state:
            return False
        q = quote_display(self.store[intent.symbol], self.clock(), self.store.ws_connected)
        bid, ask = q.get("bid1Price"), q.get("ask1Price")
        if q["quote_stale"] or not _positive_number(bid) or not _positive_number(ask) or bid > ask:
            # No evidence is not a stop/target hit. Submission still requires fresh native prices.
            return not require_untouched
        buy = intent.direction == "BUY"
        between = intent.stop_loss < bid < intent.take_profit if buy else intent.take_profit < ask < intent.stop_loss
        untouched = ask > intent.entry if buy else bid < intent.entry
        return between and (not require_untouched or untouched)

    def clear(self, symbol: str) -> None:
        self._active.pop(symbol, None)
        self._persisted.pop(symbol, None)
        self.journal.clear(symbol)

    def _save(self, record: dict) -> None:
        self.journal.save(record)
        self._persisted[record["symbol"]] = ((record.get("plan") or {}).get("state", ""), self.clock())

    def _run(self, symbol: str, tf: str) -> dict:
        if symbol not in self.store.state:
            raise UnknownSymbol(symbol)
        if tf not in SUPPORTED_TF:
            raise Unsupported(tf)
        st = self.store[symbol]
        digits, point = _digits_point(st)
        bars = {k: list(st.bars[k]) for k in ("15", "60", "240") if st.bars.get(k)}
        closed = [b for b in bars.get(tf, []) if b.closed]
        price = (st.ticker or {}).get("lastPrice") or (closed[-1].c if closed else 0.0)
        opts = {}
        info = st.instrument or {}
        if tf == "15" and is_fx_instrument(info):
            q = quote_display(st, self.clock(), self.store.ws_connected)
            bid, ask = q.get("bid1Price"), q.get("ask1Price")
            spread = None if q["quote_stale"] else quote_spread(bid, ask)
            opts["forex_costs"] = ForexCosts(spread, self.commission_bp(), info.get("trade_tick_size"), bid, ask)
        return run_engine(symbol, tf, bars, float(price), digits, point,
                          int(self.clock()), str(uuid.uuid4()), **opts)

    async def analyze(self, symbol: str, tf: str) -> dict:
        prev = self._active.get(symbol)
        if (prev and tf in SUPPORTED_TF and SUPPORTED_TF[tf] != prev["timeframe"]
                and (prev.get("plan") or {}).get("state") in LIVE):
            raise ActivePlanConflict(f"Active plan on {prev['timeframe']}. Clear it before switching analysis timeframe.")
        if (prev and tf == "15" and not prev.get("plan") and (linked := prev.get("_entryOrder"))
                and symbol in self.store.state and is_fx_instrument(self.store[symbol].instrument or {})):
            intent = ExunuIntent(**linked["intent"])
            state = self.journal.exunu_status(intent) or {}
            if state.get("status") in ("submitted", "uncertain") and self.current_intent(intent):
                # Manual refresh does not reselect the bracket of a working LIMIT.
                # Native expiry/invalidation, Clear and Auto-trade OFF still apply.
                return prev
        result = self._run(symbol, tf)
        price = float((self.store[symbol].ticker or {}).get("lastPrice") or 0)
        return self._commit(self._carry(prev, merge_previous(prev, result, price, self._chart(symbol, tf))))

    def _chart(self, symbol: str, tf: str):
        return candles_from_bars(list(self.store[symbol].bars.get(tf) or []))

    def _carry(self, prev: dict | None, new: dict) -> dict:
        plan = (prev or {}).get("plan")
        if plan and plan["state"] in LIVE:
            if "_planCloseMs" in prev:
                new["_planCloseMs"] = prev["_planCloseMs"]
            if "_entryOrder" in prev:
                new["_entryOrder"] = prev["_entryOrder"]
            new_dir = new["marketStatus"]["direction"]
            if plan["state"] == "pending" and {new_dir, prev["marketStatus"]["direction"]} == {"BUY", "SELL"}:
                plan = {**plan, "state": "withdrawn"}
            else:
                new["_carried"] = True
                for key in ("setupName", "headline", "insights", "verdictLabel", "recommendation",
                            "recommendationDetail", "headlineFrom", "narration", "_narrationId"):
                    if key in prev:
                        new[key] = prev[key]
                if "setupBias" in prev:
                    new["setupBias"] = prev["setupBias"]
                for key in ("stage", "direction", "title", "headline", "detail", "waitingFor",
                            "focus", "statusTag", "headlineFrom"):
                    if key in prev["marketStatus"]:
                        new["marketStatus"][key] = prev["marketStatus"][key]
                for key in ("levels", "entryZone", "direction", "confidence", "entry", "stopLoss",
                            "takeProfit1", "takeProfit2", "riskReward", "plannedLevels", "pendingZone"):
                    new[key] = prev[key]
                new.pop("riskRewardBasis", None)
                if "riskRewardBasis" in prev:
                    new["riskRewardBasis"] = prev["riskRewardBasis"]
            new["plan"] = plan
        else:
            new["plan"] = tracker.plan_from_result(new, int(self.clock() * 1000))
        return new

    def _commit(self, record: dict, *, automatic: bool = False) -> dict:
        if self._closed:
            return record
        carried = record.pop("_carried", False)
        symbol = record["symbol"]
        if close_ms := self._last_scan_close.get(symbol):
            record["_autoCloseMs"] = close_ms
        new_auto_plan = automatic and not carried and _plan_alert(record) is not None
        if not carried and (record.get("plan") or {}).get("state") == "pending":
            record["_planCloseMs"] = record.get("_autoCloseMs") if new_auto_plan else None
        if not carried:
            record["narration"] = "pending" if self.narrator and (not automatic or new_auto_plan) else "fallback"
        schedule = self.narrator and record["narration"] == "pending" and "_narrationId" not in record
        if schedule:
            record["_narrationId"] = record["id"]
        intent = self._link_entry_order(record, automatic=automatic, carried=carried)
        record["updatedAt"] = int(self.clock() * 1000)
        self._active[symbol] = record
        self._save(record)
        if schedule:
            task = asyncio.create_task(self._narrate(symbol, record["id"], copy.deepcopy(record), automatic=new_auto_plan))
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)
        if intent is not None:
            task = asyncio.create_task(self._emit_trade_intent(intent))
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)
        return record

    def _link_entry_order(self, record: dict, *, automatic: bool, carried: bool) -> ExunuIntent | None:
        # Preserve an analytical plan's older MT5 association across a carry.
        # For new records a null marker prevents the legacy fallback from
        # adopting a pre-clear order that happens to share the same close.
        if not carried:
            record.setdefault("_entryOrder", None)
        key = _entry_zone_key(record)
        if key is None:
            return None
        symbol = record["symbol"]
        prev = self._active.get(symbol) or {}
        linked = prev.get("_entryOrder") or {}
        if linked.get("setup") == key:
            record["_entryOrder"] = linked
            return None
        first_seen = self.journal.observe_exunu_setup(symbol, key)
        if not first_seen or not automatic or carried or (setup := _entry_setup(record, key)) is None:
            return None
        market = self.trade_market() if self.on_trade_intent else None
        if not market:
            return None
        intent = setup.intent(market, symbol, record["_autoCloseMs"])
        if ((not record.get("plan") or record.get("riskRewardBasis") == "tp1_net")
                and not self._entry_quote_valid(intent, require_untouched=True)):
            return None
        record["_entryOrder"] = {"setup": setup.key, "intent": asdict(intent)}
        return intent

    async def _emit_trade_intent(self, intent: ExunuIntent) -> None:
        try:
            await self.on_trade_intent(intent)
        except Exception:
            log.exception("EXUNU M15 intent handler failed")

    async def _narrate(self, symbol: str, rid: str, snapshot: dict, *, automatic: bool = False) -> None:
        job_key = "_narrationId"
        payload = {k: v for k, v in snapshot.items() if not k.startswith("_")}
        try:
            if automatic:
                async with self._auto_narration_slots:
                    if (self._active.get(symbol) or {}).get(job_key) != rid:
                        return
                    texts = await self.narrator.narrate(payload)
            else:
                texts = await self.narrator.narrate(payload)
        except NarrationUnavailable:
            texts = None
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("SMC narration failed")
            texts = None
        rec = self._active.get(symbol)
        if rec is None or rec.get(job_key) != rid:
            return
        rec.pop(job_key, None)
        used = 0
        for key in TEXT_KEYS:
            value = (texts or {}).get(key)
            if key == "insights":
                value = [x for x in value if isinstance(x, str) and x.strip()] if isinstance(value, list) else None
            elif not isinstance(value, str) or not value.strip():
                value = None
            if value:
                rec[key] = value
                used += 1
        status = (texts or {}).get("marketStatus") or {}
        for key in STATUS_KEYS:
            value = status.get(key)
            if isinstance(value, str) and value.strip():
                rec["marketStatus"][key] = value
                used += 1
        if used:
            rec["headlineFrom"] = rec["marketStatus"]["headlineFrom"] = "model"
        total = len(TEXT_KEYS) + len(STATUS_KEYS)
        rec["narration"] = "done" if used == total else "partial" if used else "fallback"
        self._save(rec)

    async def on_bar_close(self, symbol: str, tf: str, close_ms: int | None = None) -> None:
        prev = self._active.get(symbol)
        if self._closed or symbol not in self.store.state:
            return
        automatic = tf == "15"
        matches_tf = prev is not None and LABEL_TO_TF.get(prev.get("timeframe")) == tf
        if automatic:
            if (close_ms is None or close_ms <= self._last_scan_close.get(symbol, 0)
                    or not close_is_recent(close_ms - M15_MS, tf, self.clock(), close_time_ms=close_ms)):
                return
            latest = next((b for b in reversed(self.store[symbol].bars.get(tf, [])) if b.closed), None)
            if latest is None or close_ms != (latest.end_t if latest.end_t is not None else latest.t + M15_MS):
                return
            if prev and not matches_tf and (prev.get("plan") or {}).get("state") in LIVE:
                return
            if quote_display(self.store[symbol], self.clock(), self.store.ws_connected)["quote_stale"]:
                return
        elif not matches_tf:
            return
        try:
            new = self._run(symbol, tf)
        except (InsufficientBars, UnknownSymbol, Unsupported):
            return
        except Exception:
            log.exception("SMC bar-close analysis failed")
            return
        price = float((self.store[symbol].ticker or {}).get("lastPrice") or 0)
        prior = prev if matches_tf else None
        new = self._carry(prior, merge_previous(prior, new, price, self._chart(symbol, tf)))
        if automatic:
            self._last_scan_close[symbol] = close_ms
        self._commit(new, automatic=automatic)

    def tick(self) -> None:
        if self._closed:
            return
        now = self.clock()
        for symbol, rec in list(self._active.items()):
            plan = rec.get("plan")
            if not plan or plan["state"] in tracker.TERMINAL or symbol not in self.store.state:
                continue
            st = self.store[symbol]
            t = quote_display(st, now, self.store.ws_connected)
            if t["quote_stale"] or not t.get("bid1Price") or not t.get("ask1Price"):
                continue
            bars = st.bars.get(LABEL_TO_TF.get(rec["timeframe"], ""), [])
            new = tracker.step(plan, float(t["bid1Price"]), float(t["ask1Price"]),
                               int(st.last_update * 1000), int(now * 1000),
                               float(rec["pip"]), bars[-1].t // 1000 if bars else 0)
            if new == plan:
                continue
            rec["plan"] = new
            rec["updatedAt"] = int(now * 1000)
            last_state, last_at = self._persisted.get(symbol, ("", 0.0))
            if new["state"] != last_state or now - last_at >= PERSIST_EVERY_S:
                self._save(rec)

    async def run_ticker(self, interval_s: float = 1.0) -> None:
        while True:
            try:
                self.tick()
            except Exception:
                log.exception("SMC tick failed")
            await asyncio.sleep(interval_s)

    def start_ticker(self, interval_s: float = 1.0) -> None:
        self._ticker = asyncio.create_task(self.run_ticker(interval_s))

    async def close(self) -> None:
        self._closed = True
        tasks = list(self._tasks)
        if self._ticker:
            tasks.append(self._ticker)
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._tasks.clear()
        self._ticker = None
        self.journal.close()
