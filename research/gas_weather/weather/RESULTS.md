# NOAA GEFS v12 extraction — sources, method, coverage, publication clock

Scope of this artifact: **point temperatures and publication timestamps only**.
No strategy scoring, no broker access, no orders. Protocol: `../PROTOCOL.md`
(sha256 `3584a1cefc5a47d5c422b1f8b497462a596f7e77b4e5085ed59b72af4b7ca177`).

Instrument of record: `gefs.py` (this directory). Tests: `test_gefs.py`.

---

## 1. Sources and URLs

| Thing | Location |
|---|---|
| S3 bucket | `noaa-gefs-pds`, region `us-east-1` |
| HTTP endpoint | `https://noaa-gefs-pds.s3.amazonaws.com` |
| Object key | `gefs.<YYYYMMDD>/12/atmos/pgrb2ap5/geavg.t12z.pgrb2a.0p50.f<NNN>` |
| Index sibling | `<object key>.idx` (wgrib2-style) |
| Registry | NOAA Open Data / NODD, GEFS v12, `pgrb2ap5` (0.5°), member `geavg` |
| Field | `TMP:2 m above ground`, values in Kelvin |
| Cycles | 12Z only |

Publication evidence is the S3 object `Last-Modified` returned by an HTTP HEAD on
**each field file actually needed**, never the cycle initialisation time.

## 2. Format and decoding facts (verified once, reused)

* A `.idx` line is `recno:offset:d=<YYYYMMDDHH>:VAR:LEVEL:fcst:...`. The **byte
  offset is field 2** (field 1 is the record number). Parsing must use
  `parts[1]`, not `parts[0]`.
  Example line: `64:12482431:d=2022120112:TMP:2 m above ground:anl:ens mean`.
* The `TMP:2 m above ground` message is bounded by the *next* line's offset
  (inclusive end = next offset − 1), so one HTTP `Range` request (~240 KB)
  fetches exactly that message; no full 12–13 MB file is downloaded.
* Decoding uses `eccodes` (2.50.0, isolated via `uv`). Grid geometry is fixed:
  `Ni=720`, `Nj=361`, lat `90 → −90`, lon `0 → 359.5`, step 0.5°, values in K.
  A decoded message is required to be a **single** GRIB message
  (`codes_count_in_file == 1`) with that geometry and `shortName ∈ {2t, t}`.
* Transport is `curl` because plain `urllib` hits a broken local SSL store.

## 3. Sampling grid and lead set

* Fixed CONUS grid, **nearest grid point, no interpolation**:
  `lat ∈ {25.0, 27.5, …, 50.0}` (11 points),
  `lon ∈ {−125.0, −122.5, …, −65.0}` (25 points). Negative longitudes are read
  as `235.0 … 295.0` in the 0..359.5 file domain. Kelvin converted to °C.
* For target US day `d ∈ 1..7` relative to the 12Z cycle, leads (h after init) =
  `[24d−12, 24d−6, 24d, 24d+6]` → 00/06/12/18Z synoptic hours of day `d`.
  That is **28 fields per cycle** (7 days × 4 synoptic hours).
* `valid_date = cycle_date + d`; `synoptic_utc_hour = (12 + lead) mod 24`.

## 4. Outputs

* `pointtemp.csv.gz` — columns
  `valid_date,cycle_date,synoptic_utc_hour,lead_hours,lat,lon,temp_c`
  (one row per point × lead; 275 points × 28 leads = **7700 rows per usable cycle**).
* `releases.csv` — columns
  `cycle_date,release_utc,objects_found,objects_missing,all_head_ok,rewritten_flag,sha256_of_idx_manifest`.
  * `release_utc` = max `Last-Modified` over the 28 required field objects (ISO 8601 `Z`).
  * `rewritten_flag` = true iff any required object `Last-Modified > cycle+48h`.
  * `sha256_of_idx_manifest` = sha256 over newline-joined, lead-sorted lines
    `"<lead:03d> <idx_key> <sha256(idx bytes)>"`.
* **Exclusion rule:** a cycle with any missing / absent-variable / undecodable /
  rewritten required object is marked in `releases.csv` and contributes **no**
  rows to `pointtemp.csv.gz`. A missing lead is never substituted by a neighbour.

## 5. Coverage

Pilot window `2022-12-01 … 2023-02-28` (12Z), and extension
`2020-12-01 … 2021-02-28` (12Z), both all dates, appended.

| Window (12Z, all dates) | cycles | usable | excluded (rewritten) | point rows |
|---|---|---|---|---|
| 2022-12-01 … 2023-02-28 (pilot) | 90 | 90 | 0 | 693,000 |
| 2020-12-01 … 2021-02-28 (extend) | 90 | 84 | 6 | 646,800 |
| **total** | **180** | **174** | **6** | **1,339,800** |

All 180 cycles returned `objects_found=28`, `objects_missing=0`,
`all_head_ok=true`. Each usable cycle contributes exactly 7700 rows
(275 points × 28 leads). `valid_date` spans 186 distinct US days
(180 cycle days + 6). No lead was ever substituted.

## 6. Publication clock evidence

