"""Isolated, rate-limited public calendar HTTP and restart-safe local cache."""
from __future__ import annotations

import asyncio
import email.utils
import json
import math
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

    def load_cache(self, *, now: float) -> bool:
        try:
            if not self.cache_path.exists():
                return False
            if self.cache_path.stat().st_size > MAX_BYTES:
                raise ValueError("calendar cache exceeds size limit")
            self.calendar.install(json.loads(self.cache_path.read_text()), now=now)
            self.next_refresh_at = max(now, self.calendar.snapshot["fetched_at"]+REFRESH_S)
            self.on_change()
            return True
        except (OSError, ValueError, TypeError, KeyError) as exc:
            self.calendar.last_error = f"calendar cache rejected: {exc}"
            self.on_change()
            return False

    async def refresh(self, *, now: float | None = None) -> bool:
        async with self._lock:
            started = time.time() if now is None else now
            if self._stop.is_set() or started < self.next_refresh_at:
                return False
            self.next_refresh_at = started+REFRESH_S
            retry_after = 0.
            try:
                async with self.session.get(SOURCE_URL, timeout=aiohttp.ClientTimeout(total=15),
                                            allow_redirects=False) as response:
                    if value := response.headers.get("Retry-After"):
                        try:
                            retry_after = float(value)
                        except ValueError:
                            try:
                                retry_after = email.utils.parsedate_to_datetime(value).timestamp()-started
                            except (ValueError, TypeError, OverflowError):
                                pass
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
                self._failures = 0
                self.next_refresh_at = finished+REFRESH_S
                try:
                    self.cache_path.parent.mkdir(parents=True, exist_ok=True)
                    temp = self.cache_path.with_suffix(self.cache_path.suffix+".tmp")
                    temp.write_text(json.dumps(snapshot))
                    temp.chmod(0o600)
                    temp.replace(self.cache_path)
                    self.calendar.cache_error = None
                except OSError as exc:
                    self.calendar.cache_error = f"calendar cache not persisted: {exc}"
                self.on_change()
                return True
            except (aiohttp.ClientError, OSError, ValueError, TypeError, asyncio.TimeoutError) as exc:
                self.calendar.last_error = f"calendar fetch failed: {type(exc).__name__}: {exc}"
                self._failures += 1
                backoff = REFRESH_S*min(4, 2**min(self._failures-1, 2))
                if not math.isfinite(retry_after):
                    retry_after = 0.
                self.next_refresh_at = max(self.next_refresh_at, started+backoff, started+retry_after)
                self.on_change()
                return False

    async def loop(self) -> None:
        while not self._stop.is_set():
            await self.refresh()
            try:
                await asyncio.wait_for(self._stop.wait(), max(1., self.next_refresh_at-time.time()))
            except asyncio.TimeoutError:
                pass

    def stop(self) -> None:
        self._stop.set()
