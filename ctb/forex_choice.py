"""Bounded demo-only Jev choice pilot. Does not have an order client."""
from __future__ import annotations

import asyncio
import json
import math
import os
import sqlite3
import time
from contextlib import closing
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction

import aiohttp

from .models import OPENROUTER_BASE_URL

VERSION = "choice-margin-v1"
MODEL = "typesafe/jev-1.14"
RESOLVED = "typesafe/jev-1.14-20261014"
MARKETS = frozenset(f"{s}.pro" for s in (
    "AUDCAD", "AUDCHF", "AUDUSD", "CADCHF", "CHFJPY", "EURAUD", "EURCAD", "EURCHF", "EURGBP",
    "EURJPY", "EURUSD", "GBPCAD", "GBPCHF", "GBPUSD", "USDCAD", "USDCHF", "USDJPY",
))
BASE_KEY = "price_higher_at_horizon"
QUESTION = {
    "type": "choice",
    "instructions": (
        "Using only the observations available at the snapshot, judge whether the probability that the price is higher in "
        "240 minutes should be revised relative to historical_base_rates.price_higher_at_horizon. "
        "Do not estimate an absolute probability or perform arithmetic."
    ),
    "criteria": {
        "revise_down": ("The current observations are clearly more bearish than historical conditions and support "
                        "lowering the probability of finishing higher."),
        "keep_base": "Current evidence is weak, absent, or conflicting, so keep the historical probability unchanged.",
        "revise_up": ("The current observations are clearly more bullish than historical conditions and support "
                      "raising the probability of finishing higher."),
    },
}
PROVIDER = {"only": ["typesafe"], "allow_fallbacks": False, "max_price": {"prompt": 0.05, "completion": 0}}
_APP_ID = 0x4A464331  # JFC1
_CALLS = 3400
_COST = Decimal("0.001")
_TREND = (
    "return_last_bar_pct", "return_last_12_bars_pct", "price_vs_ema20_pct", "price_vs_ema50_pct",
    "price_vs_ema200_pct", "ema20_vs_ema50_pct", "rsi14", "adx14", "di_plus_minus_di",
    "macd_hist_pct_of_price", "atr14_pct", "bb_width_pct", "volume_vs_20bar_avg",
)


def _finite(x):
    return (type(x) is int and x.bit_length() <= 53) or (type(x) is float and math.isfinite(x))


def _prob(x):
    return _finite(x) and 0 <= x <= 1


def in_scope(symbol, model, tf, horizon):
    return symbol in MARKETS and model == MODEL and tf == "15" and horizon == 240


def choice_probability(base, answer):
    """The frozen choice-margin-v1 conversion; invalid means no prediction."""
    if not _prob(base) or not isinstance(answer, dict) or answer.get("type") != "choice":
        return None
    probs, winner = answer.get("probabilities"), answer.get("choice")
    if (not isinstance(probs, dict) or probs.keys() != QUESTION["criteria"].keys()
            or not all(_prob(p) for p in probs.values()) or not isinstance(winner, str) or winner not in probs):
        return None
    weights = {key: Fraction(str(value)) for key, value in probs.items()}
    total = sum(weights.values())
    if not Fraction("0.998") <= total <= Fraction("1.002") or weights[winner] != max(weights.values()):
        return None
    down, keep, up = (weights[key] / total for key in ("revise_down", "keep_base", "revise_up"))
    margin = max(0, up - max(down, keep)) - max(0, down - max(up, keep))
    b = Fraction(str(base))
    return float(b + min(Fraction("0.10"), b, 1 - b) * margin)


@dataclass(frozen=True)
class Assessment:
    status: str
    base: float | None = None
    p: float | None = None
    cost: str | None = None

    def agrees(self, side, margin):
        if self.status != "ok" or not _prob(self.p) or not _prob(margin) or margin > 0.5 or self.p == 0.5:
            return False
        return (side == "long" and self.p >= 0.5 + margin) or (side == "short" and self.p <= 0.5 - margin)


