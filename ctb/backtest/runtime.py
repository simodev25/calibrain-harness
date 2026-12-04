"""Optional backtest service wiring. Live engine capabilities never cross the boundary."""
from __future__ import annotations

import os
import json
from pathlib import Path

from aiohttp import ClientSession

from ..broker.mt5_mcp import Mt5McpClient
from ..kairos.client import SystemOneClient
from ..models import get
from .history import HistorySource, freeze_history
from .journal import BacktestJournal
from .provider import JevProvider, Tariff
from .replay import make_manifest, replay
from .service import BacktestService


def configured_tariff(model: str) -> Tariff | None:
    if model not in ("typesafe/jev-1.14", "typesafe/jev-1.13"):
        return None
    # OpenRouter's SystemOne route supports provider.max_price. Jev's maximum
    # input context is 262144 tokens; 262144 * $0.042 / 1e6 rounds up to 11011 µUSD.
    # Reserve the full amount for unconfirmed calls and disallow fallback pricing.
    return Tariff(model, 11011, "https://openrouter.ai/docs/guides/community/jev",
                  {"only": ["TypeSafe"], "allow_fallbacks": False,
                   "max_price": {"prompt": "0.042", "completion": "0", "request": "0", "image": "0", "audio": "0"}})


def runtime_manifest(settings, request, control, *, calendar_mode="strict"):
    path = os.getenv("CTB_BACKTEST_CALENDAR_ARCHIVE") if calendar_mode != "disabled" else None
    calendar = []
    if path:
        file = Path(path)
        if file.stat().st_size > 16_000_000:
            raise ValueError("Historical calendar archive exceeds 16 MB")
        raw = json.loads(file.read_text())
        if not isinstance(raw, list):
            raise ValueError("Historical calendar archive must be a list")
        for r in raw:
            if not isinstance(r, dict):
                raise ValueError("Invalid calendar archive entry")
            if r.get("symbol") != request.symbol:
                continue
            keys = ("start_ms", "end_ms", "published_ms")
            if (not all(type(r.get(k)) is int for k in keys) or r["end_ms"] <= r["start_ms"] or
                    type(r.get("blocked")) is not bool or not isinstance(r.get("source"), str) or not r["source"].strip()):
                raise ValueError("Invalid calendar archive entry")
            if r["end_ms"] > request.period.start_ms and r["start_ms"] < request.period.end_ms:
                cleaned = {k: r[k] for k in ("symbol", *keys, "blocked", "source")}
                if "market_id" in r:
                    if not isinstance(r["market_id"], str) or not r["market_id"].startswith("mt5:"):
                        raise ValueError("Invalid calendar archive market")
                    cleaned["market_id"] = r["market_id"]
                calendar.append(cleaned)
    return make_manifest(settings, request.timeframe, control_ms=control, calendar=calendar, calendar_mode=calendar_mode)


def open_backtests(settings, session: ClientSession, *, live_busy=lambda: False):
    def provider_for(model):
        tariff = configured_tariff(model)
        return JevProvider(SystemOneClient(get(model), session, max_retries=0,
                                          provider_preferences=tariff.provider_preferences), tariff) if tariff else None

    async def historical(request, *, include_ticks=False, min_tail_minutes=0):
        client = Mt5McpClient(settings.mt5_command, settings.mt5_args, allow_trading=False,
                              timezone_name=settings.mt5_timezone, timezone_server=settings.mt5_timezone_server)
        try:
            await client.start()
            return await freeze_history(HistorySource(client), request, include_ticks=include_ticks,
                                        min_tail_minutes=min_tail_minutes)
        finally:
            await client.stop()

    live = settings.db_path.resolve()
    path = live.with_name(live.name + ".backtests.sqlite3")
    if path.resolve() == live or (path.exists() and live.exists() and path.samefile(live)):
        raise ValueError("Backtests database cannot use the live journal")
    return BacktestService(BacktestJournal(path), historical, None, worker=replay, live_busy=live_busy,
                           provider_for=provider_for, import_ticks=True)
