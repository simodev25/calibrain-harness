from datetime import datetime, timezone

import pytest


def epoch(text):
    return datetime.fromisoformat(text).timestamp()


NOW = epoch("2026-11-27T12:00:00+00:00")


def row(title="CPI y/y", country="USD", date="2026-11-27T08:00:00-05:00", impact="High"):
    return {"title": title, "country": country, "date": date,
            "impact": impact, "forecast": "0.3%", "previous": "0.2%"}


def calendar(rows=None, at=NOW):
    from ctb.market.economic_calendar import EconomicCalendar, parse_weekly
    cal = EconomicCalendar()
    cal.install(parse_weekly(rows or [row()], fetched_at=at), now=at)
    return cal


@pytest.mark.parametrize("date,fetched", [
    ("2026-11-27T08:00:00-05:00", NOW),
    ("2026-07-17T09:00:00-04:00", epoch("2026-07-17T12:00:00+00:00")),
])
def test_explicit_offsets_normalize_to_1300_utc(date, fetched):
    from ctb.market.economic_calendar import parse_weekly
    event = parse_weekly([row(date=date)], fetched_at=fetched)["events"][0]
    assert datetime.fromtimestamp(event["time"], timezone.utc).hour == 13
    assert event["actual"] is None and event["forecast"] == "0.3%"


@pytest.mark.parametrize("payload", [
    [], {}, "denied", [row(date="2026-11-27T13:00:00")],
    [row(date="invalid")], [row(date="2026-11-20T13:00:00+00:00")],
    [row(country="ZZZ")], [row(impact="Unknown")], [row(title="")],
    [row(), {"title": "bad row"}], [None],
])
def test_bad_weekly_export_is_not_an_all_clear(payload):
    from ctb.market.economic_calendar import parse_weekly
    with pytest.raises(ValueError):
        parse_weekly(payload, fetched_at=NOW)


@pytest.mark.parametrize("event,field", [
    (row(title="  "), "title"),
    (row(title="UNTRUSTED_PAYLOAD", country="ZZZ"), "country"),
    (row(title="UNTRUSTED_PAYLOAD", impact="Unknown"), "impact"),
    (row(date="2026-11-27T13:00:00"), "date"),
])
def test_invalid_calendar_diagnostic_identifies_row_and_field(event, field):
    from ctb.market.economic_calendar import parse_weekly
    with pytest.raises(ValueError, match=rf"row 2.*\b{field}\b") as err:
        parse_weekly([row(), event], fetched_at=NOW)
    assert "UNTRUSTED_PAYLOAD" not in str(err.value)


@pytest.mark.parametrize("symbol,country", [
    ("AU200.pro", "AUD"), ("EU50.pro", "EUR"), ("FR40.pro", "EUR"),
    ("CH20.pro", "CHF"), ("ES35.pro", "EUR"), ("US2000.pro", "USD"),
])
def test_oanda_index_calendar_routes_domestic_and_us_events(symbol, country):
    at = NOW + 3600
    cal = calendar([row(country=country), row(country="USD", title="US payrolls"),
                    row(country="JPY")], at=at-1800)
    assert not cal.risk(symbol, now=at-901)["blocked"]
    risk = cal.risk(symbol, now=at)
    assert risk["blocked"] and risk["available"]
    assert {e["country"] for e in risk["active_events"]} == {country, "USD"}
    assert not cal.risk(symbol, now=at+901)["blocked"]


def test_polish_index_does_not_inherit_missing_polish_coverage_from_forex_feed():
    risk = calendar().risk("PL20.pro", now=NOW)
    assert risk["blocked"] and not risk["available"]
    assert risk["currencies"] == ["PLN", "USD"] and "PLN" in risk["reason"]


@pytest.mark.parametrize("country", ["All", "ALL"])
def test_opep_all_day_event_is_retained_and_pauses_oil_but_not_fx(country):
    meeting = row(title="OPEC-JMMC Meetings", country=country, date="2026-11-27T00:00:00-05:00", impact="Medium")
    cal = calendar([meeting, row(country="JPY")])
    assert any(e["country"] == "ALL" and e["title"] == "OPEC-JMMC Meetings" for e in cal.snapshot["events"])
    risk = cal.risk("OILWTI.pro", now=NOW)
    assert risk["blocked"] and risk["available"]
    assert risk["resume_after"] == epoch("2026-11-28T05:15:00+00:00")
    assert cal.risk("OILBRNT.pro", now=NOW)["blocked"]
    assert not cal.risk("EURUSD.pro", now=NOW)["blocked"]


def test_global_high_impact_release_is_not_silently_discarded():
    cal = calendar([row(title="G7 Meetings", country="ALL")])
    assert cal.risk("EURUSD.pro", now=NOW+3600)["blocked"]
    assert cal.risk("US2000.pro", now=NOW+3600)["blocked"]
    assert not cal.risk("EURUSD.pro", now=NOW+4501)["blocked"]


@pytest.mark.parametrize("seconds,blocked", [(-901, False), (-900, True), (0, True), (900, True), (901, False)])
def test_inclusive_event_window(seconds, blocked):
    stamp = NOW+3600+seconds
    cal = calendar(at=stamp)
    risk = cal.risk("EURUSD.pro", now=stamp)
    assert risk["available"] is True and risk["blocked"] is blocked
    assert risk["actuals_available"] is False


