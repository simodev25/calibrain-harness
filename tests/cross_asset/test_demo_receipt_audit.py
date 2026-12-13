import importlib.util
from pathlib import Path
import sqlite3

import pytest


def audit_module():
    path = Path(__file__).resolve().parents[2] / "docs/cross_asset/audit/demo_receipt_audit.py"
    spec = importlib.util.spec_from_file_location("demo_receipt_audit", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_window_uses_the_first_actual_receipt_not_modeled_availability():
    audit = audit_module()
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE bars(market, instrument, minutes, end, available, ingested)")
    db.executemany("INSERT INTO bars VALUES ('demo', 'eurusd-pro', 5, ?, ?, ?)", [
        (0, 5, 5), (300, 305, 345), (600, 605, 646), (900, 905, 1801), (1200, 1205, 1220),
    ])
    result = audit.measure_window(db, "demo", "eurusd-pro", start=0, stop=1200, cutoff=1800, now=1800)
    assert result == {"status": "MEASURED_PROVISIONAL", "planned": 4, "on_time": 2,
                      "late": 1, "unrecorded_at_cutoff": 1, "unexpected_closes": 0}


def test_a_future_cutoff_returns_pending_not_missing():
    audit = audit_module()
    db = sqlite3.connect(":memory:")
    assert audit.measure_window(db, "demo", "eurusd-pro", start=0, stop=1200, cutoff=1800, now=1799) == {
        "status": "PENDING", "planned": 4}


def test_duplicate_closes_fail_before_a_coverage_number_is_reported():
    audit = audit_module()
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE bars(market, instrument, minutes, end, ingested)")
    db.executemany("INSERT INTO bars VALUES ('demo', 'eurusd-pro', 5, ?, ?)", [(300, 305), (300, 310)])
    with pytest.raises(ValueError, match="Duplicate"):
        audit.measure_window(db, "demo", "eurusd-pro", start=0, stop=600, cutoff=900, now=900)


def test_sampler_distinguishes_reachable_from_a_current_quote_probe():
    audit = audit_module()
    overview = {"mode": "RESEARCH", "market": "demo", "collection_provenance": "MT5_HISTORY_RPC_WITH_ACTUAL_RECEIPT_TIME", "market_policy_status": "NOT_QUALIFIED",
                "pilot_feed": {"status": "CONNECTED_QUOTES_STALE", "checked_at": 80, "fresh": 0, "stale": 3}}
    assert audit.sample_state(overview, now=95, expected_market="demo")["status"] == "PROBE_NOT_CURRENT"
    assert audit.sample_state(overview, now=90, expected_market="demo")["status"] == "CONNECTED_QUOTES_STALE"


def test_sampler_rejects_overview_from_a_different_pilot():
    audit = audit_module()
    overview = {"market": "other", "mode": "RESEARCH", "market_policy_status": "NOT_QUALIFIED",
                "collection_provenance": "MT5_HISTORY_RPC_WITH_ACTUAL_RECEIPT_TIME",
                "pilot_feed": {"status": "FRESH_DEMO_QUOTES", "checked_at": 99,
                               "expires_at": 105, "fresh": 3, "stale": 0}}
    assert audit.sample_state(overview, now=100, expected_market="demo")["status"] == "WRONG_PILOT"
    assert audit.sample_state(overview, now=100, expected_market="other")["status"] == "FRESH_DEMO_QUOTES"


def test_unavailable_probe_is_not_mislabeled_as_a_disconnect():
    audit = audit_module()
    overview = {"mode": "RESEARCH", "market": "demo", "market_policy_status": "NOT_QUALIFIED",
                "collection_provenance": "MT5_HISTORY_RPC_WITH_ACTUAL_RECEIPT_TIME",
                "pilot_feed": {"status": "SOURCE_UNAVAILABLE", "checked_at": None}}
    assert audit.sample_state(overview, now=100, expected_market="demo")["status"] == "PROBE_NOT_CURRENT"
    overview["market"] = None
    overview["collection"] = {"status": "SOURCE_UNAVAILABLE"}
    assert audit.sample_state(overview, now=100, expected_market="demo")["status"] == "COLLECTOR_UNAVAILABLE"


def test_sample_outside_window_does_not_make_a_request(monkeypatch):
    audit = audit_module()
    monkeypatch.setattr(audit.time, "time", lambda: 59)
    assert audit.read_sample("demo", start=60, stop=120) is None
    monkeypatch.setattr(audit.time, "time", lambda: 120)
    assert audit.read_sample("demo", start=60, stop=120) is None


def test_direct_client_refuses_redirects_instead_of_following_them(monkeypatch):
    audit = audit_module()
    requests = []

    class RedirectConnection:
        def __init__(self, host, port, *, timeout):
            assert (host, port, timeout) == ("127.0.0.1", 8813, 4)

        def request(self, method, path):
            requests.append((method, path))

        def getresponse(self):
            class Response:
                status = 302
            return Response()

        def close(self):
            pass

    monkeypatch.setattr(audit.time, "time", lambda: 80)
    monkeypatch.setattr("http.client.HTTPConnection", RedirectConnection)
    result = audit.read_sample("demo", start=60, stop=120)
    assert result == {"observed_at": 80, "status": "PILOT_API_UNAVAILABLE"}
    assert requests == [("GET", "/api/cross-asset/v1/overview")]


def test_report_refuses_to_join_a_different_journal_to_the_log(tmp_path):
    audit = audit_module()
    path = tmp_path / "source.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE xasset_meta(key,value)")
        db.executemany("INSERT INTO xasset_meta VALUES (?,?)", [(audit.OWNER_KEY,"mt5:demo"), ("journal_id","a"*32)])
    (tmp_path / "journal-id").write_text("b"*32 + "\n")
    with pytest.raises(ValueError, match="different pilot journal"):
        audit.report(path, tmp_path)


