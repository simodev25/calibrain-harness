"""Dashboard API + SSE + static UI. Binds to 127.0.0.1 by default; no secrets are ever returned."""

from __future__ import annotations

import asyncio
import json
import logging
import math
import math
import os
import sys
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from aiohttp import web

from .config import (HOME, ROOT, TF_PROFILES, config_env, config_view, key_hint, load_settings, parse_config,
                     save_env)
from .engine import Engine, SymbolModelConflict
from .evaluation import metrics as metrics_mod
from .evaluation import report as report_mod
from .evaluation import validation as validation_mod
from .kairos.questions import QUESTION_SET_VERSION
from .market.mt5 import mt5_market_map, quote_display
from .market.mt5_activity import mt5_quote_activity
from .market.mt5_depth import Mt5Depth, unavailable_depth
from .market.store import TIMEFRAMES
from .market.news_selection import selected as selected_news, dashboard as news_dashboard
from .research_dashboard import register_research_dashboard
from . import runs as runs_mod
from . import forex_choice
from . import universe as universe_mod
from . import symbol_models as symbol_routing
from .supervisor.worker import SupervisorConfig

log = logging.getLogger("ctb.server")
NEXT_OUT = Path(os.environ["CTB_UI_DIR"]) if os.environ.get("CTB_UI_DIR") else ROOT / "web-next" / "out"
UI_NOT_BUILT = """<!doctype html><meta charset="utf-8"><title>Calibrain Harness</title>
<body style="background:#000;color:#ddd;font:15px/1.6 ui-monospace,Menlo,monospace;padding:48px;max-width:720px">
<h2 style="color:#ff9a2e;font-weight:600">The Calibrain Harness UI is not built yet</h2>
<p>The service is running (API on this address, live socket at <code>/ws</code>). Build the terminal once:</p>
<pre style="background:#111;padding:14px;border:1px solid #333">cd web-next &amp;&amp; npm ci &amp;&amp; npm run build</pre>
<p>then reload this page. No restart is needed.</p></body>"""
PUSH_MS = 100
DEV_ORIGINS = {"localhost:3000", "127.0.0.1:3000"}  # `next dev`


LOCAL_HOSTNAMES = {"127.0.0.1", "localhost", "[::1]"}


def _allowed_host(host: str, bind_host: str) -> bool:
    """Reject DNS-rebinding requests: the Host header must name this machine, not a remote domain."""
    name = host.rsplit(":", 1)[0] if not host.endswith("]") else host
    return name in LOCAL_HOSTNAMES or (bind_host not in ("0.0.0.0", "::") and name == bind_host)


def _allowed_origin(origin: str, host: str) -> bool:
    o = origin.split("://", 1)[-1]
    return o == host or o in DEV_ORIGINS


def j(data: Any, status: int = 200) -> web.Response:
    return web.Response(text=json.dumps(data, default=str), status=status, content_type="application/json")


@web.middleware
async def dev_cors(request: web.Request, handler):
    """Let `next dev` on :3000 call this API while developing the UI. Only those two origins."""
    origin = request.headers.get("Origin", "")
    dev = origin.split("://", 1)[-1] in DEV_ORIGINS
    if dev and request.method == "OPTIONS":
        resp = web.Response(status=204)
    else:
        resp = await handler(request)
    if dev:
        resp.headers["Access-Control-Allow-Origin"] = origin
        resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
        resp.headers["Vary"] = "Origin"
    return resp


@web.middleware
async def same_origin_only(request: web.Request, handler):
    """Block cross-site requests: any web page you visit could otherwise POST to this local
    server (toggle trading, swap keys). Require JSON (forces a CORS preflight we never grant)
    and, when the browser sends an Origin, that it is this server."""
    if not _allowed_host(request.host, os.environ.get("CTB_HOST", "127.0.0.1")) and os.environ.get("CTB_ALLOW_ANY_HOST") != "1":
        return j({"error": "unexpected Host header (set CTB_ALLOW_ANY_HOST=1 to serve other hostnames)"}, 421)
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("Origin")
        if origin and not _allowed_origin(origin, request.host):
            return j({"error": "cross-origin request refused"}, 403)
        if not request.content_type.startswith("application/json"):
            return j({"error": "Content-Type must be application/json"}, 415)
    return await handler(request)


