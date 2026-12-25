"""Explicit server-pinned broker wall-clock <-> UTC boundary. Never infer an offset."""
from __future__ import annotations

from datetime import datetime, timezone
import math
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


WALL_ALIASES = {"FTMO/US-DST": ("America/New_York", 7*3600)}


def resolve_zone(zone_name: str) -> tuple[ZoneInfo, int]:
    """Brut UTC=zone ; FTMO wall = New York wall + 7 h, bascules US incluses."""
    key, shift = WALL_ALIASES.get(zone_name, (zone_name, 0))
    return ZoneInfo(key), shift


class ClockConversionError(ValueError):
    """Native wall time cannot identify exactly one UTC instant."""


class BrokerClock:
    def __init__(self, zone_name: str = "UTC", expected_server: str = ""):
        if zone_name in WALL_ALIASES and not expected_server:
            raise ValueError("Aliased MT5 clock requires an exact expected server")
        try:
            self.zone, self._wall_shift = resolve_zone(zone_name)
        except (ValueError, ZoneInfoNotFoundError) as exc:
            raise ValueError(f"Invalid MT5 timezone {zone_name!r}; install tzdata in the bridge runtime") from exc
        self.zone_name, self.expected_server = zone_name, expected_server
        if zone_name != "UTC" and not expected_server:
            raise ValueError("Non-UTC MT5 timezone requires an exact expected server")

    def verify_server(self, server: str) -> None:
        if self.expected_server and server != self.expected_server:
            raise ValueError("MT5 timezone server mismatch; refusing to reinterpret broker timestamps")

    @staticmethod
    def _finite(value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError("Invalid broker timestamp")

    def to_utc(self, seconds: float) -> float:
        self._finite(seconds)
        if self.zone_name == "UTC":
            return seconds
        wall = datetime.fromtimestamp(seconds-self._wall_shift, timezone.utc).replace(tzinfo=None)
        candidates = set()
        for fold in (0, 1):
            candidate = wall.replace(tzinfo=self.zone, fold=fold).timestamp()
            if datetime.fromtimestamp(candidate, self.zone).replace(tzinfo=None) == wall:
                candidates.add(candidate)
        if len(candidates) != 1:
            kind = "ambiguous" if candidates else "nonexistent"
            raise ClockConversionError(f"MT5 timestamp is {kind} in {self.zone_name}; UTC conversion blocked")
        return candidates.pop()

    def from_utc(self, seconds: float) -> float:
        self._finite(seconds)
        if self.zone_name == "UTC":
            return seconds
        wall = datetime.fromtimestamp(seconds, timezone.utc).astimezone(self.zone)
        raw = wall.replace(tzinfo=timezone.utc).timestamp()+self._wall_shift
        # The native API cannot represent which side of a repeated wall time is intended.
        if abs(self.to_utc(raw)-seconds) > 1e-6:  # datetime precision is one microsecond
            raise ValueError("MT5 history boundary cannot be represented unambiguously")
        return raw

    def session_second(self, utc_second: int) -> int:
        """One-way civil label for strategy rules, never a timestamp to sort or invert."""
        offset = int(datetime.fromtimestamp(utc_second, self.zone).utcoffset().total_seconds())+self._wall_shift
        if offset % 3600:
            raise ClockConversionError("Scraper H1 pivots require a whole-hour broker offset")
        return utc_second + offset

    def normalize_row(self, value: dict) -> dict:
        result = dict(value)
        for key in ("time", "time_msc", "time_update", "time_update_msc",
                    "time_setup", "time_setup_msc", "time_done", "time_done_msc"):
            if key not in value:
                continue
            stamp = value[key]
            self._finite(stamp)
            result["raw_"+key] = stamp
            if stamp == 0:  # MT5 sentinel for an unspecified timestamp, not 1970 local time
                continue
            scale = 1000 if key.endswith("_msc") else 1
            result[key] = round(self.to_utc(stamp/scale)*scale)
        return result
