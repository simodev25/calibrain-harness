from __future__ import annotations

from typing import Callable

from aiohttp import web

from ctb.smc.engine import InsufficientBars
from ctb.smc.service import ActivePlanConflict, LABEL_TO_TF, SmcService, Unsupported, UnknownSymbol

NOT_READY = {"error": "SMC service not ready"}


def public(record: dict, execution: dict | None = None) -> dict:
    """Keep the analytical plan and the broker execution status separate."""
    meta = ("narration", "plan", "updatedAt")
    return {"symbol": record.get("symbol"), "tf": LABEL_TO_TF.get(record.get("timeframe"), ""), "execution": execution,
            "result": {k: v for k, v in record.items() if k not in meta and not k.startswith("_")},
            **{k: record.get(k) for k in meta}}


def register_smc_routes(app: web.Application, service: Callable[[], SmcService | None], *,
                        market_id: Callable[[], str | None] = lambda: None) -> None:
    async def analyze(request: web.Request) -> web.Response:
        svc = service()
        if svc is None:
            return web.json_response(NOT_READY, status=503)
        try:
            body = await request.json()
        except ValueError:
            return web.json_response({"error": "invalid JSON"}, status=400)
        symbol = body.get("symbol") if isinstance(body, dict) else None
        tf = body.get("tf") if isinstance(body, dict) else None
        if not isinstance(symbol, str) or not symbol or not isinstance(tf, str) or not tf:
            return web.json_response({"error": "symbol and tf are required"}, status=400)
        try:
            record = await svc.analyze(symbol, tf)
            return web.json_response(public(record, svc.execution_status(record, market_id())))
        except UnknownSymbol:
            return web.json_response({"error": "Unknown symbol"}, status=404)
        except ActivePlanConflict as exc:
            return web.json_response({"error": str(exc)}, status=409)
        except Unsupported:
            return web.json_response({"error": "Available on 15m, 1H and 4H"}, status=409)
        except InsufficientBars:
            return web.json_response(
                {"error": "Not enough bars yet (need 200 on chart, 100 on HTF)"}, status=409)

    async def get(request: web.Request) -> web.Response:
        svc = service()
        if svc is None:
            return web.json_response(NOT_READY, status=503)
        record = svc.get(request.match_info["symbol"])
        if record is None:
            return web.json_response({"error": "No analysis"}, status=404)
        return web.json_response(public(record, svc.execution_status(record, market_id())))

    async def delete(request: web.Request) -> web.Response:
        svc = service()
        if svc is None:
            return web.json_response(NOT_READY, status=503)
        svc.clear(request.match_info["symbol"])
        return web.json_response({"cleared": True})

    app.router.add_post("/api/smc/analyze", analyze)
    app.router.add_get("/api/smc/{symbol}", get)
    app.router.add_delete("/api/smc/{symbol}", delete)
