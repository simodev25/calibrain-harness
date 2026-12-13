"""Two-window receipt audit for the local MT5 demo pilot; not a broker calendar."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import closing
from datetime import UTC, datetime
import http.client
import json
from pathlib import Path
import sqlite3
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from ctb.cross_asset.demo_pilot import FX, JOURNAL, OWNER_KEY, PROBE_TTL
from ctb.cross_asset.validation import MAX_INGEST_LAG_S

UTC_DAYS = ("2026-12-14", "2026-12-15")
OVERVIEW = "/api/cross-asset/v1/overview"
PROVENANCE = "MT5_HISTORY_RPC_WITH_ACTUAL_RECEIPT_TIME"
STEP = 300
CADENCE = 60
SETTLE_S = 30


def stamp(epoch):
    return datetime.fromtimestamp(epoch, UTC).isoformat()


def windows():
    for day in UTC_DAYS:
        start = int(datetime.fromisoformat(day + "T08:00:00+00:00").timestamp())
        yield day, start, start + 2 * 3600, start + 4 * 3600 + 15 * 60


def measure_window(db, market, instrument, *, start, stop, cutoff, now):
    if not 0 <= start < stop < cutoff or (stop - start) % STEP:
        raise ValueError("Invalid audit window")
    expected = set(range(start + STEP, stop + 1, STEP))
    if now < cutoff:
        return {"status": "PENDING", "planned": len(expected)}
    rows = db.execute("SELECT end, ingested FROM bars WHERE market=? AND instrument=? AND minutes=5 "
                      "AND end>? AND end<=? AND ingested<=?", (market, instrument, start, stop, cutoff)).fetchall()
    seen = {}
    for end, receipt in rows:
        if end in seen:
            raise ValueError("Duplicate close in pilot journal")
        if type(end) is not int or type(receipt) is not int or receipt < end:
            raise ValueError("Invalid close or receipt time in pilot journal")
        seen[end] = receipt
    received = expected & seen.keys()
    timely = sum(seen[end] - end <= MAX_INGEST_LAG_S for end in received)
    return {"status": "MEASURED_PROVISIONAL", "planned": len(expected), "on_time": timely,
            "late": len(received) - timely, "unrecorded_at_cutoff": len(expected - received),
            "unexpected_closes": len(seen.keys() - expected)}


def sample_state(overview, *, now, expected_market):
    if overview.get("collection_provenance") != PROVENANCE or overview.get("market_policy_status") != "NOT_QUALIFIED":
        return {"status": "WRONG_PILOT"}
    if overview.get("mode") != "RESEARCH":
        return {"status": "COLLECTOR_UNAVAILABLE"}
    market = overview.get("market")
    if market is not None and market != expected_market:
        return {"status": "WRONG_PILOT"}
    feed = overview.get("pilot_feed") or {}
    state = feed.get("status")
    if state == "ACCOUNT_BLOCKED":
        return {"status": state}
    if (overview.get("collection") or {}).get("status") == "SOURCE_UNAVAILABLE":
        return {"status": "COLLECTOR_UNAVAILABLE"}
    if state == "SOURCE_UNAVAILABLE" or market != expected_market:
        return {"status": "PROBE_NOT_CURRENT"}
    checked = feed.get("checked_at")
    if type(checked) is not int or not 0 <= now - checked <= PROBE_TTL:
        return {"status": "PROBE_NOT_CURRENT"}
    if state == "FRESH_DEMO_QUOTES" and not (type(feed.get("expires_at")) is int and now < feed["expires_at"]):
        return {"status": "PROBE_NOT_CURRENT"}
    if state not in ("FRESH_DEMO_QUOTES", "CONNECTED_QUOTES_STALE"):
        return {"status": "PROBE_NOT_CURRENT"}
    return {"status": state, "fresh_symbols": feed["fresh"], "stale_symbols": feed["stale"]}


def read_sample(market, *, start, stop):
    observed = int(time.time())
    if not start <= observed < stop:
        return None
    try:
        with closing(http.client.HTTPConnection("127.0.0.1", 8813, timeout=4)) as conn:
            conn.request("GET", OVERVIEW)
            response = conn.getresponse()
            if response.status != 200:
                raise ValueError("Unexpected pilot response status")
            raw = response.read(64 * 1024 + 1)
            if len(raw) > 64 * 1024:
                raise ValueError("Pilot overview exceeds response limit")
        state = sample_state(json.loads(raw), now=int(time.time()), expected_market=market)
    except (http.client.HTTPException, OSError, ValueError, TypeError, AttributeError, KeyError):
        state = {"status": "PILOT_API_UNAVAILABLE"}
    return {"observed_at": observed, **state}


def connect(path):
    db = sqlite3.connect(path.absolute().as_uri() + "?mode=ro", uri=True)
    db.execute("PRAGMA query_only=ON")
    return closing(db)


def journal_identity(db):
    meta = dict(db.execute("SELECT key,value FROM xasset_meta WHERE key IN (?,?)", (OWNER_KEY, "journal_id")))
    market = meta.get(OWNER_KEY, "")
    ident = meta.get("journal_id", "")
    if not market.startswith("mt5:") or len(ident) != 32 or any(c not in "0123456789abcdef" for c in ident):
        raise ValueError("Not a pinned demo pilot journal")
    return market, ident


def read_log(path, start, stop):
    samples = {}
    bad = 0
    if path.is_file():
        with path.open() as log:
            for line in log:
                try:
                    s = json.loads(line)
                    observed, status = s["observed_at"], s["status"]
                    if type(observed) is not int or not isinstance(status, str) or not start <= observed < stop:
                        raise ValueError("Invalid audit sample")
                except (ValueError, KeyError, TypeError):
                    bad += 1
                else:
                    samples[observed // CADENCE] = status
    return samples, bad


def report(path, log_dir):
    now = int(time.time())
    binding = log_dir / "journal-id"
    with connect(path) as db:
        db.execute("BEGIN")
        market, ident = journal_identity(db)
        if binding.exists():
            if binding.read_text().strip() != ident:
                raise ValueError("Audit log is bound to a different pilot journal")
        elif any(log_dir.glob("*.jsonl")):
            raise ValueError("Audit log has no pilot journal binding")
        result = {}
        for day, start, stop, cutoff in windows():
            samples, bad_rows = read_log(log_dir / (day + ".jsonl"), start, stop)
            states = dict(Counter(samples.values()))
            result[day] = {"start_utc": stamp(start), "stop_utc": stamp(stop), "cutoff_utc": stamp(cutoff),
                           "sampled_minutes": len(samples), "monitor_states": states,
                           "invalid_log_rows": bad_rows,
                           "monitor_complete": len(samples) == (stop-start)//CADENCE and not bad_rows if now >= stop else None,
                           "broker_calendar_attested": False, "symbols": {
                               inst.provider_symbol: measure_window(db, market, inst.instrument_id,
                                   start=start, stop=stop, cutoff=cutoff, now=now-SETTLE_S) for inst in FX}}
        return {"as_of_utc": stamp(now), "scope": "PILOT_OBSERVATION_ONLY", "journal_id": ident,
                "max_lag_s": MAX_INGEST_LAG_S, "settle_s": SETTLE_S,
                "sessions": result}


def wait_until(target):
    while (delay := target - time.time()) > 0:
        time.sleep(delay)


def save_summary(path, log_dir, day, *, cutoff):
    wait_until(cutoff + SETTLE_S)
    result = report(path, log_dir)
    output = log_dir / (day + "-summary.json")
    tmp = output.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, indent=2) + "\n")
    tmp.replace(output)
    print(f"Receipt audit snapshot written: {output}", flush=True)


def monitor(path, log_dir):
    with connect(path) as db:
        market, ident = journal_identity(db)
    log_dir.mkdir(mode=0o700, exist_ok=True)
    binding = log_dir / "journal-id"
    if binding.exists():
        if binding.read_text().strip() != ident:
            raise ValueError("Audit log is bound to a different pilot journal")
    else:
        if any(log_dir.glob("*.jsonl")):
            raise ValueError("Audit log has no pilot journal binding")
        with binding.open("x") as file:
            file.write(ident + "\n")
    print(f"Receipt audit waiting for {UTC_DAYS[0]} and {UTC_DAYS[-1]}, 08:00–10:00 UTC; output: {log_dir}", flush=True)
    failures = 0
    for day, start, stop, cutoff in windows():
        try:
            wait_until(start)
            if time.time() < stop:
                with (log_dir / (day + ".jsonl")).open("a", buffering=1) as log:
                    while time.time() < stop:
                        sample = read_sample(market, start=start, stop=stop)
                        if sample is None:
                            wait_until(start)
                            continue
                        log.write(json.dumps(sample) + "\n")
                        wait_until(min(stop, (sample["observed_at"] // CADENCE + 1) * CADENCE))
            save_summary(path, log_dir, day, cutoff=cutoff)
        except (OSError, sqlite3.Error, ValueError) as exc:
            failures += 1
            print(f"Receipt audit could not finish {day}: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
    return int(bool(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("report", "monitor"))
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    path = args.workspace / JOURNAL
    if args.command == "monitor":
        return monitor(path, args.out)
    else:
        print(json.dumps(report(path, args.out), indent=2))


if __name__ == "__main__":
    sys.exit(main())
