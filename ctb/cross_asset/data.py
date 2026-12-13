"""Broker bars, stored immutably with explicit modeled availability."""
from __future__ import annotations

import asyncio
from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict, dataclass, fields
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sqlite3
import time
from uuid import uuid4

from ..backtest.history import DAY, HistorySource, _clock_ranges, _historical_batch, canonical
from ..broker.mt5_clock import BrokerClock

FRAMES = (1, 5, 15, 60, 240)  # Exact historical frames supported by the existing bridge.
DELAY = 5  # seconds; modeled historical reporting lag, not observed publication
MAX_BARS = 140_000
SCHEMA = """
CREATE TABLE IF NOT EXISTS xasset_meta (
    key TEXT PRIMARY KEY, value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS research_embargo (
    market TEXT NOT NULL, begins INTEGER NOT NULL, ends INTEGER NOT NULL,
    PRIMARY KEY (market,begins,ends)
);
CREATE TABLE IF NOT EXISTS instruments (
    market TEXT NOT NULL, instrument TEXT NOT NULL, metadata TEXT NOT NULL,
    PRIMARY KEY (market, instrument), UNIQUE (market, metadata)
);
CREATE TABLE IF NOT EXISTS bars (
    market TEXT NOT NULL, instrument TEXT NOT NULL, minutes INTEGER NOT NULL,
    start INTEGER NOT NULL, end INTEGER NOT NULL, available INTEGER NOT NULL, ingested INTEGER NOT NULL,
    open REAL NOT NULL, high REAL NOT NULL, low REAL NOT NULL, close REAL NOT NULL,
    tick_volume INTEGER, real_volume INTEGER, spread_points INTEGER,
    PRIMARY KEY (market, instrument, minutes, start),
    FOREIGN KEY (market, instrument) REFERENCES instruments(market, instrument)
);
CREATE TABLE IF NOT EXISTS observations (
    market TEXT NOT NULL, minutes INTEGER NOT NULL, end INTEGER NOT NULL, symbol TEXT NOT NULL, evidence TEXT NOT NULL,
    PRIMARY KEY (market, minutes, end, symbol)
);
"""


@dataclass(frozen=True)
class Instrument:
    instrument_id: str
    asset_class: str
    quote_currency: str
    provider_symbol: str
    market_type: str
    calendar: str = "broker-observed"
    timezone: str = "UTC"  # normalized timestamps; broker clock in the collection manifest
    unit: str = "price"
    tradable: bool = True  # instrument metadata, never an XASSET execution capability
    provider: str = "MT5"
    availability: str = "close+5s (modeled); actual ingestion recorded separately"

    def __post_init__(self):
        if (not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}", self.instrument_id)
                or not re.fullmatch(r"[A-Za-z0-9_.#-]{1,48}", self.provider_symbol)
                or not re.fullmatch(r"[A-Z]{3}", self.quote_currency)
                or self.asset_class not in {"forex", "metals", "indices", "energy", "crypto", "equities", "other"}
                or self.market_type not in {"CFD", "SPOT", "INDEX"}
                or self.provider != "MT5" or self.unit != "price"
                or self.calendar != "broker-observed" or self.timezone != "UTC"
                or self.availability != "close+5s (modeled); actual ingestion recorded separately"
                or type(self.tradable) is not bool):
            raise ValueError("Invalid MT5 price instrument")


DEFAULT_INSTRUMENTS = (
    Instrument("eurusd-pro", "forex", "USD", "EURUSD.pro", "CFD"),
    Instrument("gbpusd-pro", "forex", "USD", "GBPUSD.pro", "CFD"),
    Instrument("usdjpy-pro", "forex", "JPY", "USDJPY.pro", "CFD"),
    Instrument("gold-cfd", "metals", "USD", "GOLD.pro", "CFD"),
    Instrument("silver-cfd", "metals", "USD", "SILVER.pro", "CFD"),
    Instrument("us100-cfd", "indices", "USD", "US100.pro", "CFD"),
    Instrument("us500-cfd", "indices", "USD", "US500.pro", "CFD"),
    Instrument("wti-cfd", "energy", "USD", "OILWTI.pro", "CFD"),
)


def instruments_from_json(raw: str | None) -> tuple[Instrument, ...]:
    if not raw:
        return DEFAULT_INSTRUMENTS
    rows = json.loads(raw)
    if not isinstance(rows, list) or not 2 <= len(rows) <= 16:
        raise ValueError("Configure 2–16 XASSET instruments")
    items = tuple(Instrument(**row) for row in rows)
    if len({x.instrument_id for x in items}) != len(items) or len({x.provider_symbol for x in items}) != len(items):
        raise ValueError("Duplicate XASSET instrument")
    return items


