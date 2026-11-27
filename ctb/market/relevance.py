"""Conservative shared routing for broker instruments and untrusted RSS data."""
from __future__ import annotations

import math
import re

FIAT = frozenset({"USD", "EUR", "GBP", "JPY", "AUD", "CAD", "CHF", "NZD", "CNY"})
CRYPTO = {
    "BTC": r"btc|bitcoin(?! cash)", "BCH": r"bch|bitcoin cash",
    "ETH": r"eth|ether|ethereum", "LTC": r"ltc|litecoin", "ADA": r"ada|cardano",
    "SOL": r"sol|solana", "XRP": r"xrp|ripple", "DOGE": r"doge|dogecoin", "BNB": r"bnb|binance",
}
ALIASES = {
    "DE30": ("index", ["EUR", "USD"], None), "GB100": ("index", ["GBP", "USD"], None),
    "JP225": ("index", ["JPY", "USD"], None),
    **{s: ("index", ["USD"], None) for s in ("US30", "US100", "US500")},
    "GOLD": ("commodity", ["USD"], "gold"), "SILVER": ("commodity", ["USD"], "silver"),
    "OILWTI": ("commodity", ["USD"], "oil"), "OILBRNT": ("commodity", ["USD"], "oil"),
    "NATGAS": ("commodity", ["USD"], "gas"),
}
BANKS = {
    "USD": r"fed|federal reserve|fomc", "EUR": r"ecb|european central bank",
    "GBP": r"boe|bank of england", "JPY": r"boj|bank of japan",
    "AUD": r"rba|reserve bank of australia", "CAD": r"boc|bank of canada",
    "CHF": r"snb|swiss national bank", "NZD": r"rbnz|reserve bank of new zealand",
    "CNY": r"pboc|people.s bank of china",
}
ECONOMIC = r"interest rates?|rate (?:cut|hike|decision)|monetary|policy|inflation|cpi|gdp|employment|payrolls?|nfp"


def _has(pattern: str, text: str) -> bool:
    return bool(re.search(rf"\b(?:{pattern})\b", text, re.I))


def instrument_profile(symbol: str, instrument: dict | None = None) -> dict | None:
    base = symbol.upper().split(".")[0]
    for asset in CRYPTO:
        if base in (asset+"USD", asset+"USDT"):
            return {"kind": "crypto", "currencies": ["USD"], "crypto_asset": asset, "commodity": None}
    if base in ALIASES:
        kind, currencies, commodity = ALIASES[base]
        return {"kind": kind, "currencies": list(currencies), "crypto_asset": None, "commodity": commodity}
    info = instrument or {}
    pair = [str(info.get("currency_base", "")).upper(), str(info.get("currency_profit", "")).upper()]
    # Two fiat currency fields also occur on non-FX CFDs. Require a broker
    # FOREX/FOREX_NO_LEVERAGE calculation mode for metadata-only aliases.
    if info.get("trade_calc_mode") not in (0, 5) or not all(c in FIAT for c in pair):
        pair = [base[:3], base[3:]] if len(base) == 6 else []
    if len(pair) == 2 and all(c in FIAT for c in pair) and pair[0] != pair[1]:
        return {"kind": "fx", "currencies": pair, "crypto_asset": None, "commodity": None}
    return None


def headline_relevance(title: str, summary: str, symbol: str, instrument: dict | None = None) -> list[str]:
    profile = instrument_profile(symbol, instrument)
    if profile is None:
        return []
    text = f"{title} {summary}"
    reasons = []
    assets = {a for a, pattern in CRYPTO.items() if _has(pattern, text)}
    if profile["kind"] == "crypto":
        if profile["crypto_asset"] in assets:
            reasons.append("asset:"+profile["crypto_asset"])
        if not assets and _has(r"crypto(?:currency)?|stablecoins?", text):
            reasons.append("crypto-wide")
    if _has(ECONOMIC, text):
        for currency in profile["currencies"]:
            if _has(BANKS[currency], text) or _has(currency, text):
                reasons.append("macro:"+currency)
    commodity = profile["commodity"]
    if commodity and _has({"oil": r"crude oil|brent|wti|opec", "gas": r"natural gas",
                          "gold": r"gold", "silver": r"silver"}[commodity], text):
        reasons.append("commodity:"+commodity)
    return reasons


def relevant_headlines(items: list[dict], symbol: str, instrument: dict | None = None, *,
                       now: float, limit: int = 3) -> list[dict]:
    candidates = []
    for item in items:
        stamp = item.get("published_ts")
        if (not isinstance(stamp, (int, float)) or isinstance(stamp, bool)
                or not math.isfinite(stamp) or not 0 <= now-stamp <= 21600):
            continue
        reasons = headline_relevance(item.get("title", ""), item.get("summary", ""), symbol, instrument)
        if reasons:
            candidates.append({**item, "relevance_reasons": reasons})
    seen, result = set(), []
    for item in sorted(candidates, key=lambda n: n["published_ts"], reverse=True):
        key = item.get("link") or item.get("id") or (item.get("source"), item.get("title"))
        if key not in seen:
            seen.add(key)
            result.append(item)
        if len(result) >= limit:
            break
    return result
