"""Shared, read-only clock guard and bounded current-week calendar source."""
import json
import time

import aiohttp

from ..http_tls import tls_context
from ..market.economic_calendar import SOURCE_URL, parse_weekly


class WallClockGuard:
    def __init__(self):
        self.anchor = None
        self.last_wall = None

    def clock_ok(self, wall, mono):
        floor = wall if self.anchor is None else self.anchor[0] + mono - self.anchor[1]
        if (self.last_wall is not None and wall < self.last_wall) or wall < floor - 2:
            return False
        self.anchor = (max(wall, floor), mono)
        self.last_wall = wall
        return True


class CalendarSource(WallClockGuard):
    def __init__(self):
        super().__init__()
        self.snapshot, self.next_refresh, self.state = None, 0.0, 'not_requested'

    async def get(self):
        now = time.monotonic()
        if not self.clock_ok(time.time(), now):
            self.state = 'clock_mismatch'
            self.snapshot = None
            return None
        if now < self.next_refresh:
            return self.snapshot
        self.next_refresh = now + 3600
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=6)) as session:
                async with session.get(SOURCE_URL, ssl=tls_context(), allow_redirects=False) as response:
                    if response.status != 200:
                        raise ValueError(f'calendar HTTP {response.status}')
                    data = bytearray()
                    async for chunk in response.content.iter_chunked(65536):
                        data.extend(chunk)
                        if len(data) > 1024*1024:
                            raise ValueError('calendar too large')
            finished = time.time()
            if not self.clock_ok(finished, time.monotonic()):
                self.state = 'clock_mismatch'
                self.snapshot = None
                return None
            self.snapshot = parse_weekly(json.loads(data), fetched_at=finished)
            self.state = 'ok'
        except (aiohttp.ClientError, TimeoutError, ValueError, OSError):
            self.next_refresh = now + 300
            self.state = 'fetch_failed'  # prior snapshot still goes through freshness/coverage validation
        return self.snapshot
