#!/usr/bin/env python3
"""Offline verification of the GEFS weather deliverables (no network, stdlib only).

Run from this directory:

    shasum -a 256 -c SHA256SUMS
    python3 -B verify.py

Checks performed:
  * SHA256SUMS: every listed file hashes to the recorded value.
  * pointtemp.csv.gz: exact schema, every row on the fixed grid, valid synoptic
    hour / lead / date, finite plausible temperature, and exactly 7700 rows per
    cycle that releases.csv marks usable.
  * releases.csv: exact schema, objects_found+objects_missing==28, and the set of
    cycles with rows in pointtemp equals the set of usable cycles.
  * no raw GRIB / .idx caches are present in this directory.
"""

from __future__ import annotations

import csv
import datetime as dt
import gzip
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

LATS = {round(25.0 + 2.5 * i, 3) for i in range(11)}
LONS = {round(-125.0 + 2.5 * i, 3) for i in range(25)}
LEADS = {24 * d - 12 + 6 * k for d in range(1, 8) for k in range(4)}
SYNOPTIC = {0, 6, 12, 18}

POINT_COLUMNS = ["valid_date", "cycle_date", "synoptic_utc_hour", "lead_hours",
                 "lat", "lon", "temp_c"]
RELEASE_COLUMNS = ["cycle_date", "release_utc", "objects_found", "objects_missing",
                   "all_head_ok", "rewritten_flag", "sha256_of_idx_manifest"]

failures: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        failures.append(msg)


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify_sha256sums() -> None:
    path = os.path.join(HERE, "SHA256SUMS")
    check(os.path.exists(path), "SHA256SUMS missing")
    if not os.path.exists(path):
        return
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            digest, name = line.split(None, 1)
            name = name.strip()
            target = os.path.join(HERE, name)
            check(os.path.exists(target), f"SHA256SUMS: {name} missing")
            if os.path.exists(target):
                check(sha256(target) == digest,
                      f"SHA256SUMS: {name} hash mismatch")


def verify_pointtemp() -> dict:
    path = os.path.join(HERE, "pointtemp.csv.gz")
    check(os.path.exists(path), "pointtemp.csv.gz missing")
    rows_per_cycle: dict[str, int] = {}
    if not os.path.exists(path):
        return rows_per_cycle
    with gzip.open(path, "rt", newline="") as fh:
        r = csv.reader(fh)
        header = next(r, None)
        check(header == POINT_COLUMNS, f"pointtemp header {header} != {POINT_COLUMNS}")
        n = 0
        for row in r:
            n += 1
            if len(row) != 7:
                failures.append(f"pointtemp row has {len(row)} fields: {row}")
                continue
            vd, cd, hour, lead, lat, lon, tc = row
            try:
                dt.date.fromisoformat(vd)
                cycle = dt.date.fromisoformat(cd)
                h = int(hour)
                lh = int(lead)
                la = round(float(lat), 3)
                lo = round(float(lon), 3)
                t = float(tc)
            except ValueError:
                failures.append(f"pointtemp unparsable row: {row}")
                continue
            check(h in SYNOPTIC, f"pointtemp bad synoptic hour {h}")
            check(lh in LEADS, f"pointtemp bad lead {lh}")
            check(la in LATS, f"pointtemp lat off-grid {la}")
            check(lo in LONS, f"pointtemp lon off-grid {lo}")
            check(-100.0 < t < 60.0, f"pointtemp implausible temp {t}")
            check(h == (12 + lh) % 24, f"pointtemp lead {lh} not synoptic hour {h}")
            rows_per_cycle[cd] = rows_per_cycle.get(cd, 0) + 1
    for cd, cnt in rows_per_cycle.items():
        check(cnt == 7700, f"pointtemp cycle {cd} has {cnt} rows, expected 7700")
    return rows_per_cycle


def verify_releases() -> dict:
    path = os.path.join(HERE, "releases.csv")
    check(os.path.exists(path), "releases.csv missing")
    info: dict[str, dict] = {}
    if not os.path.exists(path):
        return info
    with open(path, newline="") as fh:
        r = csv.reader(fh)
        header = next(r, None)
        check(header == RELEASE_COLUMNS, f"releases header {header} != {RELEASE_COLUMNS}")
        for row in r:
            if len(row) != 7:
                failures.append(f"releases row has {len(row)} fields: {row}")
                continue
            cd, rel, found, missing, head_ok, rewritten, manifest = row
            check(found.isdigit() and missing.isdigit(),
                  f"releases counts not numeric: {row}")
            check(int(found) + int(missing) == 28,
                  f"releases {cd}: found+missing != 28")
            check(head_ok in ("true", "false"), f"releases {cd}: bad all_head_ok")
            check(rewritten in ("true", "false"), f"releases {cd}: bad rewritten_flag")
            check(len(manifest) == 64, f"releases {cd}: manifest not 64 hex")
            if rel:
                check(rel.endswith("Z"), f"releases {cd}: release not ISO-Z")
            info[cd] = {
                "found": int(found), "missing": int(missing),
                "head_ok": head_ok == "true", "rewritten": rewritten == "true",
            }
    return info


def verify_no_raw_cache() -> None:
    for name in os.listdir(HERE):
        if name.endswith((".grib2", ".grib", ".idx")):
            failures.append(f"raw cache file present in repo: {name}")


def main() -> int:
    verify_sha256sums()
    rows = verify_pointtemp()
    rel = verify_releases()
    verify_no_raw_cache()

    # cross-check: pointtemp cycles == usable cycles
    usable = {cd for cd, i in rel.items()
              if i["found"] == 28 and i["head_ok"] and not i["rewritten"]}
    have = set(rows)
    check(have == usable,
          f"pointtemp cycles != usable cycles "
          f"(extra {sorted(have - usable)[:3]}, missing {sorted(usable - have)[:3]})")

    if failures:
        print(f"FAIL ({len(failures)}):")
        for f in failures:
            print("  -", f)
        return 1
    print(f"OK: {len(rel)} cycles ({len(usable)} usable, "
          f"{len(rel) - len(usable)} excluded), "
          f"{sum(rows.values())} point rows verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
