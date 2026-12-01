"""Validated best-effort schedule and synchronous, entry-only risk evaluation."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import math
import re
from zoneinfo import ZoneInfo
from time import monotonic

from .relevance import FIAT, instrument_profile

SOURCE = "Forex Factory / Fair Economy"
SOURCE_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
CONTEXT_VERSION = "instrument-news-calendar-v1"
WINDOW_S = 900
MAX_AGE_S = 7200
# Calendar-only exposure for the verified MT5 index aliases. News routing stays separate.
INDEX_EXPOSURE = {
    "AU200": ("AUD", "USD"), "EU50": ("EUR", "USD"), "FR40": ("EUR", "USD"),
    "CH20": ("CHF", "USD"), "ES35": ("EUR", "USD"), "PL20": ("PLN", "USD"),
    "US2000": ("USD",),
}
OPEC_MEETINGS = frozenset({"opec meetings", "opec-jmmc meetings"})


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _week(stamp: float) -> tuple[float, float]:
    local = datetime.fromtimestamp(stamp, ZoneInfo("America/New_York"))
    start = (local - timedelta(days=(local.weekday()+1) % 7)).replace(hour=0, minute=0, second=0, microsecond=0)
    return start.timestamp(), (start+timedelta(days=7)).timestamp()


def parse_weekly(payload: object, *, fetched_at: float) -> dict:
    if not _number(fetched_at) or not isinstance(payload, list) or not 0 < len(payload) <= 1000:
        raise ValueError("calendar export must contain 1..1000 events and a valid fetch time")
    begin, end = _week(fetched_at)
    events = {}
    for index, row in enumerate(payload, 1):
        prefix = f"invalid calendar row {index}"
        if not isinstance(row, dict):
            raise ValueError(f"{prefix}: expected an object")
        for key, bound in (("title", 300), ("country", 3), ("date", 50),
                           ("impact", 10), ("forecast", 100), ("previous", 100)):
            if not isinstance(row.get(key), str) or len(row[key]) > bound:
                raise ValueError(f"{prefix}: invalid {key} type or length")
        if not row["title"].strip():
            raise ValueError(f"{prefix}: blank title")
        country = "ALL" if row["country"] in ("All", "ALL") else row["country"]
        if country not in FIAT and country != "ALL":
            detail = country if re.fullmatch(r"[A-Za-z]{3}", country) else "unexpected format"
            raise ValueError(f"{prefix}: unsupported country ({detail})")
        if row["impact"] not in {"High", "Medium", "Low", "Holiday"}:
            impact = row["impact"] if re.fullmatch(r"[A-Za-z-]+", row["impact"]) else "unexpected format"
            raise ValueError(f"{prefix}: unsupported impact ({impact})")
        try:
            date = datetime.fromisoformat(row["date"])
            if date.utcoffset() is None:
                raise ValueError("calendar timestamp has no UTC offset")
            stamp = date.timestamp()
        except (ValueError, TypeError, OverflowError) as exc:
            raise ValueError(f"{prefix}: invalid or offset-less date") from exc
        if not begin <= stamp < end:
            raise ValueError(f"{prefix}: date is outside the current source week")
        normalized_date = date.astimezone(timezone.utc).isoformat()
        title = row["title"].strip()
        eid = hashlib.sha256(f"{normalized_date}|{country}|{title}".encode()).hexdigest()[:20]
        event = {
            "id": eid, "title": title, "country": country, "date": normalized_date,
            "time": stamp, "impact": row["impact"], "forecast": row["forecast"],
            "previous": row["previous"], "actual": None, "source": SOURCE,
        }
        if eid in events and events[eid] != event:
            raise ValueError("conflicting duplicate calendar event")
        events[eid] = event
    return {"source": SOURCE, "fetched_at": fetched_at, "coverage_start": begin,
            "coverage_end": end, "events": sorted(events.values(), key=lambda e: (e["time"], e["id"]))}


def _relevant_event(event: dict, profile: dict) -> bool:
    # Sector labels are denominated USD, not inherently USD-wide macro releases.
    title = event["title"].casefold()
    if title == "crude oil inventories":
        return profile["commodity"] == "oil"
    if title == "natural gas storage":
        return profile["commodity"] == "gas"
    if title in OPEC_MEETINGS:
        return profile["commodity"] == "oil"
    return event["impact"] == "High" and (event["country"] == "ALL" or event["country"] in profile["currencies"])


def _event_window(event: dict) -> tuple[float, float]:
    stamp = event["time"]
    if event["title"].casefold() in OPEC_MEETINGS:
        # The export does not distinguish an all-day placeholder from a fixed hour.
        # For these meetings the source lists an all-day/tentative time, not a release minute.
        day = datetime.fromtimestamp(stamp, ZoneInfo("America/New_York")).replace(
            hour=0, minute=0, second=0, microsecond=0)
        return day.timestamp()-WINDOW_S, (day+timedelta(days=1)).timestamp()+WINDOW_S
    return stamp-WINDOW_S, stamp+WINDOW_S


class EconomicCalendar:
    def __init__(self):
        self._snapshot = None
        self.last_error = None
        self.cache_error = None
        self._clock_anchor = None
        self._last_wall = None

    def _clock_ok(self, now: float) -> bool:
        if not _number(now):
            return False
        mono = monotonic()
        if self._clock_anchor is not None:
            wall, before = self._clock_anchor
            projected = wall+max(0., mono-before)
            if now < self._last_wall or now < projected-2:
                return False
            # Do not move the trusted wall/monotonic lower bound backward.
            now_anchor = max(now, projected)
        else:
            now_anchor = now
        self._last_wall = now
        self._clock_anchor = (now_anchor, mono)
        return True

    @property
    def snapshot(self) -> dict | None:
        return deepcopy(self._snapshot)

    def install(self, snapshot: dict, *, now: float) -> None:
        if not isinstance(snapshot, dict):
            raise ValueError("invalid calendar cache")
        fetched = snapshot.get("fetched_at")
        if not _number(fetched) or not _number(now) or not 0 <= now-fetched <= MAX_AGE_S:
            raise ValueError("calendar cache is stale or future dated")
        clean = parse_weekly(snapshot.get("events"), fetched_at=fetched)
        if (snapshot != clean or _week(now) != (clean["coverage_start"], clean["coverage_end"])):
            raise ValueError("calendar cache is inconsistent or wrong week")
        self._snapshot = clean
        self._clock_ok(now)

    def status(self, *, now: float) -> dict:
        snap = self._snapshot
        age = now-snap["fetched_at"] if snap else None
        status = "unavailable"
        clock_ok = self._clock_ok(now)
        if snap:
            if not clock_ok:
                status = "clock_mismatch"
            elif age < 0 or age > MAX_AGE_S:
                status = "stale"
            elif not snap["coverage_start"] <= now-WINDOW_S or not now+WINDOW_S < snap["coverage_end"]:
                status = "uncovered"
            else:
                status = "healthy"
        return {
            "source": SOURCE, "source_url": SOURCE_URL, "status": status,
            "available": status == "healthy", "fetched_at": snap["fetched_at"] if snap else None,
            "age_s": age, "coverage_start": snap["coverage_start"] if snap else None,
            "coverage_end": snap["coverage_end"] if snap else None,
            "event_count": len(snap["events"]) if snap else None,
            "last_error": self.last_error, "cache_error": self.cache_error,
            "actuals_available": False, "source_updated_at": None,
            "context_version": CONTEXT_VERSION,
            "limitations": "Best-effort current-week schedule; approximate times; no actuals or unscheduled-event coverage.",
        }

    def risk(self, symbol: str, instrument: dict | None = None, *, now: float) -> dict:
        result = self.status(now=now)
        currencies = INDEX_EXPOSURE.get(symbol.upper().split(".")[0])
        profile = ({"currencies": list(currencies), "commodity": None} if currencies
                   else instrument_profile(symbol, instrument))
        result.update(symbol=symbol, currencies=profile["currencies"] if profile else [],
                      events=[], active_events=[], resume_after=None, blocked=True)
        if profile is None:
            result.update(status="unmapped", available=False, reason="economic calendar: unknown instrument exposure")
            return result
        unsupported = [c for c in profile["currencies"] if c not in FIAT]
        if unsupported:
            result.update(status="uncovered", available=False,
                          reason="economic calendar: source does not cover " + ", ".join(unsupported))
            return result
        if not result["available"]:
            result["reason"] = f"economic calendar {result['status']}: scheduled risk unknown; new entries paused"
            return result
        events = [(e, _event_window(e)) for e in self._snapshot["events"] if _relevant_event(e, profile)]
        active = [(deepcopy(e), end) for e, (start, end) in events if start <= now <= end]
        upcoming = [deepcopy(e) for e, (start, end) in events if now <= end and start <= now+86400+WINDOW_S]
        result.update(events=upcoming[:10], active_events=[e for e, _ in active], blocked=bool(active))
        if active:
            result["resume_after"] = max(end for _, end in active)
            result["reason"] = "economic calendar pause: "+", ".join(f"{e['country']} {e['title']}" for e, _ in active)
        else:
            result["reason"] = "economic calendar healthy: no relevant event pause"
        return result
