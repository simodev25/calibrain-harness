"""Supported Jev models, routed exclusively through OpenRouter's System One API."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

OPENROUTER_BASE_URL = "https://openrouter.ai/api"
DEFAULT_MODEL = "typesafe/jev-1.14"
# A preference, not authorization: the supervisor still requires its own qualified catalogue.
DEFAULT_SUPERVISOR_MODEL = "deepseek/deepseek-v4.1-flash"


@dataclass(frozen=True)
class ModelSpec:
    provider: str
    label: str                    # shown in the terminal
    vendor: str
    key_env: str                  # environment variable holding the API key
    base_url_env: str | None
    default_base_url: str
    model_env: str | None         # environment variable that may override the model id
    default_model: str
    max_questions: int | None     # hard limit per request, if the API has one
    max_payload_bytes: int
    retry_statuses: frozenset[int] = field(default_factory=frozenset)
    supports_news_return: bool = False  # Kairos-only task_profile for headline forecasts
    key_url: str = ""
    key_hint: str = ""

    @property
    def api_key(self) -> str:
        return os.environ.get(self.key_env, "").strip()

    @property
    def base_url(self) -> str:
        return OPENROUTER_BASE_URL

    @property
    def model(self) -> str:
        return self.default_model


MODELS: dict[str, ModelSpec] = {
    f"typesafe/jev-{version}": ModelSpec(
        provider="openrouter", label=f"Jev {version}", vendor="TypeSafe via OpenRouter",
        key_env="OPENROUTER_API_KEY", base_url_env=None, default_base_url=OPENROUTER_BASE_URL,
        model_env=None, default_model=f"typesafe/jev-{version}",
        max_questions=None, max_payload_bytes=32 * 1024 * 1024,
        retry_statuses=frozenset({429, 529, 502, 503, 504}), supports_news_return=False,
        key_url="https://openrouter.ai/settings/keys",
        key_hint="Use an OpenRouter API key. Requests are billed to your OpenRouter account.",
    ) for version in ("1.14", "1.13")
}


def get(model_id: str) -> ModelSpec:
    if model_id not in MODELS:
        raise ValueError(f"unsupported model {model_id!r}; choose one of {', '.join(MODELS)}")
    return MODELS[model_id]
