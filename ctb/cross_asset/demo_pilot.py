"""Loopback XASSET demo research with no trading, Jev or backtest services."""
from __future__ import annotations

import argparse
import asyncio
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import stat
import time

from aiohttp import web

from ..backtest.history import HistorySource
from ..broker.mt5_mcp import Mt5McpClient, Mt5ToolError
from .data import DEFAULT_INSTRUMENTS, collect, market_key
from .proposer import DEFAULT_MODEL, propose_for_run
from .research import Journal, Protocol
from .runtime import BASE, Runtime, register_routes, study_series
from .shadow import quote_stamp

FX = DEFAULT_INSTRUMENTS[:3]
JOURNAL = "terminal.sqlite3.xasset.sqlite3"
OWNER_KEY = "xasset-demo-pilot-v1"
NEXT_OUT = Path(__file__).resolve().parents[2] / "web-next" / "out"
STALE_AFTER = 15
PROBE_TTL = 10


class IdentityBlocked(PermissionError):
    """The attached account is not the pinned read-only demo."""


def verified_market(account):
    if not isinstance(account, dict) or not isinstance(account.get("account_id"), str) or not account["account_id"]:
        raise ValueError("Malformed MT5 account response")
    try:
        return market_key(account)
    except PermissionError as exc:
        raise IdentityBlocked("MT5 account is not a read-only demo") from exc


class PinnedSource(HistorySource):
    def __init__(self, client, expected_market):
        super().__init__(client)
        self.expected_market = expected_market

    async def account(self):
        try:
            account = await self._client.call("account")
        except Mt5ToolError as exc:
            if "MT5 account changed;" in str(exc):
                raise IdentityBlocked("MT5 bridge detected an account change") from exc
            raise
        if verified_market(account) != self.expected_market:
            raise IdentityBlocked("MT5 demo identity changed")
        return account

    async def candles(self, symbol, tf, start, end):
        rows = await super().candles(symbol, tf, start, end)
        await self.account()  # refuse this page if the account changed since fetch
        return rows


def quote_feed_state(payload, *, now: int, bridge_connected: bool) -> dict:
    checked = payload.get("checked_at")
    connected = bridge_connected and payload.get("verified_demo") is True and type(checked) is int and now >= checked
    stamps = tuple(payload.get("quotes", {}).values())
    expiries = [min(t + STALE_AFTER, checked + PROBE_TTL) for t in stamps
                if connected and type(t) is int and t <= now < min(t + STALE_AFTER, checked + PROBE_TTL)]
    status = ("SOURCE_UNAVAILABLE" if not connected else "FRESH_DEMO_QUOTES" if expiries else
              "CONNECTED_QUOTES_STALE")
    return {"status": status, "fresh": len(expiries), "stale": len(stamps) - len(expiries),
            "checked_at": checked, "expires_at": max(expiries, default=None)}