def test_fx_legs_and_overlapping_windows():
    cal = calendar([row(country="EUR"), row(country="JPY", date="2026-11-27T13:10:00+00:00")])
    assert cal.risk("GBPJPY.pro", now=NOW+3600)["blocked"]
    assert not cal.risk("AUDCAD.pro", now=NOW+3600)["blocked"]
    risk = cal.risk("EURJPY.pro", now=NOW+3600)
    assert len(risk["active_events"]) == 2
    assert risk["resume_after"] == NOW+5100


@pytest.mark.parametrize("title,symbol,blocked", [
    ("Crude Oil Inventories", "OILWTI.pro", True),
    ("Crude Oil Inventories", "OILBRNT.pro", True),
    ("Crude Oil Inventories", "NATGAS.pro", False),
    ("Crude Oil Inventories", "US30.pro", False),
    ("Crude Oil Inventories", "EURUSD.pro", False),
    ("Natural Gas Storage", "NATGAS.pro", True),
    ("Natural Gas Storage", "OILWTI.pro", False),
    ("Natural Gas Storage", "US100.pro", False),
])
def test_inventory_override_is_commodity_scoped(title, symbol, blocked):
    cal = calendar([row(title=title, impact="Low")])
    assert cal.risk(symbol, now=NOW+3600)["blocked"] is blocked


def test_high_impact_sector_release_still_not_blanket_usd():
    cal = calendar([row(title="Crude Oil Inventories")])
    assert not cal.risk("US30.pro", now=NOW+3600)["blocked"]
    assert cal.risk("OILWTI.pro", now=NOW+3600)["blocked"]


def test_missing_stale_negative_age_unknown_mapping_and_recovery():
    from ctb.market.economic_calendar import EconomicCalendar
    cal = EconomicCalendar()
    assert cal.risk("EURUSD.pro", now=NOW)["status"] == "unavailable"
    cal = calendar([row(country="JPY")])
    assert not cal.risk("EURUSD.pro", now=NOW+7200)["blocked"]
    assert cal.risk("EURUSD.pro", now=NOW+7200.01)["status"] == "stale"
    assert cal.risk("EURUSD.pro", now=NOW-1)["blocked"]
    assert cal.risk("MYSTERY", now=NOW)["status"] == "unmapped"
    cal = calendar([row(country="JPY")])  # independent healthy-cache/error case, no simulated rollback
    cal.last_error = "source unavailable"
    risk = cal.risk("EURUSD.pro", now=NOW)
    assert not risk["blocked"] and risk["last_error"] == "source unavailable"


def test_week_boundary_needs_adjacent_coverage_not_just_last_event():
    at = epoch("2026-11-29T04:50:00+00:00")  # Saturday 23:50 NY
    cal = calendar(at=at)
    assert cal.risk("EURUSD.pro", now=at)["status"] == "uncovered"
    assert cal.risk("EURUSD.pro", now=at+1200)["blocked"]


def test_install_revalidates_cache_and_does_not_mutate_on_failure():
    cal = calendar()
    before = cal.status(now=NOW)
    bad = {**cal.snapshot, "fetched_at": NOW+1}
    with pytest.raises(ValueError):
        cal.install(bad, now=NOW)
    assert cal.status(now=NOW) == before
    bad = {**cal.snapshot, "coverage_end": NOW+999999}
    with pytest.raises(ValueError):
        cal.install(bad, now=NOW)


@pytest.mark.parametrize("first,later", [(NOW+7201, NOW+7199), (NOW+2701, NOW+2699)])
def test_clock_rollback_never_reopens_entry_gate(first, later, monkeypatch):
    from ctb.market import economic_calendar as mod
    from types import SimpleNamespace
    mono = SimpleNamespace(value=0.)
    monkeypatch.setattr(mod, "monotonic", lambda: mono.value, raising=False)
    cal = calendar()
    assert cal.risk("EURUSD.pro", now=first)["blocked"]
    mono.value += 1
    risk = cal.risk("EURUSD.pro", now=later)
    assert risk["blocked"] and risk["status"] == "clock_mismatch"


def test_monotonic_clock_detects_stopped_wall_clock(monkeypatch):
    from ctb.market import economic_calendar as mod
    from types import SimpleNamespace
    mono = SimpleNamespace(value=0.)
    monkeypatch.setattr(mod, "monotonic", lambda: mono.value, raising=False)
    cal = calendar()
    assert not cal.risk("EURUSD.pro", now=NOW)["blocked"]
    mono.value = 10.
    assert cal.risk("EURUSD.pro", now=NOW)["blocked"]


@pytest.mark.parametrize("impacts", [("High", "Low"), ("Low", "High")])
def test_conflicting_duplicate_release_rejects_whole_export(impacts):
    from ctb.market.economic_calendar import parse_weekly
    with pytest.raises(ValueError, match="conflicting"):
        parse_weekly([row(impact=i) for i in impacts], fetched_at=NOW)


def test_identical_duplicate_release_remains_one_event():
    from ctb.market.economic_calendar import parse_weekly
    assert len(parse_weekly([row(), row()], fetched_at=NOW)["events"]) == 1
