from datetime import datetime, timezone
from types import SimpleNamespace

from scripts.jev_eurusd_fixed_check import complete_minutes


def bar(t):
    return SimpleNamespace(start_ms=t, end_ms=t + 60_000)


def test_complete_minutes_needs_the_entire_forward_path_not_a_nearby_bar():
    path = (bar(0), bar(60_000), bar(120_000), bar(180_000))
    assert complete_minutes(path, 60_000, 3)
    assert not complete_minutes(path, 60_000, 4)
    assert not complete_minutes((bar(60_000), bar(180_000), bar(240_000)), 60_000, 3)
    assert not complete_minutes(path, 61_000, 2)


def test_forward_preflight_counts_complete_weeks_and_caps_the_period():
    from scripts.jev_eurusd_fixed_check import forward_readiness

    at = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
    assert forward_readiness(at("2026-12-05"))["completed_weeks"] == 0
    assert not forward_readiness(at("2027-01-10T23:59:59"))["enough_calendar_weeks"]
    assert forward_readiness(at("2027-01-11"))["completed_weeks"] == 5
    assert forward_readiness(at("2027-03-01"))["completed_weeks"] == 8


def test_forward_preflight_does_not_read_an_archive_before_five_weeks(tmp_path):
    import pytest
    from scripts.jev_eurusd_fixed_check import prepare_forward

    absent = tmp_path / "not-imported-yet.json.gz"
    out = tmp_path / "plan.json"
    with pytest.raises(ValueError, match="five completed UTC weeks"):
        prepare_forward(absent, absent, out, now=datetime(2026, 12, 5, tzinfo=timezone.utc))
    assert not out.exists()


def test_forward_preparation_freezes_the_first_sufficient_week_prefix(tmp_path, monkeypatch):
    import gzip
    import json
    import sqlite3
    from dataclasses import asdict

    from ctb.backtest.history import Candle, Dataset, HistoryRequest, Period
    from ctb.kairos.questions import QUESTION_SET_VERSION
    from scripts import jev_eurusd_fixed_check as study

    start = 1_796_601_600_000  # 2026-12-07 00:00 UTC
    day, minute = 86_400_000, 60_000
    candidates = tuple(start + (week * 7 + d) * day + 15 * n * minute
                       for week in range(6) for d in range(3) for n in range(2))
    mins = tuple(Candle(t + i * minute, t + (i + 1) * minute, 1., 1., 1., 1., 1, 1)
                 for t in candidates for i in range(15))
    dataset = Dataset(HistoryRequest("EURUSD.pro", Period(start, start + 42 * day), "15"),
                      "demo", "UTC", .00001, {"1": mins}, candidates=candidates).sealed()
    history = tmp_path / "history.json.gz"
    history.write_bytes(gzip.compress(json.dumps(asdict(dataset)).encode()))
    reference = tmp_path / "reference.sqlite3"
    with sqlite3.connect(reference) as db:
        db.execute("CREATE TABLE previews(id, manifest)")
        db.execute("CREATE TABLE runs(id, preview_id)")
        db.execute("INSERT INTO previews VALUES (1, ?)", (json.dumps({"model": study.MODEL,
                   "calendar_mode": "disabled", "questions_version": QUESTION_SET_VERSION,
                   "control_ms": None, "profile": {"horizon_bars": 1}}),))
        db.execute("INSERT INTO runs VALUES (?, 1)", (study.REFERENCE,))
    rate = {"target_first": .25, "stop_first": .25, "neither": .5}
    meta = {"price": 1., "sl_bp": 10., "tp_bp": 20., "horizon_min": 15,
            "base_rates": {"long_bracket": rate, "short_bracket": rate}}
    monkeypatch.setattr(study, "build_replay_context", lambda *args, **kwargs: ({}, meta))

    plan = tmp_path / "cohort.json"
    study.prepare_forward(history, reference, plan, now=datetime(2027, 1, 18, tzinfo=timezone.utc))

    prepared = json.loads(plan.read_bytes())
    assert [w["at"] for w in prepared["windows"]] == list(candidates[:30])
    assert prepared["jev_weight"] == .1


def test_mirror_request_keeps_questions_and_never_takes_original_answers():
    from scripts.jev_eurusd_mirror_check import mirror_payload

    original = {"state": {"last_price": 1.08, "change_24h_pct": .3, "open_position": {"side": "long"}},
                "questions": {"direction": {"type": "noul"}}}
    payload = mirror_payload(original)
    assert payload["questions"] == original["questions"]
    assert payload["state"] == {"last_price": 1.08, "change_24h_pct": -.3}
    assert original["state"]["change_24h_pct"] == .3
    assert "open_position" in original["state"]


def test_scoring_remaps_mirror_long_to_original_short_before_blending():
    from scripts.jev_eurusd_mirror_check import paired_brier

    even = {"target_first": .5, "stop_first": .5, "neither": 0.}
    target = {"probs": {"target_first": 1., "stop_first": 0., "neither": 0.}}
    stop = {"probs": {"target_first": 0., "stop_first": 1., "neither": 0.}}
    original = {"long_bracket": target, "short_bracket": stop}
    reflected = {"long_bracket": stop, "short_bracket": target}
    labels = {"long": {"outcome": "target_first", "ambiguous": False},
              "short": {"outcome": "stop_first", "ambiguous": False}}
    value, status = paired_brier(10, 20, labels, dict.fromkeys(original, even), original, reflected)
    assert status == "eligible"
    assert value == (.5, .125, .125)
