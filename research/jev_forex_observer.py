"""Read-only, no-model timing qualification for Jev Forex."""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import re
import sqlite3
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode

import aiohttp

MODEL = "typesafe/jev-1.14"
BAR_SECONDS = 900
MAX_VISIBLE_DELAY = 20
_APP_ID = 0x4A464F31  # JFO1
FX = (
    "AUDCAD.pro", "AUDCHF.pro", "AUDUSD.pro", "CADCHF.pro", "CHFJPY.pro", "EURAUD.pro",
    "EURCAD.pro", "EURCHF.pro", "EURGBP.pro", "EURJPY.pro", "EURUSD.pro", "GBPCAD.pro",
    "GBPCHF.pro", "GBPUSD.pro", "USDCAD.pro", "USDCHF.pro", "USDJPY.pro",
)
_SYMBOL = re.compile(r"[A-Z]{6}\.pro")
_TREND = frozenset({
    "return_last_bar_pct", "return_last_12_bars_pct", "price_vs_ema20_pct", "price_vs_ema50_pct",
    "price_vs_ema200_pct", "ema20_vs_ema50_pct", "rsi14", "adx14", "di_plus_minus_di",
    "macd_hist_pct_of_price", "atr14_pct", "bollinger_position_0_to_1", "bollinger_width_pct",
    "range_position_50_bars_0_to_1", "volume_vs_20bar_avg",
})
_VOL = frozenset({
    "sigma_next_bar_pct", "sigma_over_horizon_pct", "long_run_sigma_per_bar_pct",
    "vol_percentile_vs_recent_0_to_1", "persistence_alpha_plus_beta",
})


@dataclass(frozen=True)
class Study:
    market_id: str
    symbols: tuple[str, ...]

    def __post_init__(self):
        if (not re.fullmatch(r"mt5:[0-9a-f]{20}", self.market_id)
                or not self.symbols or len(set(self.symbols)) != len(self.symbols)
                or any(s not in FX for s in self.symbols)):
            raise ValueError("unapproved study identity or symbol list")


class SourceUnavailable(RuntimeError):
    """A read failed. It does not prove that the underlying observation was absent."""


class HttpSource:
    """Narrow GET-only reader of the locally running application's existing API."""

    def __init__(self, session):
        self._session = session

    async def _get(self, path):
        try:
            async with self._session.get(f"http://127.0.0.1:8800{path}", allow_redirects=False) as response:
                if response.status != 200:
                    raise SourceUnavailable(f"local read HTTP {response.status}")
                return await response.json()
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            raise SourceUnavailable("local read unavailable") from exc

    async def overview(self):
        return await self._get("/api/overview")

    async def mt5(self):
        """The light identity endpoint, cheap enough to call every polling round."""
        return await self._get("/api/mt5")

    async def recent_decisions(self, limit=300):
        """One bulk read of the latest decisions for every routed pair.

        The engine serializes this endpoint (~140 ms per call), so one call per pair cost
        ~2.4 s a polling round and pushed the last pair past the 20 s visibility window.
        """
        return await self._get("/api/decisions?" + urlencode({"limit": limit, "model_id": MODEL}))

    async def detail(self, decision_id):
        if type(decision_id) is not int or decision_id <= 0:
            raise ValueError("invalid decision ID")
        return await self._get(f"/api/decision/{decision_id}")

    async def market(self, symbol):
        if symbol not in FX:
            raise ValueError("unapproved symbol")
        return await self._get(f"/api/market/{symbol}?tf=15")


