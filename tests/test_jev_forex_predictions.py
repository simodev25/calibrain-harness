import asyncio
import json
from types import SimpleNamespace

import pytest

from ctb.kairos.client import KairosError
from research import jev_forex_predictions as pred
from research.jev_forex_budget import BudgetLedger
from test_jev_forex_budget import START

BAR = int(START.timestamp())


def observation(**changes):
    return {
        "symbol": "EURUSD.pro", "admissible": True, "first_seen_s": BAR + 10, "horizon_min": 240,
        "sl_bp": 10, "tp_bp": 20, "p_base": 0.48,
        "state": {"last_price": 1.2, "historical_base_rates": {"price_higher_at_horizon": 0.48}},
    } | changes


def test_dispatch_paired_single_question_and_no_charged_retry(tmp_path):
    calls = []

    async def ask(state, questions):
        assert state["last_price"] == 1.2
        state["last_price"] = 99
        key, = questions
        calls.append(key)
        answer = {"type": "noul", "noul": 0.45} if key == "direction" else {
            "type": "choice", "choice": "revise_up",
            "probabilities": {"revise_up": 1, "keep_base": 0, "revise_down": 0},
        }
        return SimpleNamespace(
            raw={"model": "typesafe/jev-1.14-20261014", "provider": "TypeSafe", "id": f"test-{key}"},
            answers={key: answer}, usage={"cost": 0.000022218}, attempts=1,
        )

    with BudgetLedger(tmp_path / "budget.db") as book:
        rows = asyncio.run(pred.dispatch_pair(observation(), START, book, ask, clock=lambda: BAR + 12))
        assert asyncio.run(pred.dispatch_pair(observation(), START, book, ask, clock=lambda: BAR + 12)) is None
        assert book.summary()["known_cost_usd"] == "0.000044436"
    assert sorted(calls) == ["direction", "residual_direction"]
    assert {k: v.p for k, v in rows.items()} == {"A": 0.45, "B": 0.58, "C": 0.48}


def test_dispatch_refuses_early_future_late_or_oversized_states_before_side_effects(tmp_path):
    async def ask(*_):
        raise AssertionError("an ineligible state reached transport")

    with BudgetLedger(tmp_path / "budget.db") as book:
        for row, now in ((observation(), BAR-1), (observation(), BAR+30), (observation(first_seen_s=BAR+21), BAR+22),
                         (observation(horizon_min=120), BAR+12), (observation(state={
                             "last_price": 1.2, "historical_base_rates": {"price_higher_at_horizon": 0.48},
                             "too_large": "x"*12_000,
                         }), BAR+12)):
            assert asyncio.run(pred.dispatch_pair(row, START, book, ask, clock=lambda: now)) is None
        assert book.summary()["reserved_calls"] == 0


def test_dispatch_halts_budget_on_unknown_charge_or_provider(tmp_path):
    async def ask(_, questions):
        key, = questions
        return SimpleNamespace(raw={"model": "unknown", "provider": "TypeSafe", "id": "test"},
                               answers={key: {}}, usage={"cost": 0.00002}, attempts=1)

    with BudgetLedger(tmp_path / "budget.db") as book:
        out = asyncio.run(pred.dispatch_pair(observation(), START, book, ask, clock=lambda: BAR + 12))
        assert out["A"].status == out["B"].status == "error"
        assert out["C"].p == 0.48
        assert book.summary()["halted"]


@pytest.mark.parametrize("http_status", [200, 429])
def test_provider_sends_the_dated_model_once_even_on_rate_limit(monkeypatch, http_status):
    sent = []

    class HttpResponse:
        status = http_status

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            return None

        async def text(self):
            return json.dumps({"id": "request", "provider": "TypeSafe", "model": "typesafe/jev-1.14-20261014",
                               "answers": {"direction": {"type": "noul", "noul": 0.5}}, "usage": {"cost": 0.00002}})

    def post(url, **kwargs):
        sent.append((url, kwargs))
        return HttpResponse()

    monkeypatch.setenv("OPENROUTER_API_KEY", "fixture-key-not-used-on-network")
    client = pred.provider_client(SimpleNamespace(post=post))
    call = client.ask({"last_price": 1.2}, {"direction": {"type": "noul", "instructions": "Higher?"}})
    if http_status == 200:
        assert asyncio.run(call).answers["direction"]["noul"] == 0.5
    else:
        with pytest.raises(KairosError, match="429"):
            asyncio.run(call)
    (url, kwargs), = sent
    assert url == "https://openrouter.ai/api/v1/systemone"
    assert kwargs["allow_redirects"] is False
    envelope = json.loads(kwargs["data"])
    assert envelope["model"] == "typesafe/jev-1.14-20261014"
    assert envelope["provider"] == {"only": ["typesafe"], "allow_fallbacks": False,
                                    "max_price": {"prompt": 0.05, "completion": 0}}


def test_dispatch_does_not_score_a_provider_truncated_state(tmp_path):
    async def ask(_, questions):
        key, = questions
        return SimpleNamespace(
            raw={"model": "typesafe/jev-1.14-20261014", "provider": "TypeSafe", "id": f"test-{key}",
                 "truncated": key == "direction"},
            answers={key: {"type": "noul", "noul": 0.7}}, usage={"cost": 0.00002}, attempts=1,
        )

    with BudgetLedger(tmp_path / "budget.db") as book:
        rows = asyncio.run(pred.dispatch_pair(observation(), START, book, ask, clock=lambda: BAR + 12))
        assert rows["A"].status == "invalid" and rows["A"].p is None
        assert rows["C"].p == 0.48
        assert book.summary()["known_cost_usd"] == "0.00004"
