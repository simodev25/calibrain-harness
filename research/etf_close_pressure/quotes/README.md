# X21: historical `US500.pro` quote snapshots

Join `broker.csv` on `date` (New York exchange date). One row per scheduled full XNYS session from 2020-01-01 through 2025-12-31 inclusive. The cash-close fields are **broker CFD quotes at the cash-market closing time**, not the official US index closing print.

**Observed coverage:** 1,496 full sessions; 1,388 have all five required 15:45/15:59 quotes. The strict-before 15:59 quote exists on all 1,496. The 16:00 quote exists on 1,410; all 86 missing 16:00 windows were Fridays in 2024–2025 and also lack both post-15:59 snapshots. The missingness is therefore not uniform across weekdays. For a separate prior-day 15:59 check, join `prior_session_date` to a full session's `date` and use `pre1559`; do not treat a missing 16:00 field as a 15:59 observation.

## Source and calendar

- OANDA TMS demo server `OANDATMS-MT5`, exact preselected visible symbol `US500.pro`, native Windows MetaTrader5 Python SDK under the existing Wine terminal. `capture.json` records the SDK/build, masked account scope, independently observed before/after settings and broker-file hashes.
- `sessions.csv` is from [`exchange-calendars`](https://pypi.org/project/exchange-calendars/4.13.4/) 4.13.4 `XNYS`, filtered to scheduled 09:30–16:00 local sessions. Exchange holidays, special closures (including 2025-01-09) and early closes are excluded. `prior_session_date` is the **immediately preceding exchange session**, including short days. An intraday halt doesn't change a scheduled session's classification.
- Historical clock convention follows `research/global_audit/fixing/capture.py`: determine the actual instant in `America/New_York`, convert to `Europe/Warsaw` wall time, and encode that wall time as an SDK query datetime with UTC label. Decode returned `time_msc` by subtracting that date's Warsaw offset. Never use a constant NY-to-server hour difference. Returned `*_utc` fields are real UTC. For example, 15:45 NY on 2024-03-12 is 19:45 UTC / 20:45 Warsaw; on 2024-04-02 it is 19:45 UTC / 21:45 Warsaw.
- Three sequential `COPY_TICKS_INFO` requests per day: each 15:45 and 15:59 range spans 43 seconds, and the 16:00 range spans 31 seconds. A three-date availability probe preceded the export. The optional intraday volatility grid is omitted. No present-day quotes, signals, account funds, exposures, orders or fills are included. No configuration or Market Watch changes requested. The native SDK guard checks the connected demo identity, selected symbol and terminal settings before capture, each session and after capture; connection or unexpected SDK errors abort publication.

## Quote columns

| Prefix | New York target | Quote chosen | Maximum age / delay |
|---|---|---|---:|
| `pre` | 15:45:00 | last strictly before | 30 s |
| `en1`, `en2` | 15:45:01, 15:45:02 | first at or after each target | 10 s from each target |
| `pre1559` | 15:59:00 | last strictly before | 30 s |
| `ex1`, `ex2` | 15:59:01, 15:59:02 | first at or after each target | 10 s from each target |
| `close` | 16:00:00 | last at or before | 30 s |
| `prior_close` | prior session 16:00:00 | copy of that session's `close` | same |

Each prefix has `_bid`, `_ask`, `_utc` (ISO 8601, milliseconds), `_age_ms` (nonnegative distance from its own target), `_flags` (native tick flags), and `_status`. `symbol` is literal; `warsaw_utc_offset_s` is the server wall-clock offset from real UTC. `prior_session_full` is `1` for a scheduled full predecessor and `0` for an early-close predecessor.

Both sides come from **one native tick record**, finite, positive and uncrossed. At least one bid/ask change flag is required; the other side can legitimately be unchanged in the same tick. Selection preserves SDK order at duplicate millisecond timestamps (first for post-target, last for pre/as-of). Do not infer two distinct ticks if +1s and +2s selected the same update.

`ok` means observed. A missing quote has empty bid, ask, time, age and flags, with the reason in `_status`: `empty_range`, `sdk_no_history`, `no_tick_in_window` or `invalid_boundary_tick`. No filling or search past a malformed boundary tick. `prior_close` is blank for the out-of-range 2019 predecessor (`prior_out_of_range`) and after an early close (`prior_not_full`); no earlier full day's price is substituted. A predecessor’s missing quote otherwise retains its original status.

## Files and verification

- `calendar_xnys.py`, `sessions.csv`: pinned calendar generator and its frozen output.
- `capture.py`, `capture.json`: native reader, run provenance, request counts, status counts and file hashes.
- `broker.csv`: day rows; `coverage.csv`: counts by year, with `all_five` requiring `pre`, `en1`, `en2`, `ex1` and `ex2` together.
- `verify.py`: offline check of hashes, session keys, synchronized quote values, UTC timestamps/ages, +1/+2 ordering, prior-session joins and count reconciliation. `SHA256SUMS` covers the deliverables except itself.

From this directory, run `shasum -a 256 -c SHA256SUMS` and `python3 verify.py`. Reproduction in an empty directory: generate the calendar with `uv run --no-project --with exchange-calendars==4.13.4 python calendar_xnys.py`, then invoke `capture.py` with the existing Windows SDK Python against the already-running demo terminal. Both writers refuse to overwrite their outputs. A later broker history revision can change quote hashes.
