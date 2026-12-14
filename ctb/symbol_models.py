"""Model routing for the live watchlist (independent of the Backtest registry)."""

import json

from .models import MODELS

ENV_KEY = "CTB_SYMBOL_MODELS"
GOLD_MODEL = "scraper-gold"
GOLD_SYMBOL = "GOLD.pro"
#: Live Scraper models: one per validated symbol, each with its own tunable geometry
#: (see ``ctb/backtest/scraper_clone.py``). Gold is exact; the others are volatility-scaled.
LIVE_MODELS = {
    'scraper-gold': 'GOLD.pro',
    'scraper-eth': 'ETHUSD',
    'scraper-btc': 'BTCUSD',
    'scraper-sol': 'SOLUSD',
    'scraper-us100': 'US100.pro',
    'scraper-us500': 'US500.pro',
}
LIVE_SYMBOLS = tuple(LIVE_MODELS.values())
MODEL_LABELS = {'scraper-gold': 'Scraper Gold', 'scraper-eth': 'Scraper ETH', 'scraper-btc': 'Scraper BTC',
                'scraper-sol': 'Scraper SOL', 'scraper-us100': 'Scraper US100', 'scraper-us500': 'Scraper US500'}


#: Only a model shown to hold up on executable ticks may trade. The clones are
#: experimental transfers; on real ETH ticks the reference clone is significantly
#: negative (see docs), so they stay in observation until a signal is validated.
VALIDATED_MODELS = frozenset({GOLD_MODEL})


def validated(model: str) -> bool:
    return model in VALIDATED_MODELS


def allowed(symbol: str, model: str, venue: str) -> bool:
    return model in MODELS or (venue == "mt5" and LIVE_MODELS.get(model) == symbol)


def load(raw: str) -> dict[str, str]:
    overrides = json.loads(raw)
    if not isinstance(overrides, dict) or any(
        not symbol or not isinstance(model, str) or not allowed(symbol, model, "mt5")
        for symbol, model in overrides.items()
    ):
        raise ValueError(f"{ENV_KEY} must map exact symbols to supported model IDs")
    return overrides


def encode(overrides: dict[str, str]) -> str:
    return json.dumps(overrides, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def catalogue() -> list[dict]:
    return [
        *({"id": key, "label": spec.label} for key, spec in MODELS.items()),
        *({"id": model, "label": MODEL_LABELS[model], "symbol": symbol, "timeframe": "15"}
          for model, symbol in LIVE_MODELS.items()),
    ]


def gold_status() -> dict[str, str]:
    return {
        "code": "scraper_model",
        "message": "Scraper model: no Jev analysis for this symbol; orders go through the Scraper loop when Auto-trade is on.",
    }