def test_corrupt_partial_log_is_detected_without_discarding_valid_samples(tmp_path):
    audit = audit_module()
    log = tmp_path / "day.jsonl"
    log.write_text('{"observed_at": 60,"status": "PILOT_API_UNAVAILABLE"}\n{"observed_at":')
    assert audit.read_log(log, 60, 180) == ({1: "PILOT_API_UNAVAILABLE"}, 1)


def test_snapshot_waits_past_the_inclusive_cutoff(monkeypatch, tmp_path):
    audit = audit_module()
    now = [900]
    monkeypatch.setattr(audit.time, "time", lambda: now[0])
    monkeypatch.setattr(audit.time, "sleep", lambda delay: now.__setitem__(0, now[0] + delay))
    monkeypatch.setattr(audit, "report", lambda *args: {"as_of": now[0]})
    audit.save_summary(tmp_path / "source.sqlite3", tmp_path, "day", cutoff=900)
    assert (tmp_path / "day-summary.json").read_text().strip().splitlines()[1].strip() == '"as_of": 930'


def test_failed_first_snapshot_does_not_skip_the_second_window(monkeypatch, tmp_path):
    audit = audit_module()
    path = tmp_path / "source.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE xasset_meta(key,value)")
        db.executemany("INSERT INTO xasset_meta VALUES (?,?)", [(audit.OWNER_KEY,"mt5:demo"), ("journal_id","a"*32)])
    monkeypatch.setattr(audit, "windows", lambda: [("first", 0, 60, 120), ("second", 120, 180, 240)])
    monkeypatch.setattr(audit.time, "time", lambda: 300)
    attempted = []

    def save(path, log_dir, day, *, cutoff):
        attempted.append(day)
        if day == "first":
            raise sqlite3.OperationalError("fixture unavailable")

    monkeypatch.setattr(audit, "save_summary", save, raising=False)
    assert audit.monitor(path, tmp_path / "logs") == 1
    assert attempted == ["first", "second"]