class Journal:
    """Create-only observer log. A sealed bar cannot be edited or reprocessed."""

    def __init__(self, path: Path, *, resume: bool = False):
        created = False
        if not resume:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
            created = True
        self._db = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True)
        try:
            if created:
                self._db.executescript(f"""
                    BEGIN;
                    PRAGMA application_id = {_APP_ID};
                    CREATE TABLE bars (close_utc INTEGER PRIMARY KEY, records TEXT NOT NULL);
                    COMMIT;
                """)
            else:
                try:
                    app = self._db.execute("PRAGMA application_id").fetchone()[0]
                except sqlite3.DatabaseError as exc:
                    raise ValueError("not a Jev observer journal") from exc
                if app != _APP_ID:
                    raise ValueError("not a Jev observer journal")
        except BaseException:
            self._db.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._db.close()

    def write(self, bar, records):
        data = json.dumps(records, allow_nan=False, separators=(",", ":"), sort_keys=True)
        with self._db:
            try:
                self._db.execute("INSERT INTO bars VALUES (?, ?)", (bar, data))
            except sqlite3.IntegrityError as exc:
                raise ValueError("bar already sealed") from exc

    def read(self, bar):
        row = self._db.execute("SELECT records FROM bars WHERE close_utc=?", (bar,)).fetchone()
        return json.loads(row[0]) if row else []


def _verified(payload, study, at):
    if not isinstance(payload, dict):
        raise SourceUnavailable("unexpected overview")
    mt5, acct, cfg = (payload.get(k) or {} for k in ("mt5", "account", "settings"))
    routes = cfg.get("symbol_models") or {}
    data = payload.get("data") or {}
    synced, age = acct.get("last_sync"), data.get("ws_last_msg_age_s")
    checks = {
        "mt5_disconnected": mt5.get("connected") is True,
        "demo_unverified": mt5.get("mode") == acct.get("mode") == "demo",
        "identity_mismatch": mt5.get("market_id") == study.market_id,
        "clock_mismatch": mt5.get("time_basis") == {"timezone": "Europe/Warsaw", "server": "OANDATMS-MT5"},
        "account_sync_error": not any((payload.get("executor_error"), acct.get("sync_error"), mt5.get("error"))),
        "feed_disconnected": data.get("ws_connected") is True,
        "feed_age": _finite(age) and 0 <= age <= 30,
        "account_sync_age": _finite(synced) and 0 <= at - synced <= 30,
        "cadence_mismatch": cfg.get("decision_tf") == "15",
        "symbol_mismatch": set(study.symbols) <= set(cfg.get("symbols") or ()),
        "route_mismatch": all(routes.get(s, cfg.get("model_id")) == MODEL for s in study.symbols),
    }
    failures = [name for name, passed in checks.items() if not passed]
    if failures:
        raise PermissionError("Jev demo observer blocked: " + ", ".join(failures))


def _identity(payload, study):
    """Re-check the demo identity from the light endpoint, without the heavy overview."""
    if not isinstance(payload, dict):
        raise SourceUnavailable("unexpected mt5 status")
    checks = {
        "mt5_disconnected": payload.get("connected") is True,
        "demo_unverified": payload.get("mode") == "demo",
        "identity_mismatch": payload.get("market_id") == study.market_id,
        "clock_mismatch": payload.get("time_basis") == {"timezone": "Europe/Warsaw", "server": "OANDATMS-MT5"},
        "account_sync_error": not payload.get("error"),
    }
    failures = [name for name, passed in checks.items() if not passed]
    if failures:
        raise PermissionError("Jev demo observer blocked: " + ", ".join(failures))


async def _confirm(source, study, clock, wait, attempts=3):
    """The full readiness check, retried so one slow overview does not lose a bar."""
    for attempt in range(attempts):
        try:
            _verified(await source.overview(), study, clock())
            return
        except SourceUnavailable:
            if attempt == attempts - 1:
                raise
            await wait(1)


def _finite(value):
    if type(value) is int:
        return value.bit_length() <= 53  # real JSON numbers here need no arbitrary precision
    return type(value) is float and math.isfinite(value)


def _numeric_block(raw, keys):
    return {k: v for k, v in raw.items() if k in keys and _finite(v)} if isinstance(raw, dict) else {}


