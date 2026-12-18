import asyncio
import json

import pytest

from research import jev_forex_observer as obs

BAR = 1797501600
MARKET = "mt5:" + "1" * 20
FX = ("EURUSD.pro", "EURJPY.pro")


class Clock:
    now = float(BAR)

    def __call__(self):
        return self.now

    async def wait(self, seconds):
        self.now += seconds


class Source:
    def __init__(self, clock, *, delays=(20, 21), change_at=None, detail_updates=None, cached_error_at=None):
        self.clock, self.delays, self.change_at = clock, delays, change_at
        self.detail_updates = detail_updates or {}
        self.cached_error_at = cached_error_at
        self.bulk_calls = 0
        self.detail_calls = []
        self.overview_calls = 0
        self.mt5_calls = 0

    def _fault(self):
        return self.cached_error_at is not None and self.clock() >= self.cached_error_at

    async def overview(self):
        self.overview_calls += 1
        mode = "live" if self.change_at is not None and self.clock() >= self.change_at else "demo"
        fault = self._fault()
        return {
            "mt5": {"mode": mode, "connected": True, "market_id": MARKET,
                    "time_basis": {"timezone": "Europe/Warsaw", "server": "OANDATMS-MT5"}},
            "account": {"mode": mode, "last_sync": self.clock() - 3,
                        "sync_error": "MT5 account identity changed" if fault else None},
            "executor_error": "MT5 account identity changed" if fault else None,
            "data": {"ws_connected": not fault, "ws_last_msg_age_s": 1},
            "settings": {"decision_tf": "15", "model_id": "typesafe/jev-1.14", "symbols": list(FX)},
        }

    async def mt5(self):
        """The light identity endpoint the observer uses between full checks."""
        self.mt5_calls += 1
        mode = "live" if self.change_at is not None and self.clock() >= self.change_at else "demo"
        fault = self._fault()
        return {"connected": True, "market_id": MARKET, "mode": mode,
                "error": "MT5 account identity changed" if fault else None,
                "time_basis": {"timezone": "Europe/Warsaw", "server": "OANDATMS-MT5"}}

    async def recent_decisions(self, limit=300):
        """One bulk read for every routed pair, not one call per pair."""
        self.bulk_calls += 1
        if self.clock() < BAR + 2:
            return []
        return [{"id": i + 1, "ts": BAR + 1, "symbol": symbol, "market_id": MARKET,
                 "model_id": "typesafe/jev-1.14", "gate_kinds": {"hard": []}, "probe": None}
                for i, symbol in enumerate(FX) if self.delays[i] is not None]

    async def detail(self, decision_id):
        self.detail_calls.append(decision_id)
        i = decision_id - 1
        if self.clock() < BAR + self.delays[i]:
            return {}
        return {
            "id": decision_id, "symbol": FX[i], "ts": BAR + 1, "market_id": MARKET,
            "model_id": "typesafe/jev-1.14", "probe": None, "decision_tf": "15", "horizon_min": 240,
            "price": 1.2, "sl_bp": 10, "tp_bp": 15, "label_json": {"future": "must not leave read boundary"},
            "state_json": {"last_price": 1.2, "historical_base_rates": {"price_higher_at_horizon": 0.47},
                           "as_of_utc": "2026-12-17T10:00:00Z", "decision_timeframe": "15m",
                           "trend_by_timeframe": {"15m": {"return_last_bar_pct": 0.033,
                                                          "label_json": {"up": True}, "account_id": "PRIVATE"}},
                           "open_position": {"ticket": 88}, "unexpected": "must not leave read boundary"},
            "decision_json": {"analysis_only": False, "meta": {"bar_close_time": BAR * 1000}, "events": ["range_break_up"],
                              "gate_kinds": {"hard": []}},
        } | self.detail_updates

    async def market(self, symbol):
        return {"source": "mt5", "symbol": symbol, "ticker": {
            "bid1Price": 1.2 if symbol == FX[0] else 1.3, "ask1Price": 1.201,
            "quote_time_s": self.clock() - 0.3, "quote_stale": False, "feed_connected": True,
        }}


def observe(tmp_path, source, clock):
    with obs.Journal(tmp_path / "observer.db") as journal:
        rows = asyncio.run(obs.observe_bar(
            source, journal, obs.Study(MARKET, FX), BAR,
            clock=clock, wait=clock.wait, grace_s=24,
        ))
        return rows, journal.read(BAR)