def _state(symbol, raw):
    rates, trend = (raw.get(k) for k in ("historical_base_rates", "trend_by_timeframe"))
    base, price = rates.get(BASE_KEY) if isinstance(rates, dict) else None, raw.get("last_price")
    if not (_prob(base) and _finite(price) and price > 0 and isinstance(trend, dict)):
        return None
    clean = {}
    for tf in ("5m", "15m", "1h", "4h"):
        block = trend.get(tf)
        if isinstance(block, dict):
            clean[tf] = {k: block[k] for k in _TREND if _finite(block.get(k))}
    if "return_last_bar_pct" not in clean.get("15m", {}):
        return None
    return {"instrument": symbol, "last_price": price, "decision_timeframe": "15m",
            "historical_base_rates": {BASE_KEY: base}, "trend_by_timeframe": clean}


def _open(path):
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        fd = None
    if fd is not None:
        os.close(fd)
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True, timeout=0.25)
    try:
        if fd is not None:
            db.executescript(f"""
                BEGIN IMMEDIATE;
                PRAGMA application_id = {_APP_ID};
                CREATE TABLE calls (symbol TEXT, bar INTEGER, cost TEXT, PRIMARY KEY(symbol, bar));
                COMMIT;
            """)
        elif db.execute("PRAGMA application_id").fetchone()[0] != _APP_ID:
            raise ValueError("not a Forex choice pilot journal")
    except BaseException:
        db.close()
        raise
    return db


def _reserve(path, symbol, bar):
    with closing(_open(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        total, pending = db.execute("SELECT count(*), count(*)-count(cost) FROM calls").fetchone()
        if pending or total >= _CALLS:
            return False
        return db.execute("INSERT OR IGNORE INTO calls(symbol, bar) VALUES (?, ?)", (symbol, bar)).rowcount == 1


def _settle(path, symbol, bar, cost):
    with closing(_open(path)) as db, db:
        return db.execute("UPDATE calls SET cost=? WHERE symbol=? AND bar=? AND cost IS NULL",
                          (str(cost), symbol, bar)).rowcount == 1


def _verified_cost(data):
    if (not isinstance(data, dict) or data.get("model") != RESOLVED or data.get("provider") != "TypeSafe"
            or not isinstance(data.get("id"), str) or not data["id"] or not isinstance(data.get("usage"), dict)):
        return None
    cost = data["usage"].get("cost")
    bill = Decimal(str(cost)) if _finite(cost) else None
    return bill if bill is not None and 0 <= bill <= _COST else None


async def assess(session, path, symbol, bar_ms, state, *, ready, clock=time.time):
    """Request a veto signal once, leaving at least one second for broker execution."""
    if not ready():
        return Assessment("scope_unverified")
    if symbol not in MARKETS or type(bar_ms) is not int or bar_ms <= 0 or bar_ms % 900_000:
        return Assessment("invalid_bar")
    bar = bar_ms // 1000
    deadline = bar + 29
    if not bar <= clock() < deadline:
        return Assessment("expired")
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    snapshot = _state(symbol, state)
    if not key or session is None or snapshot is None:
        return Assessment("unavailable")
    base = snapshot["historical_base_rates"][BASE_KEY]
    payload = json.dumps({"model": RESOLVED, "provider": PROVIDER, "state": snapshot,
                          "questions": {"residual_direction": QUESTION}}, separators=(",", ":"), allow_nan=False)
    if len(payload.encode()) > 12_000:
        return Assessment("unavailable", base)
    try:
        if not _reserve(path, symbol, bar):
            return Assessment("budget_or_duplicate", base)
        async with asyncio.timeout(min(3, deadline-clock())):
            if not ready() or not bar <= clock() < deadline:
                _settle(path, symbol, bar, 0)
                return Assessment("scope_unverified", base)
            async with session.post(OPENROUTER_BASE_URL+"/v1/systemone", data=payload, allow_redirects=False,
                                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}) as reply:
                if reply.status != 200:
                    return Assessment("billing_unverified", base)
                data = json.loads(await reply.text())
        bill = _verified_cost(data)
        if bill is None or not _settle(path, symbol, bar, bill):
            return Assessment("billing_unverified", base)
    except (aiohttp.ClientError, TimeoutError, OSError, sqlite3.Error, ValueError):
        return Assessment("billing_unverified", base)
    if not bar <= clock() <= deadline or not ready():
        return Assessment("expired_or_scope_changed", base, cost=str(bill))
    answers = data.get("answers")
    p = (choice_probability(base, answers["residual_direction"])
         if isinstance(answers, dict) and list(answers) == ["residual_direction"]
         and data.get("truncated", False) is False else None)
    return Assessment("ok" if p is not None else "invalid", base, p, str(bill))
