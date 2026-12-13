# X22 CONUS gas-demand weights — sources and construction

Frozen **2026-12-06** for `research/gas_weather/PROTOCOL.md` §1 ("Pondérations régionales").
This file documents how `conus_weights.csv` was built. It answers one question: which
CONUS weather grid points should matter most to a US natural-gas heating-demand index,
measured by **where gas is actually consumed**, not by where it is cold.

**No price and no market/outcome data were used**, and no broker was contacted. The only
inputs are public EIA consumption data and public US Census boundaries.

## Frozen grid

Exactly the weather extractor's grid: **latitude 25.0…50.0 step 2.5 (11 values)** and
**longitude −125.0…−65.0 step 2.5 (25 values)**, negative = degrees west. That is
`11 × 25 = 275` points. `build.py` asserts this and that the 275 weights sum to 1.

## Chosen measure

Natural gas **delivered to the residential and commercial sectors**, summed per state and
averaged over **2020–2024** — EIA State Energy Data System (SEDS) series `NGRCB` +
`NGCCB`, units **billion Btu (BBtu)**, annual.

Residential + commercial consumption is the standard proxy for **gas heating demand**
(those sectors are dominated by space and water heating), and it is the citable,
state-level, machine-readable EIA figure that PROTOCOL §1 allows. The population fallback
was **not needed**: the gas-consumption source is public, current and complete.

| key | URL | retrieved | measures | units | year |
|---|---|---|---|---|---|
| `complete_seds` | https://www.eia.gov/state/seds/CDF/Complete_SEDS.csv | 2026-12-06 | natural gas delivered to the residential (`NGRCB`) + commercial (`NGCCB`) sectors, per state | billion Btu (BBtu) | annual 1960–2024; **2020–2024 mean** used |
| `msn_descriptions` | https://www.eia.gov/state/seds/CDF/Codes_and_Descriptions.xlsx | 2026-12-06 | SEDS code dictionary confirming the `NGRCB`/`NGCCB` meanings and BBtu units | — | 2024 vintage |
| `census_states` | https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_state_20m.zip | 2026-12-06 | US State cartographic boundaries (1:20,000,000), used **only** to map grid points to states | — | 2023 |

Sizes and SHA-256s are pinned in `sources.json`; `build.py` refuses to run if a cached
raw file does not match. Raw files are cached **outside the repo** (default
`~/.cache/calibrain/gas_weather`, override with `GAS_WEATHER_CACHE` or `--cache`).

## Nearest-state mapping

1. Each grid point is tested against the 48 contiguous states + DC with **point-in-polygon**
   (even–odd ray casting over every polygon ring of the Census shapefile). A point inside
   exactly one state takes that state.
2. Points over ocean, the Great Lakes, Canada or Mexico match no state (147 of 275) and are
   assigned to the **nearest state boundary** by point-to-segment distance (local
   equirectangular projection). This puts, for example, the Gulf points on TX/LA/FL, the
   Great Lakes points on WI/MI, and the lat-50 row on WA/MT/ND/MN/WI/MI/NY/VT/ME.
3. Six states — **CT, NH, RI, DE, DC, WV** — contain no grid point at 2.5° resolution.
   Their demand is not dropped: it is added to the single grid point nearest their boundary
   (CT/NH/RI → the MA point `42.5, −72.5`; DE → the NJ point `40.0, −75.0`; DC → the PA
   point `40.0, −77.5`; WV → the VA point `37.5, −80.0`).

## Weight construction

For each state *s* with *n_s* mapped grid points, its 2020–2024 mean residential +
commercial consumption *R_s* (BBtu) is split **equally** over those points
(`R_s / n_s`). The six point-less states are added to their nearest point as above.
`weight_gas` is then `point_gas_bbtu / Σ point_gas_bbtu`, so the 275 values sum to 1.
Splitting each state's demand across its points (rather than giving every point the whole
state figure) is essential: otherwise a sparse, large state such as Montana would outweigh
a small, dense state such as New Jersey purely through point count.

Columns: `lat`, `lon` (degrees, one decimal, negative = west), `state` (USPS code),
`weight_gas` (normalised, Σ = 1), `raw_state_gas_bbtu` (the state's 2020–2024 mean
residential + commercial consumption), `point_gas_bbtu` (share attributed to the point,
including any routed small-state demand).

Resulting structure: Midwest ≈ 0.343, Northeast ≈ 0.240, South ≈ 0.216, West ≈ 0.201.
Top states by weight: NY 0.090, CA 0.087, IL 0.076, MI 0.059, OH 0.056.

## Limitations

- **Regional, not point truth.** A weight is the state's aggregate demand divided over its
  grid points; it is not the gas burned at that exact coordinate. Intra-state variation is
  ignored.
- **Fixed across years.** The same weights apply to every winter (training 2018-19…2021-22,
  test 2022-23…2024-25). Actual gas-consuming population shifts slowly, so this is an
  approximation held constant, by protocol, and never re-estimated from outcomes.
- **Consumption embeds climate.** Annual residential + commercial use is higher in cold
  states, so multiply-weighting HDD by consumption partly double-counts climate. Averaging
  2020–2024 damps but does not remove this. (A pure "gas-consuming population" weight would
  separate population from climate; PROTOCOL §1 permits the consumption proxy instead.)
- **Annual, not heating-season.** SEDS is calendar-year; year-round uses (cooking, water
  heating, industrial-style commercial load) are included, not only space heating.
- **Coarse grid.** 2.5° cannot resolve CT, NH, RI, DE, DC, WV, which are merged into a
  neighbouring point. Ocean/foreign points are counted as their nearest US state, so some
  coastal/lakes weather stands in for inland demand and vice versa.
- **2020–2024 window overlaps the test winters.** These are structural consumption figures,
  not prices or outcomes; PROTOCOL does not require point-in-time weights. It is documented
  rather than hidden.
- **Live source.** SEDS is re-published yearly; `sources.json` pins the exact bytes and the
  retrieval date, and the SHA check fails loudly if EIA changes the file.

## Reproduce

From the repository root with `uv` (public downloads, no keys):

```sh
uv run --no-project --python 3.11 --script research/gas_weather/weights/build.py --verify
```

Omit `--verify` to regenerate `conus_weights.csv`. `research/gas_weather/weights/test_weights.py`
re-checks the frozen invariants (275 points, weights sum to 1) directly from the CSV.
