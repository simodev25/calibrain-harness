#!/usr/bin/env python3
"""NOAA GEFS v12 (pgrb2ap5, geavg) 2 m temperature extraction for X22 gas-weather.

Scope: point temperatures and publication timestamps ONLY.
No strategy scoring, no broker access, no orders.

Facts used (verified once, reused here):
  * Bucket ``noaa-gefs-pds`` (us-east-1). Object key:
        gefs.<YYYYMMDD>/12/atmos/pgrb2ap5/geavg.t12z.pgrb2a.0p50.f<NNN>
    Sibling ``<key>.idx`` is a wgrib2-style index whose line format is
        recno:offset:d=<YYYYMMDDHH>:VAR:LEVEL:fcst:...
    i.e. the BYTE OFFSET is FIELD 2 (field 1 is the message record number).
  * Only the message of ``TMP:2 m above ground`` is needed; the next line's
    offset bounds it, so a single HTTP Range request (~240 KB) suffices.
  * Decoding via ``eccodes`` (grid Ni=720, Nj=361, lat 90 -> -90,
    lon 0 -> 359.5, values in Kelvin).
  * Publication evidence is the S3 object ``Last-Modified`` from a HEAD.

Cycles: 12Z only.  Leads for target US day d in 1..7 (relative to the 12Z
cycle): [24d-12, 24d-6, 24d, 24d+6] hours -> 00/06/12/18Z the four synoptic
hours of day d.  28 fields per cycle.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import io
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from email.utils import parsedate_to_datetime
from typing import Dict, Iterable, List, Optional, Tuple

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

BUCKET = "noaa-gefs-pds"
S3_BASE = f"https://{BUCKET}.s3.amazonaws.com"
CYCLE_HOUR = 12
PGRB = "pgrb2ap5"
MEMBER = "geavg"
TARGET_VAR = "TMP"
TARGET_LEVEL = "2 m above ground"

# Fixed CONUS sampling grid (no interpolation, nearest grid point).
LATS: List[float] = [25.0 + 2.5 * i for i in range(11)]        # 25.0 .. 50.0
LONS: List[float] = [-125.0 + 2.5 * i for i in range(25)]      # -125.0 .. -65.0

# Decoded grid geometry (validated at decode time).
GRID_NI = 720
GRID_NJ = 361
GRID_LAT1 = 90.0
GRID_LON1 = 0.0
GRID_INC = 0.5
KELVIN_OFFSET = 273.15

REWRITE_HOURS = 48  # Last-Modified > cycle + 48h => rewritten


class GEFSError(Exception):
    """Base error for the GEFS extraction."""


class GEFSNetworkError(GEFSError):
    """Transport failure (curl error, timeout)."""


class GEFSNotFound(GEFSError):
    """HTTP 404/403 for a required object."""


# --------------------------------------------------------------------------
# Key helpers
# --------------------------------------------------------------------------

def object_key(cycle_date: dt.date, lead: int, cycle_hour: int = CYCLE_HOUR) -> str:
    ymd = cycle_date.strftime("%Y%m%d")
    return (
        f"gefs.{ymd}/{cycle_hour:02d}/atmos/{PGRB}/"
        f"{MEMBER}.t{cycle_hour:02d}z.pgrb2a.0p50.f{lead:03d}"
    )


def idx_key(cycle_date: dt.date, lead: int, cycle_hour: int = CYCLE_HOUR) -> str:
    return object_key(cycle_date, lead, cycle_hour) + ".idx"


def object_url(key: str) -> str:
    return f"{S3_BASE}/{key}"


def lead_hours_for_day(d: int) -> List[int]:
    """Four synoptic leads (h after the 12Z init) for US day d in 1..7."""
    return [24 * d - 12, 24 * d - 6, 24 * d, 24 * d + 6]


def all_leads() -> List[int]:
    out: List[int] = []
    for d in range(1, 8):
        out.extend(lead_hours_for_day(d))
    return sorted(set(out))  # 28 fields


def synoptic_utc_hour(lead: int) -> int:
    """UTC hour (0/6/12/18) of the valid time for a lead from a 12Z cycle."""
    return (CYCLE_HOUR + lead) % 24


def valid_date(cycle_date: dt.date, lead: int) -> dt.date:
    return (dt.datetime(cycle_date.year, cycle_date.month, cycle_date.day,
                        CYCLE_HOUR) + dt.timedelta(hours=lead)).date()


def cycle_datetime(cycle_date: dt.date, cycle_hour: int = CYCLE_HOUR) -> dt.datetime:
    return dt.datetime(cycle_date.year, cycle_date.month, cycle_date.day,
                       cycle_hour, tzinfo=dt.timezone.utc)


def is_rewritten(last_mods: Iterable[dt.datetime], cycle_date: dt.date,
                 cycle_hour: int = CYCLE_HOUR, hours: int = REWRITE_HOURS) -> bool:
    """A required object was rewritten if its Last-Modified is > cycle + hours."""
    threshold = cycle_datetime(cycle_date, cycle_hour) + dt.timedelta(hours=hours)
    return any(lm > threshold for lm in last_mods)


# --------------------------------------------------------------------------
# HTTP (curl) helpers -- plain urllib has a broken local SSL store
# --------------------------------------------------------------------------

def _curl(url: str, timeout: int = 90, byte_range: Optional[Tuple[int, int]] = None,
          retries: int = 2) -> Tuple[int, bytes]:
    """Return (http_status, body). Raises GEFSNetworkError on transport failure."""
    last_err: Optional[str] = None
    for attempt in range(retries + 1):
        fd, path = tempfile.mkstemp(prefix="gefs_")
        os.close(fd)
        args = ["curl", "-sS", "--max-time", str(timeout), "-o", path,
                "-w", "%{http_code}"]
        if byte_range is not None:
            args += ["-r", f"{byte_range[0]}-{byte_range[1]}"]
        args.append(url)
        try:
            p = subprocess.run(args, capture_output=True, text=True)
        except Exception as exc:  # pragma: no cover - environment dependent
            os.unlink(path)
            last_err = str(exc)
            continue
        code = (p.stdout or "").strip()
        if not code:
            last_err = f"curl rc={p.returncode}: {p.stderr.strip()}"
            os.unlink(path)
            continue
        with open(path, "rb") as fh:
            body = fh.read()
        os.unlink(path)
        try:
            status = int(code)
        except ValueError:
            last_err = f"unparsable http code {code!r}"
            continue
        return status, body
    raise GEFSNetworkError(f"curl failed for {url}: {last_err}")


def head(url: str, timeout: int = 60) -> Tuple[int, Dict[str, str]]:
    """HEAD an object; return (status, lowercased headers)."""
    last_err: Optional[str] = None
    for _ in range(3):
        p = subprocess.run(["curl", "-sS", "-I", "--max-time", str(timeout), url],
                           capture_output=True, text=True)
        if p.returncode != 0:
            last_err = p.stderr.strip()
            continue
        status: Optional[int] = None
        headers: Dict[str, str] = {}
        for line in p.stdout.splitlines():
            if line.startswith("HTTP/"):
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    status = int(parts[1])
                    headers = {}
            elif ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()
        if status is None:
            last_err = "no HTTP status in HEAD response"
            continue
        return status, headers
    raise GEFSNetworkError(f"HEAD failed for {url}: {last_err}")


def fetch_text(url: str, timeout: int = 90) -> Tuple[int, str]:
    status, body = _curl(url, timeout=timeout)
    return status, body.decode("utf-8", errors="replace")


def fetch_bytes(url: str, byte_range: Tuple[int, int],
                timeout: int = 90) -> Tuple[int, bytes]:
    return _curl(url, timeout=timeout, byte_range=byte_range)


# --------------------------------------------------------------------------
# .idx parsing
# --------------------------------------------------------------------------

@dataclass
class IdxRecord:
    rec: int
    offset: int
    date: str          # d=YYYYMMDDHH
    var: str
    level: str
    fcst: str
    raw: str


def parse_idx(text: str) -> List[IdxRecord]:
    """Parse a wgrib2-style .idx. Field 1 = recno, FIELD 2 = byte offset."""
    records: List[IdxRecord] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(":")
        if len(parts) < 5:
            continue
        try:
            rec = int(parts[0])
            offset = int(parts[1])
        except ValueError:
            continue  # not a data line
        fcst = parts[5] if len(parts) > 5 else ""
        records.append(IdxRecord(rec, offset, parts[2], parts[3], parts[4],
                                 fcst, line))
    return records


def find_message(records: List[IdxRecord], var: str, level: str
                 ) -> Optional[Tuple[int, int]]:
    """Byte range [start, end] of the first message matching (var, level).

    end is inclusive; it is the next record's offset minus one (or EOF when the
    message is last). Returns None when no record matches.
    """
    for i, rec in enumerate(records):
        if rec.var == var and rec.level == level:
            start = rec.offset
            if i + 1 < len(records):
                end = records[i + 1].offset - 1
            else:
                end = None  # open-ended -> read to EOF
            return start, end
    return None


# --------------------------------------------------------------------------
# GRIB decoding
# --------------------------------------------------------------------------

@dataclass
class DecodedField:
    ni: int
    nj: int
    lat1: float
    lat2: float
    lon1: float
    lon2: float
    inc: float
    short_name: str
    level: int
    values: object  # numpy array
    message_count: int


def decode_grib(raw: bytes, expect_single: bool = True) -> DecodedField:
    """Decode a raw GRIB byte blob; validate single message and 0.5deg geometry."""
    import eccodes

    fd, path = tempfile.mkstemp(prefix="gefs_dec_", suffix=".grib2")
    os.close(fd)
    try:
        with open(path, "wb") as fh:
            fh.write(raw)
        with open(path, "rb") as fh:
            count = eccodes.codes_count_in_file(fh)
        if expect_single and count != 1:
            raise GEFSError(f"expected exactly 1 GRIB message, found {count}")
        with open(path, "rb") as fh:
            gid = eccodes.codes_new_from_file(fh, eccodes.CODES_PRODUCT_GRIB)
            if gid is None:
                raise GEFSError("eccodes returned no handle")
            try:
                ni = int(eccodes.codes_get(gid, "Ni"))
                nj = int(eccodes.codes_get(gid, "Nj"))
                lat1 = float(eccodes.codes_get(gid, "latitudeOfFirstGridPointInDegrees"))
                lat2 = float(eccodes.codes_get(gid, "latitudeOfLastGridPointInDegrees"))
                lon1 = float(eccodes.codes_get(gid, "longitudeOfFirstGridPointInDegrees"))
                lon2 = float(eccodes.codes_get(gid, "longitudeOfLastGridPointInDegrees"))
                inc = float(eccodes.codes_get(gid, "iDirectionIncrementInDegrees"))
                short_name = str(eccodes.codes_get(gid, "shortName"))
                level = int(eccodes.codes_get(gid, "level"))
                values = eccodes.codes_get_array(gid, "values")
            finally:
                eccodes.codes_release(gid)
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass

    if (ni, nj) != (GRID_NI, GRID_NJ):
        raise GEFSError(f"unexpected grid shape Ni={ni} Nj={nj}")
    if abs(lat1 - GRID_LAT1) > 1e-6 or abs(lat2 + GRID_LAT1) > 1e-6:
        raise GEFSError(f"unexpected latitude span {lat1}..{lat2}")
    if abs(lon1 - GRID_LON1) > 1e-6 or abs(inc - GRID_INC) > 1e-9:
        raise GEFSError(f"unexpected longitude origin/step {lon1}/{inc}")
    if expect_single and short_name not in ("2t", "t"):
        raise GEFSError(f"unexpected shortName {short_name!r}")
    return DecodedField(ni, nj, lat1, lat2, lon1, lon2, inc, short_name,
                        level, values, count)


def sample_points(dec: DecodedField, lats: Iterable[float] = LATS,
                  lons: Iterable[float] = LONS) -> List[Tuple[float, float, float]]:
    """Nearest-grid-point Kelvin -> Celsius over the fixed grid. No interpolation."""
    out: List[Tuple[float, float, float]] = []
    for lat in lats:
        j = int(round((dec.lat1 - lat) / dec.inc))
        if j < 0 or j >= dec.nj:
            raise GEFSError(f"lat {lat} outside grid")
        for lon in lons:
            lon_pos = lon % 360.0
            i = int(round((lon_pos - dec.lon1) / dec.inc))
            if i < 0 or i >= dec.ni:
                raise GEFSError(f"lon {lon} outside grid")
            val = float(dec.values[j * dec.ni + i])
            out.append((float(lat), float(lon), round(val - KELVIN_OFFSET, 3)))
    return out


# --------------------------------------------------------------------------
# Per-lead / per-cycle extraction
# --------------------------------------------------------------------------

@dataclass
class LeadFetch:
    lead: int
    head_status: int
    last_modified: Optional[dt.datetime]
    idx_status: int
    idx_text: Optional[str]
    grib_status: int
    grib_bytes: Optional[bytes]
    error: Optional[str] = None
    bytes_fetched: int = 0


def _parse_last_modified(headers: Dict[str, str]) -> Optional[dt.datetime]:
    lm = headers.get("last-modified")
    if not lm:
        return None
    parsed = parsedate_to_datetime(lm)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def _cache_read(path: str, binary: bool = False):
    try:
        return open(path, "rb" if binary else "r").read()
    except OSError:
        return None


def _cache_write(path: str, data) -> None:
    """Best-effort cache write; never let a vanished cache dir abort a run."""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb" if isinstance(data, bytes) else "w") as fh:
            fh.write(data)
    except OSError:
        pass


def fetch_lead(cycle_date: dt.date, lead: int, cache_dir: Optional[str],
              cycle_hour: int = CYCLE_HOUR) -> LeadFetch:
    """Fetch HEAD + .idx + the TMP 2m byte range for one lead."""
    key = object_key(cycle_date, lead, cycle_hour)
    ik = key + ".idx"
    fetched = 0

    # HEAD for publication evidence.
    try:
        hstatus, headers = head(object_url(key))
        last_modified = _parse_last_modified(headers) if hstatus == 200 else None
    except GEFSNetworkError as exc:
        return LeadFetch(lead, 0, None, 0, None, 0, None, str(exc), fetched)
    if hstatus != 200:
        return LeadFetch(lead, hstatus, None, 0, None, 0, None,
                         f"HEAD status {hstatus}", fetched)

    # .idx (cached, best-effort).
    idx_path = os.path.join(cache_dir, key.replace("/", "_") + ".idx") if cache_dir else None
    idx_text = _cache_read(idx_path) if idx_path else None
    if idx_text is not None:
        idx_status = 200
    else:
        try:
            idx_status, idx_text = fetch_text(object_url(ik))
        except GEFSNetworkError as exc:
            return LeadFetch(lead, hstatus, last_modified, 0, None, 0, None,
                             str(exc), fetched)
        fetched += len(idx_text.encode("utf-8"))
        if idx_status == 200 and idx_path:
            _cache_write(idx_path, idx_text)
    if idx_status != 200:
        return LeadFetch(lead, hstatus, last_modified, idx_status, None, 0, None,
                         f".idx status {idx_status}", fetched)

    records = parse_idx(idx_text or "")
    rng = find_message(records, TARGET_VAR, TARGET_LEVEL)
    if rng is None:
        return LeadFetch(lead, hstatus, last_modified, idx_status, idx_text, 0,
                         None, "TMP:2 m above ground absent from .idx", fetched)

    start, end = rng
    grib_path = os.path.join(cache_dir, key.replace("/", "_") + f".f{lead:03d}.grib2") if cache_dir else None
    grib_bytes = _cache_read(grib_path, binary=True) if grib_path else None
    if grib_bytes is not None:
        grib_status = 200
    else:
        try:
            if end is None:
                grib_status, grib_bytes = _curl(object_url(key))
            else:
                grib_status, grib_bytes = fetch_bytes(object_url(key), (start, end))
        except GEFSNetworkError as exc:
            return LeadFetch(lead, hstatus, last_modified, idx_status, idx_text,
                             0, None, str(exc), fetched)
        fetched += len(grib_bytes)
        if grib_status in (200, 206) and grib_path:
            _cache_write(grib_path, grib_bytes)

    return LeadFetch(lead, hstatus, last_modified, idx_status, idx_text,
                     grib_status, grib_bytes, None, fetched)


@dataclass
class CycleResult:
    cycle_date: dt.date
    release_utc: Optional[dt.datetime]
    objects_found: int
    objects_missing: int
    all_head_ok: bool
    rewritten_flag: bool
    idx_manifest_sha256: str
    usable: bool
    reason: str
    rows: List[Tuple]  # (valid_date, cycle_date, synoptic_utc_hour, lead, lat, lon, temp_c)
    fields_decoded: int
    bytes_fetched: int
    per_lead_notes: List[str] = field(default_factory=list)


def process_cycle(cycle_date: dt.date, cache_dir: Optional[str] = None,
                  workers: int = 8, cycle_hour: int = CYCLE_HOUR,
                  decode_ok = True) -> CycleResult:
    leads = all_leads()
    n = len(leads)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        fetches = list(ex.map(lambda L: fetch_lead(cycle_date, L, cache_dir, cycle_hour), leads))

    last_mods: List[dt.datetime] = []
    found = 0
    head_ok = True
    rows: List[Tuple] = []
    notes: List[str] = []
    fields_decoded = 0
    bytes_fetched = sum(f.bytes_fetched for f in fetches)
    manifest_lines: List[str] = []
    missing_reasons: List[str] = []

    for f in fetches:
        if f.last_modified is not None:
            last_mods.append(f.last_modified)
        if f.grib_bytes is not None and f.grib_status in (200, 206) and f.error is None:
            found += 1
        if f.head_status != 200 or f.last_modified is None:
            head_ok = False
        if f.error:
            missing_reasons.append(f"lead {f.lead}: {f.error}")
        # .idx manifest (hash whatever .idx content we actually used)
        if f.idx_text is not None:
            manifest_lines.append(
                f"{f.lead:03d} {object_key(cycle_date, f.lead, cycle_hour)}.idx "
                f"{hashlib.sha256(f.idx_text.encode()).hexdigest()}"
            )

    manifest_sha = hashlib.sha256(
        ("\n".join(sorted(manifest_lines)) + "\n").encode()).hexdigest()

    rewritten = is_rewritten(last_mods, cycle_date, cycle_hour)
    release = max(last_mods) if last_mods else None

    usable = True
    reason = ""
    if found != n:
        usable = False
        reason = "missing required object(s): " + "; ".join(missing_reasons[:4])
    elif rewritten:
        usable = False
        reason = "rewritten object(s): Last-Modified > cycle+48h"
    elif not head_ok:
        usable = False
        reason = "HEAD incomplete"

    # Decode serially (eccodes is safest single-threaded).
    if usable and decode_ok:
        for f in fetches:
            try:
                dec = decode_grib(f.grib_bytes)
                pts = sample_points(dec)
            except Exception as exc:  # noqa: BLE001
                usable = False
                reason = f"decode/sample failed at lead {f.lead}: {exc}"
                rows = []
                break
            fields_decoded += 1
            vd = valid_date(cycle_date, f.lead).isoformat()
            hour = synoptic_utc_hour(f.lead)
            for (lat, lon, tc) in pts:
                rows.append((vd, cycle_date.isoformat(), hour, f.lead, lat, lon, tc))

    return CycleResult(
        cycle_date=cycle_date,
        release_utc=release,
        objects_found=found,
        objects_missing=n - found,
        all_head_ok=head_ok,
        rewritten_flag=rewritten,
        idx_manifest_sha256=manifest_sha,
        usable=usable,
        reason=reason,
        rows=rows,
        fields_decoded=fields_decoded,
        bytes_fetched=bytes_fetched,
        per_lead_notes=missing_reasons,
    )


# --------------------------------------------------------------------------
# Writers
# --------------------------------------------------------------------------

POINT_COLUMNS = ["valid_date", "cycle_date", "synoptic_utc_hour", "lead_hours",
                 "lat", "lon", "temp_c"]
RELEASE_COLUMNS = ["cycle_date", "release_utc", "objects_found", "objects_missing",
                   "all_head_ok", "rewritten_flag", "sha256_of_idx_manifest"]


def _iso_z(value: Optional[dt.datetime]) -> str:
    if value is None:
        return ""
    return value.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_releases(path: str, results: List[CycleResult]) -> None:
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(RELEASE_COLUMNS)
        for r in sorted(results, key=lambda r: r.cycle_date):
            w.writerow([
                r.cycle_date.isoformat(),
                _iso_z(r.release_utc),
                r.objects_found,
                r.objects_missing,
                "true" if r.all_head_ok else "false",
                "true" if r.rewritten_flag else "false",
                r.idx_manifest_sha256,
            ])


def write_pointtemp(path: str, rows: Iterable[Tuple]) -> None:
    with gzip.open(path, "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(POINT_COLUMNS)
        for row in rows:
            w.writerow(row)


def read_pointtemp(path: str) -> List[Tuple]:
    if not os.path.exists(path):
        return []
    out: List[Tuple] = []
    with gzip.open(path, "rt", newline="") as fh:
        r = csv.reader(fh)
        header = next(r, None)
        for row in r:
            if row:
                out.append(tuple(row))
    return out


# --------------------------------------------------------------------------
# Driver
# --------------------------------------------------------------------------

def daterange(start: dt.date, end: dt.date):
    d = start
    while d <= end:
        yield d
        d += dt.timedelta(days=1)


def run_range(start: dt.date, end: dt.date, out_dir: str,
              cache_dir: Optional[str], workers: int = 8,
              append: bool = False, quiet: bool = False) -> Dict:
    os.makedirs(out_dir, exist_ok=True)
    pt_path = os.path.join(out_dir, "pointtemp.csv.gz")
    rel_path = os.path.join(out_dir, "releases.csv")

    dates = list(daterange(start, end))
    results: List[CycleResult] = []
    all_rows: List[Tuple] = []
    t0 = dt.datetime.now(dt.timezone.utc)
    total_fields = 0
    total_bytes = 0
    usable = 0

    for i, d in enumerate(dates, 1):
        res = process_cycle(d, cache_dir=cache_dir, workers=workers)
        results.append(res)
        total_fields += res.fields_decoded
        total_bytes += res.bytes_fetched
        if res.usable:
            usable += 1
            all_rows.extend(res.rows)
        if not quiet and (i % 5 == 0 or i == len(dates) or not res.usable):
            print(f"[{i}/{len(dates)}] {d} usable={res.usable} "
                  f"found={res.objects_found}/28 release={_iso_z(res.release_utc)} "
                  f"{res.reason}", file=sys.stderr)

    if append:
        prev_rows = read_pointtemp(pt_path)
        # dedupe by (cycle_date, lead, lat, lon)
        seen = {(r[1], r[3], r[4], r[5]) for r in prev_rows}
        for r in all_rows:
            key = (r[1], r[3], r[4], r[5])
            if key not in seen:
                prev_rows.append(r)
                seen.add(key)
        all_rows = prev_rows
        if os.path.exists(rel_path):
            with open(rel_path, newline="") as fh:
                rr = csv.DictReader(fh)
                existing = {row["cycle_date"]: row for row in rr}
        else:
            existing = {}
    else:
        existing = {}

    write_pointtemp(pt_path, sorted(all_rows, key=lambda r: (r[1], r[3], r[4], r[5])))
    if append and existing:
        # merge previous release rows not in this run
        by_date = {r.cycle_date.isoformat(): r for r in results}
        for cd, row in existing.items():
            if cd not in by_date:
                results.append(_release_from_row(row))
        write_releases(rel_path, results)
    else:
        write_releases(rel_path, results)

    t1 = dt.datetime.now(dt.timezone.utc)
    elapsed_s = max((t1 - t0).total_seconds(), 1e-9)
    report = {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "cycles": len(dates),
        "usable_cycles": usable,
        "point_rows": len(all_rows),
        "fields_decoded": total_fields,
        "bytes_fetched": total_bytes,
        "elapsed_s": elapsed_s,
        "fields_per_min": total_fields * 60.0 / elapsed_s,
        "mb_per_min": total_bytes / 1e6 * 60.0 / elapsed_s,
    }
    if not quiet:
        print("RUN REPORT: " + ", ".join(f"{k}={v}" for k, v in report.items()),
              file=sys.stderr)
    return report


def _release_from_row(row: Dict[str, str]) -> CycleResult:
    cd = dt.date.fromisoformat(row["cycle_date"])
    rel = None
    if row.get("release_utc"):
        rel = dt.datetime.strptime(row["release_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=dt.timezone.utc)
    return CycleResult(cd, rel, int(row["objects_found"]), int(row["objects_missing"]),
                       row["all_head_ok"] == "true", row["rewritten_flag"] == "true",
                       row["sha256_of_idx_manifest"], True, "", [], 0, 0)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add_common(p):
        p.add_argument("--start", required=True)
        p.add_argument("--end", required=True)
        p.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
        p.add_argument("--cache-dir", default=None,
                       help="raw grib/.idx cache (keep OUTSIDE the repo)")
        p.add_argument("--workers", type=int, default=8)
        p.add_argument("--append", action="store_true")
        p.add_argument("--quiet", action="store_true")

    p_pilot = sub.add_parser("pilot")
    add_common(p_pilot)
    p_run = sub.add_parser("extract")
    add_common(p_run)

    p_probe = sub.add_parser("probe")
    p_probe.add_argument("--date", required=True)
    p_probe.add_argument("--lead", type=int, default=24)
    p_probe.add_argument("--cache-dir", default=None)

    ns = ap.parse_args(argv)

    if ns.cmd == "probe":
        d = dt.date.fromisoformat(ns.date)
        f = fetch_lead(d, ns.lead, ns.cache_dir)
        print(f"lead={ns.lead} head={f.head_status} lm={f.last_modified} "
              f"idx={f.idx_status} grib={f.grib_status} err={f.error}")
        if f.grib_bytes:
            dec = decode_grib(f.grib_bytes)
            pts = sample_points(dec)
            print(f"decoded ni={dec.ni} nj={dec.nj} shortName={dec.short_name} "
                  f"count={dec.message_count} pts={len(pts)} "
                  f"sample={pts[0]} {pts[len(pts)//2]} {pts[-1]}")
        return 0

    start = dt.date.fromisoformat(ns.start)
    end = dt.date.fromisoformat(ns.end)
    cache = ns.cache_dir or os.path.join(tempfile.gettempdir(), "opencode", "gefs_cache")
    os.makedirs(cache, exist_ok=True)
    run_range(start, end, ns.out, cache, workers=ns.workers,
              append=ns.append, quiet=ns.quiet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
