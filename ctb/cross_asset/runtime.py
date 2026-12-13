"""Calibrain service lifecycle, rate-bounded observation, and versioned terminal API."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from dataclasses import asdict
import ipaddress
import json
import logging
import math
import os
from pathlib import Path
import sqlite3
import time
from urllib.parse import urlsplit

from aiohttp import ClientError, ClientSession, web

from ..backtest.history import HistorySource
from ..broker.mt5_mcp import Mt5McpClient
from ..broker.mt5_clock import BrokerClock, ClockConversionError
from ..quant import classify_regime
from .ablation import readiness
from .data import DELAY, FRAMES, collect, instruments_from_json
from .lead_lag import timing_diagnostics
from .monitoring import BreakMonitor
from .quant import features, simultaneous
from .research import Agent, Journal, Protocol, STANDARD_GRID, grid_offsets
from .proposer import DEFAULT_MODEL, MAX_CALLS_PER_24H, PRICE_LIMITS, ProposalClient, propose_for_run
from .release import load_publication
from .scheduling import schedule_completed_window
from .sessions import SessionCalendar
from .shadow import ShadowRunner, quote_stamp
from .treasury import fetch_curve
from .validation import MARKET_POLICY_QUALIFIED, MAX_INGEST_LAG_S, registered

BASE = "/api/cross-asset/v1"
LOG = logging.getLogger("ctb.cross_asset")
MODES = {"DISABLED", "RESEARCH", "SHADOW"}
MAX_RESEARCH_GRID = 20_000
RETURN_SHOCK_Z = 3.5
UTC_DAY = 86400


def archive_research_bounds(runtime, now: int) -> dict | None:
    if (runtime.mode != "RESEARCH" or not runtime.market or not runtime.universe
            or (runtime.collection or {}).get("status") != "ARCHIVE_ONLY"):
        return None
    symbols = tuple(i.instrument_id for i in runtime.universe)
    with runtime.journal.store.connect() as db:
        first, last = db.execute(
            "SELECT min(b.start),max(b.end) FROM bars b WHERE b.market=? AND b.minutes=? AND b.available<=? "
            f"AND b.instrument IN ({','.join('?' for _ in symbols)}) "
            "AND NOT EXISTS (SELECT 1 FROM research_embargo e WHERE e.market=b.market "
            "AND e.begins<=b.end AND e.ends>b.start)", (runtime.market,runtime.minutes,now,*symbols)).fetchone()
        if first is None:
            return None
        stop = last + DELAY + 1  # Protocol.stop is an exclusive availability bound.
        overlap = db.execute("SELECT 1 FROM research_embargo WHERE market=? AND begins<? AND ends>? LIMIT 1",
                             (runtime.market,stop,first)).fetchone()
    full = stop-first <= min(60*UTC_DAY, MAX_RESEARCH_GRID*runtime.minutes*60) and overlap is None
    return {"first_start":first,"last_close":last,"full_available":full}


@asynccontextmanager
async def broker_source(settings):
    client = Mt5McpClient(settings.mt5_command, settings.mt5_args, allow_trading=False,
                          timezone_name=settings.mt5_timezone, timezone_server=settings.mt5_timezone_server)
    try:
        await client.start()
        yield HistorySource(client)
    finally:
        await client.stop()


def database_path(settings):
    live = settings.db_path.resolve()
    path = live.with_name(live.name + ".xasset.sqlite3")
    if path.is_symlink() or (path.exists() and live.exists() and path.samefile(live)):
        raise ValueError("XASSET requires a dedicated evidence database")
    return path


def study_series(journal, protocol):
    journal.require_development(protocol)
    if not journal.store.distinct_mappings(protocol.market, protocol.symbols):
        raise ValueError("Non-distinct exact provider symbols in research universe")
    if (protocol.stop - protocol.start) // (protocol.minutes * 60) > MAX_RESEARCH_GRID:
        raise ValueError("XASSET protocol exceeds the observation budget")
    return {s: journal.store.bars(protocol.market, s, protocol.minutes, protocol.start, protocol.stop - 1)
            for s in protocol.symbols}


def next_collection(now: int, minutes: int, zone: str) -> int:
    """Schedule native broker wall-clock closes; skip ambiguous/nonexistent times."""
    clock = BrokerClock(zone, "xasset-cadence")
    step = minutes*60
    try:
        local = clock.from_utc(now)
    except ClockConversionError:
        return now+60
    due = (int(local-15)//step+1)*step+15
    for i in range(4):
        try:
            stamp = int(clock.to_utc(due+i*step))
        except ClockConversionError:
            continue
        if stamp > now:
            return stamp
    return now+60


def _timing_at(panel, minutes, window, now):
    step = minutes * 60
    # Keep the radar's bounded lookback and its exclusion of first-bar returns
    # without a predecessor, even though its input panel includes warmup bars.
    begin = now - window * step + step
    trimmed = {s: {t: f for t,f in seq.items() if t >= begin+step and f.bar.start >= begin-step}
               for s,seq in panel.items()}
    return timing_diagnostics(trimmed, minutes, as_of=now)


def observation(journal, market, universe, minutes, now, *, window=160, method="pearson", include_timing=False,
                retain_panel=False):
    step = minutes * 60
    store = journal.store
    since = max(0, now - (window + 25) * step)
    window_start = now - window * step
    series = {i.instrument_id: store.bars(market, i.instrument_id, minutes, since, now,
                                         limit=window + 25, observed=True, public=True) for i in universe}
    panel = features(series, minutes)
    quality, events = [], []
    for inst in universe:
        symbol = inst.instrument_id
        candles = series[symbol]
        latest = candles[-1] if candles else None
        last_end = latest.end if latest else None
        age = now - last_end if latest else None
        current = bool(latest and age <= step + 30)
        counted = [b for b in candles if b.end > window_start]
        gaps = sum((b.start - a.end) // step for a, b in zip(counted, counted[1:]) if b.start > a.end)
        recent = []
        for item in reversed(candles):
            if recent and recent[-1].start != item.end:
                break
            recent.append(item)
        recent.reverse()
        close = [b.close for b in recent[-24:]] if current else []
        ret = [panel[symbol][b.end].ret for b in recent[-96:]] if current else []
        ret = [r for r in ret if r is not None]
        vols = [math.sqrt(sum(r*r for r in ret[i-11:i+1])) for i in range(11, len(ret))]
        rank = (sum(x < vols[-1] for x in vols[:-1])+.5 * sum(x == vols[-1] for x in vols[:-1])) / (
            len(vols)-1) if len(vols) >= 16 else None
        regime = classify_regime(rank, close)
        quality.append({**asdict(inst), "minutes": minutes, "bars_in_window": len(counted),
                         "timely_bars_in_window": sum(b.ingested <= b.end + MAX_INGEST_LAG_S for b in counted),
                        "unobserved_intervals": gaps, "latest_close_epoch": last_end, "age_s": age,
                        "latest_ingest_epoch": latest.ingested if latest else None,
                        "state": "CURRENT" if current else "STALE" if latest else "UNAVAILABLE",
                        "latest_return": panel[symbol][last_end].ret if latest else None,
                        "regime": {**regime, "risk": "unknown", "macro": "unknown"}})
        if current:
            f = panel[symbol][last_end]
            if f.return_zscore is not None and abs(f.return_zscore) >= RETURN_SHOCK_Z:
                events.append({"id": f"{market}:{symbol}:{minutes}:{last_end}:return_shock",
                               "symbol": symbol, "type": "return_shock", "bar_end": last_end,
                               "observed_at": now, "return": f.ret, "robust_z": f.return_zscore})
    result = {"quality": quality, "events": events, "minutes": minutes, "method": method,
              "correlations": simultaneous(panel, method=method, since=window_start+1, until=now, observed=True)}
    if include_timing:
        result["timing"] = _timing_at(panel, minutes, window, now)
    if retain_panel:
        return result, panel
    return result


class Runtime:
    def __init__(self, journal, universe, *, mode="RESEARCH", allow_control=False, minutes=5, settings=None,
                 model=None, vault=None, treasury=False, auto_days=0, shadow_calendar=None, shadow_publication=None,
                 proposal_daily_cap: int | None = MAX_CALLS_PER_24H, research_grid: str = STANDARD_GRID):
        if proposal_daily_cap is None and auto_days:
            raise ValueError("Uncapped XASSET proposals require manual campaigns")
        grid_offsets(research_grid, minutes)
        self.journal, self.universe, self.mode = journal, universe, mode
        self.allow_control, self.minutes, self.settings = allow_control, minutes, settings
        self.market = None
        self.collection = None
        self.next_collect = 0
        self._agent = Agent(journal)
        self._task = None
        self._source = None
        self.model = model
        self.proposal_daily_cap = proposal_daily_cap
        self.research_grid = research_grid
        self.vault = vault
        self.shadow_calendar = shadow_calendar
        self.calendar_status = "CONFIGURED_NOT_READ" if shadow_calendar else "NOT_CONFIGURED"
        self.calendar = None
        self._observation_tasks = {}
        self._timing_tasks = {}
        self.shadow_publication = shadow_publication
        self.shadow = ShadowRunner(journal.store)
        self.shadow_status = "INSUFFICIENT_EVIDENCE"
        self.shadow_at = None
        self.treasury = treasury
        self.macro = {"status": "UNAVAILABLE" if treasury else "DISABLED", "item": None}
        self.breaks = BreakMonitor(journal.store)
        self.auto_days = auto_days
        self._next_auto = 0
        self.automatic = {"status": "WAITING_FOR_SOURCE" if auto_days else "DISABLED"}

    @classmethod
    def open(cls, settings, *, proposal_daily_cap: int | None = MAX_CALLS_PER_24H, research_grid: str = STANDARD_GRID):
        mode = os.getenv("CTB_XASSET_MODE", "DISABLED").strip().upper()
        if mode not in MODES:
            raise ValueError("Unsupported XASSET mode")
        if mode == "DISABLED":
            return None
        minutes = int(os.getenv("CTB_XASSET_MINUTES", "5"))
        if minutes not in FRAMES:
            raise ValueError("Unsupported XASSET timeframe")
        control = os.getenv("CTB_XASSET_LOCAL_CONTROL") == "1" and os.getenv("CTB_HOST", "127.0.0.1") in {
            "127.0.0.1", "::1", "localhost"}
        universe = instruments_from_json(os.getenv("CTB_XASSET_INSTRUMENTS"))
        llm_flag = os.getenv("CTB_XASSET_LLM_ENABLED")
        model = os.getenv("CTB_XASSET_LLM_MODEL") if mode == "RESEARCH" and llm_flag != "0" else None
        if mode == "RESEARCH" and not model and llm_flag == "1":
            model = DEFAULT_MODEL
        vault = os.getenv("CTB_XASSET_VALIDATION_VAULT")
        calendar = os.getenv("CTB_XASSET_SHADOW_CALENDAR")
        release, public_key = (os.getenv(k) for k in ("CTB_XASSET_SHADOW_RELEASE", "CTB_XASSET_SHADOW_PUBLIC_KEY"))
        if mode == "SHADOW" and bool(release) != bool(public_key):
            raise ValueError("Shadow release and pinned Ed25519 public key must be configured together")
        auto_days = int(os.getenv("CTB_XASSET_AUTO_DAYS", "0")) if mode == "RESEARCH" else 0
        if auto_days != 0 and (not 7 <= auto_days <= 60 or auto_days * 1440 // minutes > MAX_RESEARCH_GRID):
            raise ValueError("Unsupported XASSET automatic cadence")
        return cls(Journal(database_path(settings)), universe, mode=mode, minutes=minutes,
                   allow_control=control, settings=settings, model=model, vault=Path(vault) if vault else None,
                   treasury=os.getenv("CTB_XASSET_TREASURY") == "1", auto_days=auto_days,
                   shadow_calendar=Path(calendar) if calendar else None,
                    shadow_publication=(Path(release), Path(public_key)) if release and public_key else None,
                     proposal_daily_cap=proposal_daily_cap, research_grid=research_grid)

    def start(self):
        if self._task is None:
            self._task = asyncio.create_task(self._loop(), name="xasset-scheduler")

    async def close(self):
        if self._task:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
            self._task = None
        tasks=[*self._observation_tasks.values(), *self._timing_tasks.values()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
        self._observation_tasks.clear()
        self._timing_tasks.clear()

    async def observation_snapshot(self, *, market, minutes, window, method, now, include_timing=False):
        # Share incoming data and features; only radar requests need the timing sweep.
        # No request that originates in the past can receive a later observation.
        bucket=now//5
        key=(market,minutes,window,method,bucket)
        entries=self._observation_tasks
        for old,future in tuple(entries.items()):
            radar = self._timing_tasks.get(future)
            if future.done() and (radar is None or radar.done()) and (old[-1]<bucket-1 or len(entries)>=32):
                entries.pop(old,None)
                self._timing_tasks.pop(future,None)
        if key not in entries:
            if len(entries)>=32:
                raise ValueError("Observation cache busy")
            entries[key]=asyncio.create_task(asyncio.to_thread(observation,self.journal,market,self.universe,
                minutes,bucket*5,window=window,method=method,retain_panel=True))
        task=entries[key]
        try:
            result, panel = await asyncio.shield(task)
        except Exception:
            if entries.get(key) is task:
                entries.pop(key,None)
            raise
        if not include_timing:
            return result
        radar = self._timing_tasks.get(task)
        if radar is None:
            if entries.get(key) is not task:
                raise ValueError("Observation cache expired; refresh radar")
            radar = self._timing_tasks[task] = asyncio.create_task(asyncio.to_thread(_timing_at, panel, minutes, window, bucket*5))
        try:
            return {**result, "timing": await asyncio.shield(radar)}
        except Exception:
            if self._timing_tasks.get(task) is radar:
                self._timing_tasks.pop(task,None)
            raise

    async def _collect(self, now):
        try:
            async with asyncio.timeout(90):
                if self._source is None:
                    self._source = Mt5McpClient(self.settings.mt5_command, self.settings.mt5_args, allow_trading=False,
                                                timezone_name=self.settings.mt5_timezone,
                                                timezone_server=self.settings.mt5_timezone_server)
                    await self._source.start()
                report = await collect(HistorySource(self._source), self.journal.store, self.universe, self.minutes,
                                       now - 3 * 86400, now, incremental=True)
                self.market, self.collection = report["market"], report
        except (OSError, sqlite3.Error, RuntimeError, TimeoutError, ValueError, PermissionError, KeyError) as exc:
            self.market, self.collection = None, {"status": "SOURCE_UNAVAILABLE"}
            LOG.warning("XASSET broker observation unavailable (%s)", type(exc).__name__)
            if self._source:
                await self._source.stop()
                self._source = None
        if self.market:
            if self.mode == "SHADOW":
                await self._shadow_step()
            now = int(time.time())
            await asyncio.to_thread(self._persist_events, now)
            await asyncio.to_thread(self.breaks.observe, self.market, tuple(i.instrument_id for i in self.universe),
                                    self.minutes, now=now)

    async def _shadow_step(self):
        market = self.market
        now = int(time.time())
        try:
            field = self.collection.get("instruments", {})
            available = {i.instrument_id: i.provider_symbol for i in self.universe
                         if field.get(i.instrument_id, {}).get("status") == "OK"}
            if self.shadow_publication:
                path, public_key = self.shadow_publication
                specs = await asyncio.to_thread(load_publication, path, public_key, self.journal.store, market, now)
            else:
                specs = []
            specs = [s for s in specs if s.rule.minutes == self.minutes and
                     {s.rule.target, *s.rule.sources, *s.controls} <= set(available)]
            calendar = None
            if self.shadow_calendar:
                try:
                    calendar = await asyncio.to_thread(SessionCalendar.load, self.shadow_calendar)
                except (ValueError, OSError, RecursionError):
                    self.calendar_status = "INVALID_OR_UNREADABLE"
                else:
                    self.calendar_status = "VALID_STRUCTURE_ORIGIN_NOT_ATTESTED"
                self.calendar = calendar
            quotes = {}
            if self._source and specs and calendar:
                try:
                    async with asyncio.timeout(12):
                        for target in sorted({s.rule.target for s in specs}):
                            symbol = available[target]
                            try:
                                raw = await self._source.call("quote", {"symbol": symbol})
                            except (OSError, ValueError, RuntimeError):
                                continue
                            stamp = quote_stamp(raw, symbol, time.time())
                            if stamp is not None:
                                quotes[target] = stamp
                except TimeoutError:
                    quotes.clear()
            now = int(time.time())
            self.shadow_status = await asyncio.to_thread(self.shadow.tick, market, self.minutes, specs, quotes,
                                                        now=now, clock=time.time, calendar=calendar, require_calendar=True)
            if self.vault and not self.shadow_publication and self.shadow_status == "INSUFFICIENT_EVIDENCE":
                self.shadow_status = "SIGNED_RELEASE_REQUIRED"
        except (OSError, sqlite3.Error, KeyError, TypeError, ValueError):
            self.shadow_status = "EVIDENCE_UNAVAILABLE"
            # A registry outage must not prevent maturity of already-issued forecasts.
            await asyncio.to_thread(self.shadow.tick, market, self.minutes, [], {}, now=now)
        self.shadow_at = now

    def _persist_events(self, now):
        snapshot = observation(self.journal, self.market, self.universe, self.minutes, now, window=100)
        if not snapshot["events"]:
            return
        with self.journal.store.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            for event in snapshot["events"]:
                # Instrument-level cooldown, keyed by bar event time, not UI polling time.
                prior = db.execute("SELECT 1 FROM observations WHERE market=? AND minutes=? AND end>? "
                                   "AND symbol=?",
                                   (self.market, self.minutes, event["bar_end"] - 3 * self.minutes * 60,
                                    event["symbol"])).fetchone()
                if not prior:
                    db.execute("INSERT OR IGNORE INTO observations VALUES (?,?,?,?,?)", (
                        self.market, self.minutes, event["bar_end"], event["symbol"], json.dumps(event)))

    def events(self) -> list:
        if not self.market:
            return []
        with self.journal.store.connect() as db:
            rows = db.execute("SELECT evidence FROM observations o WHERE market=? AND minutes=? "
                              "AND NOT EXISTS (SELECT 1 FROM research_embargo e WHERE e.market=o.market "
                              "AND e.begins<=o.end AND e.ends>o.end-o.minutes*60) ORDER BY end DESC LIMIT 100",
                              (self.market, self.minutes)).fetchall()
        return [json.loads(e) for (e,) in rows]

    async def _loop(self):
        async with asyncio.TaskGroup() as group:
            group.create_task(self._collection_loop(), name="xasset-collector")
            group.create_task(self._research_loop(), name="xasset-research")
            if self.treasury:
                group.create_task(self._macro_loop(), name="xasset-treasury")

    async def _macro_loop(self):
        async with ClientSession() as http:
            while True:
                try:
                    item = await fetch_curve(http)
                    self.macro = {"status": ("DATED_CONTEXT" if item["date_age_days"] <= 4 else "STALE") if item
                                  else "UNAVAILABLE", "item": item}
                except (TimeoutError, ClientError, ValueError):
                    self.macro = {"status": "UNAVAILABLE", "item": None}
                await asyncio.sleep(6 * 3600)

    async def _collection_loop(self):
        try:
            while True:
                now = int(time.time())
                if self.settings is not None and now >= self.next_collect:
                    self.next_collect = next_collection(now, self.minutes, (self.collection or {}).get("broker_timezone", "UTC"))
                    try:
                        await self._collect(now)
                    except (ValueError, sqlite3.Error, OSError) as exc:
                        LOG.warning("XASSET observation step interrupted (%s)", type(exc).__name__)
                    else:
                        basis = (self.collection or {}).get("broker_timezone")
                        if basis:
                            self.next_collect = next_collection(now, self.minutes, basis)
                await asyncio.sleep(2)
        finally:
            if self._source:
                await self._source.stop()
                self._source = None

    async def _work_once(self, client):
        market = self.market
        if self.mode != "RESEARCH" or not market:
            return
        now = int(time.time())
        if self.auto_days and now >= self._next_auto:
            self._next_auto = now + 300
            self.automatic = await asyncio.to_thread(schedule_completed_window, self.journal, market,
                                                     tuple(i.instrument_id for i in self.universe), self.minutes,
                                                     self.auto_days, now=now)
        item = await asyncio.to_thread(self.journal.next_runnable, market, now=now)
        if not item or item["status"] != "RUNNING":
            return
        p = Protocol(**item["protocol"])
        try:
            series = await asyncio.to_thread(study_series, self.journal, p)
        except PermissionError:
            await asyncio.to_thread(self.journal.fail_unrunnable, item["id"], "RESERVED_HOLDOUT")
            return
        except ValueError:
            await asyncio.to_thread(self.journal.fail_unrunnable, item["id"], "INVALID_RESEARCH_INPUTS")
            return
        suggestions = await propose_for_run(self.journal, item["id"], p, series, client,
                                            daily_cap=self.proposal_daily_cap) if client else ()
        coverage = self.allow_control and (self.collection or {}).get("status") == "ARCHIVE_ONLY"
        await asyncio.to_thread(self._agent.advance, item["id"], series, suggestions=suggestions,
                                preview_coverage=coverage)

    async def _research_loop(self):
        http = None
        try:
            client = None
            if self.model:
                http = ClientSession()
                try:
                    client = ProposalClient(http, lambda: self.settings.kairos_api_key, self.model)
                except ValueError:
                    LOG.warning("XASSET proposer disabled: model is not in the capped price catalogue")
            while True:
                try:
                    await self._work_once(client)
                except (ValueError, sqlite3.Error, OSError) as exc:
                    LOG.warning("XASSET scheduler step interrupted (%s)", type(exc).__name__)
                await asyncio.sleep(2)
        finally:
            if http:
                await http.close()

    def overview(self):
        status = "INSUFFICIENT_EVIDENCE" if self.market else "DATA_STALE"
        if self.market and self.mode == "SHADOW" and self.shadow_at is not None:
            status = self.shadow_status
            if int(time.time()) - self.shadow_at > self.minutes * 60 + MAX_INGEST_LAG_S:
                status = "DATA_STALE"
        stopped = self._task is not None and self._task.done()
        llm_status = ("DISABLED" if not self.model else "UNPRICED_MODEL" if self.model not in PRICE_LIMITS
                      else "KEY_MISSING" if not (self.settings and self.settings.kairos_api_key) else "CONFIGURED")
        return {"mode": "UNAVAILABLE" if stopped else self.mode, "market": self.market if not stopped else None,
                "automatic_research": self.automatic,
                "default_research_model": DEFAULT_MODEL, "research_model": self.model,
                "research_model_status": llm_status,
                "research_model_daily_cap": self.proposal_daily_cap,
                "research_grid": self.research_grid,
                "calendar_status": self.calendar_status,
                "market_policy_status": "QUALIFIED" if MARKET_POLICY_QUALIFIED else "NOT_QUALIFIED",
                "controls": not stopped and self.allow_control and self.mode == "RESEARCH",
                "collection": self.collection, "minutes": self.minutes, "active_relationships": 0,
                "signal_status": "SCHEDULER_STOPPED" if stopped else status}

    def relationships(self):
        if self.mode != "SHADOW" or not (self.vault and self.market):
            return []
        market = self.market
        entries = registered(self.vault, market, now=int(time.time()))
        suspended = self.shadow.suspensions(market)
        for item in entries:
            reason = suspended.get((item["id"],item["evidence"]["evidence_id"]))
            if reason and item["state"] == "VALIDATED":
                item.update(state="DEGRADED",reason=reason)
        return entries


def _loopback(host):
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _can_write(request, runtime):
    if not runtime.overview()["controls"] or not _loopback(request.remote):
        return False
    origin = request.headers.get("Origin")
    if origin is None:
        return True  # native local operator, not a credentialed remote API
    try:
        a = urlsplit(origin)
        b = urlsplit("//" + request.host)
        return (a.scheme in ("http", "https") and _loopback(a.hostname) and
                (a.netloc == b.netloc or a.port == 3000) and not a.username and not a.password)
    except ValueError:
        return False


def register_routes(app, get_runtime, get_startup_failed=lambda: False):
    def reply(data, status=200):
        return web.json_response(data, status=status, headers={"Cache-Control": "no-store"})

    async def overview(request):
        rt = get_runtime()
        if rt is None and get_startup_failed():
            return reply({"mode": "UNAVAILABLE", "active_relationships": 0,
                          "signal_status": "STARTUP_FAILED", "controls": False})
        if not rt:
            return reply({"mode": "DISABLED", "active_relationships": 0,
                          "signal_status": "DISABLED", "controls": False})
        summary = rt.overview()
        if (summary.get("collection") or {}).get("status") == "ARCHIVE_ONLY":
            try:
                summary["archive_research"] = await asyncio.to_thread(archive_research_bounds, rt, int(time.time()))
            except (OSError, sqlite3.Error):
                summary["archive_research"] = None
        return reply(summary)

    async def macro(request):
        rt = get_runtime()
        return reply(rt.macro if rt else {"status": "DISABLED", "item": None})

    async def ablation(request):
        rt = get_runtime()
        if not rt:
            return reply({"status": "DISABLED"})
        scored = await asyncio.to_thread(rt.shadow.scored_count, rt.market) if rt.market else 0
        return reply(readiness(shadow_scored=scored))

    async def views(request):
        rt = get_runtime()
        kind = request.match_info["kind"]
        if not rt:
            return reply({"items": [], "status": "DISABLED"})
        if kind == "instruments":
            return reply({"items": [asdict(i) for i in rt.universe], "supported_minutes": FRAMES})
        if kind == "events":
            return reply({"items": await asyncio.to_thread(rt.events)})
        if kind == "breaks":
            return reply({"items": await asyncio.to_thread(rt.breaks.events, rt.market, rt.minutes) if rt.market else [],
                          "scope": "EXPLORATORY_NOT_PREDICTIVE", "minutes": rt.minutes})
        if kind in ("predictions", "performance"):
            if not rt.market:
                return reply({"items": [], "status": "DATA_STALE"})
            reader = rt.shadow.predictions if kind == "predictions" else rt.shadow.performance
            return reply({"items": await asyncio.to_thread(reader, rt.market),
                          "status": rt.overview()["signal_status"]})
        if kind in ("relationships", "graph"):
            if not rt.vault:
                return reply({"items": [], "status": "REGISTRY_NOT_CONFIGURED"})
            if rt.mode != "SHADOW":
                return reply({"items": [], "status": "DEVELOPMENT_ONLY"})
            try:
                registry = await asyncio.to_thread(rt.relationships)
            except (OSError, sqlite3.Error, ValueError):
                return reply({"items": [], "status": "REGISTRY_UNAVAILABLE"})
            if kind == "graph":
                edges = [{"source": s, "target": item["rule"]["target"], "id": item["id"],
                          "lag_bars": item["rule"]["lag_bars"], "state": item["state"]}
                         for item in registry if item["state"] == "VALIDATED" for s in item["rule"]["sources"]]
                return reply({"items": edges, "status": "INFORMATION_ONLY"})
            return reply({"items": registry, "status": "INFORMATION_ONLY"})
        if not rt.market:
            return reply({"items": [], "status": "DATA_STALE"})
        try:
            method = request.query.get("method", "pearson")
            window = int(request.query.get("window", "160"))
            minutes = int(request.query.get("minutes", str(rt.minutes)))
            if method not in ("pearson", "spearman") or not 30 <= window <= 1000 or minutes not in FRAMES:
                raise ValueError
        except ValueError:
            return reply({"error": "Unsupported window, timeframe or method"}, 400)
        try:
            stats=await rt.observation_snapshot(market=rt.market,minutes=minutes,window=window,method=method,
                                                now=int(time.time()),include_timing=kind=="timing")
        except (ValueError, sqlite3.Error, OSError):
            return reply({"items":[],"status":"OBSERVATION_UNAVAILABLE"},503)
        if kind == "timing":
            return reply({"items":stats["timing"],"scope":"DESCRIPTIVE_NOT_EXECUTABLE", "minutes":minutes})
        if kind == "correlations":
            return reply({"items": stats[kind], "method": method, "window": window, "minutes": minutes})
        return reply({"items": stats["quality"], "minutes": minutes, "calendar_status":rt.calendar_status})

    async def runs(request):
        rt = get_runtime()
        if not rt:
            return reply({"items": [], "status": "DISABLED"})
        rows = await asyncio.to_thread(rt.journal.runs)
        return reply({"items": [{**r, "manifest": None} for r in rows]})

    async def run_details(request):
        rt, key = get_runtime(), request.match_info["run"]
        if not rt or not (row := await asyncio.to_thread(rt.journal.run, key)):
            return reply({"error": "Unknown run"}, 404)
        attempts, plans, audit = await asyncio.gather(
            asyncio.to_thread(rt.journal.experiments, key), asyncio.to_thread(rt.journal.plans, key),
            asyncio.to_thread(rt.journal.audit, key))
        return reply({"run": row, "experiments": attempts, "hypotheses": plans, "audit": audit})

    async def relationship_details(request):
        rt = get_runtime()
        try:
            rows = await asyncio.to_thread(rt.relationships) if rt else []
        except (OSError, sqlite3.Error, ValueError):
            return reply({"error": "Registry unavailable"}, 503)
        item = next((r for r in rows if r["id"] == request.match_info["rel"]), None)
        return reply(item) if item else reply({"error": "Unknown relationship"}, 404)

    async def mutate(request):
        rt = get_runtime()
        if not rt:
            return reply({"error": "XASSET is disabled"}, 409)
        if not _can_write(request, rt):
            return reply({"error": "XASSET write requires the local operator and opt-in"}, 403)
        if request.content_type != "application/json" or request.content_length is None or request.content_length > 4096:
            return reply({"error": "Expected a bounded JSON body"}, 415)
        try:
            body = await request.json()
            if not isinstance(body, dict):
                raise ValueError
            action = request.match_info.get("action")
            if action:
                if body:
                    raise ValueError
                key = request.match_info["run"]
                result = await asyncio.to_thread(rt.journal.command, key, action)
                return reply({"id": key, "status": result})
            if set(body) not in ({"request_key", "days", "budget"}, {"request_key", "scope", "budget"}) or not rt.market:
                return reply({"error": "An available MT5 source and bounded request are required"}, 409)
            archive = (rt.collection or {}).get("status") == "ARCHIVE_ONLY"
            if "scope" in body and (not archive or body["scope"] != "archive"):
                raise ValueError
            days = body.get("days")
            if "days" in body and (type(days) is not int or not 1 <= days <= 60
                                    or days * 1440 // rt.minutes > MAX_RESEARCH_GRID):
                raise ValueError
            now = int(time.time())
            if archive:
                limits = await asyncio.to_thread(archive_research_bounds, rt, now)
                if not limits:
                    return reply({"error": "Aucune bougie publique disponible pour cette archive."}, 409)
                if days is None and not limits["full_available"]:
                    return reply({"error": "L’archive entière dépasse les limites de recherche ou contient une période réservée."}, 409)
                stop = limits["last_close"] + DELAY + 1
                start = limits["first_start"] if days is None else max(limits["first_start"],stop-days*UTC_DAY)
            else:
                stop = now // UTC_DAY * UTC_DAY
                start = stop - days * UTC_DAY
            p = Protocol(rt.market, rt.minutes, start, stop, tuple(i.instrument_id for i in rt.universe),
                         budget=body["budget"], research_grid=rt.research_grid)
            key = await asyncio.to_thread(rt.journal.start, body["request_key"], p)
            return reply({"id": key}, 202)
        except KeyError:
            return reply({"error": "Unknown run"}, 404)
        except PermissionError:
            return reply({"error": "Window reserved for independent validation"}, 403)
        except (OSError, sqlite3.Error):
            return reply({"error": "Research journal unavailable"}, 503)
        except (ValueError, TypeError, RecursionError):
            return reply({"error": "Invalid request or research state"}, 400)

    app.router.add_get(BASE + "/overview", overview)
    app.router.add_get(BASE + "/macro", macro)
    app.router.add_get(BASE + "/ablation", ablation)
    app.router.add_get(BASE + "/{kind:instruments|data-quality|regimes|correlations|timing|events|breaks|relationships|predictions|graph|performance}", views)
    app.router.add_get(BASE + "/research/runs", runs)
    app.router.add_get(BASE + r"/relationships/{rel:[a-f0-9]{64}}", relationship_details)
    app.router.add_get(BASE + r"/research/runs/{run:[a-f0-9]{32}}", run_details)
    app.router.add_post(BASE + "/research/runs", mutate)
    app.router.add_post(BASE + r"/research/runs/{run:[a-f0-9]{32}}/{action:pause|resume|cancel}", mutate)
