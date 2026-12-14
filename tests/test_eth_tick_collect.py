import gzip
import hashlib
import json
import sqlite3

import pytest

from scripts import eth_tick_collect as c


def store():
    db = sqlite3.connect(":memory:")
    c.initialize(db, "mt5:demo")
    return db


def test_window_waits_for_start_and_end_witness_lag():
    db = store()
    b = c.START + c.WINDOW
    assert c.due(db, b + c.SETTLE - 1) == []
    assert c.due(db, b + c.SETTLE) == [c.START]
    assert c.due(db, c.END + c.GRACE) == []


def test_export_preserves_duplicates_source_order_and_half_open_boundaries():
    start = c.START
    a = [start, 100, 101]
    b = [start, 99, 101]
    r = c.encode_window(start, {"covered": True, "ticks": [a, b, b, [start+c.WINDOW, 102, 103]]})
    assert r.status == "covered" and r.count == 3
    data = gzip.decompress(r.payload)
    assert json.loads(data) == [a, b, b]
    assert r.digest == hashlib.sha256(data).hexdigest()


def test_empty_and_malformed_windows_are_not_covered():
    start = c.START
    assert c.encode_window(start, {"covered": True, "ticks": []}).status == "unverified"
    r = c.encode_window(start, {"covered": True, "ticks": [[start, 102, 100]]})
    assert r.status == "error" and r.count == 0


def test_failed_window_retries_but_verified_window_is_never_requeried():
    db = store()
    start = c.START
    now = start + c.WINDOW + c.SETTLE
    c.save(db, start, now, c.encode_window(start, {"covered": False, "ticks": []}))
    assert c.due(db, now) == []
    assert start in c.due(db, now + c.RETRY)
    c.save(db, start, now + c.RETRY, c.encode_window(start, {"covered": True, "ticks": [[start, 1, 2]]}))
    assert start not in c.due(db, now+2*c.RETRY)
    assert db.execute("SELECT COUNT(*) FROM attempts").fetchone()[0] == 2


def test_pinned_database_rejects_a_different_account():
    with pytest.raises(ValueError):
        c.initialize(store(), "mt5:other")
