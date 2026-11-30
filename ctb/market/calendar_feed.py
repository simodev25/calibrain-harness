"""Isolated, rate-limited public calendar HTTP and restart-safe local cache."""
from __future__ import annotations

import asyncio
import email.utils
import json
import math
import re
from pathlib import Path
import time

import aiohttp

from .economic_calendar import EconomicCalendar, SOURCE_URL, parse_weekly

MAX_BYTES = 1024*1024
REFRESH_S = 3600


class CalendarFeed:
    def __init__(self, calendar: EconomicCalendar, session: aiohttp.ClientSession, cache_path: Path, on_change):
        self.calendar, self.session, self.cache_path, self.on_change = calendar, session, cache_path, on_change
        self.next_refresh_at = 0.
        self._failures = 0
        self._stop = asyncio.Event()
        self._lock = asyncio.Lock()
        self._schedule_loaded = False
        self._last_attempt_at = 0.
        self._last_result = None
        self.retry_path = cache_path.with_suffix(cache_path.suffix+".retry.json")

    @staticmethod
    def _write_json(path: Path, data: dict) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(path.suffix+".tmp")
        temp.write_text(json.dumps(data))
        temp.chmod(0o600)
        temp.replace(path)

    def _load_schedule(self, now: float) -> None:
        if self._schedule_loaded:
            return
        self._schedule_loaded = True
        try:
            if not self.retry_path.exists():
                return
            if self.retry_path.stat().st_size > 4096:
                raise ValueError("oversized retry state")
            state = json.loads(self.retry_path.read_text())
            attempt, deadline = state["last_attempt_at"], state["next_refresh_at"]
            if (state.get("version") != 1 or not all(
                    isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
                    for v in (attempt, deadline)) or attempt < 0 or deadline < attempt+REFRESH_S):
                raise ValueError("invalid retry state")
            self._last_attempt_at = attempt
            code=state.get('last_result')
            if isinstance(code,str) and re.fullmatch(r'ok|started|invalid_payload|network_error|http_[1-5]\d\d',code):
                self._last_result=code
            self.next_refresh_at = max(self.next_refresh_at, deadline)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            self.calendar.cache_error = f"calendar retry state rejected: {exc}"
            self.next_refresh_at = max(self.next_refresh_at, now+REFRESH_S)

    def _save_schedule(self) -> bool:
        try:
            self._write_json(self.retry_path, {"version": 1, "last_attempt_at": self._last_attempt_at,
                                              "next_refresh_at": self.next_refresh_at,"last_result":self._last_result})
            return True
        except OSError as exc:
            self.calendar.cache_error = f"calendar retry state not persisted: {exc}"
            return False

    def diagnostics(self):
        return {'last_attempt_at':self._last_attempt_at or None,'next_refresh_at':self.next_refresh_at or None,
                'last_result':self._last_result}

    def load_cache(self, *, now: float) -> bool:
        self._load_schedule(now)
        try:
            if not self.cache_path.exists():
                return False
            if self.cache_path.stat().st_size > MAX_BYTES:
                raise ValueError("calendar cache exceeds size limit")
            self.calendar.install(json.loads(self.cache_path.read_text()), now=now)
            self.next_refresh_at = max(self.next_refresh_at, now, self.calendar.snapshot["fetched_at"]+REFRESH_S)
            self.on_change()
            return True
        except (OSError, ValueError, TypeError, KeyError) as exc:
            self.calendar.last_error = f"calendar cache rejected: {exc}"
            self.on_change()
            return False

    async def refresh(self, *, now: float | None = None) -> bool:
        async with self._lock:
            started = time.time() if now is None else now
            self._load_schedule(started)
            if self._stop.is_set() or started < self.next_refresh_at:
                return False
            self.next_refresh_at = started+REFRESH_S
            self._last_attempt_at = started
            self._last_result = 'started'
            if not self._save_schedule():
                self.calendar.last_error = "calendar fetch postponed: retry deadline cannot be persisted"
                self.on_change()
                return False
            retry_after = 0.
            try:
                async with self.session.get(SOURCE_URL, timeout=aiohttp.ClientTimeout(total=15),
                                            allow_redirects=False) as response:
                    if value := response.headers.get("Retry-After"):
                        received = time.time() if now is None else now
                        try:
                            retry_after = float(value)
                        except ValueError:
                            try:
                                retry_after = email.utils.parsedate_to_datetime(value).timestamp()-received
                            except (ValueError, TypeError, OverflowError):
                                pass
                        if math.isfinite(retry_after) and retry_after > 0:
                            self.next_refresh_at = max(self.next_refresh_at, received+retry_after)
                            self._save_schedule()
                    if 300 <= response.status < 400:
                        raise ValueError("calendar redirect refused")
                    response.raise_for_status()
                    content = bytearray()
                    async for chunk in response.content.iter_chunked(65536):
                        content.extend(chunk)
                        if len(content) > MAX_BYTES:
                            raise ValueError("calendar export exceeds size limit")
                    finished = time.time() if now is None else now
                    snapshot = parse_weekly(json.loads(content), fetched_at=finished)
                    self.calendar.install(snapshot, now=finished)
                self.calendar.last_error = None
                self._last_result = 'ok'
                self._failures = 0
                self.next_refresh_at = max(self.next_refresh_at, finished+REFRESH_S)
                try:
                    self._write_json(self.cache_path, snapshot)
                    self.calendar.cache_error = None
                except OSError as exc:
                    self.calendar.cache_error = f"calendar cache not persisted: {exc}"
                self._save_schedule()
                self.on_change()
                return True
            except (aiohttp.ClientError, OSError, ValueError, TypeError, asyncio.TimeoutError) as exc:
                self._last_result = (f'http_{exc.status}' if isinstance(exc,aiohttp.ClientResponseError) else
                                     'invalid_payload' if isinstance(exc,(ValueError,TypeError)) else 'network_error')
                self.calendar.last_error = f"calendar fetch failed: {type(exc).__name__}: {exc}"
                self._failures += 1
                backoff = REFRESH_S*min(4, 2**min(self._failures-1, 2))
                if not math.isfinite(retry_after):
                    retry_after = 0.
                self.next_refresh_at = max(self.next_refresh_at, started+backoff, started+retry_after)
                self._save_schedule()
                self.on_change()
                return False

    async def loop(self) -> None:
        while not self._stop.is_set():
            await self.refresh()
            try:
                # asyncio timers may exclude host suspend time. Recheck the
                # wall deadline promptly on wake, without bypassing HTTP quotas.
                await asyncio.wait_for(self._stop.wait(), min(60., max(1., self.next_refresh_at-time.time())))
            except asyncio.TimeoutError:
                pass

    def stop(self) -> None:
        self._stop.set()