def test_observer_uses_actual_receipt_for_timing_and_exports_only_allowed_fields(tmp_path):
    clock = Clock()
    rows, stored = observe(tmp_path, Source(clock), clock)
    assert rows == stored
    on_time, late = rows
    assert (on_time["status"], on_time["first_seen_s"], on_time["admissible"]) == ("on_time", BAR + 20, True)
    assert (late["status"], late["first_seen_s"], late["admissible"]) == ("late", BAR + 21, False)
    assert on_time["quote"]["ask"] == 1.201 and late["quote"] is None
    assert on_time["state"]["historical_base_rates"]["price_higher_at_horizon"] == 0.47
    assert on_time["state"]["trend_by_timeframe"]["15m"]["return_last_bar_pct"] == 0.033
    assert on_time["state"]["as_of_utc"] == "2026-12-17T10:00:00+00:00"
    assert all(x not in json.dumps(stored) for x in ("future", "open_position", "unexpected", "ticket", "PRIVATE", "label_json"))


def test_observer_reads_every_pair_from_one_bulk_decision_list_per_round(tmp_path):
    """One decision-list read per polling round, whatever the pair count.

    The engine serializes ``/api/decisions`` (~140 ms per call): one call per pair made a
    round cost ~2.4 s and pushed the last pair past the 20 s visibility window on a real
    close, which is what blocks the source qualification.
    """
    clock = Clock()
    source = Source(clock, delays=(3, 4))
    rows, _ = observe(tmp_path, source, clock)
    assert {r["status"] for r in rows} == {"on_time"}
    assert source.bulk_calls == source.mt5_calls >= 1  # exactly one bulk read per round


@pytest.mark.parametrize("changes", [
    {"decision_tf": "5"}, {"market_id": "another"}, {"model_id": "typesafe/jev-1.13"}, {"probe": "repeat"},
    {"decision_json": {"analysis_only": True, "meta": {"bar_close_time": BAR * 1000},
                       "events": ["range_break_up"], "gate_kinds": {"hard": []}}},
])
def test_observer_does_not_count_wrong_scope_as_a_fresh_decision(tmp_path, changes):
    clock = Clock()
    rows, _ = observe(tmp_path, Source(clock, delays=(3, None), detail_updates=changes), clock)
    assert [row["status"] for row in rows] == ["missing", "missing"]


def test_observer_separates_timeliness_from_wrong_horizon(tmp_path):
    clock = Clock()
    rows, _ = observe(tmp_path, Source(clock, delays=(3, None), detail_updates={"horizon_min": 120}), clock)
    assert (rows[0]["status"], rows[0]["admissible"]) == ("on_time", False)
    assert rows[1]["status"] == "missing"


def test_observer_rejects_live_runtime_before_any_market_read(tmp_path):
    clock = Clock()
    source = Source(clock, change_at=BAR)
    with pytest.raises(PermissionError):
        observe(tmp_path, source, clock)
    assert source.bulk_calls == 0  # no decision read happened before the runtime check


def test_observer_does_not_seal_bar_when_account_changes(tmp_path):
    clock = Clock()
    with obs.Journal(tmp_path / "observer.db") as journal:
        with pytest.raises(PermissionError):
            asyncio.run(obs.observe_bar(Source(clock, delays=(3, 5), change_at=BAR + 4), journal,
                                        obs.Study(MARKET, FX), BAR, clock=clock, wait=clock.wait, grace_s=24))
        assert journal.read(BAR) == []


def test_observer_stops_when_cached_demo_identity_hides_a_sync_error(tmp_path):
    clock = Clock()
    with obs.Journal(tmp_path / "observer.db") as journal:
        with pytest.raises(PermissionError):
            asyncio.run(obs.observe_bar(Source(clock, delays=(3, 5), cached_error_at=BAR + 4), journal,
                                        obs.Study(MARKET, FX), BAR, clock=clock, wait=clock.wait, grace_s=24))
        assert journal.read(BAR) == []


def test_observer_reports_failure_codes_without_exposing_raw_account_data():
    clock = Clock()
    payload = asyncio.run(Source(clock).overview())
    payload["account"]["sync_error"] = "private account details"
    payload["account"]["last_sync"] = BAR - 31
    payload["data"]["ws_connected"] = False
    with pytest.raises(PermissionError, match=r"account_sync_error, feed_disconnected, account_sync_age") as e:
        obs._verified(payload, obs.Study(MARKET, FX), BAR)
    assert "private" not in str(e.value)


def test_observer_waits_for_complete_fresh_state_before_marking_visible(tmp_path):
    clock = Clock()

    class Incomplete(Source):
        async def detail(self, decision_id):
            raw = await super().detail(decision_id)
            if raw and self.clock() < BAR + 21:
                raw["state_json"].pop("last_price")
            return raw

    rows, _ = observe(tmp_path, Incomplete(clock, delays=(19, 20)), clock)
    assert [r["first_seen_s"] for r in rows] == [BAR + 21, BAR + 21]
    assert {r["status"] for r in rows} == {"late"}


def test_observer_rejects_recycled_state_from_previous_bar(tmp_path):
    clock = Clock()

    class Recycled(Source):
        async def detail(self, decision_id):
            raw = await super().detail(decision_id)
            if raw:
                raw["state_json"]["as_of_utc"] = "2026-12-17T09:45:00Z"
            return raw

    rows, _ = observe(tmp_path, Recycled(clock), clock)
    assert [r["status"] for r in rows] == ["missing", "missing"]