@dataclass(frozen=True)
class Bar:
    start: int
    end: int
    available: int
    ingested: int
    open: float
    high: float
    low: float
    close: float
    tick_volume: int | None = None
    real_volume: int | None = None
    spread_points: int | None = None


BAR_COLUMNS = ", ".join(f.name for f in fields(Bar))


def _validate_prices(o, h, l, c):
    try:
        valid = all(type(v) in (float, int) and math.isfinite(v) and v > 0 for v in (o, h, l, c))
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError("Invalid candle prices")
    if not l <= min(o, c) <= max(o, c) <= h:
        raise ValueError("Invalid OHLC envelope")


def normalize(raw: dict, *, step: int, ingested: int) -> Bar | None:
    if not isinstance(raw, dict):
        raise ValueError("Malformed candle")
    start, end = raw.get("time"), raw.get("close_time")
    if type(start) is not int or type(end) is not int or not 0 <= start < end < 2**63 or end - start != step:
        raise ValueError("Invalid candle interval")
    if end + DELAY > ingested:
        return None
    o, h, l, c = (raw.get(k) for k in ("open", "high", "low", "close"))
    _validate_prices(o, h, l, c)
    def count(k):
        value = raw.get(k)
        return value if type(value) is int and 0 <= value < 2**63 else None
    return Bar(start, end, end + DELAY, ingested, o, h, l, c,
               count("tick_volume"), count("real_volume"), count("spread_points"))


