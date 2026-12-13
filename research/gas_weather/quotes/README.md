# X22: historical `NATGAS.pro` quote snapshots

Read-only bid/ask snapshots for the X22 gas-weather pilot (protocol: `research/gas_weather/PROTOCOL.md`). Instrument: `NATGAS.pro`, CFD on the **OANDA TMS demo** account, native Windows MetaTrader5 Python SDK under the already-running Wine terminal, `copy_ticks_range` / `COPY_TICKS_INFO` (bid/ask only, no bars substituted for an executable price). No orders, no symbol selection, no Market Watch or configuration change; the terminal's Auto-trade setting is untouched.

## Scope and clock

- US calendar dates `2020-12-01 … 2021-02-28` and `2022-12-01 … 2023-02-28`: **180 dates**, weekends and holidays included on purpose (`dates.csv`).
- Targets are **real UTC** instants. Clock convention follows `research/global_audit/fixing/capture.py`: convert the real UTC instant to the server's `Europe/Warsaw` wall time, encode that wall time as the SDK query datetime; decode the returned `time_msc` by subtracting **that date's** Warsaw offset. A constant offset is never used. The end-to-end conversion was validated before the run (a 15:00–15:30 UTC request decodes entirely inside that UTC window; see `probe.py`).
- For each date, snapshots at every **30-minute boundary from 13:00 to 23:00 UTC inclusive — 21 targets** — plus an extra robustness snapshot at 15:00, 16:00, 17:00 and 18:00 UTC.
- Small sequential bounded requests: one ~43-second window `[target − 30 s, target + 13 s]` per target, `2310` non-empty + `1470` empty of `3780` calls.

## Snapshots and columns

| `kind` | selection | tolerance |
|---|---|---|
| `pre` | last tick **strictly before** the target | 1 ms … 30 s |
| `plus1` | first tick at/after **target + 1 s** | 0 … 10 s from target+1 s |
| `plus2` | first tick at/after **target + 2 s** | 0 … 10 s from target+2 s |
| `asof` | first tick at/after the target (robustness, 15–18 UTC only) | 0 … 10 s |

> The task listed `kind ∈ {pre, plus1, plus2}`; the requested robustness snapshots ("the exact tick at or first-after 15:00/16:00/17:00/18:00 UTC") need a fourth selector, recorded as `asof`. Filter by `kind` as needed.

`broker.csv` columns: `date, snapshot_utc_target, kind, bid, ask, tick_utc, age_ms, status, flags`. `snapshot_utc_target` is the 30-minute boundary in real UTC (`…Z`); `age_ms` is the distance from the kind-specific anchor (`pre`: target − tick; `plus1/plus2/asof`: tick − (target + delay)); `tick_utc` is real UTC with milliseconds. Both sides of a row come from **one** native tick, finite, positive and uncrossed, with at least one bid/ask-change flag set. `(date, snapshot_utc_target, kind)` is unique. 67 rows per date (`21 × 3 + 4`).

## Observed coverage

**6,495 of 12,060 snapshots are `ok`** (`pre` 2,178; `plus1` 1,935; `plus2` 1,920; `asof` 462). Missing reasons:

- `no_history` — the CFD had no ticks in that window (closed market or beyond depth). **43 dates are fully `no_history`:** every Saturday and Sunday, plus the US holidays `2020-12-25`, `2021-01-01` (both Fridays) and `2022-12-26`, `2023-01-02` (both Mondays). Never substituted by another day.
- `no_tick_in_window` — the window held ticks but none satisfied the kind's tolerance (e.g. the Friday close, the daily settlement pause, or the Sunday reopen boundary).
- `invalid_quote` — none observed.

Session shape read from the data (descriptive, not a rule): Friday quotes stop around **21:00 UTC (16:00 ET)**; the Sunday session reopens at **23:00 UTC (18:00 ET)**, so Sunday `pre`/open rows are often `no_tick_in_window` while `plus1`/`plus2` are `ok`; a short daily gap near **19:00 UTC (14:00 ET)** appears as `no_tick_in_window`. Partial holidays (reduced hours) are visible, e.g. `2020-12-24`, `2021-01-18`, `2021-02-15`, `2023-01-16`, `2023-02-20`.

## Market-history depth

`copy_ticks_range` returns NATGAS.pro ticks from **2018-06-19** (first tick `2018-06-19T05:22:39.857Z`); nothing before that (confirmed by a daily scan from 2018-06-01 and same-weekday all-hours probes). Daily **bars** reach back to 2014, but carry no intraday ticks. Both requested windows (Dec 2020–Feb 2021 and Dec 2022–Feb 2023) are therefore fully inside available tick depth — **no `2020-unavailable` limitation applies**. `capture.json → history` records this; `probe.py` reproduces the probe.

## Files and verification

- `calendar_us.py`, `dates.csv`: pinned date generator and its frozen output.
- `capture.py`, `capture.json`: native reader, provenance (SDK/build, masked demo scope, before/after identity), request and status counts, history depth, calendar and hashes.
- `probe.py`: read-only identity + history-depth probe.
- `broker.csv`: snapshot rows; `coverage.csv`: per date and UTC hour, counts of `ok` and missing.
- `verify.py`: offline checks of hashes, demo identity, calendar completeness, key uniqueness, quote-pair validity, tolerance-bounded timestamps and `pre ≤ plus1 ≤ plus2` ordering, plus count reconciliation. `SHA256SUMS` covers the deliverables except itself.

From this directory:

```sh
shasum -a 256 -c SHA256SUMS
python3 -B verify.py
```

Reproduce in an empty directory: generate the dates with `python3 -B calendar_us.py`, then run the native reader from the repository root against the already-running demo terminal:

```sh
WINEDEBUG=-all WINEPREFIX="$HOME/Library/Application Support/net.metaquotes.wine.metatrader5" \
  '/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine' \
  ../.runtime/python-windows/python.exe -B -u research/gas_weather/quotes/capture.py
```

`capture.py` refuses to overwrite its outputs and aborts (no partial publish) on a connection or SDK error; a later broker-history revision can change quote hashes.
