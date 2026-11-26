# MT5 clock correction — verification record

## User authorization

User approved direct demo diagnostics/deployment/model calls and explicitly said
to retain Auto-trade. Authorization is recorded in the parent workspace's
`AGENTS.md`. The connected server was independently verified as OANDATMS-MT5 demo.
No authorization extends to real-money accounts. Existing pending orders,
positions and unrelated configuration are outside the intentional mutation scope.

## Cause and correction

Host UTC matches independent HTTP Date headers. Windows kernel FILETIME and
Windows Python UTC match the host. Native SDK tick/bar timestamps are already
~3600 seconds ahead; the bridge previously compared these directly with UTC.
Running a new probe process with TZ=UTC did not repair native stamps.

The actual deployment now has an explicit Europe/Warsaw -> UTC boundary pinned
to OANDATMS-MT5. This is not inferred on each tick, a universal OANDA rule, or a
weakening of freshness checks.

### Independent timezone/DST evidence

Read-only historical AAPL_CFD.US M1 sessions:

| Broker raw date/time | UTC after Warsaw conversion | New York |
|---|---|---|
| 2026-11-23/24 15:31 | 14:31 | 09:31 EST |
| 2026-06-22/23 15:31 | 13:31 | 09:31 EDT |
| 2026-03-16/17 14:31 | 13:31 | 09:31 EDT |

The March sample is between US and European DST switches and distinguishes
European DST from a US-based broker schedule. No live MQL clock probe was run:
two MetaEditor compile attempts returned no artifact; historical session evidence
was used instead. The broker's unpublished historical timezone policy is not
certified beyond the tested evidence.

## Evidence before deployment

- Baseline **193 Python tests**.
- Timestamp boundary regressions observed RED -> GREEN. Full suite after boundary:
  **217 passed**.
- Observable model lifecycle regressions observed RED -> GREEN, including actual
  HTTP API / stdio MCP / fake SDK execution. Full suite: **221 passed**.
- **12 UI tests**, **1 desktop test**, production static/TypeScript build pass.
  Build has the existing Rosetta performance warning.
- Real corrected read-only MCP warmup: **20 symbols x 5 timeframes** loaded;
  ordered unique UTC bars; all symbols retain >200 H1 bars.
- At that sample **19 fresh quotes** (0.02s upward); one genuinely 33.59s-old
  quote remained blocked. That is expected safety behavior, not a clock failure.
- Five crypto H1 batches crossed the autumn repeated hour. They retain only
  the unambiguous suffix, with explicit metadata/feed/System event warnings.
- Recent deal-history range query succeeds with correctly translated bounds.
- One real full-state Jev request on EURUSD.pro: **380 ms**, 1 attempt,
  **3,727 input tokens**, seven valid answers, no schema issues,
  reported cost **USD 0.000156534**. Policy stayed FLAT for normal event/edge
  filters, not a data freshness blocker. Standalone smoke is read-only and
  cannot place orders.

## Rollout and final evidence

Independent review found no Critical and two Important issues: DST-spanning H4
closure assumed fixed elapsed duration, and live history truncation merged older
cached bars back into the usable window. Both were reproduced RED and corrected.
The false model_ready/insufficient-history finding was regraded Important because
it misrepresented activity; its regression also went RED -> GREEN.
The single fix pass now passes **224 Python tests**. No deferred Minor findings.
Explicit UTC bar end times now drive closure, freshness and signal expiration.

- Final corrected native read-only warmup: **20/20 fresh quotes**, at least
  **735 H1 bars** per symbol, all five timeframes loaded.
- Nonempty native history verification: **26 deals** returned over 14 days;
  querying a narrow window around the latest historical deal returned the exact
  expected ticket set (1 deal), all tested raw -> UTC deal offsets were 3600s.
  This validates actual nonempty history ranges, not real order execution.
- Native BTC H4 data around October 25 confirms elapsed interval durations
  **5h, 4h, 4h**, matching explicit converted interval ends.
- Identified old backend PID/cwd and demo account; restarted only that backend.
  New live PID **34067**, same account identity, same 20 symbols, unchanged
  commission/write permissions. Explicitly restored the prior **Auto-trade ON**
  state through the normal guarded API after startup synchronization. No KILL,
  manual position closure or pending-order mutation was performed.
- Live API: future-dating removed on all 20 symbols; latest chart bars are not
  in the future. One sampled slow quote aged 38.81s and correctly remained stale.
- Read-only browser verification with authorized Auto-trade ON: **16 checks
  passed**, including all six screens, visible clock/model System events,
  symbol switch, five chart timeframes, real WebSocket, unchanged settings and
  no JavaScript/HTTP errors or browser mutation requests.

- Genuine automatic 15m cycle captured over the real WebSocket, no forced model
  request: **38 model_request and 38 model_response events** (19 symbols, primary
  plus mirror), **19 model_decision events**, all FLAT, **0 errors**. The
  twentieth symbol (`ADAUSD`) was correctly withheld because its quote was
  genuinely stale (~31-34s) at that instant, then recovered (`model_ready`);
  this is fail-closed freshness behavior, not a clock failure.
  Live Auto-trade remained ON and **no trade was opened** (0 active bot trades)
  because the strategy filters correctly declined every symbol.

## Decisions retained / limits

- Existing local feature checkout retained, as explicitly requested; no worktree,
  merge or push. Cost: no second filesystem-isolated checkout.
- Demo Auto-trade restored to its prior ON state, per explicit user instruction.
  Cost: normal valid signals may produce autonomous demo orders.
- European broker timezone selected from raw winter/summer/mismatched-DST session
  evidence after the optional native MQL probe failed to build. Raw timestamps
  remain available; wrong current mapping still fails freshness checks. Cost:
  unpublished broker rules outside those samples remain unverified.
- DST-ambiguous historical bars are not guessed: discard the uncertain prefix
  and reset cached history for that timeframe. Cost: some older feature history
  is unavailable until enough unambiguous bars exist (all current symbols already
  retain at least 735 H1 bars).
- Independent reviewer used the harness default model, respecting the developer's
  restriction on model overrides. Cost: no separately selected reviewer model.
- Nonempty native history was verified using 26 existing deals and a narrow
  latest-deal window. Cost: this still does not certify new order fill quality,
  protection retention, broker execution or every historical timezone regime.

No review findings remain deferred. No success claim about profitability is made.
The cycle demonstrates propagation, cost accounting and the strategy filters,
not that Jev forecasts are profitable.

Artifacts (ignored local data): `data/e2e-20261126/clock-session-probe.jsonl`,
`corrected-mcp.json`, `clock-native-final.json`, `jev-clock-smoke.log`,
`clock-live-api.json`, `clock-browser.json`, `clock-log.png`, `clock-monitor.png`.
Credentials were not printed.