class MarketData:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript(SCHEMA)
            db.execute("INSERT OR IGNORE INTO xasset_meta VALUES ('journal_id',?)", (uuid4().hex,))

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        try:
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db
        finally:
            db.close()

    def ingest(self, market: str, inst: Instrument, minutes: int, bars: list[Bar]) -> int:
        if type(minutes) is not int or minutes not in FRAMES:
            raise ValueError("Invalid stored candle timeframe")
        meta = canonical(asdict(inst)).decode()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            alias = db.execute("SELECT instrument FROM instruments WHERE market=? AND instrument<>? "
                               "AND json_extract(metadata,'$.provider_symbol')=?",
                               (market, inst.instrument_id, inst.provider_symbol)).fetchone()
            if alias is not None:
                raise ValueError("Exact provider symbol is already mapped to a different canonical ID")
            db.execute("INSERT OR IGNORE INTO instruments VALUES (?,?,?)", (market, inst.instrument_id, meta))
            stored = db.execute("SELECT metadata FROM instruments WHERE market=? AND instrument=?",
                                (market, inst.instrument_id)).fetchone()
            if stored != (meta,):
                raise ValueError("Instrument identity changed; choose another canonical ID")
            key = (market, inst.instrument_id, minutes)
            inserted = 0
            for bar in bars:
                row = db.execute(f"SELECT {BAR_COLUMNS} FROM bars WHERE market=? AND instrument=? AND minutes=? AND start=?",
                                 (*key, bar.start)).fetchone()
                values = tuple(asdict(bar).values())
                if row is None:
                    if (not all(type(t) is int for t in (bar.start, bar.end, bar.available, bar.ingested)) or
                            not 0 <= bar.start < bar.end < bar.available <= bar.ingested < 2**63 or
                            bar.end - bar.start != minutes*60 or bar.available != bar.end+DELAY):
                        raise ValueError("Invalid stored candle availability or interval")
                    _validate_prices(bar.open, bar.high, bar.low, bar.close)
                    db.execute("INSERT INTO bars VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (*key, *values))
                    inserted += 1
                elif row[:3] + row[4:] != values[:3] + values[4:]:
                    raise ValueError("Conflicting historical candle revision")
            return inserted

    def bars(self, market: str, instrument: str, minutes: int, since: int, as_of: int,
             *, limit: int = MAX_BARS, observed: bool = False, public: bool = False) -> list[Bar]:
        if not 1 <= limit <= MAX_BARS:
            raise ValueError("Invalid bar budget")
        # observed=True uses actual ingestion, e.g. for decisions/observations made now.
        with self.connect() as db:
            live = " AND ingested<=?" if observed else ""
            guard = (" AND NOT EXISTS (SELECT 1 FROM research_embargo e WHERE e.market=bars.market"
                     " AND e.begins<=bars.end AND e.ends>bars.start)") if public else ""
            params = (market, instrument, minutes, since, as_of, *((as_of,) if observed else ()), limit)
            rows = db.execute(f"SELECT {BAR_COLUMNS} FROM bars WHERE market=? AND instrument=? AND minutes=? "
                              f"AND start>=? AND available<=?{live}{guard} ORDER BY start DESC LIMIT ?", params)
            return [Bar(*row) for row in reversed(rows.fetchall())]

    def latest(self, market: str, instrument: str, minutes: int) -> int | None:
        with self.connect() as db:
            return db.execute("SELECT max(start) FROM bars WHERE market=? AND instrument=? AND minutes=?",
                              (market, instrument, minutes)).fetchone()[0]

    def distinct_mappings(self, market: str, instruments: tuple[str, ...]) -> bool:
        with self.connect() as db:
            rows = db.execute(f"SELECT metadata FROM instruments WHERE market=? AND instrument IN "
                              f"({','.join('?' for _ in instruments)})", (market, *instruments)).fetchall()
        symbols = [json.loads(row[0])["provider_symbol"] for row in rows]
        return len(set(symbols)) == len(symbols)


def market_key(account: dict) -> str:
    if account.get("mode") != "demo" or account.get("read_only") is not True:
        raise PermissionError("XASSET requires verified read-only MT5 demo")
    return "mt5:" + sha256(account["account_id"].encode()).hexdigest()[:20]


async def collect(source: HistorySource, store: MarketData, universe: tuple[Instrument, ...],
                  minutes: int, start: int, end: int, *, incremental: bool = False,
                  overlap_bars: int = 2, clock=time.time) -> dict:
    """Fetch complete bars in bounded pages without assuming any bar during closures."""
    step = minutes * 60
    if (minutes not in FRAMES or not 0 <= start < end <= int(clock())
            or end - start > min(93 * 86400, MAX_BARS * step) or not 1 <= overlap_bars <= MAX_BARS):
        raise ValueError("Invalid XASSET history period or timeframe")
    try:
        account = await source.account()
    except AttributeError as exc:
        raise ValueError("Malformed broker account response") from exc
    if not isinstance(account, dict):
        raise ValueError("Malformed broker account response")
    market = market_key(account)
    basis = BrokerClock((account.get("time_basis") or {}).get("timezone", "UTC"), account["server"])
    symbols = await source.symbols()
    if not isinstance(symbols, list) or any(not isinstance(x, dict) or not isinstance(x.get("symbol"), str) for x in symbols):
        raise ValueError("Malformed broker catalogue")
    catalogue = Counter(x["symbol"] for x in symbols)
    report = {}
    for inst in universe:
        key = inst.instrument_id
        if catalogue[inst.provider_symbol] != 1:
            report[key] = {"status": "SYMBOL_UNAVAILABLE"}
            continue
        last = await asyncio.to_thread(store.latest, market, key, minutes) if incremental else None
        # Re-fetch an overlap to recover delayed bars; duplicates are idempotent.
        lo = max(start, last - overlap_bars * step) if last is not None else start
        inserted, invalid, pages, accepted = 0, 0, 0, 0
        warnings: set[str] = set()
        status = "OK"
        for a, b, reliable in _clock_ranges(basis, lo * 1000, end * 1000) if lo < end else ():
            if not reliable:
                warnings.add("Ambiguous broker clock range omitted")
                continue
            for left in range(a, b, 3 * DAY):
                right = min(left + 3 * DAY, b)
                for attempt in range(3):
                    try:
                        async with asyncio.timeout(25):
                            records = await _historical_batch(source, inst.provider_symbol, str(minutes), left, right, warnings)
                            if not isinstance(records, (list, tuple)):
                                raise ValueError("Malformed candle page")
                        break
                    except (TimeoutError, RuntimeError, OSError, ValueError):
                        if attempt == 2:
                            records = ()
                            status = "PARTIAL"
                            warnings.add("Broker page unavailable after retries")
                        else:
                            await asyncio.sleep(.5 * 2**attempt)
                pages += 1
                seen = int(clock())
                batch = []
                for item in records:
                    if isinstance(item, dict) and item.get("clock_warning"):
                        warnings.add("Broker omitted ambiguous clock rows")
                    try:
                        bar = normalize(item, step=step, ingested=seen)
                    except ValueError:
                        invalid += 1
                        continue
                    if bar and left <= bar.start * 1000 < right and bar.end <= end:
                        batch.append(bar)
                try:
                    inserted += await asyncio.to_thread(store.ingest, market, inst, minutes, batch)
                    accepted += len(batch)
                except ValueError:
                    status = "PARTIAL"
                    warnings.add("Conflicting identity or candle revision; page omitted")
                await asyncio.sleep(.05)  # serialize and pace the existing broker RPC
        report[key] = {"status": "PARTIAL" if (warnings or invalid) else "NO_DATA" if not accepted else status,
                       "inserted": inserted, "invalid": invalid, "pages": pages,
                       "warnings": sorted(warnings)}
    return {"market": market, "minutes": minutes, "start": start, "end": end,
            "broker_timezone": basis.zone_name, "instruments": report}
