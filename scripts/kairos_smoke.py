"""One live model request with a real market state; prints validation results (never the key).

    .venv/bin/python scripts/kairos_smoke.py EURUSD.pro
    .venv/bin/python scripts/kairos_smoke.py EURUSD.pro --model typesafe/jev-1.13
"""
import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import aiohttp  # noqa: E402

from ctb.config import load_settings  # noqa: E402
from ctb.costs import CostModel  # noqa: E402
from ctb.broker.mt5_mcp import Mt5McpClient  # noqa: E402
from ctb.features import build_state  # noqa: E402
from ctb.kairos.client import KairosError, SystemOneClient  # noqa: E402
from ctb.models import MODELS, get as get_model  # noqa: E402
from ctb.kairos.parse import validate  # noqa: E402
from ctb.kairos.questions import build_questions  # noqa: E402
from ctb.market.mt5 import Mt5Feed  # noqa: E402
from ctb.market.store import MarketStore  # noqa: E402
from ctb.policy import decide  # noqa: E402


async def main(symbol: str, model_id: str | None) -> None:
    spec = get_model(model_id or os.environ.get("CTB_OPENROUTER_MODEL", "typesafe/jev-1.14"))
    if not spec.api_key:
        sys.exit(f"{spec.key_env} is not set (add it to .env or under KEYS). Create a key at {spec.key_url}")
    # CLI symbol overrides the market list for this disposable process only; never saves .env.
    os.environ["CTB_MT5_SYMBOLS"] = symbol
    s = load_settings()
    mcp = Mt5McpClient(s.mt5_command, s.mt5_args, allow_trading=False,
                      timezone_name=s.mt5_timezone, timezone_server=s.mt5_timezone_server)
    store = MarketStore([symbol])
    feed = Mt5Feed(store, mcp)
    try:
        await mcp.start()
        await feed.warmup()
        if store[symbol].ticker.get("quote_stale", True):
            sys.exit("MT5 quote is stale/future-dated; model smoke refused before any paid request")
        costs = CostModel(s)
        costs.quote_fn = lambda name: store[name].ticker
        built = build_state(store, symbol, s, costs=costs.outcome_costs(symbol=symbol))
        if built is None:
            sys.exit("MT5 history is insufficient to build model state")
        state, meta = built
        questions = build_questions(meta["sl_bp"], meta["tp_bp"], meta["horizon_min"])
        async with aiohttp.ClientSession() as session:
            client = SystemOneClient(spec, session, timeout_s=s.kairos_timeout_s)
            try:
                res = await client.ask(state, questions)
            except KairosError as exc:
                sys.exit(f"{spec.label} request failed: {exc.kind}: {exc.message} (status={exc.status}, request_id={exc.request_id})")
            print(f"model {spec.label} ({client.model}), source MT5, symbol {symbol}")
            parsed, issues = validate(res.answers, questions)
            print(f"latency {res.latency_ms:.0f} ms, attempts {res.attempts}, {res.request_bytes} bytes, usage {res.usage}, meta {res.metadata}")
            print("contract issues:", issues or "none")
            print(json.dumps(res.answers, indent=1))
            print("policy:", decide(parsed, meta, s, has_position=False).as_dict())
    finally:
        feed.stop()
        await mcp.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="One paid Jev System One request through OpenRouter.")
    parser.add_argument("symbol", nargs="?", default="EURUSD.pro")
    parser.add_argument("--model", choices=tuple(MODELS), help="Jev version; defaults to CTB_OPENROUTER_MODEL")
    args = parser.parse_args()
    asyncio.run(main(args.symbol, args.model))