def _export(state, symbol, bar, at, price, p):
    stamp = state.get("as_of_utc")
    try:
        stamp = datetime.fromisoformat(stamp) if isinstance(stamp, str) else None
    except ValueError:
        return None
    trends = state.get("trend_by_timeframe")
    if not (
        stamp and stamp.utcoffset() is not None and bar <= stamp.timestamp() <= at
        and state.get("decision_timeframe") == "15m"
        and _finite(state.get("last_price")) and state["last_price"] == price
        and isinstance(trends, dict)
    ):
        return None
    numeric = {tf: _numeric_block(trends.get(tf), _TREND) for tf in ("5m", "15m", "1h", "4h")}
    if "return_last_bar_pct" not in numeric["15m"]:
        return None
    return {
        "instrument": symbol, "last_price": price, "as_of_utc": stamp.astimezone(UTC).isoformat(),
        "decision_timeframe": "15m", "trend_by_timeframe": numeric,
        "historical_base_rates": {"price_higher_at_horizon": p},
        "volatility_forecast": _numeric_block(state.get("volatility_forecast"), _VOL),
        **_numeric_block(state, {"change_24h_pct", "range_position_24h_0_to_1"}),
    }


def _quote(payload, symbol, at):
    if not isinstance(payload, dict) or payload.get("source") != "mt5" or payload.get("symbol") != symbol:
        return None
    tick = payload.get("ticker") or {}
    bid, ask, stamp = (tick.get(k) for k in ("bid1Price", "ask1Price", "quote_time_s"))
    if (tick.get("quote_stale") is False and tick.get("feed_connected") is True
            and all(_finite(v) for v in (bid, ask, stamp)) and 0 < bid <= ask and 0 <= at - stamp <= 30):
        return {"source_time_s": stamp, "seen_s": at, "bid": bid, "ask": ask}
    return None


def _match(row, study, symbol, bar):
    return (
        isinstance(row, dict) and row.get("market_id") == study.market_id and row.get("symbol") == symbol
        and row.get("model_id") == MODEL and row.get("probe") is None
        and _finite(row.get("ts")) and bar <= row["ts"] <= bar + 30
    )


def _extract(raw, study, symbol, bar, at):
    if not _match(raw, study, symbol, bar) or str(raw.get("decision_tf")) != "15" or at < bar:
        return None
    decision, state = raw.get("decision_json"), raw.get("state_json")
    if not isinstance(decision, dict) or not isinstance(state, dict) or decision.get("analysis_only") is not False:
        return None
    if (decision.get("meta") or {}).get("bar_close_time") != bar * 1000:
        return None
    hard = (decision.get("gate_kinds") or {}).get("hard")
    events = decision.get("events")
    rates = state.get("historical_base_rates") or {}
    p = rates.get("price_higher_at_horizon")
    geometry = [raw.get(k) for k in ("price", "sl_bp", "tp_bp")]
    if not (isinstance(hard, list) and isinstance(events, list) and _finite(p) and 0 <= p <= 1
            and all(_finite(v) and v > 0 for v in geometry)):
        return None
    clean = _export(state, symbol, bar, at, geometry[0], p)
    if clean is None:
        return None
    kinds = decision.get("gate_kinds") or {}
    quality = [g for g in (kinds.get("quality") or []) if isinstance(g, str)]
    timely = at - bar <= MAX_VISIBLE_DELAY
    return {
        "symbol": symbol, "decision_id": raw["id"], "source_sent_s": raw["ts"], "first_seen_s": at,
        "status": "on_time" if timely else "late", "horizon_min": raw.get("horizon_min"),
        "admissible": timely and raw.get("horizon_min") == 240 and bool(events) and not hard,
        "market_event": bool(events), "hard_gates_clear": not hard, "p_base": p,
        "events": [e for e in events if isinstance(e, str)],
        "hard_gates": [g for g in hard if isinstance(g, str)],
        "quality_gates": quality,
        "model_drift": any(g.startswith("model drift detected") for g in quality),
        "reference_price": geometry[0], "sl_bp": geometry[1], "tp_bp": geometry[2],
        "state": clean,
    }