`release_utc` minus 12Z of the cycle date, for sampled cycles:

| cycle_date | release_utc | offset vs 12Z | flag |
|---|---|---|---|
| 2020-12-01 | 2020-12-01T16:57:24Z | +4h57m | |
| 2020-12-15 | 2020-12-15T16:58:37Z | +4h58m | |
| 2021-01-01 | 2021-01-01T16:56:18Z | +4h56m | |
| 2021-01-12 | 2021-04-06T02:42:35Z | (5 weeks later) | rewritten |
| 2021-02-25 | 2021-02-25T17:12:35Z | +5h12m | |
| 2021-02-27 | 2021-04-06T04:07:25Z | (5 weeks later) | rewritten |
| 2022-12-01 | 2022-12-01T17:00:55Z | +5h00m | |
| 2022-12-25 | 2022-12-25T17:01:29Z | +5h01m | |
| 2023-01-15 | 2023-01-15T17:00:52Z | +5h00m | |
| 2023-01-20 | 2023-01-20T19:57:52Z | +7h57m | (late, genuine) |
| 2023-02-28 | 2023-02-28T17:03:16Z | +5h03m | |

Over the 174 usable cycles the offset ranges from `+4h52m` to `+8h32m`, mean
`+5h03m`. Every value is a genuine same-day publication tracking the *slowest* of
the 28 required lead files, which GEFS v12 writes over a window starting a few
hours after the 12Z initialisation.

## 7. Rewrite detections

Six cycles in the 2020-21 extension carry `rewritten_flag=true` and are excluded
from `pointtemp.csv.gz` (no neighbour substitution). All six required objects
`Last-Modified` fall on **2021-04-06**, ~5 weeks after their cycles, i.e. a late
re-upload of that batch, not a same-day publication:

| cycle_date | release_utc (max Last-Modified) |
|---|---|
| 2021-01-12 | 2021-04-06T02:42:35Z |
| 2021-02-22 | 2021-04-06T03:28:01Z |
| 2021-02-23 | 2021-04-06T03:38:13Z |
| 2021-02-24 | 2021-04-06T03:48:49Z |
| 2021-02-26 | 2021-04-06T04:02:20Z |
| 2021-02-27 | 2021-04-06T04:07:25Z |

No rewrite was detected in the 2022-23 pilot window. `objects_found=28` for the
six excluded cycles too: the files are present, only the publication evidence is
deemed unreliable.

## 8. Throughput

| run | cycles | fields decoded | bytes fetched | elapsed | fields/min | MB/min |
|---|---|---|---|---|---|---|
| pilot (2022-23) | 90 | 2520 | 559,234,628 | 294.5 s | 513 | 114 |
| extend (2020-21) | 90 (84 usable) | 2352 | 554,453,779 | 281.6 s | 501 | 118 |
| **combined** | **180** | **4872** | **1,113,688,407** | **576.1 s** | **507** | **116** |

≈ 3.2 s per cycle with 16 parallel workers. Scaling is feasible: the full
2018-19 … 2024-25 heating seasons (≈ 7 × 151 days ≈ 1057 cycles) would run in
roughly **1 hour** and ~6.5 GB of ranged downloads.

## 9. Limitations

* `geavg` is the ensemble mean of **temperature**; an HDD computed on the mean is
  not exactly the mean HDD (protocol §7).
* `Last-Modified` attests the *write* of that S3 object; if the archive were
  migrated/re-uploaded wholesale, every object would appear late. Observed values
  are 12Z+~4–5 h across both 2020 and 2022–23, so no bulk rewrite is visible, but
  a silent re-upload with a plausible timestamp could not be distinguished.
* Weather only: no price/quote data, no weighting, no signal.
* Raw GRIB bytes are cached **outside the repo** (system temp `opencode/gefs_cache`)
  and are never committed; only the compact derived files here are kept.

## 10. Reproduce

Frozen deliverables are listed in [`SHA256SUMS`](SHA256SUMS); the offline
checker [`verify.py`](verify.py) re-hashes them and re-validates the schema,
grid membership, row counts and the usable-cycle set:

```bash
cd research/gas_weather/weather
shasum -a 256 -c SHA256SUMS
python3 -B verify.py
```

Full pipeline:

```bash
cd research/gas_weather/weather

# unit + integration tests (offline; network test opt-in)
uv run --no-project --isolated --python 3.12 --with eccodes --with pytest \
    pytest test_gefs.py -q
GEFS_NETWORK_TESTS=1 uv run --no-project --isolated --python 3.12 \
    --with eccodes --with pytest pytest test_gefs.py -q

# pilot
uv run --no-project --isolated --python 3.12 --with eccodes \
  python gefs.py pilot --start 2022-12-01 --end 2023-02-28 --out . --workers 16

# extension (appends into the same pointtemp.csv.gz / releases.csv)
uv run --no-project --isolated --python 3.12 --with eccodes \
  python gefs.py extract --start 2020-12-01 --end 2021-02-28 --out . \
  --workers 16 --append

# single-cycle probe
uv run --no-project --isolated --python 3.12 --with eccodes \
  python gefs.py probe --date 2022-12-01 --lead 24
```