class DemoPilot(Runtime):
    def __init__(self, settings, journal, *, expected_market, with_llm=False):
        super().__init__(journal, FX, mode="RESEARCH", settings=settings, minutes=5,
                         model=DEFAULT_MODEL if with_llm else None)
        self.expected_market = expected_market
        self.identity_blocked = False
        self.quote_probe = {}
        self._bridge_lock = asyncio.Lock()
        self._last_feed = None
        self._campaign = None
        self._campaign_deadline = time.monotonic() + 120
        self.campaign_status = ("ALREADY_RECORDED" if journal.runs() else
                                "WAITING_FOR_INPUTS" if with_llm else "DISABLED")
        with journal.store.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS pilot_feed_transitions ("
                       "id INTEGER PRIMARY KEY, observed_at INTEGER NOT NULL, state TEXT NOT NULL)")

    def _feed(self, now):
        feed = quote_feed_state(self.quote_probe, now=now,
                                bridge_connected=bool(self.market and self._source and self._source.connected))
        if self.identity_blocked:
            feed["status"] = "ACCOUNT_BLOCKED"
        return feed

    def overview(self):
        result = super().overview()
        feed = self._feed(int(time.time()))
        result["pilot_feed"] = feed
        result["pilot_campaign_status"] = self.campaign_status
        result["collection_provenance"] = "MT5_HISTORY_RPC_WITH_ACTUAL_RECEIPT_TIME"
        if not feed["fresh"] and result["mode"] != "UNAVAILABLE":
            result["signal_status"] = "DATA_STALE"
        return result

    async def _disconnect(self, status, *, reason=None):
        self.market, self.collection, self.quote_probe = None, {"status": status}, {}
        if reason:
            self.collection["reason"] = reason
        client, self._source = self._source, None
        if client:
            await client.stop()

    async def _collect(self, now):
        if self.identity_blocked:
            return
        async with self._bridge_lock:
            try:
                async with asyncio.timeout(90):
                    if self._source is None:
                        s = self.settings
                        self._source = Mt5McpClient(s.mt5_command, s.mt5_args, allow_trading=False,
                                                   timezone_name=s.mt5_timezone, timezone_server=s.mt5_timezone_server)
                        await self._source.start()
                    source = PinnedSource(self._source, self.expected_market)
                    report = await collect(source, self.journal.store, self.universe, self.minutes,
                                           now - 3 * 86400, now, incremental=True, overlap_bars=24)
                    await source.account()
                    self.market, self.collection = report["market"], report
            except IdentityBlocked:
                self.identity_blocked = True
                await self._disconnect("ACCOUNT_BLOCKED")
            except (OSError, sqlite3.Error, RuntimeError, ValueError, TypeError, KeyError):
                await self._disconnect("SOURCE_UNAVAILABLE")
        if self.market:
            await asyncio.to_thread(self._persist_events, int(time.time()))
            await asyncio.to_thread(self.breaks.observe, self.market, tuple(i.instrument_id for i in self.universe),
                                    self.minutes, now=int(time.time()))

    async def _loop(self):
        async with asyncio.TaskGroup() as group:
            group.create_task(super()._loop())
            group.create_task(self._poll_quote_status())

    async def _probe_quotes(self):
        if self._bridge_lock.locked():
            return  # a history RPC must not be timed out by an optional quote probe
        async with self._bridge_lock:
            client = self._source
            if not (client and client.connected and self.market):
                self.quote_probe = {}
                return
            try:
                async with asyncio.timeout(6):
                    await PinnedSource(client, self.expected_market).account()
                    samples = {}
                    for inst in self.universe:
                        try:
                            raw = await client.call("quote", {"symbol": inst.provider_symbol})
                        except Mt5ToolError:
                            raw = None
                        samples[inst.instrument_id] = quote_stamp(raw, inst.provider_symbol, time.time())
                    self.quote_probe = {"checked_at": int(time.time()), "verified_demo": True, "quotes": samples}
            except IdentityBlocked:
                self.identity_blocked = True
                await self._disconnect("ACCOUNT_BLOCKED")
            except TimeoutError:
                await self._disconnect("SOURCE_UNAVAILABLE", reason="QUOTE_PROBE_TIMEOUT")
                self.next_collect = int(time.time()) + 15
            except (OSError, ValueError, RuntimeError, TypeError, KeyError):
                self.quote_probe = {}

    def _record_transition(self, now, state):
        with self.journal.store.connect() as db:
            db.execute("INSERT INTO pilot_feed_transitions(observed_at,state) VALUES (?,?)", (now, state))

    async def _poll_quote_status(self):
        while True:
            await self._probe_quotes()
            now = int(time.time())
            feed = self._feed(now)
            state = json.dumps({"status": feed["status"], "fresh": sorted(
                symbol for symbol, stamp in self.quote_probe.get("quotes", {}).items()
                if feed["fresh"] and stamp is not None and 0 <= now - stamp < STALE_AFTER)})
            if state != self._last_feed:
                await asyncio.to_thread(self._record_transition, now, state)
                self._last_feed = state
            await asyncio.sleep(5)

    async def _work_once(self, client):
        if self.campaign_status not in ("WAITING_FOR_INPUTS", "RUNNING"):
            return
        if not self._campaign and time.monotonic() >= self._campaign_deadline:
            self.campaign_status = "EXPIRED_WITHOUT_INPUTS"
            return
        if not self.market or self.identity_blocked:
            return
        if self._campaign:
            ident, protocol = self._campaign
            series = await asyncio.to_thread(study_series, self.journal, protocol)
            await asyncio.to_thread(self._agent.advance, ident, series)
            state = await asyncio.to_thread(self.journal.run, ident)
            self.campaign_status = state["status"]
            return
        report = (self.collection or {}).get("instruments", {})
        symbols = tuple(i.instrument_id for i in self.universe)
        if not all(report.get(s, {}).get("status") == "OK" for s in symbols):
            return
        end = int(time.time()) // 86400 * 86400
        protocol = Protocol(self.market, self.minutes, end - 2 * 86400, end, symbols, budget=8, seed=37)
        series = await asyncio.to_thread(study_series, self.journal, protocol)
        common = set.intersection(*({b.end for b in series[s]} for s in symbols))
        middle = (protocol.start + protocol.stop) // 2
        if sum(t < middle for t in common) < 64 or sum(t >= middle for t in common) < 64:
            return
        async with self._bridge_lock:
            if self.identity_blocked or not (self._source and self._source.connected and self.market == self.expected_market):
                return
            try:
                await PinnedSource(self._source, self.expected_market).account()
            except IdentityBlocked:
                self.identity_blocked = True
                await self._disconnect("ACCOUNT_BLOCKED")
                return
            except (OSError, ValueError, RuntimeError, TypeError, KeyError):
                return
            ident = await asyncio.to_thread(self.journal.start, "demo-pilot-first-campaign", protocol)
            self._campaign = ident, protocol
            self.campaign_status = "RUNNING"
        # The journal reserves the single request before sending. Reopens never
        # attempt an existing run, including one interrupted before the reservation.
        suggestions = await propose_for_run(self.journal, ident, protocol, series, client) if client else ()
        await asyncio.to_thread(self._agent.advance, ident, series, suggestions=suggestions)


