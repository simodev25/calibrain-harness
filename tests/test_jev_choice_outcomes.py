import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from research import jev_choice_outcomes as out
from research import jev_forex_observer as obs
from research.jev_choice_shadow import ChoicePrediction, ChoiceShadowStore, ChoiceSnapshot
from research.jev_forex_observer import Study
from test_jev_choice_budget import START
from test_jev_forex_observer import MARKET

RUN = "choice-2027-01"
BAR = int(START.timestamp())
CLOSE = datetime.fromtimestamp(BAR, UTC)
MATURE = CLOSE + timedelta(minutes=240)


def snapshot(**changes):
    row = ChoiceSnapshot(
        id="7", symbol="EURUSD.pro", account_id=MARKET, account_mode="demo",
        model_id="typesafe/jev-1.14", tf="15", horizon_min=240,
        bar_close_at=CLOSE, available_at=CLOSE + timedelta(seconds=5),
        state={"instrument": "EURUSD.pro", "last_price": 1.2,
               "historical_base_rates": {"price_higher_at_horizon": 0.47}},
        p_base=0.47, reference_price=1.2, events=("range_break_up",), hard_gates=(),
        quality_gates=(), model_drift=False, quote={"bid": 1.1999, "ask": 1.2001},
    )
    return replace(row, **changes)


def quote(symbol="EURUSD.pro", *, bid=1.2009, ask=1.2011, seen=None, stale=False,
          connected=True, age=0.3, source="mt5"):
    seen = seen or MATURE + timedelta(seconds=3)
    return {"source": source, "symbol": symbol, "ticker": {
        "bid1Price": bid, "ask1Price": ask, "quote_time_s": seen.timestamp() - age,
        "quote_stale": stale, "feed_connected": connected}}


class Clock:
    def __init__(self, now):
        self.now = float(now)

    def __call__(self):
        return self.now

    async def wait(self, seconds):
        self.now += seconds


class Source:
    def __init__(self, clock, *, mode="demo", payload=None):
        self.clock, self.mode, self.payload = clock, mode, payload
        self.market_calls = []
        self.mt5_calls = 0

    async def mt5(self):
        self.mt5_calls += 1
        return {"connected": True, "market_id": MARKET, "mode": self.mode, "error": None,
                "time_basis": {"timezone": "Europe/Warsaw", "server": "OANDATMS-MT5"}}

    async def market(self, symbol):
        self.market_calls.append(symbol)
        if self.payload is None:
            raise obs.SourceUnavailable("no market")
        return self.payload


def matured_store(tmp_path, *, status="ok", symbol="EURUSD.pro"):
    store = ChoiceShadowStore(tmp_path / "shadow.db")
    store.reserve(RUN, snapshot(symbol=symbol), CLOSE + timedelta(seconds=30))
    prediction = ChoicePrediction(status, 0.51, CLOSE + timedelta(seconds=7)) if status == "ok" \
        else ChoicePrediction(status)
    store.finish(RUN, "7", prediction)
    return store


def test_label_from_quote_uses_midpoint_against_the_frozen_reference():
    at = MATURE + timedelta(seconds=3)
    outcome = out.label_from_quote(snapshot(), quote(seen=at), at)
    assert outcome.direction == 1
    assert (outcome.bid, outcome.ask) == (1.2009, 1.2011)
    assert outcome.midpoint == pytest.approx(1.201)
    assert outcome.observed_at == at
    assert outcome.source_time_s == pytest.approx(at.timestamp() - 0.3)


def test_label_from_quote_equal_or_lower_price_is_not_higher():
    at = MATURE + timedelta(seconds=3)
    assert out.label_from_quote(snapshot(), quote(bid=1.1999, ask=1.2001, seen=at), at).direction == 0
    assert out.label_from_quote(snapshot(), quote(bid=1.1989, ask=1.1991, seen=at), at).direction == 0


def test_label_from_quote_rejects_invalid_windows_and_quotes():
    snap = snapshot()
    at = MATURE + timedelta(seconds=3)
    assert out.label_from_quote(snap, quote(seen=at), MATURE - timedelta(seconds=1)) is None  # pre-maturity
    assert out.label_from_quote(snap, quote(seen=at), MATURE + timedelta(seconds=31)) is None  # late
    assert out.label_from_quote(snap, quote(seen=at), MATURE.replace(tzinfo=None)) is None  # naive clock
    assert out.label_from_quote(snap, quote(seen=at, stale=True), at) is None
    assert out.label_from_quote(snap, quote(seen=at, bid=1.2011, ask=1.2009), at) is None  # crossed
    assert out.label_from_quote(snap, quote(symbol="EURJPY.pro", seen=at), at) is None
    assert out.label_from_quote(snap, quote(seen=at, connected=False), at) is None
    assert out.label_from_quote(snap, quote(seen=at, bid=float("inf")), at) is None
    assert out.label_from_quote(snap, quote(seen=at, age=31), at) is None  # quote too old
    assert out.label_from_quote(snap, quote(seen=at) | {"source": "other"}, at) is None
    assert out.label_from_quote(snap, None, at) is None


