"""OpenRouter narration of an engine result; rewrites text fields only."""
from __future__ import annotations

import asyncio
import json
import math
import re
from typing import Callable

import aiohttp

from ..models import DEFAULT_SUPERVISOR_MODEL, OPENROUTER_BASE_URL

NARRATION_MODEL = DEFAULT_SUPERVISOR_MODEL
PRICE_LIMIT = {"prompt": .15, "completion": .70}
MAX_RESPONSE_BYTES = 64*1024
PRICE_KEYS = frozenset((
    "price", "entry", "stopLoss", "takeProfit1", "takeProfit2", "top", "bottom", "high", "low",
    "equilibrium", "drawPrice", "awaitingSweepPrice", "sweepLevel", "raidExtreme", "confirmLevel"))
TEXT_KEYS = ("setupName", "headline", "insights", "recommendationDetail")
STATUS_KEYS = ("title", "headline", "detail", "waitingFor")
NUMBER = re.compile(r"(?<![A-Za-z\d.,])\d[\d,]*(?:\.\d+)?(%?)(?![A-Za-z\d])")
SNAKE = re.compile(r"\b[a-z]+_[a-z_]+\b")
BANNED = re.compile(r"json|engine", re.I)
INSTRUCTIONS = (
    "You are an experienced smart-money trader writing a short chart note for another trader. "
    "This is analysis only; give no advice to trade real money. "
    "You receive the current read of the chart: bias, stage, liquidity, zones and levels. Describe it faithfully. "
    "Use only prices present in the input, exactly as given; never invent, round into new levels, or compute prices. "
    "Write plain trading English. Never output snake_case identifiers or field names, never mention JSON, "
    "data, inputs or any engine, and never say that a value is empty, missing or zero. "
    "Fields: setupName is 3-6 words in Title Case naming the pattern, the bias and the zone, "
    "for example Bearish FVG Retracement. headline is one short sentence on what price is doing. "
    "recommendationDetail says what to wait for before acting, for example wait for price to retrace into the zone. "
    "insights are 1 to 3 short observations, one idea each. marketStatus.title is a few words on the current "
    "stage, marketStatus.headline one short sentence, marketStatus.detail one sentence with the key level, "
    "marketStatus.waitingFor names the next event to watch. Keep every field under 400 characters."
)
_STR = {"type": "string", "minLength": 3, "maxLength": 400}
SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": [*TEXT_KEYS, "marketStatus"],
    "properties": {
        "setupName": _STR, "headline": _STR, "recommendationDetail": _STR,
        "insights": {"type": "array", "minItems": 1, "maxItems": 3, "items": _STR},
        "marketStatus": {"type": "object", "additionalProperties": False, "required": list(STATUS_KEYS),
                         "properties": {k: _STR for k in STATUS_KEYS}},
    },
}
LABELS = {
    "stage": {"no_direction": "No clear direction", "awaiting_sweep": "Waiting for a liquidity sweep",
              "awaiting_shift": "Waiting for a structure shift", "awaiting_zone": "Waiting for an entry zone",
              "awaiting_retrace": "Waiting for a retracement into the zone", "ready": "Plan ready"},
    "recommendation": {"wait_for_retracement": "Wait for a retracement", "enter_on_zone": "Enter on the zone"},
    "verdictLabel": {"WAIT": "Wait", "BUY": "Buy", "SELL": "Sell"},
    "type": {"fvg": "Fair Value Gap", "ob": "Order Block"},
    "kind": {"mss": "Market structure shift", "bos": "Break of structure"},
}
_TREND = {"bullish": "Bullish", "bearish": "Bearish", "sideways": "Sideways", "bull": "Bullish", "bear": "Bearish"}
for _k in ("htf", "htfBias", "trend", "bias"):
    LABELS[_k] = _TREND
DROP_KEYS = frozenset(("id", "headlineFrom", "narration", "plan", "updatedAt", "drawnWait", "createdAt"))
class NarrationUnavailable(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def _collect(node, out: list[float]) -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            if k in PRICE_KEYS and isinstance(v, (int, float)) and not isinstance(v, bool):
                out.append(float(v))
            else:
                _collect(v, out)
    elif isinstance(node, list):
        for v in node:
            _collect(v, out)


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from _strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v)


def cited_prices_ok(texts, result: dict) -> bool:
    allowed: list[float] = []
    _collect(result, allowed)
    for k in ("riskReward", "confidence"):
        v = result.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            allowed.append(float(v))
    tol = 10.0 ** -int(result.get("decimals", 2)) / 2 + 1e-9
    for text in _strings(texts):
        for m in NUMBER.finditer(text):
            if m.group(1):
                continue
            token = m.group(0).replace(",", "")
            if "." not in token and len(token) <= 2:
                continue
            value = float(token)
            if any(abs(value - a) <= tol for a in allowed):
                continue
            if "." not in token and any(value in (math.floor(a), round(a)) for a in allowed if a >= 1000):
                continue
            return False
    return True


