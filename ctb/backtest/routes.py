"""Backtest endpoints. No route accepts live account or broker write parameters."""
from __future__ import annotations

import asyncio
import json
import logging
import time
from functools import wraps

from aiohttp import web

from ..config import TF_PROFILES
from .history import HistoryRequest, backtest_max_days, parse_period
from .journal import Budget, JobError
from .playback import PAGE_LIMIT, playback_page
from .replay import compare_rules
from .replay_models import CHECKPOINT, LAYA, bracket_input, probabilities
from .scraper_gold import SCRAPER_GOLD, SYMBOL as SG_SYMBOL, SYMBOLS as SG_SYMBOLS, TIMEFRAME as SG_TIMEFRAME
from .scraper_clone import CLONES as CLONE_MODELS

ROOT = "/api/backtests"


def register_backtest_routes(app, service, *, catalogue,
                             manifest=lambda request, control, *, calendar_mode, **opts: {
                                 "control_ms": control, "calendar_mode": calendar_mode, **opts},
                              clock=time.time, replay_models=None):
    def handle(fn):
        @wraps(fn)
        async def route(req):
            try:
                svc = service()
                if svc is None:
                    return web.json_response({"error": "backtest_unavailable"}, status=503)
                return await fn(req, svc)
            except JobError as exc:
                code = str(exc)
                status = (404 if code in ("run_not_found", "preview_not_found") else
                          400 if code.startswith("invalid_") else 409)
                return web.json_response({"error": code}, status=status)
            except (TypeError, KeyError, ValueError, json.JSONDecodeError) as exc:
                return web.json_response({"error": "invalid_backtest_request", "detail": str(exc)[:150]}, status=400)
            except PermissionError:
                return web.json_response({"error": "verified_demo_history_required"}, status=403)
            except (RuntimeError, asyncio.TimeoutError):
                logging.getLogger(__name__).exception("Backtest history or worker unavailable")
                return web.json_response({"error": "backtest_source_unavailable"}, status=503)
        return route

    async def json_body(req):
        if req.content_type != "application/json":
            raise web.HTTPUnsupportedMediaType()
        body = await req.json()
        if not isinstance(body, dict):
            raise ValueError("JSON object required")
        return body

    @handle
    async def catalog(req, svc):
        return web.json_response({"symbols": sorted(set(catalogue()) | set(SG_SYMBOLS)), "timeframes": list(TF_PROFILES),
                                  "max_days_by_timeframe": {tf: backtest_max_days(tf) for tf in TF_PROFILES},
                                  "horizon_minutes_by_timeframe": {
                                      tf: int(tf) * p["horizon_bars"] for tf, p in TF_PROFILES.items()}})

    @handle
    async def preview(req, svc):
        data = await json_body(req)
        today = int(clock() * 1000)
        period = parse_period(data["start"], data["end"], now_ms=today)
        spec = HistoryRequest(data["symbol"], period, data["timeframe"])
        model = data.get('model', 'jev')
        if spec.symbol not in catalogue() and not (model == SCRAPER_GOLD and spec.symbol in SG_SYMBOLS) \
                and not (model in CLONE_MODELS and spec.symbol == CLONE_MODELS[model]):
            raise ValueError("Unknown broker symbol")
        calendar_mode = data.get("calendar_mode", "strict")
        if model not in ('jev', LAYA, SCRAPER_GOLD, *CLONE_MODELS):
            raise JobError('invalid_backtest_model')
        if model == LAYA and (spec.symbol, spec.timeframe) != ('EURUSD.pro','15'):
            raise JobError('invalid_laya_scope')
        if model == SCRAPER_GOLD and (spec.symbol not in SG_SYMBOLS or spec.timeframe != SG_TIMEFRAME):
            raise JobError('invalid_scraper_gold_scope')
        if model in CLONE_MODELS and (spec.symbol != CLONE_MODELS[model] or spec.timeframe != SG_TIMEFRAME):
            raise JobError('invalid_scraper_clone_scope')
        if calendar_mode not in ("strict", "disabled"):
            raise ValueError("Calendar mode must be strict or disabled")
        control = None
        if data.get("control"):
            control = parse_period(data["control"], data["control"], now_ms=today).start_ms
            if not period.start_ms < control < period.end_ms:
                raise ValueError("Control must start after tuning and within the period")
        opts = {'model':model} if model != 'jev' else {}
        return web.json_response(await svc.preview(spec, manifest=manifest(spec, control, calendar_mode=calendar_mode, **opts)))

    @handle
    async def launch(req, svc):
        p = await json_body(req)
        return web.json_response(await svc.launch(p["preview_id"], p["idempotency_key"],
                                                  Budget(p["max_calls"], p["max_cost_microusd"])), status=202)

    @handle
    async def runs(req, svc):
        return web.json_response([svc.describe(r) for r in svc.journal.list()])

    @handle
    async def run(req, svc):
        return web.json_response(svc.describe(svc.journal.get(req.match_info["id"])))

    @handle
    async def journal(req, svc):
        limit, cursor = int(req.query.get("limit", 25)), int(req.query.get("cursor", -1))
        if not 1 <= limit <= 100 or not -1 <= cursor <= 100_000:
            raise ValueError("Invalid page")
        ident = req.match_info["id"]
        svc.journal.get(ident)
        rows = svc.journal.steps(ident, limit=limit + 1, cursor=cursor)
        return web.json_response({"rows": rows[:limit],
                                  "next_cursor": rows[limit - 1]["ordinal"] if len(rows) > limit else None})

    @handle
    async def detail(req, svc):
        ident, ordinal = req.match_info["id"], int(req.match_info["ordinal"])
        svc.journal.get(ident)
        rows = svc.journal.steps(ident, cursor=ordinal - 1, limit=1)
        if ordinal < 0 or not rows or rows[0]["ordinal"] != ordinal:
            raise web.HTTPNotFound()
        return web.json_response({"decision": rows[0], "request": svc.journal.call(ident, ordinal)})

    @handle
    async def stop(req, svc):
        return web.json_response(svc.stop(req.match_info["id"]))

    @handle
    async def forecast(req, svc):
        model = (await json_body(req)).get('model') if req.method == 'POST' else req.query.get('model','recorded')
        if model not in ('recorded', LAYA) or (req.method == 'POST' and model != LAYA):
            raise JobError('invalid_forecast_model')
        ident, ordinal = req.match_info['id'], int(req.match_info['ordinal'])
        run = svc.journal.playback_state(ident)
        summary, mf = svc.journal.run_summary(run)
        if (summary['symbol'],summary['timeframe']) != ('EURUSD.pro','15'):
            raise JobError('invalid_forecast_scope')
        if not 0 <= ordinal < run['processed']:
            raise web.HTTPNotFound()
        call = svc.journal.call(ident, ordinal)
        if not call or not call['input']:
            return web.json_response({'status':'missing_input'})
        if model == 'recorded':
            out = call['outcome'] or {}
            try:
                probs = probabilities(out.get('parsed'), 'probs')
            except ValueError:
                return web.json_response({'status':'no_forecast','model':mf.get('model')})
            return web.json_response({'status':'ready','model':mf.get('model'),'brackets':probs})
        payload = bracket_input(call['input'])
        if payload is None:
            return web.json_response({'status':'unsupported_questions','model':CHECKPOINT})
        if replay_models is None:
            return web.json_response({'status':'not_installed','model':CHECKPOINT})
        try:
            value = await replay_models.forecast(payload, compute=req.method == 'POST')
        except (RuntimeError, ValueError, OSError, asyncio.TimeoutError):
            logging.getLogger(__name__).exception('Local replay forecast unavailable')
            return web.json_response({'error':'laya_forecast_unavailable'}, status=503)
        return web.json_response(value)

    @handle
    async def resume(req, svc):
        return web.json_response(await svc.resume(req.match_info["id"]))

    @handle
    async def compare(req, svc):
        p = await json_body(req)
        if p.get("variant") != "positive_explore":
            raise JobError("invalid_variant")
        return web.json_response(compare_rules(svc.journal, req.match_info["id"]))

    def replay_parameters(req):
        cursor = req.query.get("after_ms")
        return {"after_ms": int(cursor) if cursor is not None else None,
                "limit": int(req.query.get("limit", PAGE_LIMIT))}

    @handle
    async def preview_replay(req, svc):
        return web.json_response(playback_page(svc.journal, preview_id=req.match_info["id"], **replay_parameters(req)))

    @handle
    async def run_replay(req, svc):
        return web.json_response(playback_page(svc.journal, run_id=req.match_info["id"], **replay_parameters(req)))

    app.add_routes([
        web.get(ROOT + "/catalog", catalog), web.post(ROOT + "/preview", preview),
        web.get(ROOT + "/runs", runs), web.post(ROOT + "/runs", launch),
        web.get(ROOT + "/runs/{id}", run), web.get(ROOT + "/runs/{id}/journal", journal),
        web.get(ROOT + "/previews/{id}/replay", preview_replay), web.get(ROOT + "/runs/{id}/replay", run_replay),
        web.get(ROOT + "/runs/{id}/journal/{ordinal}", detail),
        web.get(ROOT + "/runs/{id}/forecast/{ordinal}", forecast),
        web.post(ROOT + "/runs/{id}/forecast/{ordinal}", forecast),
        web.post(ROOT + "/runs/{id}/stop", stop), web.post(ROOT + "/runs/{id}/resume", resume),
        web.post(ROOT + "/runs/{id}/compare", compare),
    ])