def test_observer_journal_refuses_overwrite_and_repeated_bars(tmp_path):
    path = tmp_path / "observer.db"
    with obs.Journal(path) as journal:
        journal.write(BAR, [{"symbol": FX[0], "status": "missing"}])
        with pytest.raises(ValueError, match="already sealed"):
            journal.write(BAR, [{"symbol": FX[1], "status": "on_time"}])
        assert journal.read(BAR) == [{"symbol": FX[0], "status": "missing"}]
    with pytest.raises(FileExistsError):
        obs.Journal(path)


def test_observer_journal_can_resume_without_losing_or_rewriting_sealed_bars(tmp_path):
    path = tmp_path / "observer.db"
    with obs.Journal(path) as journal:
        journal.write(BAR, [{"symbol": FX[0], "status": "missing"}])
    with obs.Journal(path, resume=True) as journal:
        assert journal.read(BAR) == [{"symbol": FX[0], "status": "missing"}]
        journal.write(BAR + 900, [{"symbol": FX[1], "status": "on_time"}])
        with pytest.raises(ValueError, match="already sealed"):
            journal.write(BAR, [{"symbol": FX[0], "status": "on_time"}])
        assert journal.read(BAR + 900) == [{"symbol": FX[1], "status": "on_time"}]


def test_observer_journal_refuses_to_resume_a_foreign_database(tmp_path):
    path = tmp_path / "other.db"
    path.write_bytes(b"not the observer journal")
    with pytest.raises(ValueError, match="not a Jev observer journal"):
        obs.Journal(path, resume=True)
    assert path.read_bytes() == b"not the observer journal"


def test_probe_requires_16_out_of_17_timely_for_three_closes():
    assert obs.probe_status([16, 16, 17]) == "qualified"
    assert obs.probe_status([16, 15]) == "blocked"
    assert obs.probe_status([16, 17]) == "pending"


def test_observer_keeps_reading_when_the_heavy_overview_stalls(tmp_path):
    clock = Clock()

    class Stalling(Source):
        async def overview(self):
            if self.overview_calls:
                raise obs.SourceUnavailable("the heavy overview is slow during the close burst")
            return await super().overview()

    source = Stalling(clock, delays=(5, 6))
    with obs.Journal(tmp_path / "observer.db") as journal:
        with pytest.raises(obs.SourceUnavailable):
            asyncio.run(obs.observe_bar(source, journal, obs.Study(MARKET, FX), BAR,
                                        clock=clock, wait=clock.wait, grace_s=24))
        assert journal.read(BAR) == []
    assert set(source.detail_calls) == {1, 2}  # every pair was still read
    assert source.mt5_calls >= 1  # identity was re-checked cheaply


def test_observer_retries_a_transient_overview_failure_instead_of_losing_the_bar(tmp_path):
    clock = Clock()

    class Flaky(Source):
        async def overview(self):
            if self.overview_calls < 2:
                self.overview_calls += 1
                raise obs.SourceUnavailable("transient")
            return await Source.overview(self)

    rows, stored = observe(tmp_path, Flaky(clock, delays=(5, 6)), clock)
    assert stored and all(r["status"] == "on_time" for r in rows)


def test_observer_exports_gate_diagnostics_without_changing_admissibility(tmp_path):
    clock = Clock()
    rows, _ = observe(tmp_path, Source(clock, delays=(3, 4), detail_updates={
        "decision_json": {
            "analysis_only": False, "meta": {"bar_close_time": BAR * 1000},
            "events": ["range_break_up", "gap_up"],
            "gate_kinds": {"hard": [], "filters": ["no market event on this bar"],
                           "quality": ["model drift detected (direction, long_bracket)"]},
        },
    }), clock)
    on_time = rows[0]
    assert on_time["events"] == ["range_break_up", "gap_up"]
    assert on_time["hard_gates"] == []
    assert on_time["quality_gates"] == ["model drift detected (direction, long_bracket)"]
    assert on_time["model_drift"] is True
    assert on_time["admissible"] is True  # model drift alone must never exclude a snapshot


@pytest.mark.parametrize("gates,events,expected_admissible", [
    ({"hard": ["liquidity: broker spread 12.3bp > 5bp"], "filters": [], "quality": []},
     ["range_break_up"], False),
    ({"hard": [], "filters": [], "quality": []}, [], False),
])
def test_observer_marks_hard_gate_or_missing_event_ineligible(tmp_path, gates, events, expected_admissible):
    clock = Clock()
    rows, _ = observe(tmp_path, Source(clock, delays=(3, 4), detail_updates={
        "decision_json": {"analysis_only": False, "meta": {"bar_close_time": BAR * 1000},
                          "events": events, "gate_kinds": gates},
    }), clock)
    row = rows[0]
    assert row["status"] == "on_time"
    assert row["admissible"] is expected_admissible
