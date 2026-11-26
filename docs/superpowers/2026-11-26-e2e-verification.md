# End-to-end verification — 26 November 2026

## Scope and safety

User requested end-to-end checks after enabling demo bridge writes and configuring
the commission estimate to 0 bp. Auto-trade remained OFF on the live application.
No live position/order was created, changed, closed or cancelled by these tests.
The previous 24-hour server had expired; it was relaunched with Auto-trade OFF
after read-only verification found no tracked/owned bot exposure.
The user's changing symbol selections and external watchlist were preserved.

## Evidence

| Check | Result |
|---|---|
| Python suite | **193 passed**, including 2 full HTTP/stdio-MCP E2E scenarios |
| UI render/loader suite | **12 passed** |
| Desktop environment suite | **1 passed** |
| TypeScript / production static build | Passed; Rosetta performance warning only |
| Real browser | **18 checks passed** using Playwright-matched Chromium 159 |
| Live read-only API audit | **15 endpoints** returned valid responses |
| Currently selected broker instruments | **20** checked; nonempty ordered bars, exact names, MT5 source and tick volume |
| Real WebSocket | `market` frames observed in browser |
| Real OpenRouter connectivity | One tiny request; Jev 1.14 (`typesafe/jev-1.14-20261014`), HTTP 200, **327 ms** |
| Live settings safety | Before/after equal in browser; Auto-trade OFF; browser mutations **0** |

Browser covers monitor/chart, Evaluate, Validation, Trades, News, Log, connection
dialog, commission/settings readback, exact broker catalogue, symbol switching,
and 1m/5m/15m/1h/4h chart views. No JavaScript errors, failed requests or HTTP errors
were recorded in the successful final run. Local artifacts are in
`data/e2e-20261126/browser.json`, `monitor.png`, and `api.json` (ignored, not published).
One real OpenRouter connectivity call was made; it may incur a small API charge.
The complete 18-check browser run passed twice with matching Chromium, including
again after safely restarting the corrected backend. Before that restart the live
API/SQLite checks reconfirmed Auto-trade OFF and no owned/tracked active bot trade.
The user's 20 selected symbols, write permission and commission setting were preserved.

## Isolated order-path E2E

`tests/test_mt5_e2e.py` starts the real application lifecycle/API/WebSocket, real
System One serialization/parser/policy, real backend MCP client and native bridge,
and a separate stdio MCP process backed by an explicitly fake SDK. The fake model
uses an actual local HTTP endpoint; no real model key/destination is contacted.
SQLite and kill-file paths live in pytest temporary directories.

Verified: startup cannot resume trading or decide during warmup; explicit fake-only
activation; typed forecast -> policy -> broker lots -> atomic SL/TP entry ->
persisted account-scoped trade -> close through HTTP -> actual background
reconciliation -> exact **23.80 EUR** fake net P&L/1 EUR fees -> complete label ->
metrics/report -> disabled state. A separate read-only E2E rejects activation
and exposes no write tools, with zero fake broker submissions.

## Defects found and corrected

1. **External watchlist leaked into tests.** `../desk.json` had grown to 35 symbols,
   making three model-smoke tests fail during settings initialization. Tests now
   explicitly isolate MT5 symbols rather than depending on the user's file.
2. **Old standalone model smoke still used Bybit.** Migrated it to read-only MT5 MCP,
   exact symbol casing, source-aware costs, proper MCP cleanup and a stale-quote
   refusal. Missing model keys are now reported before unrelated market settings.
   Both new regressions were observed failing before the fix.
3. **Metrics HTTP 500 for a neutral return distribution.** The full E2E produced
   a zero expected/realized directional move. The old code called `fmean()` on an
   empty filtered sequence. Directional hit rate now returns unknown (`None`).
   The full E2E failed with the real 500 before the fix and passes afterward.

## Remaining limitations — not “everything ready to trade”

- **All 20 live quotes are approximately one hour in the future** relative to UTC.
  Freshness guards correctly reject them; live decisions and entries remain
  blocked. No timezone correction or freshness bypass was guessed.
- Installed Google Chrome 158 intermittently failed automation on initialization
  or tab clicks; one early 13-check run passed, later repeats timed out. Matching
  Playwright Chromium 159 passed the complete 18-check run. No unsupported claim
  that every installed-browser combination is certified is made.
- No actual broker execution, fill quality, protection retention, commission
  schedule across every instrument, or packaged Electron binary is certified.
- The 0 bp commission is a user-approved estimate based on observed demo deals;
  it is not a universal broker fee guarantee.
- No real auto-trade activation, KILL, close, cancel or pending-order mutation
  endpoint was exercised. Trading mutations were confined to the fake SDK process.
