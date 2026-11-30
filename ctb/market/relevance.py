"""Conservative shared routing for broker instruments and untrusted RSS data."""
from __future__ import annotations

import math
import re
from functools import lru_cache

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


# News aliases only. They are NOT evidence of a calendar provider's coverage.
INDEX_NEWS = {
    'US100': (r'nasdaq[ -]?100|nasdaq futures', 'USD'),
    'US30': (r'dow jones industrial average|dow futures|dow industrials|djia', 'USD'),
    'US500': (r's&p[ -]?500', 'USD'), 'US2000': (r'russell[ -]?2000', 'USD'),
    'DE30': (r'dax(?:[ -]?40)?', 'EUR'), 'EU50': (r'euro stoxx[ -]?50', 'EUR'),
    'FR40': (r'cac[ -]?40', 'EUR'), 'GB100': (r'ftse[ -]?100', 'GBP'),
    'CH20': (r'swiss market index|swiss smi', 'CHF'), 'ES35': (r'ibex[ -]?35', 'EUR'),
    'PL20': (r'wig[ -]?20', 'PLN'), 'JP225': (r'nikkei(?:[ -]?225)?', 'JPY'),
    'AU200': (r'asx[ -]?200', 'AUD'),
}
SECTOR_TERMS = {'oil': r'crude oil|crude (?:prices|stockpiles|inventories)|oil (?:futures|prices|production|exports)|brent|wti|opec',
                'gas': r'natural gas|lng (?:prices|imports|exports|shipments|storage)',
                **{m: rf'spot {m}|{m} (?:prices?|futures|bullion|rallies|slides|climbs|falls|rises)'
                   for m in ('gold','silver')}}


def candidate_reasons(title: str, summary: str, symbol: str, instrument: dict | None = None):
    base = symbol.upper().split('.')[0]
    p = instrument_profile(symbol, instrument) or {}
    currencies = tuple(p.get('currencies', ()))
    return list(_candidate_reasons(title, summary, base, currencies, p.get('crypto_asset'), p.get('commodity')))


@lru_cache(maxsize=16384)
def _candidate_reasons(title, summary, base, currencies, asset, commodity):
    text = f'{title} {summary}'
    reasons = []
    if base in INDEX_NEWS:
        terms, local = INDEX_NEWS[base]
        # Remove incidental uses, not the whole story: a subsequent benchmark move still counts.
        index_text=re.sub(r'\bNikkei (?:Asia|Asian Review)\b',' ',text,flags=re.I)
        index_text=re.sub(rf'\b(?:{terms})[ -]+(?:constituent|member|listed|component|company)\b|'
                          rf'\b(?:constituent|member|component) of (?:the )?(?:{terms})\b',' ',index_text,flags=re.I)
        if _has(terms, index_text):
            reasons.append('index:'+base)
        currencies = (local,) if local == 'USD' else (local, 'USD')
    if commodity and _has(SECTOR_TERMS[commodity], text):
        reasons.append('commodity:'+commodity)
    if asset:
        reasons.extend(r for r in headline_relevance(title, summary, base) if not r.startswith('macro:'))
    if _has(ECONOMIC, text):
        for c in currencies:
            if _has(BANKS.get(c, 'national bank of poland'),text) or (
                    _has(c,text) and _has(r'interest rates?|rate (?:cut|hike|decision)|monetary policy|inflation|cpi|gdp|payrolls?|nfp',text)):
                reasons.append('macro:'+c)
    return tuple(reasons)


def candidate_headlines(items, symbol, instrument=None, *, now, limit=3, since=0):
    result = []
    for row in items:
        pub, seen, expiry = (row.get(k) for k in ('published_ts','first_seen_ts','fresh_until'))
        if not (all(type(v) in (float,int) and math.isfinite(v) for v in (pub,seen,expiry))
                and max(now-21600,since) <= pub <= now and since <= seen <= now <= expiry):
            continue
        reasons = candidate_reasons(row['title'],row.get('summary',''),symbol,instrument)
        if reasons:
            result.append({**row,'relevance_reasons':reasons})
    result.sort(key=lambda r:(-r['published_ts'],r['id']))
    return result[:limit]
