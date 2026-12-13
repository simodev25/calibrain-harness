"""Optional backtest service wiring. Live engine capabilities never cross the boundary."""
from __future__ import annotations

import os
import json
from datetime import datetime, timezone
from pathlib import Path

from aiohttp import ClientSession

from ..broker.mt5_mcp import Mt5McpClient
from ..kairos.client import SystemOneClient
from ..models import get
from .history import HistorySource, freeze_history
from .journal import BacktestJournal
from .laya_provider import LayaProvider
from .replay_models import CHECKPOINT, LAYA, ReplayModels
from .provider import JevProvider, Tariff
from .replay import make_manifest, replay
from .scraper_gold import SCRAPER_GOLD, SYMBOL, SYMBOLS, TIMEFRAME, ScraperGoldProvider, history_dir, run as scraper_gold_run
from .scraper_clone import CLONES as CLONE_MODELS, ScraperCloneProvider, history_digest, params_digest, run as scraper_clone_run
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


def _history_first_ms(symbol):
    """First day of the earliest tester history file for the symbol, in ms (UTC)."""
    years = sorted(int(p.stem) for p in history_dir(symbol).glob("*.hcc") if p.stem.isdigit())
    return int(datetime(years[0], 1, 1, tzinfo=timezone.utc).timestamp()) * 1000 if years else None


def runtime_manifest(settings, request, control, *, calendar_mode="strict", model="jev"):
    if model not in ("jev", LAYA, SCRAPER_GOLD, *CLONE_MODELS):
        raise ValueError("Unknown backtest model")
    if model == LAYA and (request.symbol, request.timeframe) != ('EURUSD.pro','15'):
        raise ValueError("Laya classic currently supports EURUSD.pro M15")
    if model in CLONE_MODELS:
        symbol = CLONE_MODELS[model]
        if request.symbol != symbol or request.timeframe != TIMEFRAME:
            raise ValueError(f"{model} supports only {symbol} on M15")
        first = _history_first_ms(request.symbol)
        if first is not None and request.period.start_ms - 45 * 86400 * 1000 < first:
            earliest = datetime.fromtimestamp((first + 45 * 86400 * 1000) / 1000, timezone.utc).strftime("%Y-%m-%d")
            raise ValueError(f"{request.symbol} history starts {datetime.fromtimestamp(first / 1000, timezone.utc):%Y-%m-%d}; "
                             f"{model} needs 45 days of warm-up, so choose dates from {earliest}")
        return {'model': model, 'replay_mode': 'events', 'control_ms': control,
                'params_sha256': params_digest(model),
                'history_sha256': history_digest(model, request.period.start_ms, request.period.end_ms),
                'calendar_mode': 'disabled', 'context': [
                    f'{model} research replay \u00b7 {symbol} M15 \u00b7 historical tester M1 prices',
                    'A Scraper Gold clone with its own tunable geometry; simulated entries, stops and exits',
                    'Approximation: gold-calibrated distances scaled to the symbol; P&L is gold-equivalent',
                ]}
    if model == SCRAPER_GOLD:
        if request.symbol not in SYMBOLS or request.timeframe != TIMEFRAME:
            raise ValueError("Scraper Gold currently supports " + ", ".join(SYMBOLS) + " on M15")
        first = _history_first_ms(request.symbol)
        if first is not None and request.period.start_ms - 45 * 86400 * 1000 < first:
            earliest = datetime.fromtimestamp((first + 45 * 86400 * 1000) / 1000, timezone.utc).strftime("%Y-%m-%d")
            raise ValueError(f"{request.symbol} history starts {datetime.fromtimestamp(first / 1000, timezone.utc):%Y-%m-%d}; "
                             f"Scraper Gold needs 45 days of warm-up, so choose dates from {earliest}")
        approximate = request.symbol != SYMBOL
        return {'model': SCRAPER_GOLD, 'replay_mode': 'events', 'control_ms': control,
                'calendar_mode': 'disabled', 'context': [
                    f'Scraper Gold research replay · {request.symbol} M15 · historical tester M1 prices',
                    'Simulated entries, stops and exits; realized USD P&L includes simulated swaps',
                    'No model forecasts, economic calendar filter or live orders; native parity is not guaranteed',
                    *(['Approximation: the gold-calibrated distances are scaled to this metal; P&L is gold-equivalent']
                      if approximate else []),
                ]}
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
    manifest = make_manifest(settings, request.timeframe, control_ms=control, calendar=calendar, calendar_mode=calendar_mode)
    if model == LAYA:
        device = os.getenv('CTB_BACKTEST_LAYA_DEVICE', 'cpu').strip().lower()
        if device not in ('cpu', 'mps'):
            raise ValueError('CTB_BACKTEST_LAYA_DEVICE must be cpu or mps')
        manifest['model'] = CHECKPOINT
        manifest['laya_device'] = device
    return manifest


def open_backtests(settings, session: ClientSession, *, live_busy=lambda: False):
    def provider_for(manifest):
        model = manifest.get('model')
        if model == SCRAPER_GOLD:
            return ScraperGoldProvider()
        if model in CLONE_MODELS:
            return ScraperCloneProvider(model)
        if model == CHECKPOINT:
            device = manifest.get('laya_device', 'cpu')
            if device not in ('cpu', 'mps'):
                return None
            return LayaProvider(ReplayModels(live.parent / 'replay-models'), device=device)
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

    async def worker(service, run):
        _, manifest, _ = service.journal.preview(run['preview_id'])
        if manifest.get('model') == SCRAPER_GOLD:
            return await scraper_gold_run(service, run)
        if manifest.get('model') in CLONE_MODELS:
            return await scraper_clone_run(service, run)
        return await replay(service, run)

    live = settings.db_path.resolve()
    path = live.with_name(live.name + ".backtests.sqlite3")
    if path.resolve() == live or (path.exists() and live.exists() and path.samefile(live)):
        raise ValueError("Backtests database cannot use the live journal")
    return BacktestService(BacktestJournal(path), historical, None, worker=worker, live_busy=live_busy,
                           provider_for=provider_for, import_ticks=True)
