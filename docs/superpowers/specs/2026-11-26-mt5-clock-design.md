# MT5 broker clock normalization and visible Jev activity

Approved direction: explicit broker-to-UTC conversion, retained freshness guards,
coherent quote/bar/history timestamps, visible analysis lifecycle. User authorized
direct execution on 2026-11-26 and explicitly overrode the earlier proposal to
disable Auto-trade: preserve the current demo Auto-trade state on deployment.
Demo authorization is persisted in the workspace's parent `AGENTS.md`.

## Evidence / approaches

Mac UTC agrees with independent HTTP Date headers; Windows kernel and Python
clocks agree. Raw SDK ticks/bars are already ~3600 s ahead; changing the probe
process to UTC does not affect them. Correcting host time or weakening freshness
guards is therefore inappropriate. An upstream terminal/SDK repair would require
an independently established upstream defect.

Chosen approach: explicit server-pinned IANA timezone conversion at the native
bridge boundary, UTC by default, no automatic inferred offset. For the actual
OANDATMS-MT5 installation use Europe/Warsaw. Empirical cross-check: AAPL_CFD.US
first M1 bars are 15:31 server time on 2026-11-23/24 and 2026-06-22/23, and 14:31
on 2026-03-16/17; these map to 09:31 New York in all three periods. This supports
the European DST rule rather than fixed -3600 or the US DST rule. It is an
empirically verified deployment setting, not a universal broker tariff/time guarantee.
The attempted native MQL probe did not compile/run; do not claim otherwise.

## Design

- `BrokerClock` owns UTC <-> broker wall-clock conversions. Preserve milliseconds.
  UTC mode is a no-op. Non-UTC mode requires an exact expected broker server.
  Reject nonexistent/ambiguous local times instead of guessing a DST fold.
- For historical candles spanning an old DST ambiguity, return only the verified
  suffix after the last uncertain bar, explicitly mark truncation and surface a
  warning. Current ambiguous quotes/deals still fail closed; do not guess a fold.
- Normalize ticks, candles, native position/deal timestamps and symbol quote time;
  retain raw timestamps alongside normalized values. Convert UTC history range
  bounds back to broker time; expand ambiguous boundary queries if necessary
  and filter normalized results in UTC. Never silently skip ambiguous records.
- Feed, engine, labeler and executor continue consuming UTC; keep the existing
  quote-age bounds (-5..30 s) and fresh-bar-close limit (30 s). Existing persisted
  history remains untouched. Reload feed history on deployment, not a mixed cache.
- Settings `CTB_MT5_TIMEZONE` (default UTC) and `CTB_MT5_TIMEZONE_SERVER` (default
  empty) are explicitly passed through the allowlisted MCP subprocess environment.
  Reject invalid zones / unpinned non-UTC configuration before any model/order.
  Include `tzdata` for Windows, which has no built-in IANA database.
- System events show deduplicated per-symbol model blockers, request start,
  response latency/validation, and the decision/action/reason. No invented
  chain-of-thought; no model credentials or raw provider error URLs added.
- Preserve demo/account ownership, native protections, risk gates, budget guards,
  source identity, user symbols, credentials, pending orders and existing trades.

## Verification / scope

TDD: winter/summer/mismatched DST weeks, milliseconds, UTC default, wrong server,
invalid timezone, ambiguous/nonexistent local timestamps, genuinely stale/future
quotes after normalization, history query bounds/filtering, feed close scheduling
and deduplicated observable model lifecycle. Full existing suites + browser/API.
Read-only broker validation first; tiny real model call on valid current bars
is authorized if needed. No deliberate new broker order is needed to prove this fix.
Preserve the live Auto-trade setting, which may independently result in demo
orders after correct live signals resume. No merge/push or real-money operation.
