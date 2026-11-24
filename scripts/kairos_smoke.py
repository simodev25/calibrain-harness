"""One live model request with a real market state; prints validation results (never the key).

    .venv/bin/python scripts/kairos_smoke.py SOLUSDT  # selected Jev via OpenRouter
    .venv/bin/python scripts/kairos_smoke.py SOLUSDT --model typesafe/jev-1.13
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import aiohttp  # noqa: E402

from ctb.config import load_settings  # noqa: E402
from ctb.features import build_state  # noqa: E402
from ctb.kairos.client import KairosError, SystemOneClient  # noqa: E402
from ctb.models import MODELS, get as get_model  # noqa: E402
from ctb.kairos.parse import validate  # noqa: E402
from ctb.kairos.questions import build_questions  # noqa: E402
from ctb.market.bybit_public import BybitPublicFeed  # noqa: E402
from ctb.market.store import MarketStore  # noqa: E402
from ctb.policy import decide  # noqa: E402


async def main(symbol: str, model_id: str | None) -> None:
    s = load_settings()
    spec = get_model(model_id or s.model_id)
    if not spec.api_key:
        sys.exit(f"{spec.key_env} is not set (add it to .env or under KEYS). Create a key at {spec.key_url}")
    syms = sorted({symbol, "BTCUSDT"})
    s.symbols = syms
    async with aiohttp.ClientSession() as session:
        store = MarketStore(syms)
        await BybitPublicFeed(store, session).warmup()
        state, meta = build_state(store, symbol, s)
        questions = build_questions(meta["sl_bp"], meta["tp_bp"], meta["horizon_min"])
        client = SystemOneClient(spec, session, timeout_s=s.kairos_timeout_s)
        try:
            res = await client.ask(state, questions)
        except KairosError as exc:
            sys.exit(f"{spec.label} request failed: {exc} (status={exc.status}, request_id={exc.request_id})")
        print(f"model {spec.label} ({client.model})")
        parsed, issues = validate(res.answers, questions)
        print(f"latency {res.latency_ms:.0f} ms, attempts {res.attempts}, {res.request_bytes} bytes, usage {res.usage}, meta {res.metadata}")
        print("contract issues:", issues or "none")
        print(json.dumps(res.answers, indent=1))
        print("policy:", decide(parsed, meta, s, has_position=False).as_dict())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="One paid Jev System One request through OpenRouter.")
    parser.add_argument("symbol", nargs="?", default="BTCUSDT")
    parser.add_argument("--model", choices=tuple(MODELS), help="Jev version; defaults to CTB_OPENROUTER_MODEL")
    args = parser.parse_args()
    asyncio.run(main(args.symbol.upper(), args.model))
