"""SystemOne transport with no retries and an independently verified price bound."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_CEILING

from ..kairos.client import KairosError
from ..kairos.parse import validate


@dataclass(frozen=True)
class Tariff:
    model: str
    max_microusd: int
    evidence: str
    provider_preferences: dict | None = None

    def __post_init__(self):
        if type(self.max_microusd) is not int or self.max_microusd <= 0 or not self.evidence.strip():
            raise ValueError("A verified SystemOne maximum price is required")


@dataclass(frozen=True)
class CallInput:
    state: dict
    questions: dict


@dataclass(frozen=True)
class CallOutcome:
    status: str
    parsed: dict = field(default_factory=dict)
    answers: dict = field(default_factory=dict)
    latency_ms: float | None = None
    charge_microusd: int | None = None
    usage: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)
    error: str | None = None


class JevProvider:
    def __init__(self, client, tariff: Tariff):
        if client.max_retries != 0 or client.model != tariff.model:
            raise ValueError("Replay expects a single-attempt client and matched tariff")
        if tariff.provider_preferences is not None and client.provider_preferences != tariff.provider_preferences:
            raise ValueError("SystemOne provider price filter must match the reserved tariff")
        self.client, self.tariff = client, tariff

    @property
    def available(self):
        return self.client.configured

    async def ask(self, payload: CallInput) -> CallOutcome:
        try:
            reply = await self.client.ask(payload.state, payload.questions)
        except KairosError as exc:
            return CallOutcome("error", error=exc.kind)
        usage = reply.usage if isinstance(reply.usage, dict) else {}
        charge = None
        try:
            price = Decimal(str(usage.get("cost")))
            if price.is_finite() and 0 <= price <= 100_000 and usage.get("is_byok") is not True:
                charge = int((price * 1_000_000).to_integral_value(rounding=ROUND_CEILING))
        except (InvalidOperation, ValueError):
            pass
        parsed, issues = validate(reply.answers, payload.questions)
        status = "ok" if {"long_bracket", "short_bracket", "setup_quality"} <= parsed.keys() else "invalid"
        keys = ("request_id", "model", "model_version", "prompt_version", "calibration_version")
        metadata = {k: reply.metadata[k] for k in keys if k in reply.metadata}
        return CallOutcome(status, parsed, reply.answers, reply.latency_ms, charge,
                           {k: usage[k] for k in ("input_tokens", "output_tokens", "prompt_tokens", "completion_tokens",
                                                  "total_tokens", "cost", "is_byok") if k in usage},
                           metadata, "; ".join(issues)[:1000] or None)