def make_app(engine: Engine) -> web.Application:
    s = engine.s
    app = web.Application(middlewares=[dev_cors, same_origin_only])
    routes = web.RouteTableDef()
    open_sockets: set[web.WebSocketResponse] = set()
    stops_in_progress = 0
    depth = Mt5Depth(s)
    from .backtest.routes import register_backtest_routes
    from .backtest.replay_models import ReplayModels
    from .backtest.runtime import open_backtests, runtime_manifest
    from .cross_asset.runtime import Runtime as CrossAssetRuntime, register_routes as register_xasset_routes

    from .smc.routes import register_smc_routes

    backtests = None
    smc = None
    exunu = None
    exunu_task = None
    smc_http = None
    xasset = None
    xasset_startup_failed = False
    register_xasset_routes(app, lambda: xasset, lambda: xasset_startup_failed)
    register_backtest_routes(app, lambda: backtests, catalogue=lambda: s.symbols if s.venue == "mt5" else [],
                             replay_models=ReplayModels(s.db_path.resolve().parent / "replay-models"),
                             manifest=lambda request, control, **opts: runtime_manifest(s, request, control, **opts))

    register_smc_routes(app, lambda: smc, market_id=lambda: s.market_id)

    def mt5_status() -> dict:
        mcp, ex = engine.mcp, engine.executor
        account = ex.account if ex else engine.store.context.get("broker_account", {})
        return {"connected": bool(mcp and mcp.connected), "market_id": s.market_id,
                "mode": account.get("mode"), "currency": account.get("currency"),
                "hedging": account.get("hedging"), "read_only": account.get("read_only", True),
                "can_trade": bool(ex and not ex.execution_blocker()),
                "error": (ex.sync_error if ex else None) or (mcp.error if mcp else engine.mt5_error),
                "execution_blocker": ex.execution_blocker() if ex else "MT5 executor unavailable",
                "time_basis": account.get("time_basis", {}),
                "protected_entry_deadline": account.get("protected_entry_deadline") is True,
                "capabilities": sorted(mcp.tools) if mcp else []}

    @routes.get("/api/mt5")
    async def mt5(_: web.Request) -> web.Response:
        return j(mt5_status())

    @routes.get("/")
    async def index(_: web.Request) -> web.StreamResponse:
        if (NEXT_OUT / "index.html").exists():
            return web.FileResponse(NEXT_OUT / "index.html")
        return web.Response(status=503, content_type="text/html", text=UI_NOT_BUILT)

    @routes.get("/api/health")
    async def health(_: web.Request) -> web.Response:
        """Liveness probe for the desktop app (also tells it this port is really ours)."""
        return j({"ok": True, "app": "calibrain-harness", "pid": os.getpid()})

    @routes.get("/api/overview")
    async def overview(_: web.Request) -> web.Response:
        ex = engine.executor
        st = engine.store
        return j({
            "settings": {**s.public_view(), "scraper_status": engine.scraper_status_view()},
            "run": getattr(engine, "run", None),
            "forex_choice_pilot": {"version": forex_choice.VERSION,
                                   "configured": bool(engine.forex_choice_demo_market)},
            "model_recovery": engine.model_recovery,
            "uptime_s": time.time() - engine.started_at,
            "data": {
                "ws_connected": st.ws_connected, "ws_messages": st.ws_messages, "ws_last_msg_age_s": time.time() - st.ws_last_msg if st.ws_last_msg else None,
                "errors": list(st.data_errors)[-15:], "fear_greed": st.context.get("fear_greed"), "macro": st.context.get("macro"),
                "economic_calendar": engine.calendar_status(),
            },
            # "kairos" = the ACTIVE classification model's status (key name kept for older clients)
            "kairos": {"provider": engine.kairos.provider, "label": engine.kairos.spec.label, "model_id": engine.kairos.model,
                       "configured": engine.kairos.configured, "requests_last_hour": engine.budget.used(),
                       "budget_per_hour": engine.budget.per_hour, "news_requests_last_hour": engine.news_budget.used(),
                       "last_error": engine.last_decision_error, "probe_rate": engine.probe_rate, "inflight": sorted(engine.inflight)},
            "account": ex.account_view() if ex else None,
            "mt5": mt5_status(),
            "executor_error": (ex.sync_error if ex else engine.mt5_error),
            "labelled_total": (engine.db.one("SELECT COUNT(*) n FROM decisions WHERE label_json IS NOT NULL AND market_id=?",
                                             (s.market_id,)) or {}).get("n", 0),
        })

    @routes.get("/api/market/{symbol}")
    async def market(req: web.Request) -> web.Response:
        sym = req.match_info["symbol"]
        if sym not in engine.store.state:
            return j({"error": "unknown symbol"}, 404)
        tf = req.query.get("tf", s.decision_tf)
        if tf not in TIMEFRAMES:
            tf = s.decision_tf
        st = engine.store[sym]
        bars = [b.as_dict() for b in st.bars[tf][-300:]]
        preview = engine.latest_state.get(sym)
        return j({
            "symbol": sym, "tf": tf, "bars": bars,
            "ticker": quote_display(st, time.time(), bool(engine.mcp and engine.mcp.connected and engine.store.ws_connected)),
            "testnet_ticker": st.testnet_ticker,
            "pct24h": next((r["pct24h"] for r in mt5_market_map(engine.store, time.time()) if r["symbol"] == sym), None),
            "source": "mt5", "volume_unit": "ticks",
            "book": {"available": False, "bids": [], "asks": [], "age_s": None},
            "flow": {"available": False, "5m": None, "15m": None, "60m": None},
            "liquidations": {"available": False, "15m": None, "60m": None, "recent": []},
            "oi_history": st.oi_history[-96:], "ls_ratio": st.ls_ratio[-48:], "funding_history": st.funding_history[-21:],
            "instrument": st.instrument, "state_preview": preview,
            "news": selected_news(engine.store,sym,now=time.time(),limit=20),
            "economic_calendar": engine.calendar_risk(sym),
        })

    @routes.get("/api/calendar")
    async def calendar(_: web.Request) -> web.Response:
        feed = getattr(engine,'calendar_feed',None)
        return j({"status": engine.calendar_status(), "refresh":feed.diagnostics() if feed else None,
                  "symbols": {symbol: engine.calendar_risk(symbol) for symbol in s.symbols}})

    @routes.get("/api/order-book/{symbol}")
    async def order_book(req: web.Request) -> web.Response:
        symbol = req.match_info["symbol"]
        if symbol not in s.symbols:
            return j({"error": "unknown symbol"}, 404)
        account = engine.store.context.get("broker_account", {})
        account_id = account.get("account_id")
        market_id = s.market_id
        book = unavailable_depth(symbol)
        if engine.mcp and engine.mcp.connected and account.get("mode") == "demo" and account_id:
            book = await depth.snapshot(symbol, account_id)
            if (s.market_id != market_id or not engine.mcp.connected or
                    engine.store.context.get("broker_account", {}).get("account_id") != account_id):
                book = unavailable_depth(symbol)
        return j({**book, "market_id": market_id, "broker": account.get("server")})

    @routes.get("/api/decisions")
    async def decisions(req: web.Request) -> web.Response:
        sym = req.query.get("symbol")
        limit = min(int(req.query.get("limit", 100)), 1000)
        where = "probe IS NULL AND model_provider=? AND market_id=?"
        params = [s.model_provider, s.market_id]
        requested = req.query.get("model_id")
        if not requested and not sym and req.query.get("scope") == "effective":
            # Match the routing before LIMIT; stale decisions from a prior route
            # must not crowd out the current version or appear as Gold signals.
            scope = [(name, s.model_for(name)) for name in s.symbols if s.model_for(name) != symbol_routing.GOLD_MODEL]
            if not scope:
                return j([])
            where += " AND (" + " OR ".join("(symbol=? AND model_id=?)" for _ in scope) + ")"
            params.extend(x for pair in scope for x in pair)
        else:
            where += " AND model_id=?"
            params.append(requested or (s.model_for(sym) if sym else s.model_id))
        if sym:
            where += " AND symbol=?"
            params.append(sym)
        rows = engine.db.query(f"SELECT id, ts, symbol, action, decision_json, latency_ms, error_kind, error_msg, issues_json, parsed_json, "
                               f"price, sl_bp, tp_bp, horizon_min, label_json, probe, qset_version, model_provider, model_id, market_id "
                               f"FROM decisions WHERE {where} ORDER BY id DESC LIMIT ?", params + [limit])
        return j([engine._decision_view(r) for r in rows])

    @routes.get("/api/decision/{id}")
    async def decision(req: web.Request) -> web.Response:
        r = engine.db.one("SELECT * FROM decisions WHERE id=?", (int(req.match_info["id"]),))
        if not r:
            return j({"error": "not found"}, 404)
        probes = engine.db.query("SELECT id, probe, parsed_json, error_kind FROM decisions WHERE probe_of=?", (r["id"],))
        r["probes"] = probes
        return j(r)

    @routes.get("/api/trades")
    async def trades(req: web.Request) -> web.Response:
        run = req.query.get("run")
        if run:
            return j(engine.db.query("SELECT * FROM trades WHERE run_id=? ORDER BY id DESC LIMIT 1000", (int(run),)))
        return j(engine.db.query("SELECT * FROM trades WHERE market_id=? ORDER BY id DESC LIMIT 1000", (s.market_id,)))

    def run_summary(m: dict[str, Any]) -> dict[str, Any]:
        t, e, mq, ops = m["trading"], m.get("edge") or {}, m.get("model_quality") or {}, m["ops"]
        return {
            "decisions": ops["requests"], "errors": ops["requests"] - ops["ok"], "labelled": m.get("labelled"),
            "latency_p50_ms": ops.get("latency_ms_p50"),
            "closed": t.get("closed", 0), "currency": t.get("currency"), "net_pnl": t.get("net_pnl_usdt"), "fees": t.get("fees_usdt"), "win_rate": t.get("win_rate"),
            "avg_r": t.get("avg_r"), "profit_factor": t.get("profit_factor"), "max_dd": t.get("max_drawdown_usdt"),
            "by_side": t.get("by_side"), "attempts": t.get("attempts_by_status"),
            "entry_slip_bp": ((t.get("execution") or {}).get("entry_slip_bp") or {}).get("mean"),
            "stop_slip_bp": ((t.get("execution") or {}).get("stop_exit_slip_bp") or {}).get("mean"),
            "strict_n": e.get("strict_signals_n"), "strict_r": e.get("strict_signals_mean_r"),
            "explore_n": e.get("exploration_signals_n"), "explore_r": e.get("exploration_signals_mean_r"),
            "skill_long": (mq.get("long_bracket") or {}).get("skill_vs_climatology"),
            "skill_short": (mq.get("short_bracket") or {}).get("skill_vs_climatology"),
            "vs_base_long": ((m.get("vs_base_rates") or {}).get("long_bracket") or {}).get("kairos_skill_vs_base"),
        }

    @routes.get("/api/runs")
    async def runs(_: web.Request) -> web.Response:
        out = []
        for r in engine.db.query("SELECT * FROM runs ORDER BY id"):
            m = await asyncio.to_thread(metrics_mod.compute, engine.db, run_id=r["id"])
            open_n = (engine.db.one("SELECT COUNT(*) n FROM trades WHERE run_id=? AND status IN ('open','opening')", (r["id"],)) or {}).get("n", 0)
            out.append({**r, "current": r["ended_ts"] is None, "open_trades": open_n, **run_summary(m)})
        m = await asyncio.to_thread(metrics_mod.compute, engine.db, market_id=s.market_id)
        overall = {"id": None, "name": "Overall", "started_ts": out[0]["started_ts"] if out else None, "ended_ts": None,
                   "open_trades": (engine.db.one("SELECT COUNT(*) n FROM trades WHERE status IN ('open','opening')") or {}).get("n", 0),
                   **run_summary(m)}
        return j({"runs": out, "overall": overall})

    @routes.post("/api/runs/start")
    async def run_start(req: web.Request) -> web.Response:
        body = await req.json()
        if engine.db.one("SELECT id FROM trades WHERE status IN ('open','opening') LIMIT 1"):
            return j({"error": "close the open bot trades first (KILL, or wait for their exits) so each run's P&L stays its own"}, 409)
        engine.run = runs_mod.start(engine.db, s, name=(body.get("name") or None), notes=body.get("notes"))
        engine.emit("event", engine.db.event("warn", "run", f"started {engine.run['name']}"))
        engine.emit("settings", {})
        return j(engine.run)

    @routes.get("/api/news")
    async def news(_: web.Request) -> web.Response:
        forecasts = engine.db.query("SELECT * FROM news ORDER BY ts DESC LIMIT 200")
        return j({**news_dashboard(engine.store,time.time()),"forecasts":forecasts})

    @routes.get("/api/events")
    async def events(_: web.Request) -> web.Response:
        return j(engine.db.query("SELECT * FROM events ORDER BY id DESC LIMIT 200"))

    def evaluation_filters(req: web.Request, *, validation_defaults: bool = False) -> tuple[dict, dict]:
        """One validated scope for metrics, downloads and their embedded validation."""
        def invalid(message: str):
            raise web.HTTPBadRequest(text=json.dumps({"error": message}), content_type="application/json")

        values = {}
        for key in ("run", "model", "model_id", "symbol", "tf", "qset", "hours"):
            if len(req.query.getall(key, [])) > 1:
                invalid(f"{key} must be specified only once")
            values[key] = req.query.get(key) or None
        run, historic = None, {}
        if values["run"]:
            try:
                run = int(values["run"])
            except ValueError:
                invalid("run must be a positive integer")
            record = engine.db.one("SELECT config_json FROM runs WHERE id=?", (run,)) if 0 < run <= 2**63 - 1 else None
            if not record:
                invalid("unknown run")
            historic = record.get("config_json") or {}
        hours = None
        if values["hours"]:
            try:
                hours = float(values["hours"])
            except ValueError:
                invalid("hours must be a finite positive number")
            if not math.isfinite(hours) or hours <= 0 or not math.isfinite(hours * 3600):
                invalid("hours must be a finite positive number")
        tf = values["tf"] or (s.decision_tf if validation_defaults and not run else None)
        if tf and tf not in TIMEFRAMES:
            invalid("unknown timeframe")
        # Historical identities/instruments remain selectable even when retired from live settings.
        for key, col, known in (
            ("symbol", "symbol", [*s.symbols, *(historic.get("symbols") or [])]),
            ("model", "model_provider", ("openrouter", "kairos", "jev", historic.get("model_provider"))),
            ("model_id", "model_id", [*s.public_view()["models"], historic.get("model_id")]),
            ("qset", "qset_version", ("perp-v1", "perp-v2", QUESTION_SET_VERSION, historic.get("qset"))),
        ):
            value = values[key]
            if value and (len(value) > 256 or
                          (value not in known and not engine.db.one(f"SELECT id FROM decisions WHERE {col}=? LIMIT 1", (value,)))):
                invalid(f"unknown {key}")
        qset = values["qset"]
        if qset and any(c in qset for c in ("%", "_", "\\")):
            invalid("qset must be a literal question-set version")
        provider, model_id = values["model"], values["model_id"]
        if not run and provider in (None, s.model_provider):
            provider = s.model_provider
            model_id = model_id or s.model_id
        since = time.time() - hours * 3600 if hours is not None else None
        if since is not None:
            try:
                datetime.fromtimestamp(since, timezone.utc)
            except (ValueError, OverflowError, OSError):
                invalid("hours is outside the supported date range")
        filters = {"run": run, "model": provider, "model_id": model_id, "symbol": values["symbol"],
                   "tf": tf, "qset": qset, "hours": hours, "since_ts": since,
                   "market_id": None if run else s.market_id}
        kwargs = {"run_id": run, "model": provider, "model_id": model_id, "symbol": values["symbol"],
                  "decision_tf": tf, "qset": qset, "since_ts": since, "market_id": filters["market_id"]}
        return kwargs, filters

    def calibration_view(provider: str | None, model_id: str | None, tf: str | None) -> dict:
        # Do not present the active model's weights as a historical model's calibration.
        if provider != s.model_provider or model_id != s.model_id or tf not in (None, s.decision_tf):
            return {"weights": {}, "fitted_at": None, "report": {}, "overrides": {}}
        return {"weights": engine.calibrator.weights_view(), "fitted_at": engine.calibrator.fitted_at,
                "report": engine.calibrator.report, "overrides": engine.calibrator.overrides}

    @routes.get("/api/metrics")
    async def metrics(req: web.Request) -> web.Response:
        kwargs, filters = evaluation_filters(req)
        m = await asyncio.to_thread(metrics_mod.compute, engine.db, **kwargs)
        m["filters"] = filters
        m["calibration_weights"] = calibration_view(filters["model"], filters["model_id"], filters["tf"])
        m["observations"] = report_mod.observations(m)
        return j(m)

    @routes.get("/api/validation")
    async def validation(req: web.Request) -> web.Response:
        """Per-symbol skill with intervals, time-of-day / session / regime / event splits, drift,
        walk-forward, edge vs cost and execution quality (independent windows only)."""
        kwargs, filters = evaluation_filters(req, validation_defaults=True)
        v = await asyncio.to_thread(validation_mod.compute, engine.db, **kwargs)
        v["filters"] = filters
        v["live_cost_model"] = engine.costs.outcome_costs()
        v["calibration"] = calibration_view(filters["model"], filters["model_id"], filters["tf"])
        return j(v)

    @routes.get("/api/strategy")
    async def strategy_get(_: web.Request) -> web.Response:
        return j({"strategy": s.strategy_view(), "choices": s.STRATEGY_CHOICES, "costs": engine.costs.outcome_costs()})

    @routes.post("/api/strategy")
    async def strategy_set(req: web.Request) -> web.Response:
        """Change strategy settings (only while flat; starts a new run)."""
        body = await req.json()
        try:
            return j(await engine.set_strategy(body if isinstance(body, dict) else {}))
        except ValueError as exc:
            return j({"error": str(exc)}, 409)

    @routes.get("/api/report")
    async def report(req: web.Request) -> web.Response:
        kwargs, filters = evaluation_filters(req)
        run, model_id = filters["run"], filters["model_id"]
        m = await asyncio.to_thread(metrics_mod.compute, engine.db, **kwargs)
        m["filters"] = filters
        m["validation"] = await asyncio.to_thread(validation_mod.compute, engine.db, **kwargs)
        m["validation"]["filters"] = filters
        view = s.public_view()
        if run:
            historic = engine.db.one("SELECT config_json FROM runs WHERE id=?", (run,))
            cfg = (historic or {}).get("config_json") or {}
            # Do not borrow the live account's instrument, timeframe or venue for an old run.
            view = {**cfg, "symbols": cfg.get("symbols", ["unknown historical instruments"]),
                    "decision_tf_minutes": int(cfg["decision_tf"]) if str(cfg.get("decision_tf", "")).isdigit() else None,
                    "horizon_minutes": cfg.get("horizon_minutes"),
                    "model_id": cfg.get("model_id") or cfg.get("model_provider") or "unknown historical model"}
            view["model_label"] = view["model_id"]
        elif model_id:
            view["model_id"] = view["model_label"] = model_id
        md = report_mod.render(m, view)
        return web.Response(text=md, content_type="text/markdown",
                            headers={"Content-Disposition": 'attachment; filename="model_report.md"'})

    # ---------------------------------------------------------------- controls
    def supervisor_view() -> dict:
        observer = engine.supervisor
        client = observer.client
        view = observer.view()
        return {**view, "positions": [] if stops_in_progress else view["positions"],
                "configured": bool(client and client.configured),
                "models": [asdict(m) for m in client.catalogue] if client else []}

    @routes.get("/api/supervisor")
    async def supervisor_status(_: web.Request) -> web.Response:
        return j(supervisor_view())

    @routes.post("/api/supervisor/settings")
    async def supervisor_settings(req: web.Request) -> web.Response:
        try:
            body = await req.json()
        except ValueError:
            return j({"error": "Invalid supervisor settings"}, 400)
        if (not isinstance(body, dict) or set(body) != {"enabled", "model_id"}
                or type(body["enabled"]) is not bool
                or (body["model_id"] is not None and not isinstance(body["model_id"], str))):
            return j({"error": "Invalid supervisor settings"}, 400)
        observer = engine.supervisor
        client = observer.client
        selected = body["model_id"]
        supported = {m.id for m in client.catalogue} if client else set()
        if selected is not None and selected not in supported:
            return j({"error": "Unknown supervisor model"}, 400)
        if body["enabled"] and not (selected and client and client.configured):
            return j({"error": "Select an available supervisor model and configure the OpenRouter key"}, 409)
        try:
            save_env({"CTB_SUPERVISOR_ENABLED": "1" if body["enabled"] else "0",
                      "CTB_SUPERVISOR_MODEL": selected or ""})
        except OSError:
            return j({"error": "Could not save supervisor settings"}, 503)
        s.supervisor_enabled, s.supervisor_model_id = body["enabled"], selected
        observer.configure(SupervisorConfig(body["enabled"], selected))
        return j(supervisor_view())

    @routes.get("/api/supervisor/history")
    async def supervisor_history(req: web.Request) -> web.Response:
        def positive_id(name: str) -> int:
            (value,) = req.query.getall(name, [])
            if not (value.isascii() and value.isdecimal() and 1 <= len(value) <= 19
                    and 0 < int(value) <= 2**63-1):
                raise ValueError
            return int(value)
        try:
            trade_id = positive_id("trade_id")
            before = positive_id("before_id") if "before_id" in req.query else None
        except ValueError:
            return j({"error": "Invalid supervisor history cursor"}, 400)
        observer = engine.supervisor
        market = observer.scope(observer.clock())
        if stops_in_progress or not market or not engine.db.one("SELECT id FROM trades WHERE id=? AND market_id=? AND venue='mt5' "
                                          "AND broker_ticket IS NOT NULL AND broker_position_id IS NOT NULL",
                                          (trade_id, market)):
            return j({"error": "Trade unavailable for this account"}, 404)
        rows = observer.journal.history(market, trade_id, before_id=before, limit=26)
        return j({"items": rows[:25], "next_before_id": rows[24]["id"] if len(rows) > 25 else None})

    @routes.post("/api/trading")
    async def trading(req: web.Request) -> web.Response:
        body = await req.json()
        if not isinstance(body, dict) or not isinstance(body.get("enabled"), bool):
            return j({"error": "enabled must be a boolean"}, 400)
        enabled = body["enabled"]
        if enabled and engine.model_recovery:
            return j({"error": "historical trades are in management-only recovery; new trading is disabled"}, 409)
        if enabled and not engine.executor:
            return j({"error": "MT5 MCP is unavailable"}, 409)
        if enabled:
            await engine.executor.sync()
            if blocker := engine.executor.execution_blocker():
                return j({"error": blocker}, 409)
            if s.kill_file.exists():
                return j({"error": "kill file is present"}, 409)
        s.trading_enabled = enabled
        exunu_unresolved = []
        if not enabled:
            if exunu is not None:
                exunu_unresolved = await exunu.cancel_pending("Auto-trade OFF")
            await engine.gold_cancel_pending()  # turning Auto-trade off stops new Gold exposure
        engine.emit("event", engine.db.event("warn", "trading_toggled", f"{s.venue} trading {'ENABLED' if enabled else 'disabled'} from dashboard"))
        return j({"trading_enabled": s.trading_enabled, **({"exunu_unresolved": exunu_unresolved} if exunu_unresolved else {})})

    @routes.post("/api/close")
    async def close(req: web.Request) -> web.Response:
        body = await req.json()
        if not engine.executor:
            return j({"error": "no executor"}, 400)
        ok = await engine.executor.close(str(body.get("symbol", "")), "manual")
        return j({"closed": ok})

    @routes.post("/api/kill")
    async def kill(_: web.Request) -> web.Response:
        nonlocal stops_in_progress
        stops_in_progress += 1
        engine.emit("stop_all", {"pending": True})
        try:
            result = await engine.executor.kill("dashboard kill switch") if engine.executor else {"ok": False, "unresolved": ["MT5 unavailable"]}
            exunu_unresolved = await exunu.cancel_pending("KILL", force=True) if exunu is not None else []
            gold = await engine.gold_kill()
            s.trading_enabled = False
            return j({"killed": True, "result": result, "scraper_gold": gold,
                      **({"exunu_unresolved": exunu_unresolved} if exunu_unresolved else {})})
        finally:
            stops_in_progress -= 1
            engine.emit("stop_all", {"pending": bool(stops_in_progress)})

    @routes.post("/api/decide")
    async def decide_now(req: web.Request) -> web.Response:
        body = await req.json()
        if engine.model_recovery:
            return j({"error": "historical trades are in management-only recovery; new decisions are disabled"}, 409)
        sym = str(body.get("symbol", ""))
        if sym not in engine.store.state:
            return j({"error": "unknown symbol"}, 404)
        model_client = engine.decision_client(sym)
        if model_client is not None and not model_client.configured:
            return j({"error": f"{model_client.spec.key_env} is not set"}, 400)
        row = await engine.decide(sym, force_probe=bool(body.get("probe")), execute=False)
        if model_client is None:
            return j({"skipped": True, **symbol_routing.gold_status()})
        return j(engine._decision_view(row) if row else {"skipped": True})

    @routes.post("/api/decision-tf")
    async def decision_tf(req: web.Request) -> web.Response:
        """Switch the trading timeframe live: cadence, horizon and stop sizing change together."""
        body = await req.json()
        tf = str(body.get("tf", ""))
        if tf not in TF_PROFILES:
            return j({"error": f"timeframe must be one of {sorted(TF_PROFILES, key=int)} (minutes)"}, 400)
        old = s.decision_tf
        try:
            updates = engine.change_decision_tf(tf)
        except ValueError as exc:
            return j({"error": str(exc)}, 409)
        need = s.required_rph(tf, engine.probe_rate)
        if body.get("raise_budget") and need > s.kairos_max_requests_per_hour:
            s.kairos_max_requests_per_hour = need
            engine.budget.per_hour = need
            updates["CTB_KAIROS_MAX_RPH"] = str(need)
        save_env(updates)
        p = TF_PROFILES[tf]
        msg = (f"trading timeframe {TF_PROFILES[old]['label'] if old in TF_PROFILES else old} -> {p['label']}: "
               f"horizon {p['horizon_bars'] * int(tf)} min, stop from {p['atr_tf']}m ATR, needs ~{need} req/h "
               f"(budget {s.kairos_max_requests_per_hour}). Open positions keep their original time-stop.")
        engine.emit("event", engine.db.event("warn", "decision_tf", msg))
        engine.emit("settings", {"decision_tf": tf})
        return j(s.public_view())

    @routes.post("/api/settings")
    async def settings(req: web.Request) -> web.Response:
        body = await req.json()
        allowed = {"min_edge_r": float, "min_setup_quality": float, "risk_per_trade_pct": float, "allow_short": bool, "max_positions": int,
                   "exploration_mode": bool, "explore_min_lean_r": float, "explore_risk_pct": float}
        if "max_positions" in body:
            try:
                n = int(body["max_positions"])
            except (TypeError, ValueError):
                return j({"error": "max_positions must be a whole number"}, 400)
            if not 1 <= n <= 50:
                return j({"error": "max_positions must be between 1 and 50"}, 400)
            body["max_positions"] = n
        try:  # same bounds as the CONFIG dialog
            parse_config(s, {k: body[k] for k in allowed if k in body and k != "exploration_mode"})
        except ValueError as exc:
            return j({"error": str(exc)}, 400)
        for k, typ in allowed.items():
            if k in body:
                setattr(s, k, typ(body[k]))
        # everything changed here survives restarts (open positions untouched)
        save_env({**config_env({k: getattr(s, k) for k in allowed if k in body and k != "exploration_mode"}),
                  **({"CTB_EXPLORATION": "1" if s.exploration_mode else "0"} if "exploration_mode" in body else {})})
        if "probe_rate" in body:
            engine.probe_rate = max(0.0, min(float(body["probe_rate"]), 0.5))
        engine.emit("event", engine.db.event("info", "settings", f"settings updated: { {k: body[k] for k in body if k in allowed or k == 'probe_rate'} }"))
        return j(s.public_view())

    # ---------------------------------------------------------------- every other setting (CONFIG dialog)
    def restart(resume: bool) -> None:
        overrides = {"CTB_TRADING_ENABLED": "0", "CTB_RESUME_TRADING": "0"}

        def reexec() -> None:
            if SUPERVISED:
                # the desktop app owns this process: stop cleanly and let it start us again (execve is
                # not a real exec on Windows, and the app must keep tracking the backend's PID)
                RESTART_ENV.write_text(json.dumps(overrides), encoding="utf-8")
                os.chmod(RESTART_ENV, 0o600)
                _request_exit(RESTART_EXIT_CODE)
                return
            env = {**os.environ, **{k: v for k, v in overrides.items() if v}}
            argv = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, "-m", "ctb.server"]
            os.execve(sys.executable, argv, env)
        asyncio.get_running_loop().call_later(1.0, reexec)

    @routes.get("/api/config")
    async def config_get(_: web.Request) -> web.Response:
        return j(config_view(s))

    @routes.post("/api/config")
    async def config_set(req: web.Request) -> web.Response:
        """Validate, apply and save settings. Most apply at once (new entries and the next decision use
        them); a venue switch needs that venue's keys, no open bot trades, and restarts the service."""
        body = await req.json()
        if isinstance(body, dict) and "venue" in body:
            return j({"error": "MT5 is the only venue; terminal account changes require a backend restart"}, 400)
        try:
            ch = parse_config(s, body if isinstance(body, dict) else {})
        except ValueError as exc:
            return j({"error": str(exc)}, 400)
        if not ch:
            return j({**config_view(s), "unchanged": True})
        for k, v in ch.items():
            setattr(s, k, v)
        save_env(config_env(ch))
        # live objects that copied a setting at start-up
        if "kairos_max_requests_per_hour" in ch:
            engine.budget.per_hour = ch["kairos_max_requests_per_hour"]
        if "kairos_news_max_per_hour" in ch:
            engine.news_budget.per_hour = ch["kairos_news_max_per_hour"]
        if "kairos_concurrency" in ch:
            engine.kairos_sem = asyncio.Semaphore(ch["kairos_concurrency"])
        if "max_leverage" in ch and engine.executor:
            engine.executor._lev_set.clear()  # re-set on each symbol's next entry
        if "cost_realism" in ch:
            engine.costs.refresh(force=True)
        engine.emit("event", engine.db.event("warn" if "venue" in ch else "info", "settings",
                                             f"settings updated from CONFIG: {ch}" + ("; restarting on the new venue (auto-trade off)" if "venue" in ch else "")))
        if "venue" in ch:
            s.trading_enabled = False  # a different account starts observe-only
            os.environ["CTB_TRADING_ENABLED"] = "0"
            restart(resume=False)
            return j({**config_view(s), "restarting": True})
        return j(config_view(s))

    # ---------------------------------------------------------------- terminal panels
    @routes.get("/api/monitor")
    async def monitor(_: web.Request) -> web.Response:
        """Everything the always-on panels need, in one poll."""
        rows = []
        now = time.time()
        universe = mt5_market_map(engine.store, now)
        changes = {r["symbol"]: r["pct24h"] for r in universe}
        latest = {(r["symbol"], r["model_id"]): r for r in engine.db.query(
            "SELECT d.symbol, d.model_id, d.ts, d.action, d.error_kind, d.decision_json FROM decisions d "
            "JOIN (SELECT symbol, model_id, MAX(id) mid FROM decisions WHERE probe IS NULL AND market_id=? "
            "AND model_provider=? GROUP BY symbol, model_id) m ON d.id = m.mid", (s.market_id, s.model_provider))}
        for sym in s.symbols:
            st = engine.store[sym]
            t = quote_display(st, now, bool(engine.mcp and engine.mcp.connected and engine.store.ws_connected))
            c15 = st.closes("15")[-96:]  # 24h of 15m closes
            last = t.get("lastPrice")
            tn = st.testnet_ticker.get("lastPrice")
            d = latest.get((sym, s.model_for(sym)))
            rows.append({
                "symbol": sym, "last": last, "mark": t.get("markPrice"), "index": t.get("indexPrice"),
                "bid": t.get("bid1Price"), "ask": t.get("ask1Price"),
                "pct24h": changes.get(sym),
                "high24h": t.get("highPrice24h"), "low24h": t.get("lowPrice24h"),
                "turnover24h": float(t["turnover24h"]) if t.get("turnover24h") else None,
                "oi_value": float(t["openInterestValue"]) if t.get("openInterestValue") else None,
                "funding": float(t["fundingRate"]) if t.get("fundingRate") else None,
                "next_funding_ms": int(t["nextFundingTime"]) if t.get("nextFundingTime") else None,
                "testnet_last": tn,
                "divergence_bp": round(10000 * (float(tn) / float(last) - 1), 1) if tn and last else None,
                "spark": c15, "age_s": round(time.time() - st.last_update, 1) if st.last_update else None,
                "quote_stale": t.get("quote_stale", True), "quote_age_s": t.get("quote_age_s"),
                "quote_time_s": t.get("quote_time_s"), "feed_connected": t.get("feed_connected"),
                "smcAlert": smc.alert(sym) if smc is not None and not t["quote_stale"] else None,
                "decision": {"ts": d["ts"], "action": d["action"], "error": d["error_kind"],
                             "ev_long": (d["decision_json"] or {}).get("ev_long_r"), "ev_short": (d["decision_json"] or {}).get("ev_short_r")} if d else None,
            })
        ctx = engine.store.context
        monitor_news=news_dashboard(engine.store,now)
        return j({"rows": rows, "tape": [], "activity": mt5_quote_activity(engine.store, now),
                  "universe": universe, "universe_ts": now,
                  "news": [h for h in monitor_news['headlines'] if monitor_news['mode']=='legacy' or h['symbols']][:40],
                  "news_mode":monitor_news['mode'],"news_health":monitor_news.get('health',{}),
                  "macro": ctx.get("macro", {}), "fear_greed": ctx.get("fear_greed"), "server_ts": now})

    @routes.get("/api/perf")
    async def perf(req: web.Request) -> web.Response:
        """24h relative performance: % change of each symbol's 5m closes from the first common bar."""
        out = {}
        for sym in s.symbols:
            bars = engine.store[sym].closed_bars("5")[-288:]
            if bars:
                points = {b.t // 1000: b.c for b in bars if isinstance(b.c, (int, float)) and math.isfinite(b.c) and b.c > 0}
                if points:
                    out[sym] = points
        if not out:
            return j({})
        start = max(min(v) for v in out.values())
        out = {sym: pts for sym, pts in out.items() if max(pts) >= start}
        common = sorted(set.intersection(*(set(pts) for pts in out.values())))
        if not common:
            return j({})
        res = {}
        for sym, pts in out.items():
            base = pts[common[0]]
            returns = [[t, round(100 * (pts[t] / base - 1), 4)] for t in common]
            if all(math.isfinite(c) for _, c in returns):
                res[sym] = returns
        return j(res)

    # ---------------------------------------------------------------- keys
    @routes.get("/api/keys")
    async def keys_status(_: web.Request) -> web.Response:
        return j({
            "storage": "project" if HOME == ROOT else "app",  # where .env lives (no path: the browser needs no more)
            "openrouter": {**key_hint(s.model_spec.api_key), "model_id": s.model_id},
            "active_model": s.model_id,
            "mt5": mt5_status(),
        })

    @routes.post("/api/keys/bybit")
    async def keys_bybit(req: web.Request) -> web.Response:
        return j({"error": "Bybit was removed; connect the existing MT5 demo terminal"}, 410)

    @routes.post("/api/keys/openrouter")
    async def keys_openrouter(req: web.Request) -> web.Response:
        body = await req.json()
        if not isinstance(body, dict) or not isinstance(body.get("api_key"), str):
            return j({"error": "API key must be a string"}, 400)
        key = body["api_key"].strip()
        if not key:
            return j({"error": "API key is required"}, 400)
        try:
            return j(await engine.set_model_key("openrouter", key))
        except ValueError as exc:
            return j({"error": str(exc)}, 400)

    @routes.post("/api/keys/openrouter/test")
    async def keys_openrouter_test(_: web.Request) -> web.Response:
        return j(await engine.test_model())

    @routes.post("/api/model")
    async def set_model(req: web.Request) -> web.Response:
        """Switch the classification model (only while flat; starts a new run)."""
        body = await req.json()
        if not isinstance(body, dict) or not isinstance(body.get("model_id"), str):
            return j({"error": "model_id must be a supported OpenRouter model ID"}, 400)
        try:
            return j(await engine.set_model(body["model_id"].strip()))
        except ValueError as exc:
            return j({"error": str(exc)}, 409)

    @routes.get("/stream")
    async def stream(req: web.Request) -> web.StreamResponse:
        resp = web.StreamResponse(headers={"Content-Type": "text/event-stream", "Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
        await resp.prepare(req)
        q: asyncio.Queue = asyncio.Queue()
        engine.subscribers.add(q)
        try:
            while True:
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=15)
                    await resp.write(f"data: {msg}\n\n".encode())
                except asyncio.TimeoutError:
                    await resp.write(b": ping\n\n")
        except (ConnectionResetError, asyncio.CancelledError):
            pass
        finally:
            engine.subscribers.discard(q)
        return resp

    @routes.get("/api/market-map")
    async def market_map(req: web.Request) -> web.Response:
        """MT5 watchlist moves, in watchlist order; n=0 returns the full list."""
        try:
            n = max(0, min(int(req.query.get("n", "200")), 2000))
        except ValueError:
            n = 200
        now = time.time()
        uni = mt5_market_map(engine.store, now)
        return j({"universe": uni[:n] if n else uni, "total": len(uni), "ts": now})

    # ---------------------------------------------------------------- symbol universe
    @routes.get("/api/universe")
    async def universe(_: web.Request) -> web.Response:
        try:
            cands = await universe_mod.candidates(engine.mcp, s.symbols)
        except Exception as exc:
            return j({"error": str(exc)}, 503)
        per_sym = (60 / s.decision_tf_minutes) * ((2 if s.symmetrize else 1) + 3 * engine.probe_rate)
        return j({"selected": s.symbols, "candidates": cands, "max_symbols": universe_mod.MAX_SYMBOLS,
                  "budget_per_hour": s.kairos_max_requests_per_hour, "rph_per_symbol": round(per_sym, 2),
                  "decision_tf": s.decision_tf, "thin_depth_usd": s.max_notional_usdt,
                  "max_entry_slip_bp": s.max_entry_slip_bp,
                  "default_model_id": s.model_id, "model_options": symbol_routing.catalogue(),
                  "model_overrides": {sym: model for sym, model in s.symbol_models.items() if sym in s.symbols},
                  "gold_status": symbol_routing.gold_status()})

    @routes.post("/api/symbol-models")
    async def set_symbol_models(req: web.Request) -> web.Response:
        body = await req.json()
        if not isinstance(body, dict) or not isinstance(body.get("models"), dict):
            return j({"error": "models must map watched symbols to model IDs or null"}, 400)
        try:
            overrides = await engine.set_symbol_models(body["models"])
        except SymbolModelConflict as exc:
            return j({"error": str(exc)}, 409)
        except ValueError as exc:
            return j({"error": str(exc)}, 400)
        return j({"ok": True, "model_overrides": overrides})

    @routes.post("/api/symbols")
    async def set_symbols(req: web.Request) -> web.Response:
        """Change the traded universe. Saved to .env, then the service restarts itself (~15 s) so
        every feed, stream, store and instrument filter is rebuilt for the new list."""
        body = await req.json()
        if not isinstance(body, dict) or not isinstance(body.get("symbols"), list) or not all(isinstance(x, str) for x in body["symbols"]):
            return j({"error": "symbols must be an array of exact broker names"}, 400)
        syms = [x.strip() for x in body["symbols"]]
        try:
            errs = await universe_mod.validate(engine.mcp, syms)
        except Exception as exc:
            return j({"error": str(exc)}, 503)
        if errs:
            return j({"error": "; ".join(errs)}, 400)
        open_syms = {r["symbol"] for r in engine.db.query("SELECT symbol FROM trades WHERE status IN ('open','opening')")}
        if dropped := sorted(open_syms - set(syms)):
            return j({"error": f"{', '.join(dropped)} still has an open bot trade; close it (or wait for its exit) before removing it"}, 409)
        minutes = s.decision_tf_minutes
        overrides = {sym: model for sym, model in s.symbol_models.items() if sym in syms}
        request_symbols = sum(overrides.get(sym) != symbol_routing.GOLD_MODEL for sym in syms)
        need = int(round(request_symbols * (60 / minutes) * ((2 if s.symmetrize else 1) + 3 * engine.probe_rate)))
        updates = {"CTB_MT5_SYMBOLS": ",".join(syms)}
        if overrides != s.symbol_models:
            updates[symbol_routing.ENV_KEY] = symbol_routing.encode(overrides)
        if need > s.kairos_max_requests_per_hour:
            if not body.get("raise_budget"):
                return j({"error": f"{len(syms)} symbols on {minutes}m bars need ~{need} Kairos requests/hour; the cap is "
                                   f"{s.kairos_max_requests_per_hour}. Remove symbols, use a slower trading timeframe, or raise the cap.",
                          "need": need}, 409)
            updates["CTB_KAIROS_MAX_RPH"] = str(need)
        save_env(updates)
        engine.symbol_routes_frozen = True
        s.trading_enabled = False
        engine.emit("event", engine.db.event("warn", "symbols", f"universe set to {len(syms)} symbols ({', '.join(syms)}); "
                                             f"~{need} model req/h; restarting with auto-trade off"))
        restart(False)
        return j({"ok": True, "symbols": syms, "need_rph": need, "restarting": True})

    @routes.get("/ws")
    async def ws_endpoint(req: web.Request) -> web.WebSocketResponse:
        """One socket per tab. Pushes engine events as they happen, plus market ticks, the order
        book and the forming candle for the symbol the client is watching, every PUSH_MS (only
        what changed). Replaces polling, so the UI updates within ~100 ms of Bybit."""
        origin = req.headers.get("Origin")
        if origin and not _allowed_origin(origin, req.host):
            raise web.HTTPForbidden(text="cross-origin websocket refused")
        ws = web.WebSocketResponse(heartbeat=20, compress=True)
        await ws.prepare(req)
        open_sockets.add(ws)
        q: asyncio.Queue = asyncio.Queue()
        q.put_nowait(json.dumps({"kind": "stop_all", "data": {"pending": bool(stops_in_progress)}}))
        engine.subscribers.add(q)
        watch = {"symbol": s.symbols[0], "tf": "5"}

        async def reader() -> None:
            async for msg in ws:
                if msg.type == web.WSMsgType.TEXT:
                    try:
                        m = json.loads(msg.data)
                    except ValueError:
                        continue
                    if m.get("op") == "watch":
                        if m.get("symbol") in s.symbols:
                            watch["symbol"] = m["symbol"]
                        if m.get("tf") in TIMEFRAMES:
                            watch["tf"] = m["tf"]

        async def forward_events() -> None:
            while True:
                await ws.send_str(await q.get())

        async def market() -> None:
            last_sent: dict[str, Any] = {}
            while True:
                await asyncio.sleep(PUSH_MS / 1000)
                ticks = {}
                for sym in s.symbols:
                    st = engine.store[sym]
                    t, tn = st.ticker, st.testnet_ticker
                    row = (t.get("lastPrice"), t.get("markPrice"), t.get("bid1Price"), t.get("ask1Price"), tn.get("lastPrice"))
                    if last_sent.get(sym) != row:
                        last_sent[sym] = row
                        ticks[sym] = {"last": row[0], "mark": row[1], "bid": row[2], "ask": row[3], "testnet_last": row[4],
                                      "pct24h": 100 * float(t["price24hPcnt"]) if t.get("price24hPcnt") else None}
                st = engine.store[watch["symbol"]]
                book = (st.bids[:15], st.asks[:15])
                bars = st.bars.get(watch["tf"]) or []
                bar = bars[-1].as_dict() if bars else None
                out: dict[str, Any] = {}
                if ticks:
                    out["ticks"] = ticks
                if last_sent.get("_book") != (watch["symbol"], book):
                    last_sent["_book"] = (watch["symbol"], book)
                    out["book"] = {"symbol": watch["symbol"], "bids": book[0], "asks": book[1]}
                if bar and last_sent.get("_bar") != (watch["symbol"], watch["tf"], bar):
                    last_sent["_bar"] = (watch["symbol"], watch["tf"], bar)
                    out["bar"] = {"symbol": watch["symbol"], "tf": watch["tf"], **bar}
                if out:
                    out["ts"] = time.time()
                    await ws.send_str(json.dumps({"kind": "market", "data": out}, default=str))

        tasks = [asyncio.create_task(forward_events()), asyncio.create_task(market())]
        try:
            await reader()
        except (ConnectionResetError, asyncio.CancelledError):
            pass
        finally:
            for t in tasks:
                t.cancel()
            engine.subscribers.discard(q)
            open_sockets.discard(ws)
        return ws

    # The UI is the Next.js static export (web-next/out), served on the same origin as the API.
    # Files are resolved per request, so a fresh `npm run build` is picked up without a restart.
    def export_file(rel: str) -> Path:
        f = (NEXT_OUT / rel).resolve()
        if NEXT_OUT.resolve() not in f.parents or not f.is_file():
            raise web.HTTPNotFound()
        return f

    async def next_asset(req: web.Request) -> web.FileResponse:
        return web.FileResponse(export_file("_next/" + req.match_info["tail"]),
                                headers={"Cache-Control": "public, max-age=31536000, immutable"})  # hashed names

    async def root_asset(req: web.Request) -> web.FileResponse:
        """Icons and small files the export writes at its root (favicon.ico, icon.svg, ...)."""
        return web.FileResponse(export_file(req.match_info["name"]))

    register_research_dashboard(routes, s.db_path.parent)
    app.add_routes(routes)
    app.router.add_get("/_next/{tail:.+}", next_asset)
    app.router.add_get(r"/{name:[A-Za-z0-9_.-]+\.(?:ico|svg|png|webmanifest|txt)}", root_asset)

    async def on_startup(_: web.Application) -> None:
        global _loop
        nonlocal backtests, smc, smc_http, exunu, exunu_task, xasset, xasset_startup_failed
        _loop = asyncio.get_running_loop()
        await engine.start()
        if s.venue == "mt5":
            import aiohttp
            import sqlite3
            from .http_tls import tls_context
            backtest_http = aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=tls_context()))
            try:
                import os
                from .smc.journal import SmcJournal
                from .smc.narrate import SmcNarrator
                from .smc.service import SmcService
                smc_http = aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=tls_context()))
                smc = SmcService(engine.store, SmcJournal(s.db_path.resolve().parent / "smc.db"),
                                 SmcNarrator(smc_http, lambda: os.environ.get("OPENROUTER_API_KEY", "").strip()),
                                 commission_bp=lambda: s.mt5_commission_bp)
                feed = getattr(engine, "feed", None)
                if feed is not None and hasattr(feed, "on_m15_close"):
                    feed.on_m15_close.append(smc.on_bar_close)
                    async def update_smc_higher_tf(symbol, tf, close_ms):
                        if tf != "15":
                            await smc.on_bar_close(symbol, tf, close_ms)
                    feed.on_bar_close.append(update_smc_higher_tf)
                smc.start_ticker()
            except Exception:
                logging.getLogger(__name__).exception("SMC service disabled")
                smc = None
                if smc_http is not None:
                    await smc_http.close()
                    smc_http = None
            if smc is not None and engine.executor and engine.mcp and {
                    "place_exunu_pending", "exunu_order_state"} <= engine.mcp.tools:
                from .smc.execution import ExunuExecutor

                def exunu_market():
                    account = engine.executor.account
                    if (s.trading_enabled and engine.mcp.connected and account.get("mode") == "demo"
                            and s.market_id.startswith("mt5:")):
                        return s.market_id
                    return None

                def exunu_event(symbol, status, reason, ticket):
                    detail = f"EXUNU SMC {status}" + (f" #{ticket}" if ticket else "")
                    if reason:
                        detail += f": {reason}"
                    level = "warn" if status in {"uncertain", "blocked", "not_submitted"} else "info"
                    engine.emit("event", engine.db.event(level, "exunu_order", detail[:500], symbol))

                def exunu_submitted(intent, ticket):
                    engine.emit("exunu_order_submitted", {
                        "action": "exunu_order_submitted", "market_id": intent.market_id,
                        "broker_ticket": ticket, "symbol": intent.symbol, "confirmed_ts": time.time(),
                    })

                try:
                    exunu = ExunuExecutor(
                        engine.executor, smc.journal, s, current=smc.current_intent,
                        halted=lambda: engine.model_recovery or engine.symbol_routes_frozen, notify=exunu_event,
                        on_submitted=exunu_submitted)
                    await exunu.reconcile()
                    smc.trade_market, smc.on_trade_intent = exunu_market, exunu.submit
                    engine.mcp.entry_blocker = exunu.legacy_blocker
                    exunu_task = asyncio.create_task(exunu.run(), name="exunu-reconcile")
                except Exception:
                    logging.getLogger(__name__).exception("EXUNU order path disabled")
                    exunu = None
            try:
                backtests = open_backtests(s, backtest_http, live_busy=lambda: bool(engine.inflight))
            except (OSError, ValueError, RuntimeError, sqlite3.Error):
                await backtest_http.close()
                logging.getLogger(__name__).exception("Backtest service disabled")
            else:
                backtests.http = backtest_http
            try:
                xasset = CrossAssetRuntime.open(s)
            except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
                xasset_startup_failed = True
                log.warning("XASSET configuration unavailable (%s)", type(exc).__name__)
            else:
                if xasset is not None:
                    xasset.start()

    async def on_cleanup(_: web.Application) -> None:
        try:
            if xasset is not None:
                await xasset.close()
        finally:
            try:
                try:
                    if exunu_task is not None:
                        exunu_task.cancel()
                        await asyncio.gather(exunu_task, return_exceptions=True)
                        engine.mcp.entry_blocker = None
                    if smc is not None:
                        await smc.close()
                    if smc_http is not None:
                        await smc_http.close()
                except Exception:
                    logging.getLogger(__name__).exception("SMC shutdown failed")
                try:
                    if backtests:
                        try:
                            await backtests.close()
                        finally:
                            await backtests.http.close()
                finally:
                    await depth.close()
            finally:
                await engine.stop()

    async def on_shutdown(_: web.Application) -> None:
        # close live sockets so a stop (restart, quit) does not wait out the shutdown timeout
        await asyncio.gather(*(ws.close(code=1001, message=b"server shutdown") for ws in list(open_sockets)),
                             return_exceptions=True)

    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)
    app.on_cleanup.append(on_cleanup)
    return app


