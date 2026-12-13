# /// script
# requires-python = ">=3.11"
# dependencies = ["pyshp==3.1.11"]
# ///
"""Freeze the X22 CONUS gas-demand weights over the fixed 25/2.5° weather-extractor grid.

Each of the 275 grid points (lat 25.0..50.0, lon -125.0..-65.0, step 2.5, negative = west)
is assigned to one CONUS state (point-in-polygon, else nearest state boundary).  The
weight is the state's natural-gas consumption delivered to the residential + commercial
sectors (EIA SEDS MSN NGRCB + NGCCB, billion Btu), averaged over 2020-2024, divided
equally among that state's grid points, then normalised so the 275 weights sum to 1.

No price and no market/outcome data are used.  Raw inputs are cached outside the repo.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import sys
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSV_PATH = HERE / "conus_weights.csv"

GRID_LAT = [round(25.0 + 2.5 * i, 4) for i in range(11)]        # 25.0 .. 50.0
GRID_LON = [round(-125.0 + 2.5 * i, 4) for i in range(25)]      # -125.0 .. -65.0
SEDS_YEARS = ("2020", "2021", "2022", "2023", "2024")
CONUS = frozenset((
    "AL AZ AR CA CO CT DE FL GA ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH "
    "NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC"
).split())
CONUS_48_DC = CONUS  # 49 entries: 48 contiguous states + DC

CACHE = Path(os.environ.get("GAS_WEATHER_CACHE", Path.home() / ".cache" / "calibrain" / "gas_weather"))
SOURCES = json.loads((HERE / "sources.json").read_text())


# --------------------------------------------------------------------------- inputs

def fetch(key, filename):
    """Return a cached raw input, downloading it once and checking the frozen hash."""
    src = SOURCES[key]
    dest = CACHE / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        sys.stderr.write(f"downloading {src['url']}\n")
        with urllib.request.urlopen(src["url"], timeout=300) as r, dest.open("wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
    data = dest.read_bytes()
    if len(data) != src["bytes"] or hashlib.sha256(data).hexdigest() != src["sha256"]:
        raise ValueError(f"{filename} does not match the frozen size/SHA-256 in sources.json")
    return dest


def seds_state_measure(path):
    """{state: mean(NGRCB+NGCCB) in billion Btu over SEDS_YEARS} for CONUS states."""
    per_state = {}
    seen = set()
    with path.open(newline="") as f:
        for row in csv.DictReader(f):
            state, msn, year = row["StateCode"], row["MSN"], row["Year"]
            if msn not in ("NGRCB", "NGCCB") or state not in CONUS or year not in SEDS_YEARS:
                continue
            seen.add((state, msn, year))
            per_state.setdefault(state, {}).setdefault(year, {})[msn] = float(row["Data"])
    expected = {(s, m, y) for s in CONUS for m in ("NGRCB", "NGCCB") for y in SEDS_YEARS}
    if seen != expected:
        raise ValueError(f"SEDS is missing {len(expected - seen)} expected (state, MSN, year) rows")
    total = {}
    for state, years in per_state.items():
        vals = [years[y]["NGRCB"] + years[y]["NGCCB"] for y in SEDS_YEARS]
        if any(not math.isfinite(v) or v < 0 for v in vals):
            raise ValueError(f"non-finite or negative SEDS value for {state}")
        total[state] = sum(vals) / len(vals)
    return total


def state_shapes(zip_path):
    """{STUSPS: polygon shape} for the 49 CONUS states + DC, from the Census shapefile."""
    import shapefile  # pyshp, declared in the inline script metadata

    out_dir = CACHE / "cb_2023_us_state_20m"
    if not (out_dir / "cb_2023_us_state_20m.shp").exists():
        out_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(out_dir)
    reader = shapefile.Reader(str(out_dir / "cb_2023_us_state_20m.shp"))
    fields = [f[0] for f in reader.fields[1:]]
    shapes = {}
    for rec in reader.shapeRecords():
        attrs = dict(zip(fields, list(rec.record)))
        if attrs["STUSPS"] in CONUS:
            shapes[attrs["STUSPS"]] = rec.shape
    if set(shapes) != CONUS:
        raise ValueError(f"Census shapefile state set differs: {set(shapes) ^ CONUS}")
    return shapes


# --------------------------------------------------------------------------- geometry

def _rings(shape):
    pts, parts = shape.points, list(shape.parts) + [len(shape.points)]
    return [pts[a:b] for a, b in zip(parts[:-1], parts[1:])]


def contains(shape, lon, lat):
    inside = False
    for ring in _rings(shape):
        n = len(ring)
        for i in range(n):
            x1, y1 = ring[i]
            x2, y2 = ring[(i + 1) % n]
            if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
                inside = not inside
    return inside


def boundary_distance(shape, lon, lat):
    """Great-circle-ish distance in degrees to the nearest polygon edge (equirectangular)."""
    k = math.cos(math.radians(lat))
    best = math.inf
    for ring in _rings(shape):
        n = len(ring)
        for i in range(n):
            x1, y1 = ring[i]
            x2, y2 = ring[(i + 1) % n]
            ax, ay = (x1 - lon) * k, y1 - lat
            bx, by = (x2 - lon) * k, y2 - lat
            dx, dy = bx - ax, by - ay
            seg = dx * dx + dy * dy
            t = 0.0 if seg == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / seg))
            d = math.hypot(ax + t * dx, ay + t * dy)
            if d < best:
                best = d
    return best


def grid_states(shapes):
    """Assign every grid point to one state: point-in-polygon, else nearest boundary."""
    assign = {}
    for lat in GRID_LAT:
        for lon in GRID_LON:
            inside = next((s for s in sorted(shapes) if contains(shapes[s], lon, lat)), None)
            if inside is None:
                inside = min(shapes, key=lambda s: boundary_distance(shapes[s], lon, lat))
            assign[(lat, lon)] = inside
    return assign


# --------------------------------------------------------------------------- weights

def build_rows(measure, assign, shapes):
    """Return the 275 output rows, normalised so the weights sum to 1."""
    demand = {}                              # billion Btu attributed to each grid point
    members = {}
    for point, state in assign.items():
        members.setdefault(state, []).append(point)
    for state, points in members.items():
        share = measure[state] / len(points)
        for point in points:
            demand[point] = demand.get(point, 0.0) + share
    # States with no interior/nearest point (coarse 2.5° grid cannot resolve them) route
    # their demand to the single closest grid point, so no gas demand is silently dropped.
    for state in sorted(CONUS - set(members)):
        point = min(assign, key=lambda p: boundary_distance(shapes[state], p[1], p[0]))
        demand[point] += measure[state]
    total = sum(demand.values())
    rows = []
    for lat in GRID_LAT:
        for lon in GRID_LON:
            point = (lat, lon)
            rows.append(dict(
                lat=f"{lat:.1f}", lon=f"{lon:.1f}", state=assign[point],
                weight_gas=f"{demand[point] / total:.12f}",
                raw_state_gas_bbtu=f"{measure[assign[point]]:.2f}",
                point_gas_bbtu=f"{demand[point]:.2f}",
            ))
    return rows


FIELDS = ["lat", "lon", "state", "weight_gas", "raw_state_gas_bbtu", "point_gas_bbtu"]


def render_csv(rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode()


def validate(rows):
    """Fail loudly if the frozen grid or the normalisation is wrong."""
    assert len(rows) == 275, f"grid has {len(rows)} points, expected 275"
    assert {r["lat"] for r in rows} == {f"{v:.1f}" for v in GRID_LAT}, "bad latitude set"
    assert {r["lon"] for r in rows} == {f"{v:.1f}" for v in GRID_LON}, "bad longitude set"
    assert len({(r["lat"], r["lon"]) for r in rows}) == 275, "duplicate grid point"
    assert all(r["state"] in CONUS for r in rows), "grid point mapped outside CONUS"
    weights = [float(r["weight_gas"]) for r in rows]
    assert all(w > 0 for w in weights), "non-positive weight"
    assert abs(sum(weights) - 1.0) <= 1e-9, f"weights sum to {sum(weights)!r}, expected 1"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify", action="store_true", help="byte-compare against the checked-in CSV")
    ap.add_argument("--cache", type=Path, help="override the raw-input cache directory")
    args = ap.parse_args()
    global CACHE
    if args.cache:
        CACHE = args.cache

    seds = fetch("complete_seds", "Complete_SEDS.csv")
    census = fetch("census_states", "cb_2023_us_state_20m.zip")
    measure = seds_state_measure(seds)
    shapes = state_shapes(census)
    assign = grid_states(shapes)
    rows = build_rows(measure, assign, shapes)
    validate(rows)
    payload = render_csv(rows)
    if args.verify:
        if CSV_PATH.read_bytes() != payload:
            raise ValueError("regenerated conus_weights.csv differs from the checked-in file")
        print("verify OK: 275 points, weights sum to 1, bytes match")
    else:
        CSV_PATH.write_bytes(payload)
        top = sorted(CONUS, key=lambda s: -measure[s])[:8]
        print(f"wrote {len(rows)} points; weights sum to {sum(float(r['weight_gas']) for r in rows):.12f}")
        print("top raw-demand states (BBtu, 2020-2024 mean):",
              ", ".join(f"{s}={measure[s]:.0f}" for s in top))


if __name__ == "__main__":
    main()
