"""Orchestration: market data -> state -> Kairos -> validation -> policy -> execution -> records."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import random
import time
from datetime import datetime, timezone
from time import monotonic
from typing import Any

import aiohttp

from .broker.mt5_mcp import Mt5McpClient
from .broker.mt5_executor import Mt5Executor
from .analytics import MarketModels
from . import runs as runs_mod
from .calibration import Calibrator
from .costs import CostModel
from .ensemble import symmetrize
from .evaluation import validation
from .config import Settings, save_env
from .db import DB
from .evaluation.labeler import Labeler
from .features import build_state, mirror_state
from .kairos import news as news_profile
from .kairos.client import KairosError, RateBudget, SystemOneClient
from .kairos.parse import validate
from .kairos.questions import QUESTION_SET_VERSION, build_questions
from .market.mt5 import Mt5Feed, close_is_recent, quote_display, MAX_CLOSE_LAG_S
from .market.context import ContextFeed
from .market.calendar_feed import CalendarFeed
from .market.economic_calendar import EconomicCalendar
from .market.news_selection import compare_selection, selected as selected_news
from .market.world_intel_news import WorldNews
from .market.store import MarketStore
from .models import get as get_model
from .policy import decide, risk_pct_for
from .supervisor.context import build_dossier
from .supervisor.contract import PositionSnapshot, number, positive
from .supervisor.journal import SupervisorJournal
from .supervisor.provider import OpenRouterSupervisorClient
from .supervisor.worker import PositionSupervisor, SupervisorConfig

log = logging.getLogger("ctb.engine")
_ANALYSIS_LOG_REPEAT_S = 120


class Engine:
    def __init__(self, s: Settings):
        self.s = s
        self.db = DB(s.db_path)
        self.store = MarketStore(s.symbols)
        if s.news_mode not in ('legacy','shadow','world_intel'):
            raise ValueError('CTB_NEWS_MODE must be legacy, shadow or world_intel')
        self.store.context['news_mode'] = s.news_mode
        self.calendar = EconomicCalendar()
        self._calendar_signatures = {}
        self.subscribers: set[asyncio.Queue] = set()
        self.session: aiohttp.ClientSession | None = None
        self.executor: Mt5Executor | None = None
        self.mcp = None
        self.mt5_error: str | None = "MT5 MCP not connected"
        self.budget = RateBudget(s.kairos_max_requests_per_hour)
        self.news_budget = RateBudget(s.kairos_news_max_per_hour)
        self.inflight: set[str] = set()
        self._analysis_blocks: dict[str, tuple] = {}
        self._analysis_log_context: tuple[str | None, str, str] | None = None
        self._analysis_log_windows: dict[tuple[str, str], tuple[float, int]] = {}
        self.probe_tasks: set[asyncio.Task] = set()
        self.latest_state: dict[str, dict[str, Any]] = {}
        self.probe_rate = 0.05
        self.started_at = time.time()
        self.tasks: list[asyncio.Task] = []
        self.last_decision_error: str | None = None
        self.model_recovery = False
        self.calibrator = self._new_calibrator()
        self.kairos_sem = asyncio.Semaphore(max(1, s.kairos_concurrency))
        self.models = MarketModels(self.store)
        self.costs = CostModel(s, self.db)
        self.costs.quote_fn = lambda symbol: self.store[symbol].ticker
        self.validation: dict[str, Any] = {}
        self.validated: dict[str, dict[str, Any]] = {}
        self.drift_state: dict[str, Any] = {}
        self._validation_generation = 0
        self._validation_wakeup = asyncio.Event()
        self.members: dict[str, SystemOneClient] = {}
        self.member_budgets: dict[str, RateBudget] = {}
        self.supervisor = PositionSupervisor(
            journal=SupervisorJournal(self.db), snapshots=self._supervisor_positions, dossier=self._supervisor_dossier,
            client=None, scope=self._supervisor_scope, entry_busy=lambda: bool(self.inflight),
            observation_quotes=self._supervisor_quote, clock=lambda: time.time(),
        )

    # ------------------------------------------------------------------ pub/sub
    def emit(self, kind: str, data: dict[str, Any]) -> None:
        msg = json.dumps({"kind": kind, "data": data}, default=str)
        for q in list(self.subscribers):
            if q.qsize() < 500:
                q.put_nowait(msg)

    # ------------------------------------------------------------------ lifecycle
    def calendar_risk(self, symbol: str) -> dict:
        state = self.store.state.get(symbol)
        return self.calendar.risk(symbol, state.instrument if state else None, now=time.time())

    def calendar_status(self) -> dict:
        return self.calendar.status(now=time.time())

    def _calendar_events(self) -> None:
        status = self.calendar_status()
        signature = (status["status"], status["last_error"], status["cache_error"])
        if self._calendar_signatures.get("source") != signature:
            self._calendar_signatures["source"] = signature
            self.emit("event", self.db.event("info" if status["available"] and not status["last_error"] else "warn",
                "calendar_status", f"Economic calendar {status['status']}; source={status['source']}; "
                f"events={status['event_count']}; error={status['last_error'] or status['cache_error'] or 'none'}"))
        for symbol in self.s.symbols:
            risk = self.calendar_risk(symbol)
            signature = (risk["status"], risk["blocked"], tuple(e["id"] for e in risk["active_events"]))
            if self._calendar_signatures.get(symbol) != signature:
                self._calendar_signatures[symbol] = signature
                self.emit("event", self.db.event("warn" if risk["blocked"] else "info",
                    "calendar_risk", risk["reason"], symbol))

    async def start(self) -> None:
        self.s.trading_enabled = False
        self.session = aiohttp.ClientSession()
        self.supervisor.client = OpenRouterSupervisorClient(self.session, lambda: self.s.model_spec.api_key)
        selected = self.s.supervisor_model_id
        if selected not in {m.id for m in self.supervisor.client.catalogue}:
            selected = None
        self.supervisor.configure(SupervisorConfig(
            bool(selected and self.s.supervisor_enabled and self.supervisor.client.configured), selected))
        self.calendar_feed = CalendarFeed(self.calendar, self.session, self.s.db_path.with_suffix(".calendar.json"),
                                          self._calendar_events)
        self.calendar_feed.load_cache(now=time.time())
        self.mcp = Mt5McpClient(self.s.mt5_command, self.s.mt5_args, allow_trading=self.s.mt5_allow_trading,
                               timezone_name=self.s.mt5_timezone, timezone_server=self.s.mt5_timezone_server)
        self.feed = Mt5Feed(self.store, self.mcp)
        self.context = ContextFeed(self.store, self.session)
        self.kairos = self._model_client()  # the active classification model (attribute name kept for history)
        self._build_members()
        self.feed.on_bar_close.append(self.on_bar_close)
        self.context.on_news.append(self.on_news)
        try:
            await self.mcp.start()
            await self.feed.warmup()
            self.mt5_error = None
            basis = self.store.context.get("broker_account", {}).get("time_basis", {})
            self.emit("event", self.db.event("info", "broker_clock",
                f"MT5 timestamps normalized to UTC; source timezone={basis.get('timezone', 'UTC')}; "
                f"server pin={basis.get('server') or 'UTC default'}"))
            for warning in self.store.data_errors:
                if warning["source"].startswith("mt5_clock:"):
                    self.emit("event", self.db.event("warn", "broker_clock_history",
                        f"{warning['source']}: {warning['error']}"))
        except Exception as exc:
            self.mt5_error = str(exc)
            self.db.event("error", "mt5_start", self.mt5_error)
        self.s.market_id = self.store.context.get("market_id") or "mt5:unbound"
        self.s.account_currency = self.store.context.get("broker_account", {}).get("currency")
        self.labeler = Labeler(self.db, self.session, self.emit, fetcher=self.feed.fetch_1m, market_id=self.s.market_id)
        # the hourly budget must survive restarts, so seed it from what was actually sent
        hour_ago = time.time() - 3600
        for r in self.db.query("SELECT ts FROM decisions WHERE ts > ? ORDER BY ts", (hour_ago,)):
            self.budget.calls.append(r["ts"])
        for r in self.db.query("SELECT ts FROM news WHERE ts > ? ORDER BY ts", (hour_ago,)):
            self.news_budget.calls.append(r["ts"])
        try:
            self.run = runs_mod.ensure(self.db, self.s, recover_open_trades=True)
        except ValueError:
            self.run = runs_mod.current(self.db)
            self.model_recovery = True
            self.db.event("error", "foreign_trade", "Historical trades from another venue/account require external resolution")
        cfg = self.run.get("config_json") or {}
        self.model_recovery = (self.model_recovery or cfg.get("model_provider") != self.s.model_provider
                               or cfg.get("model_id") != self.s.model_id or cfg.get("market_id") != self.s.market_id)
        if self.model_recovery:
            self.s.trading_enabled = False
            self.db.event("warn", "model_recovery", "Managing historical trades only; OpenRouter decisions wait until flat")
        if self.mcp.connected and self.store.context.get("broker_account", {}).get("mode") == "demo":
            await self._start_executor()
        self._maybe_finish_model_recovery()
        self.tasks = [
            asyncio.create_task(self.feed.poll_loop(), name="poll"),
            asyncio.create_task(self.context.loop(), name="context"),
            asyncio.create_task(self.calendar_feed.loop(), name="calendar"),
            asyncio.create_task(self.labeler.loop(), name="labeler"),
            asyncio.create_task(self._preview_loop(), name="preview"),
            asyncio.create_task(self.models.loop(), name="models"),
            asyncio.create_task(self._validation_loop(), name="validation"),
            asyncio.create_task(self.supervisor.run(), name="position-supervisor"),
        ]
        if self.s.news_mode != 'legacy':
            news = WorldNews(self.store, self.s.db_path.with_suffix('.world-news.db'), self.s.world_news_command,
                             lambda: self.emit('news', {'source':'world_intel'}))
            self.tasks.append(asyncio.create_task(news.run(), name='world-intel-news'))
        self.db.event("info", "started", f"engine started; model={self.s.model_spec.label} ({self.kairos.model}) "
                                         f"{'ready' if self.kairos.configured else 'NOT CONFIGURED'}; "
                                         f"trading={'on' if self.s.trading_enabled else 'observe-only'}")

    async def _start_executor(self) -> None:
        self.executor = Mt5Executor(self.s, self.db, self.mcp, self.emit)
        self.executor.entry_guard = self.calendar_risk
        self.executor.run_id_fn = lambda: self.run["id"]
        self.executor.corr_fn = self.models.corr_with
        try:
            await self.executor.start()
        except Exception as exc:  # noqa: BLE001
            self.db.event("error", "executor_start", str(exc))
            self.executor.sync_error = str(exc)
        self._reconcile_task = asyncio.create_task(self.executor.reconcile_loop(), name="reconcile")

    # ------------------------------------------------------------------ observation only
    def _supervisor_scope(self, now: float) -> str | None:
        ex = self.executor
        if (not ex or not self.mcp or not self.mcp.connected or not self.store.ws_connected
                or ex.sync_error or ex.halted_reason or self.s.kill_file.exists()
                or not 0 <= now-ex.last_sync <= 30 or ex.account.get("mode") != "demo"):
            return None
        account_id = ex.account.get("account_id")
        if not isinstance(account_id, str) or not account_id:
            return None
        market = "mt5:"+hashlib.sha256(account_id.encode()).hexdigest()[:20]
        return market if market == self.s.market_id == self.store.context.get("market_id") else None

    def _supervisor_cached_quote(self, symbol: str, now: float) -> tuple[float, float, float] | None:
        st = self.store.state.get(symbol)
        if st is None or st.source != "mt5":
            return None
        q = quote_display(st, now, self.store.ws_connected)
        ts, bid, ask = (q.get(k) for k in ("quote_time_s", "bid1Price", "ask1Price"))
        if not q["quote_stale"] and all(positive(v) for v in (ts, bid, ask)) and bid <= ask and ts <= now:
            return ts, bid, ask
        return None

    def _supervisor_quote(self, p: PositionSnapshot, now: float) -> tuple[float, float, float] | None:
        return self._supervisor_cached_quote(p.symbol, now) if self._supervisor_scope(now) == p.market_id else None

    def _supervisor_positions(self, now: float) -> list[PositionSnapshot]:
        market = self._supervisor_scope(now)
        if market is None:
            return []
        native = {p["ticket"]: p for p in self.executor.positions if p.get("owned") is True}
        rows = self.db.query("SELECT id,symbol,side,qty,remaining_qty,opened_ts,deadline_ts,sl_price,tp_price,"
                             "risk_usd,broker_ticket,broker_position_id FROM trades WHERE market_id=? "
                             "AND venue='mt5' AND status='open' AND close_state IS NULL", (market,))
        result = []
        for row in rows:
            p = native.get(row["broker_ticket"])
            if (not p or p.get("symbol") != row["symbol"] or p.get("identifier") != row["broker_position_id"]
                    or row["broker_position_id"] is None
                    or (row["side"], p.get("type")) not in (("long", 0), ("short", 1))
                    or not all(positive(v) for v in (p.get("volume"), row["remaining_qty"] or row["qty"],
                                                      p.get("price_open"), row["opened_ts"], row["deadline_ts"]))
                    or abs(p["volume"]-(row["remaining_qty"] or row["qty"])) > 1e-8
                    or not row["opened_ts"] <= now < row["deadline_ts"]):
                continue
            quote = self._supervisor_cached_quote(row["symbol"], now)
            if quote is None:
                continue
            ts, bid, ask = quote
            instrument = self.store[row["symbol"]].instrument
            safe = lambda v: v if number(v) else None
            result.append(PositionSnapshot(
                market_id=market, trade_id=row["id"], ticket=p["ticket"], symbol=row["symbol"], side=row["side"],
                qty=p["volume"], opened_ts=row["opened_ts"], deadline_ts=row["deadline_ts"], entry=p["price_open"],
                sl=safe(p.get("sl")), tp=safe(p.get("tp")), bid=bid, ask=ask, quote_ts=ts,
                tick_size=safe(instrument.get("trade_tick_size")), point=safe(instrument.get("point")),
                stops_level=safe(instrument.get("trade_stops_level")), freeze_level=safe(instrument.get("trade_freeze_level")),
                upnl=safe(p.get("profit")), currency=self.executor.account.get("currency"), risk_amount=safe(row["risk_usd"]),
                initial_sl=safe(row["sl_price"]), initial_tp=safe(row["tp_price"]),
                broker_revision=self.executor.position_revisions.get(p["ticket"]),
            ))
        return result

    def _supervisor_dossier(self, p: PositionSnapshot, now: float):
        source = self.db.one(
            "SELECT d.ts,d.action,d.decision_json,t.mode FROM trades t JOIN decisions d ON d.id=t.decision_id "
            "WHERE t.id=? AND t.market_id=? AND d.market_id=t.market_id AND d.symbol=t.symbol", (p.trade_id, p.market_id))
        decision = None
        if source:
            details = source["decision_json"] or {}
            decision = dict(trade_id=p.trade_id, market_id=p.market_id, at=source["ts"], side=source["action"],
                            reason_code=source["mode"], bracket_ev_r=details.get(f"ev_{p.side}_r"),
                            cost_bp=details.get("cost_bp"))
        st = self.store[p.symbol]
        bars = [{"at": (b.end_t if b.end_t is not None else b.t+5*60000)/1000,
                 "open": b.o, "high": b.h, "low": b.l, "close": b.c} for b in st.closed_bars("5")[-20:]]
        headlines = [{"at": max(n["published_ts"], n.get("first_seen_ts") or n["published_ts"]),
                       "source": n.get("source"), "title": n.get("title"),
                       "article_id": n.get('id') if self.s.news_mode=='world_intel' else None} for n in
                     selected_news(self.store,p.symbol,now=now,limit=5,since=p.opened_ts)]
        # Existing event messages are free-form. Only allowlisted event categories cross into context.
        events = [{"at": e["ts"], "kind": "calendar_risk",
                   "code": "blocked" if e["level"] == "warn" else "clear"} for e in self.db.query(
                       "SELECT ts,level FROM events WHERE symbol=? AND ts BETWEEN ? AND ? AND kind='calendar_risk' "
                       "ORDER BY ts DESC LIMIT 10", (p.symbol, p.opened_ts, now))]
        calendar = self.calendar.risk(p.symbol, st.instrument, now=now)
        return build_dossier(p, now=now, decision=decision, bars=bars, events=events, headlines=headlines,
                             calendar={"at": calendar.get("fetched_at"), "blocked": calendar.get("blocked")}
                             if calendar.get("available") else None)

    # ------------------------------------------------------------------ keys (set from the dashboard)
    def _maybe_finish_model_recovery(self) -> bool:
        """Keep historical exits operational, but never mix new forecasts into their run."""
        if not self.model_recovery or not self.executor or self.executor.sync_error:
            return False
        if self.db.one("SELECT id FROM trades WHERE status IN ('open','opening') LIMIT 1"):
            return False
        self.run = runs_mod.ensure(self.db, self.s)
        self.model_recovery = False
        self.s.trading_enabled = False
        self._invalidate_validation()
        self.emit("event", self.db.event("info", "model_recovery_complete",
                                        "Historical trades reconciled; new OpenRouter run started, auto-trade remains off"))
        self.emit("settings", {"model_provider": self.s.model_provider, "model_id": self.s.model_id})
        return True

    async def set_bybit_keys(self, api_key: str, api_secret: str, venue: str | None = None) -> dict[str, Any]:
        raise ValueError("Bybit was removed; use the existing MT5 demo session through MCP")

    async def set_kairos_key(self, api_key: str, base_url: str | None = None) -> dict[str, Any]:
        raise ValueError("Only OpenRouter model keys are supported")

    def _model_client(self, model_id: str | None = None) -> SystemOneClient:
        from .models import get
        spec = get(model_id or self.s.model_id)
        return SystemOneClient(spec, self.session, timeout_s=self.s.kairos_timeout_s)

    async def set_model(self, model_id: str) -> dict[str, Any]:
        """Switch the classification model. Only while flat: a run never mixes two models, so the
        current run is closed and a new one starts with the new model."""
        from . import runs as runs_mod
        from .models import get
        spec = get(model_id)
        if self.model_recovery:
            raise ValueError("wait for historical open bot trades to finish recovery")
        if model_id == self.s.model_id:
            return {"ok": True, "unchanged": True, "model_provider": "openrouter", "model_id": model_id}
        if self.inflight or any(not t.done() for t in self.probe_tasks):
            raise ValueError("wait for in-flight model decisions and probes to finish")
        if self.db.one("SELECT id FROM trades WHERE status IN ('open','opening') LIMIT 1"):
            raise ValueError("close the open bot trades first (KILL, or wait for their exits): a run must not mix two models")
        if not spec.api_key:
            raise ValueError(f"{spec.key_env} is not set; add the {spec.label} key under KEYS first")
        save_env({"CTB_OPENROUTER_MODEL": model_id})
        self.s.model_id = model_id
        self.kairos = self._model_client(model_id)
        self._invalidate_validation()
        self.run = runs_mod.start(self.db, self.s)
        self.last_decision_error = None
        self.emit("event", self.db.event("warn", "model", f"model switched to {spec.label} ({self.kairos.model}); started {self.run['name']}"))
        self.emit("settings", {"model_provider": "openrouter", "model_id": model_id})
        return {"ok": True, "model_provider": "openrouter", "model_id": model_id, "run": self.run}

    async def set_strategy(self, updates: dict[str, Any]) -> dict[str, Any]:
        """Change strategy settings. Only while flat, and a new run starts, so every run's results come
        from one strategy configuration."""
        from . import runs as runs_mod
        if self.db.one("SELECT id FROM trades WHERE status IN ('open','opening') LIMIT 1"):
            raise ValueError("close the open bot trades first (KILL, or wait for their exits): a run must not mix two strategies")
        before = self.s.strategy_view()
        env = self.s.set_strategy(updates)
        if not env:
            return {"ok": True, "unchanged": True, "strategy": before}
        save_env(env)
        self._build_members()
        self.calibrator.refit()
        changed = {k: v for k, v in self.s.strategy_view().items() if before.get(k) != v}
        self.run = runs_mod.start(self.db, self.s)
        self.emit("event", self.db.event("warn", "strategy", f"strategy changed ({', '.join(f'{k}={v}' for k, v in changed.items())}); "
                                                            f"started {self.run['name']}"))
        self.emit("settings", {"strategy": self.s.strategy_view()})
        return {"ok": True, "strategy": self.s.strategy_view(), "changed": changed, "run": self.run}

    async def set_model_key(self, provider: str, api_key: str) -> dict[str, Any]:
        """Save a model API key, then test it with one tiny request against that model."""
        if provider != "openrouter":
            raise ValueError("Only OpenRouter model keys are supported")
        if not api_key.strip():
            raise ValueError("OpenRouter API key is required")
        save_env({"OPENROUTER_API_KEY": api_key.strip()})
        self.kairos = self._model_client()
        self.last_decision_error = None
        self.emit("event", self.db.event("info", "keys", "OpenRouter key updated from dashboard"))
        return await self.test_model()

    async def test_kairos(self) -> dict[str, Any]:
        return await self.test_model()

    async def test_model(self, model_id: str | None = None) -> dict[str, Any]:
        """One tiny live request (1 noul question, counts against the hourly budget)."""
        client = self.kairos if model_id in (None, self.s.model_id) else self._model_client(model_id)
        spec = client.spec
        if not client.configured:
            return {"ok": False, "error": f"{spec.key_env} is not set"}
        if not self.budget.try_take():
            return {"ok": False, "error": "hourly model request budget exhausted"}
        questions = {"is_check": {"type": "noul", "instructions": "Does the message say it is a connectivity check?"}}
        try:
            res = await client.ask({"message": "Connectivity check from Calibrain Harness."},
                                   questions)
        except KairosError as exc:
            return {"ok": False, "error": f"{exc.kind}: {exc.message}", "request_id": exc.request_id}
        parsed, issues = validate(res.answers, questions)
        if issues or "is_check" not in parsed:
            return {"ok": False, "error_kind": "malformed_response",
                    "error": "malformed_response: " + "; ".join(issues or ["missing is_check answer"]),
                    "request_id": res.metadata.get("request_id")}
        return {"ok": True, "latency_ms": round(res.latency_ms), "answer_noul": parsed["is_check"]["p"],
                "model": res.metadata.get("model") or client.model, "provider": spec.provider}

    async def _stop_watch(self) -> None:
        """Evaluate managed stops on the mainnet ticker (pushed ~10x/s) twice a second."""
        while True:
            await asyncio.sleep(0.5)
            ex = self.executor
            if not ex:
                continue
            for sym in list(ex._managed):
                try:
                    await ex.check_stop(sym)
                except Exception as exc:  # noqa: BLE001
                    log.warning("stop watch %s: %s", sym, exc)

    async def _on_testnet_tick(self, symbol: str, t: dict) -> None:
        if self.executor:
            await self.executor.on_testnet_tick(symbol, t)

    async def stop(self) -> None:
        await self.supervisor.stop()
        if hasattr(self, "feed"):
            self.feed.stop()
        if hasattr(self, "context"):
            self.context.stop()
        if hasattr(self, "calendar_feed"):
            self.calendar_feed.stop()
        if getattr(self, "_reconcile_task", None):
            self._reconcile_task.cancel()
        if getattr(self, "_private_stream", None):
            self._private_stream.stop()
            self._private_task.cancel()
        if getattr(self, "_stop_task", None):
            self._stop_task.cancel()
        for t in self.tasks:
            t.cancel()
        for t in self.probe_tasks:
            t.cancel()
        await asyncio.gather(*self.tasks, *self.probe_tasks,
                             *([self._reconcile_task] if getattr(self, "_reconcile_task", None) else []),
                             return_exceptions=True)
        if self.mcp:
            await self.mcp.stop()
        if self.session:
            await self.session.close()

    async def _preview_loop(self) -> None:
        """Keep the latest would-be Kairos state per symbol fresh for the dashboard."""
        while True:
            self._maybe_finish_model_recovery()
            self._calendar_events()
            for sym in self.s.symbols:
                try:
                    ready = self._analysis_ready(sym)  # observability only; never schedules a model request
                    pos = self.executor.position_summary(sym) if self.executor else None
                    built = build_state(self.store, sym, self.s, position=pos, models=self.models,
                                        costs=self.costs.outcome_costs(symbol=sym), calendar_risk=self.calendar_risk(sym))
                    if built:
                        self.latest_state[sym] = {"state": built[0], "meta": built[1], "ts": time.time()}
                    elif ready:
                        self._analysis_blocked(sym, "insufficient_history", "not enough history to build the model state")
                except Exception as exc:  # noqa: BLE001
                    self.store.record_error(f"preview:{sym}", repr(exc))
            await asyncio.sleep(5)

    # ------------------------------------------------------------------ decisions
    def _sync_analysis_log_context(self) -> tuple[str | None, str, str]:
        context = (self.s.market_id, self.s.model_id, self.s.decision_tf)
        if self._analysis_log_context != context:
            self._analysis_log_context = context
            self._analysis_log_windows.clear()
        return context

    def _analysis_blocked(self, symbol: str, code: str, detail: str, *, waiting: bool = False) -> bool:
        signature = (*self._sync_analysis_log_context(), code)
        if self._analysis_blocks.get(symbol) == signature:
            return False
        self._analysis_blocks[symbol] = signature
        # Sparse ticks can bounce between these two states. Only throttle the
        # journal, not the current readiness state or the refusal to analyze.
        if code in ("stale_quote", "next_bar"):
            key = (symbol, code)
            now = monotonic()
            last, grouped = self._analysis_log_windows.get(key, (float("-inf"), 0))
            if now - last < _ANALYSIS_LOG_REPEAT_S:
                self._analysis_log_windows[key] = (last, grouped + 1)
                return False
            self._analysis_log_windows[key] = (now, 0)
            if grouped:
                detail += f" ({grouped} repeated transitions grouped)"
        self.emit("event", self.db.event("info" if waiting else "warn",
            "model_waiting" if waiting else "model_blocked",
            f"{self.s.model_spec.label} [{code}] {detail}; no model request sent", symbol))
        return False

    def _analysis_ready(self, symbol: str) -> bool:
        self._sync_analysis_log_context()  # a ready check can be the only observation of a new context
        if self.model_recovery:
            return self._analysis_blocked(symbol, "recovery", "historical account/model recovery")
        if self.s.venue == "mt5":
            if not self.mcp or not self.mcp.connected or not self.store.ws_connected:
                return self._analysis_blocked(symbol, "mt5_disconnected", "MT5 polling unavailable")
            ticker = self.store[symbol].ticker
            if ticker.get("quote_stale", True):
                age = ticker.get("quote_age_s")
                code = "future_quote" if isinstance(age, (int, float)) and age < -5 else "stale_quote"
                return self._analysis_blocked(symbol, code, f"MT5 quote rejected (age={age}s)")
        if not getattr(getattr(self, "kairos", None), "configured", False):
            return self._analysis_blocked(symbol, "not_configured", "OpenRouter credential missing")
        if symbol in self.inflight:
            return False  # a real model_request event already explains the in-flight work
        if self.s.venue == "mt5":
            closed = self.store[symbol].closed_bars(self.s.decision_tf)
            if not closed:
                return self._analysis_blocked(symbol, "no_closed_bars", "waiting for usable closed history")
            if not close_is_recent(closed[-1].t, self.s.decision_tf, now=time.time(), close_time_ms=closed[-1].end_t):
                return self._analysis_blocked(symbol, "next_bar",
                    f"waiting for the next {self.s.decision_tf}m close; last closed bar starts "
                     f"{datetime.fromtimestamp(closed[-1].t/1000, timezone.utc).isoformat()}", waiting=True)
        if not self.validation:
            return self._analysis_blocked(symbol, "validation_pending",
                f"waiting for validation and calibrated weights for {self.s.decision_tf}m", waiting=True)
        previous = self._analysis_blocks.get(symbol)
        if previous and previous[-1] == "insufficient_history":
            pos = self.executor.position_summary(symbol) if self.executor else None
            if build_state(self.store, symbol, self.s, position=pos, models=self.models,
                           costs=self.costs.outcome_costs(symbol=symbol), calendar_risk=self.calendar_risk(symbol)) is None:
                return False
        if self._analysis_blocks.pop(symbol, None) is not None:
            self.emit("event", self.db.event("info", "model_ready",
                f"{self.s.model_spec.label}: data checks recovered; awaiting the closed-bar decision trigger", symbol))
        return True

    async def on_bar_close(self, symbol: str, tf: str) -> None:
        if tf == "1":
            self.emit("bar", {"symbol": symbol})
        if tf != self.s.decision_tf:
            return
        generation = self._validation_generation
        await asyncio.sleep(self.s.bar_settle_s)  # let the last trades of the closed bar arrive
        if generation == self._validation_generation and tf == self.s.decision_tf:
            await self.decide(symbol)

    # ------------------------------------------------------------------ ensemble members and validation
    def _ensemble_names(self) -> tuple[str, ...]:
        return tuple(m for m in self.s.ensemble if m != self.s.model_provider and m in self.members)

    def _build_members(self) -> None:
        """Legacy ensemble settings cannot enable other models or direct providers."""
        self.members = {}
        self.member_budgets = {}

    def _new_calibrator(self) -> Calibrator:
        return Calibrator(self.db, tf_fn=lambda: self.s.decision_tf, provider_fn=lambda: self.s.model_provider,
                          sources_fn=lambda: ("model", *self._ensemble_names()), model_fn=lambda: self.s.model_id,
                          market_fn=lambda: self.s.market_id)

    def _invalidate_validation(self) -> None:
        self._validation_generation += 1
        self.validation, self.validated, self.drift_state = {}, {}, {}
        self.calibrator = self._new_calibrator()
        self._validation_wakeup.set()

    def change_decision_tf(self, tf: str) -> dict[str, str]:
        if tf != self.s.decision_tf:
            if self.inflight or any(not t.done() for t in self.probe_tasks):
                raise ValueError("wait for in-flight model decisions and probes before switching timeframe")
            self._invalidate_validation()
        return self.s.apply_tf_profile(tf)

    async def _refresh_validation(self) -> None:
        identity = (self.s.model_id, self.s.decision_tf, self.s.market_id)
        generation = self._validation_generation
        v = await asyncio.to_thread(validation.compute, self.db, model=self.s.model_provider,
                                    model_id=identity[0], decision_tf=identity[1], market_id=identity[2])
        if generation != self._validation_generation or identity != (self.s.model_id, self.s.decision_tf, self.s.market_id):
            return  # includes switching away and back while the worker was running
        drift = {k: v["drift"][k] for k in ("alarm", "questions")}
        overrides = {q: "drift" for q in drift["questions"]} if self.s.drift_action in ("base", "pause") else {}
        if not self.validation or overrides != self.calibrator.overrides:
            # Only publish the new scope once its fit AND its drift overrides are ready.
            cal = self._new_calibrator()
            cal.overrides = overrides
            cal.refit()
            self.calibrator = cal
        previous = set(self.drift_state.get('questions', ()))
        current = set(drift['questions'])
        self.validation, self.validated, self.drift_state = v, v['validated'], drift
        if current - previous:
            self.emit("event", self.db.event("warn", "model_drift",
                f"drift detected on {', '.join(sorted(current - previous))}; action: {self.s.drift_action}"))
        if previous - current:
            self.emit("event", self.db.event("info", "model_drift_recovered",
                f"drift no longer active on {', '.join(sorted(previous - current))}"))

    async def _validation_loop(self) -> None:
        """Refresh per-symbol validation and drift for the active model and timeframe every few minutes.
        Validation reads all runs of this model and timeframe: skill is a property of the model, not the run."""
        while True:
            self._validation_wakeup.clear()
            try:
                await self._refresh_validation()
            except Exception as exc:  # noqa: BLE001
                log.warning("validation: %s", exc)
            try:
                await asyncio.wait_for(self._validation_wakeup.wait(), timeout=300 if self.validation else 5)
            except asyncio.TimeoutError:
                pass

    def _planned_notional(self, sl_bp: float, price: float) -> float | None:
        if self.s.venue == "mt5":
            return None  # Broker sizes lots in account currency; price*lots is not USD notional.
        if not self.executor or not self.executor.wallet.get("equity"):
            return None
        eq = float(self.executor.wallet["equity"])
        pct, _ = risk_pct_for(self.s, exploration=self.s.exploration_mode)
        return min(eq * pct / 100 / (sl_bp / 10000), self.s.max_notional_usdt, eq * self.s.max_leverage * 0.9)

    async def decide(self, symbol: str, *, force_probe: bool = False, execute: bool = True) -> dict[str, Any] | None:
        if not self._analysis_ready(symbol):
            return None
        if not self.budget.try_take():
            self.emit("event", self.db.event("warn", "budget", f"model hourly budget ({self.s.kairos_max_requests_per_hour}) exhausted; skipped {symbol}", symbol))
            return None
        self.inflight.add(symbol)
        try:
            pos = self.executor.position_summary(symbol) if self.executor else None
            costs = self.costs.outcome_costs(symbol=symbol)
            news_asof=time.time()
            built = build_state(self.store, symbol, self.s, position=pos, models=self.models, costs=costs,
                                calendar_risk=self.calendar_risk(symbol),news_asof=news_asof)
            if not built:
                self._analysis_blocked(symbol, "insufficient_history", "not enough history to build the model state")
                return None
            state, meta = built
            if self.store.context.get('news_mode')=='shadow':
                try:
                    meta['news_comparison']=compare_selection(self.store,symbol,news_asof,calendar=meta['calendar_risk']) | {'manual':not execute}
                except Exception:
                    log.exception('Skipped shadow news measurement')
            if meta.get("testnet_price"):
                meta["venue_divergence_bp"] = round(10000 * (meta["testnet_price"] / meta["price"] - 1), 1)
            meta["planned_notional"] = self._planned_notional(meta["sl_bp"], meta["price"])
            questions = build_questions(meta["sl_bp"], meta["tp_bp"], meta["horizon_min"])

            mirror_task = None
            if self.s.symmetrize and self.budget.try_take():
                mirror_task = asyncio.create_task(self._ask_raw(mirror_state(state), questions, symbol=symbol, role="mirror"))
            member_tasks = {name: asyncio.create_task(self._ask_raw(state, questions, client=c, symbol=symbol, role=name))
                            for name, c in self.members.items() if self.member_budgets[name].try_take()}
            row = await self._ask(symbol, state, questions, meta, probe=None)
            mirror_parsed, members = None, {}
            if mirror_task:
                res = await mirror_task
                mirror_parsed = res.get("parsed")
                await self._store_probe(symbol, mirror_state(state), questions, meta, res, probe="mirror_pair", probe_of=row["id"])
            for name, t in member_tasks.items():
                res = await t
                if res.get("parsed"):
                    members[name] = res["parsed"]
            if row.get("parsed_json") is not None:
                try:
                    weights = self.calibrator.maybe_refit()
                except Exception as exc:  # noqa: BLE001
                    weights = self.calibrator.weights
                    self.db.event("error", "calibration", f"calibration refit failed: {exc}", symbol)
                used = symmetrize(row["parsed_json"], mirror_parsed)
                # Model/queue awaits may have crossed a release or cache-age boundary.
                meta["calendar_risk"] = self.calendar_risk(symbol)
                meta["validated"] = self.validated.get(symbol) or {"ok": False, "why": "no validation for this symbol yet"}
                meta["drift"] = self.drift_state
                decision = decide(used, meta, self.s, has_position=pos is not None, weights=weights, members=members)
                dj = {**decision.as_dict(), "analysis_only": not execute, "cost_bp": meta["cost_bp"], "meta": meta, "parsed_used": used,
                      "symmetrized": mirror_parsed is not None, "members": members}
                self.db.update("decisions", row["id"], {"decision_json": dj, "action": decision.action})
                row.update(decision_json=dj, action=decision.action)
                self.emit("decision", self._decision_view(row))
                self.emit("event", self.db.event("info", "model_decision",
                    f"{self.s.model_spec.label} {decision.action.upper()}: {decision.reason}; "
                    f"EV long={decision.ev_long_r}R, short={decision.ev_short_r}R", symbol))
                if not execute:
                    self.emit("event", self.db.event("info", "analysis_only",
                        "Manual analysis only; no order submitted, regardless of Auto-trade", symbol))
                if execute and decision.action in ("long", "short") and self.executor:
                    ev = decision.ev_long_r if decision.action == "long" else decision.ev_short_r
                    res = await self.executor.open(symbol=symbol, side=decision.action, sl_bp=meta["sl_bp"], tp_bp=meta["tp_bp"],
                                                   decision_id=row["id"], ev_r=ev or 0.0, exploration=decision.exploration,
                                                   decision_price=meta["price"], horizon_min=meta["horizon_min"],
                                                    vol_state=meta.get("vol_state"), regime=meta.get("regime"), events=meta.get("events"),
                                                     signal_expires_at=(meta["bar_close_time"]/1000 + MAX_CLOSE_LAG_S)
                                                    if self.s.venue == "mt5" else None)
                    if not res.get("ok"):
                        self.emit("event", self.db.event("info", "signal_not_traded", f"{decision.action} signal not traded: {res.get('reason')}", symbol))
            else:
                self.emit("decision", self._decision_view(row))
            if force_probe or random.random() < self.probe_rate:
                task = asyncio.create_task(self._probes(symbol, state, questions, meta, row["id"]))
                self.probe_tasks.add(task)
                task.add_done_callback(self.probe_tasks.discard)
            return row
        finally:
            self.inflight.discard(symbol)

    async def _ask_raw(self, state: dict, questions: dict, client: SystemOneClient | None = None, *,
                       symbol: str | None = None, role: str = "mirror") -> dict[str, Any]:
        """One request whose answer is used inside a decision (mirror leg, ensemble member)."""
        client = client or self.kairos
        try:
            async with self.kairos_sem:
                self.emit("event", self.db.event("info", "model_request",
                    f"{self.s.model_spec.label}: sending {role} analysis ({len(questions)} questions)", symbol))
                res = await client.ask(state, questions)
            parsed, issues = validate(res.answers, questions)
            self.emit("event", self.db.event("warn" if issues else "info", "model_response",
                f"{self.s.model_spec.label}: {role} response in {res.latency_ms:.0f}ms; validation issues={len(issues)}", symbol))
            return {"res": res, "parsed": parsed if all(q in parsed for q in ("long_bracket", "short_bracket")) else None, "issues": issues}
        except KairosError as exc:
            self.emit("event", self.db.event("error", "model_error",
                f"{self.s.model_spec.label}: {role} analysis failed ({exc.kind})", symbol))
            return {"error": exc}

    async def _store_probe(self, symbol: str, state: dict, questions: dict, meta: dict, out: dict[str, Any], *, probe: str, probe_of: int) -> None:
        row: dict[str, Any] = {
            "ts": time.time(), "symbol": symbol, "bar_time": meta.get("bar_time"), "qset_version": QUESTION_SET_VERSION,
            "probe": probe, "probe_of": probe_of, "decision_tf": self.s.decision_tf, "run_id": self.run["id"],
            "model_provider": self.s.model_provider, "model_id": self.s.model_id, "market_id": self.s.market_id,
            "state_json": state, "questions_json": questions, "price": meta["price"],
            "sl_bp": meta["sl_bp"], "tp_bp": meta["tp_bp"], "horizon_min": meta["horizon_min"],
        }
        if out.get("error"):
            exc = out["error"]
            row.update(error_kind=exc.kind, error_msg=exc.message[:1000], request_id=exc.request_id)
        else:
            res = out["res"]
            row.update(answers_json=res.answers, parsed_json=out.get("parsed"), issues_json=out.get("issues"), usage_json=res.usage,
                       model_meta_json=res.metadata, latency_ms=round(res.latency_ms, 1), attempts=res.attempts,
                       request_bytes=res.request_bytes)
        self.db.insert("decisions", row)

    async def _ask(self, symbol: str, state: dict, questions: dict, meta: dict, *, probe: str | None, probe_of: int | None = None) -> dict[str, Any]:
        row: dict[str, Any] = {
            "ts": time.time(), "symbol": symbol, "bar_time": meta.get("bar_time"), "qset_version": QUESTION_SET_VERSION,
            "probe": probe, "probe_of": probe_of, "decision_tf": self.s.decision_tf, "run_id": self.run["id"],
            "model_provider": self.s.model_provider, "model_id": self.s.model_id, "market_id": self.s.market_id,
            "state_json": state, "questions_json": questions, "price": meta["price"],
            "testnet_price": meta.get("testnet_price"), "sl_bp": meta["sl_bp"], "tp_bp": meta["tp_bp"], "horizon_min": meta["horizon_min"],
        }
        if not probe and 'news_comparison' in meta:
            row['news_comparison_json']=meta.pop('news_comparison')
        try:
            async with self.kairos_sem:
                self.emit("event", self.db.event("info", "model_request",
                    f"{self.s.model_spec.label}: sending {probe or 'primary'} analysis ({len(questions)} questions)", symbol))
                res = await self.kairos.ask(state, questions)
            parsed, issues = validate(res.answers, questions)
            self.emit("event", self.db.event("warn" if issues else "info", "model_response",
                f"{self.s.model_spec.label}: {probe or 'primary'} response in {res.latency_ms:.0f}ms; "
                f"validation issues={len(issues)}", symbol))
            row.update(answers_json=res.answers, parsed_json=parsed, issues_json=issues, usage_json=res.usage,
                       model_meta_json=res.metadata, latency_ms=round(res.latency_ms, 1), attempts=res.attempts,
                       request_bytes=res.request_bytes, request_id=res.metadata.get("request_id"))
            self.last_decision_error = None
        except KairosError as exc:
            row.update(error_kind=exc.kind, error_msg=exc.message[:1000], request_id=exc.request_id)
            self.last_decision_error = f"{exc.kind}: {exc.message[:200]}"
            self.emit("event", self.db.event("error", f"kairos_{exc.kind}", exc.message[:300], symbol))
        row["id"] = self.db.insert("decisions", row)
        return row

    async def _probes(self, symbol: str, state: dict, questions: dict, meta: dict, live_id: int) -> None:
        """Consistency probes (extra budget): identical repeat, and a mirrored market."""
        if not self.budget.try_take():
            return
        await self._ask(symbol, state, questions, meta, probe="repeat", probe_of=live_id)
        if self.s.symmetrize:
            self.emit("probe", {"symbol": symbol, "live_id": live_id})
            return  # every decision already has its mirrored pair
        if not (self.budget.try_take() and self.budget.try_take()):
            return
        base = {k: v for k, v in state.items() if k not in ("recent_headlines", "economic_calendar", "open_position")}
        base_row = await self._ask(symbol, base, questions, meta, probe="mirror_base", probe_of=live_id)
        await self._ask(symbol, mirror_state(state), questions, meta, probe="mirror", probe_of=base_row["id"])
        self.emit("probe", {"symbol": symbol, "live_id": live_id})

    # ------------------------------------------------------------------ news
    async def on_news(self, item: dict[str, Any]) -> None:
        if not (self.s.kairos_news_enabled and self.kairos.configured and self.kairos.spec.supports_news_return):
            return
        targets = item["symbols"][:2]
        for sym in targets:
            if not self.news_budget.try_take():
                return
            published = item.get("published_at") or datetime.fromtimestamp(item["first_seen_ts"], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            body = news_profile.build_request(
                news_text=f"{item['title']}. {item['summary'][:400]}".strip(), target_asset=sym.replace("USDT", ""),
                source_name=item["source"], published_at_utc=published, horizon="15m", round_trip_cost_bp=self.s.round_trip_cost_bp)
            row: dict[str, Any] = {"id": f"{item['id']}:{sym}:15m", "ts": time.time(), "symbol": sym, "source": item["source"],
                                   "title": item["title"], "published_at": published, "horizon": "15m",
                                   "cost_bp": self.s.round_trip_cost_bp, "entry_ts": item["first_seen_ts"]}
            try:
                async with self.kairos_sem:
                    res = await self.kairos.ask(body["state"], body["questions"], task_profile="news_return")
                probs, issues = news_profile.validate(res.answers)
                row.update(probs_json=probs, issues_json=issues, usage_json=res.usage, latency_ms=round(res.latency_ms, 1),
                           request_id=res.metadata.get("request_id"))
            except KairosError as exc:
                row.update(error_kind=exc.kind, error_msg=exc.message[:500], request_id=exc.request_id)
            self.db.insert("news", row)
            self.emit("news", {"id": row["id"]})

    # ------------------------------------------------------------------ views
    @staticmethod
    def _decision_view(d: dict[str, Any]) -> dict[str, Any]:
        dj = d.get("decision_json") or {}
        return {
            "id": d["id"], "ts": d["ts"], "symbol": d["symbol"], "action": d.get("action"), "reason": dj.get("reason"),
            "analysis_only": dj.get("analysis_only", False),
            "model_provider": d.get("model_provider"), "model_id": d.get("model_id"), "market_id": d.get("market_id"),
            "ev_long_r": dj.get("ev_long_r"), "ev_short_r": dj.get("ev_short_r"), "setup_quality": dj.get("setup_quality"),
            "data_sufficient": dj.get("data_sufficient"), "coherence": dj.get("coherence"), "expected_move_in_d": dj.get("expected_move_in_d"),
            "latency_ms": d.get("latency_ms"), "error_kind": d.get("error_kind"), "error_msg": d.get("error_msg"),
            "issues": d.get("issues_json"), "parsed": dj.get("parsed_used") or d.get("parsed_json"), "parsed_raw": d.get("parsed_json"),
            "price": d.get("price"), "sl_bp": d.get("sl_bp"),
            "tp_bp": d.get("tp_bp"), "label": d.get("label_json"), "probe": d.get("probe"),
            "exploration": dj.get("exploration", False), "strict_action": dj.get("strict_action"),
            "ev_long_raw_r": dj.get("ev_long_raw_r"), "ev_short_raw_r": dj.get("ev_short_raw_r"),
            "ev_long_base_r": dj.get("ev_long_base_r"), "ev_short_base_r": dj.get("ev_short_base_r"),
            "p_up": dj.get("p_up"), "p_up_raw": dj.get("p_up_raw"), "p_big_move": dj.get("p_big_move"),
            "weights": dj.get("weights"), "qset": d.get("qset_version"),
            "events": dj.get("events") or [], "regime": dj.get("regime"), "side_source": dj.get("side_source"),
            "flow_score": dj.get("flow_score"), "model_side": dj.get("model_side"), "symmetrized": dj.get("symmetrized"),
            "gate_kinds": dj.get("gate_kinds"), "horizon_min": d.get("horizon_min"),
            "costs": (dj.get("meta") or {}).get("costs"), "bracket": (dj.get("meta") or {}).get("bracket"),
            "p_big_move_base": dj.get("p_big_move_base"),
        }