# ---------------------------------------------------------------- desktop-app supervision
# CTB_SUPERVISED=1: started by the desktop app. A restart exits with RESTART_EXIT_CODE (the app starts
# us again) and stdin is a lifeline: when the app goes away, for any reason, the pipe closes and we shut down.
SUPERVISED = os.environ.get("CTB_SUPERVISED") == "1"
RESTART_EXIT_CODE = 75
RESTART_ENV = HOME / ".restart-env.json"  # read back by ctb.config at import
_loop: asyncio.AbstractEventLoop | None = None
_exit_code = 0


def _request_exit(code: int = 0) -> None:
    """Graceful stop from any thread: run_app catches GracefulExit and runs the cleanup hooks."""
    global _exit_code
    _exit_code = code

    def _raise() -> None:
        raise web.GracefulExit()
    if _loop is not None:
        _loop.call_soon_threadsafe(_raise)
    else:
        os._exit(code)


def _stdin_lifeline() -> None:
    import threading

    def watch() -> None:
        try:
            fd = sys.stdin.fileno()  # raw reads: a thread blocked in the buffered reader aborts interpreter exit
            while os.read(fd, 4096):
                pass
        except Exception:
            pass
        log.info("desktop app gone (stdin closed); shutting down")
        _request_exit(0)
        time.sleep(15)  # cleanup hung: do not linger as an orphan
        os._exit(0)
    threading.Thread(target=watch, name="lifeline", daemon=True).start()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if SUPERVISED:
        if sys.stdin is not None:
            _stdin_lifeline()
    s = load_settings()
    os.environ.pop("CTB_RESUME_TRADING", None)
    engine = Engine(s)
    print(f"Calibrain Harness: http://{s.host}:{s.port}  (venue: {s.venue_spec.label}{' + cost realism' if s.shadow_costs else ''}, "
          f"model {s.model_spec.label} ({s.model_spec.model}) key {'set' if s.model_spec.api_key else 'NOT set'}, "
          f"trading {'ON' if s.trading_enabled else 'observe-only'})")
    # supervised: open /ws sockets would otherwise hold a graceful stop for aiohttp's 60 s default, and the
    # per-request access log only bloats the app's log file
    extra = {"shutdown_timeout": 3, "access_log": None} if SUPERVISED else {}
    web.run_app(make_app(engine), host=s.host, port=s.port, print=None, **extra)
    if SUPERVISED:
        # cleanup already ran; skip interpreter teardown (the lifeline thread may still be blocked on stdin)
        logging.shutdown()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(_exit_code)


if __name__ == "__main__":
    main()
