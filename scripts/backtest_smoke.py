"""Isolated MT5-history preview or a single explicitly budgeted real Jev call."""
import argparse
import asyncio
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

from aiohttp import ClientSession

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ctb.backtest.history import HistoryRequest, parse_period
from ctb.backtest.journal import Budget
from ctb.backtest.runtime import open_backtests, runtime_manifest
from ctb.config import TF_PROFILES
from ctb.config import load_settings


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("symbol")
    parser.add_argument("start")
    parser.add_argument("end")
    parser.add_argument("--timeframe", default="15", choices=tuple(TF_PROFILES))
    parser.add_argument("--paid", action="store_true")
    parser.add_argument("--max-cost-microusd", type=int)
    args = parser.parse_args()
    if args.paid and not args.max_cost_microusd:
        parser.error("--paid requires --max-cost-microusd")
    settings = load_settings()
    if settings.venue != "mt5":
        parser.error("A configured MT5 demo bridge is required")
    request = HistoryRequest(args.symbol, parse_period(args.start, args.end, now_ms=int(time.time()*1000)), args.timeframe)
    with TemporaryDirectory(prefix="jev-backtest-smoke-") as directory:
        settings.db_path = Path(directory) / "isolated.db"
        async with ClientSession() as session:
            svc = open_backtests(settings, session)
            try:
                preview = await svc.preview(request, manifest=runtime_manifest(settings, request, None))
                print(json.dumps({k:v for k,v in preview.items() if k != "unknown_ranges"}, indent=2))
                if args.paid:
                    job = await svc.launch(preview["id"], "one-paid-smoke", Budget(1, args.max_cost_microusd))
                    await svc.task
                    result = svc.journal.get(job["id"])
                    calls = svc.journal.calls(job["id"], with_input=False)
                    if len(calls) != 1 or not calls[0]["outcome"] or calls[0]["outcome"]["status"] != "ok":
                        raise SystemExit("Single-call smoke did not produce a valid Jev response")
                    out = calls[0]["outcome"]
                    print(json.dumps({"model": job["manifest"]["model"], "latency_ms": out["latency_ms"],
                                      "confirmed_microusd": out["charge_microusd"],
                                      "uncertain_microusd": calls[0]["uncertain_microusd"],
                                      "status": result["status"]}, indent=2))
            finally:
                await svc.close()


if __name__ == "__main__":
    asyncio.run(main())