async def observe_bar(source, journal, study, bar, *, clock=time.time, wait=asyncio.sleep, grace_s=60):
    """Measure the first complete reads, not the timestamp written before the model call."""
    if type(bar) is not int or bar % BAR_SECONDS or not 20 <= grace_s <= 90:
        raise ValueError("invalid M15 bar or grace")
    if clock() > bar:
        raise ValueError("an observer cannot qualify a bar it started watching after close")
    await wait(max(0, bar - clock()))
    await _confirm(source, study, clock, wait)
    found = {}

    async def read_symbol(symbol, heads):
        try:
            for head in heads:
                if not _match(head, study, symbol, bar) or not isinstance(head.get("gate_kinds"), dict):
                    continue
                if type(head.get("id")) is not int:
                    continue
                raw = await source.detail(head["id"])
                if not isinstance(raw, dict) or raw.get("id") != head["id"]:
                    continue
                row = _extract(raw, study, symbol, bar, clock())
                if row is not None:
                    try:
                        snapshot = await source.market(symbol)
                        row["quote"] = _quote(snapshot, symbol, clock())
                    except SourceUnavailable:
                        row["quote"] = None
                    return row
        except SourceUnavailable:
            return None
        return None

    faults = 0
    while clock() < bar + grace_s and len(found) < len(study.symbols):
        try:
            _identity(await source.mt5(), study)
            heads = await source.recent_decisions()
        except SourceUnavailable:
            faults += 1
            heads = None
        if heads is not None:
            by_symbol: dict[str, list] = {}
            for head in heads:
                if isinstance(head, dict) and isinstance(head.get("symbol"), str):
                    by_symbol.setdefault(head["symbol"], []).append(head)
            pending = [s for s in study.symbols if s not in found]
            for row in await asyncio.gather(*(read_symbol(s, by_symbol.get(s, ())) for s in pending)):
                if row is not None:
                    found[row["symbol"]] = row
        if len(found) < len(study.symbols) and clock() < bar + grace_s:
            await wait(min(1, bar + grace_s - clock()))

    # Do not publish even locally if account identity changed during the reads.
    await _confirm(source, study, clock, wait)
    rows = [found.get(s, {"symbol": s, "status": "missing", "admissible": False,
                         "overview_errors": faults}) for s in study.symbols]
    journal.write(bar, rows)
    return rows


def probe_status(timely: list[int]) -> str:
    if any(n < 16 for n in timely):
        return "blocked"
    return "qualified" if len(timely) >= 3 else "pending"


async def _probe(study, journal, first_bar):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=2), trust_env=False) as session:
        source = HttpSource(session)
        _verified(await source.overview(), study, time.time())
        timely = []
        print(json.dumps({"mode": "read_only_probe", "first_close": datetime.fromtimestamp(first_bar, UTC).isoformat()}), flush=True)
        for offset in range(3):
            bar = first_bar + BAR_SECONDS * offset
            rows = await observe_bar(source, journal, study, bar)
            n = sum(r["status"] == "on_time" for r in rows)
            timely.append(n)
            summary = {
                "bar_utc": datetime.fromtimestamp(bar, UTC).isoformat(), "expected": len(rows),
                "on_time": n, "late": sum(r["status"] == "late" for r in rows),
                "missing": sum(r["status"] == "missing" for r in rows),
                "admissible": sum(r["admissible"] for r in rows), "status": probe_status(timely),
            }
            print(json.dumps(summary), flush=True)
            if summary["status"] == "blocked":
                return 2
        return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--market-id", required=True, help="already verified demo account fingerprint")
    parser.add_argument("--journal", type=Path, required=True, help="new, private SQLite journal")
    parser.add_argument("--first-close", type=int, help="UTC epoch seconds; defaults to the next M15 close")
    args = parser.parse_args()
    first = args.first_close or (int(time.time() + 3) // BAR_SECONDS + 1) * BAR_SECONDS
    with Journal(args.journal) as journal:
        return asyncio.run(_probe(Study(args.market_id, FX), journal, first))


if __name__ == "__main__":
    raise SystemExit(main())