def _clean(text, result: dict) -> str | None:
    if not isinstance(text, str) or len(text.strip()) < 3:
        return None
    if SNAKE.search(text) or BANNED.search(text) or not cited_prices_ok(text, result):
        return None
    return text.strip()


def accepted(t, result: dict) -> dict:
    """Model fields that pass validation; a rejected field is omitted so its template stays."""
    if not isinstance(t, dict):
        raise NarrationUnavailable("provider_invalid_response")
    out: dict = {}
    for k in TEXT_KEYS:
        if k == "insights":
            items = t.get(k) if isinstance(t.get(k), list) else []
            kept = [x for x in (_clean(i, result) for i in items[:3]) if x]
            if kept:
                out[k] = kept
        elif (v := _clean(t.get(k), result)) is not None:
            out[k] = v
    ms = t.get("marketStatus") if isinstance(t.get("marketStatus"), dict) else {}
    status = {k: v for k in STATUS_KEYS if (v := _clean(ms.get(k), result)) is not None}
    if status:
        out["marketStatus"] = status
    if not out:
        raise NarrationUnavailable("rejected_text")
    return out


def _humanize(node, key=None):
    if isinstance(node, dict):
        return {k: _humanize(v, k) for k, v in node.items() if k not in DROP_KEYS}
    if isinstance(node, list):
        return [_humanize(v, key) for v in node]
    if isinstance(node, str):
        label = LABELS.get(key, {}).get(node)
        if label:
            return label
        return node.replace("_", " ") if SNAKE.search(node) else node
    return node


def _without_text(result: dict) -> dict:
    out = {k: v for k, v in result.items() if k not in TEXT_KEYS}
    if isinstance(out.get("marketStatus"), dict):
        out["marketStatus"] = {k: v for k, v in out["marketStatus"].items() if k not in STATUS_KEYS}
    return _humanize(out)


class SmcNarrator:
    def __init__(self, session: aiohttp.ClientSession, key_getter: Callable[[], str], timeout_s: float = 20):
        self.session, self.key_getter, self.timeout_s = session, key_getter, timeout_s

    async def narrate(self, result: dict) -> dict:
        key = self.key_getter()
        if not key:
            raise NarrationUnavailable("model_key_missing")
        context = json.dumps(_without_text(result), ensure_ascii=True, allow_nan=False)
        body = {"model": NARRATION_MODEL, "max_tokens": 900,
                "messages": [{"role": "system", "content": INSTRUCTIONS}, {"role": "user", "content": context}],
                "provider": {"require_parameters": True, "allow_fallbacks": False, "max_price": PRICE_LIMIT},
                "reasoning": {"effort": "none"},
                "response_format": {"type": "json_schema", "json_schema": {
                    "name": "smc_narration", "strict": True, "schema": SCHEMA}}}
        try:
            async with self.session.post(OPENROUTER_BASE_URL+"/v1/chat/completions", json=body,
                                         headers={"Authorization": f"Bearer {key}"},
                                         timeout=aiohttp.ClientTimeout(total=self.timeout_s, connect=10),
                                         allow_redirects=False) as response:
                if response.status == 429:
                    raise NarrationUnavailable("provider_rate_limited")
                if response.status >= 500:
                    raise NarrationUnavailable("provider_unavailable")
                if response.status != 200:
                    raise NarrationUnavailable("provider_refused")
                data = bytearray()
                async for chunk in response.content.iter_chunked(4096):
                    data.extend(chunk)
                    if len(data) > MAX_RESPONSE_BYTES:
                        raise NarrationUnavailable("provider_invalid_response")
        except asyncio.TimeoutError:
            raise NarrationUnavailable("provider_timeout") from None
        except aiohttp.ClientError:
            raise NarrationUnavailable("provider_unavailable") from None
        try:
            (choice,) = json.loads(data)["choices"]
            if choice.get("finish_reason") == "length":
                raise NarrationUnavailable("provider_output_truncated")
            message = choice["message"]
            if choice.get("finish_reason") != "stop" or message.get("refusal") or message.get("tool_calls"):
                raise ValueError
            texts = json.loads(message["content"])
        except (KeyError, TypeError, AttributeError, ValueError):
            raise NarrationUnavailable("provider_invalid_response") from None
        return accepted(texts, result)
