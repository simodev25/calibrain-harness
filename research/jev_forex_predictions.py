"""Future paired prediction primitive, with no scheduler or live entrypoint."""
from __future__ import annotations

import asyncio
import json
import os
import time
from copy import deepcopy
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

import aiohttp

from ctb.kairos.client import KairosError
from ctb.kairos.questions import build_questions
from ctb.models import OPENROUTER_BASE_URL

from .jev_forex_budget import BudgetLedger
from .jev_residual_shadow import BASE_KEY, _CHOICE_QUESTION, Prediction, _aware, _bounded, _choice_probability

RESOLVED = "typesafe/jev-1.14-20261014"
_PROVIDER = {"only": ["typesafe"], "allow_fallbacks": False, "max_price": {"prompt": 0.05, "completion": 0}}
_CHOICE_REAL = _CHOICE_QUESTION | {
    "instructions": _CHOICE_QUESTION["instructions"].replace("synthetic observations", "observations available at the snapshot"),
}


def _wire_payload(state, questions):
    payload = json.dumps({"model": RESOLVED, "state": state, "questions": questions, "provider": _PROVIDER},
                         separators=(",", ":"), allow_nan=False)
    if len(payload.encode()) > 12_000:
        raise ValueError("Jev research envelope exceeds 12,000 bytes")
    return payload


@dataclass(frozen=True)
class _Reply:
    raw: dict
    usage: dict
    answers: dict
    attempts: int = 1


class _ResearchTransport:
    """Single POST with the dated slug; no changes to the production model registry."""

    def __init__(self, session):
        self._session = session

    async def ask(self, state, questions):
        key = os.environ.get("OPENROUTER_API_KEY", "").strip()
        if not key:
            raise KairosError("not_configured", "OPENROUTER_API_KEY is not set")
        if len(questions) != 1:
            raise ValueError("Jev research sends exactly one question")
        async with self._session.post(
            OPENROUTER_BASE_URL + "/v1/systemone", data=_wire_payload(state, questions),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            timeout=aiohttp.ClientTimeout(total=10), allow_redirects=False,
        ) as response:
            if response.status != 200:
                raise KairosError("http", f"HTTP {response.status}", status=response.status)
            data = json.loads(await response.text())
        if not isinstance(data, dict) or not all(isinstance(data.get(k), dict) for k in ("answers", "usage")):
            raise KairosError("malformed_response", "Jev response lacks answers or billing")
        return _Reply(data, data["usage"], data["answers"])


def provider_client(session) -> _ResearchTransport:
    """Prepare a separate transport; construction makes no external request."""
    return _ResearchTransport(session)


async def dispatch_pair(observation, close: datetime, book: BudgetLedger, ask, *, clock=time.time):
    """One bounded A/B attempt per selected observation. A valid C never costs a call."""
    if not _aware(close):
        return None
    bar = close.timestamp()
    now = clock()
    available = observation.get("first_seen_s")
    state = observation.get("state")
    p = observation.get("p_base")
    if not (bar <= now < bar + 30 and _bounded(available, bar, bar + 20) and available <= now
            and observation.get("admissible") is True and observation.get("horizon_min") == 240
            and isinstance(state, dict) and _bounded(p, 0, 1)
            and (state.get("historical_base_rates") or {}).get(BASE_KEY) == p
            and _bounded(observation.get("sl_bp"), 0.0001, 10_000)
            and _bounded(observation.get("tp_bp"), 0.0001, 10_000)):
        return None
    a = {"direction": build_questions(observation["sl_bp"], observation["tp_bp"], 240)["direction"]}
    b = {"residual_direction": _CHOICE_REAL}
    for questions in (a, b):
        try:
            _wire_payload(state, questions)
        except (ValueError, TypeError):
            return None
    symbol = observation["symbol"]
    if not book.reserve(symbol, close):
        return None

    async def once(arm, questions):
        remaining = bar + 30 - clock()
        if remaining <= 0:
            book.settle(symbol, close, arm, Decimal(0))
            return Prediction("late")
        try:
            response = await asyncio.wait_for(ask(deepcopy(state), deepcopy(questions)), timeout=remaining)
        except Exception:
            # A timeout may already have been billed. Do not retry or free the reservation.
            book.settle(symbol, close, arm, None)
            return Prediction("error")
        received = datetime.fromtimestamp(clock(), UTC)
        meta = response.raw
        identity = (meta.get("model") == RESOLVED and meta.get("provider") == "TypeSafe"
                    and bool(meta.get("id")) and response.attempts == 1)
        cost = response.usage.get("cost")
        bill = Decimal(str(cost)) if identity and type(cost) in (int, float) else None
        if not book.settle(symbol, close, arm, bill):
            return Prediction("error", received_at=received)
        if received.timestamp() > bar + 30:
            return Prediction("late", received_at=received)
        if meta.get("truncated", False) is not False:
            return Prediction("invalid", received_at=received)
        key, = questions
        answer = response.answers.get(key) if response.answers.keys() == questions.keys() else None
        if arm == "A":
            v = answer.get("noul") if isinstance(answer, dict) and answer.get("type") == "noul" else None
            value = float(v) if _bounded(v, 0, 1) else None
        else:
            value = _choice_probability(p, answer)
        return Prediction("ok" if value is not None else "invalid", value, received)

    plain, correction = await asyncio.gather(once("A", a), once("B", b))
    return {"A": plain, "B": correction, "C": Prediction("ok", p, datetime.fromtimestamp(available, UTC))}
