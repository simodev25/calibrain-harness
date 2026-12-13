"""Primary-source Daily Treasury Par Yield Curve, observation only (no FRED or secrets)."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import time
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

from aiohttp import ClientTimeout

URL = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml"
MAX_XML_BYTES = 192_000
METADATA = "{http://schemas.microsoft.com/ado/2007/08/dataservices/metadata}"
DATA = "{http://schemas.microsoft.com/ado/2007/08/dataservices}"
NY = ZoneInfo("America/New_York")


def parse_curve(payload: bytes, received_at: int) -> dict | None:
    if len(payload) > MAX_XML_BYTES or b"\0" in payload or b"<!DOCTYPE" in payload.upper() or b"<!ENTITY" in payload.upper():
        raise ValueError("Invalid Treasury XML envelope")
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        raise ValueError("Unrecognized Treasury XML") from exc
    if root.tag != "{http://www.w3.org/2005/Atom}feed":
        raise ValueError("Unrecognized Treasury feed")
    today = datetime.fromtimestamp(received_at, NY).date()
    available = {}
    for row in root.iter(METADATA + "properties"):
        day = row.findtext(DATA + "NEW_DATE", "")
        try:
            effective = date.fromisoformat(day.split("T", 1)[0])
            values = tuple(float(row.findtext(DATA + f"BC_{years}YEAR", "")) for years in (2, 10, 30))
        except ValueError:
            continue
        if effective > today or not all(-20 <= rate <= 100 for rate in values):
            continue
        if available.setdefault(effective, values) != values:
            raise ValueError("Conflicting Treasury observations")
    if not available:
        return None
    effective = max(available)
    y2, y10, y30 = available[effective]
    return {"source": "U.S. Treasury · Daily Treasury Par Yield Curve Rates", "frequency": "D1",
            "scope": "OBSERVATION_ONLY", "effective_date": effective.isoformat(), "available_at": received_at,
            "published_at": None, "unit": "percent", "years_2": y2, "years_10": y10, "years_30": y30,
            "curve_2s10s_bp": round((y10-y2)*100, 8), "date_age_days": (today-effective).days}


async def fetch_curve(http, *, clock=time.time):
    month = datetime.fromtimestamp(clock(), timezone.utc).date().replace(day=1)
    for day in (month, month - timedelta(days=1)):
        params = {"data": "daily_treasury_yield_curve", "field_tdr_date_value_month": day.strftime("%Y%m")}
        async with http.get(URL, params=params, timeout=ClientTimeout(total=15, connect=5),
                            allow_redirects=False) as response:
            if response.status != 200:
                raise ValueError("Treasury feed unavailable")
            data = bytearray()
            async for chunk in response.content.iter_chunked(8192):
                data.extend(chunk)
                if len(data) > MAX_XML_BYTES:
                    raise ValueError("Treasury feed exceeds size budget")
        observed = parse_curve(bytes(data), int(clock()))
        if observed:
            return observed
    return None