def test_capture_due_labels_a_matured_opportunity_once(tmp_path):
    at = MATURE + timedelta(seconds=3)
    clock = Clock(at.timestamp())
    source = Source(clock, payload=quote(seen=at))
    study = Study(MARKET, obs.FX)
    with matured_store(tmp_path) as store:
        first = asyncio.run(out.capture_due(source, store, study, RUN, clock=clock, wait=clock.wait))
        second = asyncio.run(out.capture_due(source, store, study, RUN, clock=clock, wait=clock.wait))
        row, = store.read(RUN)
    assert first["labelled"] == 1 and second["labelled"] == 0
    assert row.outcome.direction == 1
    assert source.market_calls == ["EURUSD.pro"]
    assert source.mt5_calls >= 2  # identity rechecked before and after the read


def test_capture_due_waits_for_maturity_without_calling_the_market(tmp_path):
    clock = Clock((MATURE - timedelta(seconds=5)).timestamp())
    source = Source(clock, payload=quote(seen=MATURE))
    with matured_store(tmp_path) as store:
        totals = asyncio.run(out.capture_due(source, store, Study(MARKET, obs.FX), RUN,
                                             clock=clock, wait=clock.wait))
        assert store.read(RUN)[0].outcome is None
    assert totals == {"labelled": 0, "pending": 1, "missed": 0}
    assert source.market_calls == []


def test_capture_due_never_reconstructs_a_missed_window(tmp_path):
    clock = Clock((MATURE + timedelta(seconds=60)).timestamp())
    source = Source(clock, payload=quote(seen=MATURE))
    with matured_store(tmp_path) as store:
        totals = asyncio.run(out.capture_due(source, store, Study(MARKET, obs.FX), RUN,
                                             clock=clock, wait=clock.wait))
        assert store.read(RUN)[0].outcome is None
    assert totals == {"labelled": 0, "pending": 0, "missed": 1}
    assert source.market_calls == []


def test_capture_due_polls_within_the_window_until_a_valid_quote(tmp_path):
    at = MATURE + timedelta(seconds=3)
    clock = Clock(at.timestamp())

    class Flaky(Source):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.calls = 0

        async def market(self, symbol):
            self.calls += 1
            self.market_calls.append(symbol)
            if self.calls == 1:
                raise obs.SourceUnavailable("tick gap")
            return quote(seen=datetime.fromtimestamp(clock(), UTC))

    source = Flaky(clock)
    with matured_store(tmp_path) as store:
        totals = asyncio.run(out.capture_due(source, store, Study(MARKET, obs.FX), RUN,
                                             clock=clock, wait=clock.wait))
    assert totals["labelled"] == 1 and source.calls == 2


def test_capture_due_refuses_a_non_demo_identity(tmp_path):
    at = MATURE + timedelta(seconds=3)
    clock = Clock(at.timestamp())
    source = Source(clock, mode="live", payload=quote(seen=at))
    with matured_store(tmp_path) as store:
        with pytest.raises(PermissionError):
            asyncio.run(out.capture_due(source, store, Study(MARKET, obs.FX), RUN,
                                        clock=clock, wait=clock.wait))
        assert store.read(RUN)[0].outcome is None


def test_capture_due_skips_an_unanswered_opportunity(tmp_path):
    clock = Clock((MATURE + timedelta(seconds=3)).timestamp())
    source = Source(clock, payload=quote(seen=MATURE))
    with matured_store(tmp_path, status="invalid") as store:
        totals = asyncio.run(out.capture_due(source, store, Study(MARKET, obs.FX), RUN,
                                             clock=clock, wait=clock.wait))
    assert totals["labelled"] == 0 and source.market_calls == []


def test_labels_survive_a_restart(tmp_path):
    at = MATURE + timedelta(seconds=3)
    clock = Clock(at.timestamp())
    path = tmp_path / "shadow.db"
    with ChoiceShadowStore(path) as store:
        store.reserve(RUN, snapshot(), CLOSE + timedelta(seconds=30))
        store.finish(RUN, "7", ChoicePrediction("ok", 0.51, CLOSE + timedelta(seconds=7)))
        asyncio.run(out.capture_due(Source(clock, payload=quote(seen=at)), store, Study(MARKET, obs.FX), RUN,
                                    clock=clock, wait=clock.wait))
    with ChoiceShadowStore(path, resume=True) as store:
        assert store.read(RUN)[0].outcome.direction == 1


def test_capture_until_polls_until_the_deadline(tmp_path):
    clock = Clock((MATURE - timedelta(seconds=40)).timestamp())
    source = Source(clock, payload=quote(seen=MATURE))
    calls = {"n": 0}

    async def fake_capture(*args, **kwargs):
        calls["n"] += 1
        return {"labelled": 0, "pending": 1, "missed": 0}

    with matured_store(tmp_path) as store:
        total = asyncio.run(out.capture_until(source, store, Study(MARKET, obs.FX), RUN,
                                              minutes=1, interval=15, clock=clock, wait=clock.wait,
                                              capture=fake_capture))
    assert calls["n"] >= 3
    assert total == {"labelled": 0, "pending": calls["n"], "missed": 0}


def test_capture_cli_requires_a_store(tmp_path):
    with pytest.raises(SystemExit):
        out.main(["--run-id", RUN, "--market-id", MARKET])