def workspace_journal(workspace):
    workspace.mkdir(mode=0o700, exist_ok=True)
    st = workspace.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
        raise ValueError("Expected a private pilot-owned directory")
    path = workspace / JOURNAL
    for item in workspace.iterdir():
        meta = item.lstat()
        if (item.name not in {JOURNAL, JOURNAL + "-wal", JOURNAL + "-shm"}
                or not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1 or meta.st_uid != os.getuid()
                or meta.st_mode & 0o077):
            raise ValueError("Refusing an unmarked or shared pilot workspace")
    if not path.exists():
        if any(workspace.iterdir()):
            raise ValueError("Refusing an unmarked pilot workspace")
        return path, None
    try:
        with closing(sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)) as db:
            owner = db.execute("SELECT value FROM xasset_meta WHERE key=?", (OWNER_KEY,)).fetchone()
            markets = {r[0] for r in db.execute("SELECT DISTINCT market FROM instruments")}
    except sqlite3.Error:
        raise ValueError("Refusing an unmarked pilot journal") from None
    if not owner or markets - {owner[0]}:
        raise ValueError("Refusing an unmarked or mixed pilot journal")
    return path, owner[0]


async def create_app(args):
    from ..config import load_settings
    from .runtime import broker_source

    path, owner = workspace_journal(args.workspace)
    settings = load_settings()
    async with asyncio.timeout(45):
        async with broker_source(settings) as source:
            market = verified_market(await source.account())
    if owner is not None and owner != market:
        raise IdentityBlocked("Refusing a pilot journal from another MT5 identity")
    if owner is None:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
    journal = Journal(path)
    if owner is None:
        with journal.store.connect() as db:
            db.execute("INSERT INTO xasset_meta VALUES (?,?)", (OWNER_KEY, market))
    runtime = DemoPilot(settings, journal, expected_market=market, with_llm=args.campaign)
    ui_dir = getattr(args, "ui_dir", NEXT_OUT)

    def reply(data):
        return web.json_response(data, headers={"Cache-Control": "no-store"})

    @web.middleware
    async def research_read_only(request, handler):
        if request.method not in ("GET", "HEAD") or request.path == "/ws":
            return web.json_response({"error": "Demo research pilot is read-only"}, status=403)
        if request.path in (BASE + "/predictions", BASE + "/performance"):
            return reply({"items": [], "status": "NOT_QUALIFIED"})
        return await handler(request)

    async def overview(_):
        return reply({"session_mode": "xasset_demo_pilot", "settings": {
            "trading_enabled": False, "symbols": [inst.provider_symbol for inst in FX],
            "decision_tf_minutes": runtime.minutes}})

    async def health(_):
        return reply({"ok": True, "pid": os.getpid()})

    def asset(relative, root=ui_dir, cache="no-cache"):
        path = (root / relative).resolve()
        if root.resolve() not in path.parents or not path.is_file():
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={"Cache-Control": cache})

    async def index(_):
        return asset("index.html")

    async def next_asset(req):
        return asset(req.match_info["tail"], ui_dir / "_next", "public, max-age=31536000, immutable")

    async def icon(req):
        return asset(req.match_info["name"])

    async def running(_):
        runtime.start()
        print(f"XASSET isolated demo pilot: http://127.0.0.1:{args.port}/; order engine off", flush=True)
        try:
            yield
        finally:
            await runtime.close()

    app = web.Application(middlewares=(research_read_only,))
    app.router.add_get("/", index)
    app.router.add_get("/api/overview", overview)
    app.router.add_get("/api/health", health)
    app.router.add_get("/_next/{tail:.+}", next_asset)
    app.router.add_get(r"/{name:[A-Za-z0-9_.-]+\.(?:ico|svg|png|webmanifest|txt)}", icon)
    register_routes(app, lambda: runtime)
    app.cleanup_ctx.append(running)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True, help="Private, isolated pilot directory")
    parser.add_argument("--port", type=int, default=8813)
    parser.add_argument("--ui-dir", type=Path, default=NEXT_OUT, help="Built Next.js static export")
    parser.add_argument("--campaign", action="store_true", help="Allow one research campaign after data checks")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Use an unprivileged loopback port")
    os.umask(0o077)
    web.run_app(create_app(args), host="127.0.0.1", port=args.port, access_log=None)


if __name__ == "__main__":
    main()
