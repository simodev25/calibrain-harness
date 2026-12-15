"""OpenRouter narration of an engine result; rewrites text fields only."""
from __future__ import annotations

import asyncio
import json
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
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?(%?)")
INSTRUCTIONS = (
    "You write short English commentary for a smart-money chart analysis. This is analysis only. "
    "The JSON you receive is the engine result without text fields; describe it faithfully. "
    "Use only prices present in the JSON; never invent, round into new levels, or compute new prices. "
    "Give no advice to trade real money. Keep every field under 400 characters. "
    "Return insights as at most 3 short strings."
)
_STR = {"type": "string", "maxLength": 400}
SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": [*TEXT_KEYS, "marketStatus"],
    "properties": {
        "setupName": _STR, "headline": _STR, "recommendationDetail": _STR,
        "insights": {"type": "array", "maxItems": 3, "items": _STR},
        "marketStatus": {"type": "object", "additionalProperties": False, "required": list(STATUS_KEYS),
                         "properties": {k: _STR for k in STATUS_KEYS}},
    },
}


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


def cited_prices_ok(texts: dict, result: dict) -> bool:
    allowed: list[float] = []
    _collect(result, allowed)
    for k in ("riskReward", "confidence"):
        v = result.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            allowed.append(float(v))
    for text in _strings(texts):
        for m in NUMBER.finditer(text):
            if m.group(1):
                continue
            token = m.group(0).replace(",", "")
            digits = len(token.replace(".", ""))
            if "." not in token and digits < 4:
                continue
            decimals = len(token.split(".")[1]) if "." in token else 0
            value, tol = float(token), 10.0 ** -decimals + 1e-9
            if not any(abs(value - a) <= tol for a in allowed):
                return False
    return True


def _valid(t) -> bool:
    if not isinstance(t, dict) or set(t) != {*TEXT_KEYS, "marketStatus"}:
        return False
    ms = t["marketStatus"]
    return (all(isinstance(t[k], str) for k in TEXT_KEYS if k != "insights")
            and isinstance(t["insights"], list) and len(t["insights"]) <= 3
            and all(isinstance(s, str) for s in t["insights"])
            and isinstance(ms, dict) and set(ms) == set(STATUS_KEYS)
            and all(isinstance(ms[k], str) for k in STATUS_KEYS))


def _without_text(result: dict) -> dict:
    out = {k: v for k, v in result.items() if k not in TEXT_KEYS}
    if isinstance(out.get("marketStatus"), dict):
        out["marketStatus"] = {k: v for k, v in out["marketStatus"].items() if k not in STATUS_KEYS}
    return out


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
        if not _valid(texts):
            raise NarrationUnavailable("provider_invalid_response")
        if not cited_prices_ok(texts, result):
            raise NarrationUnavailable("invented_price")
        return texts
