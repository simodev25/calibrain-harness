# Calibrain Harness — MT5 MCP + OpenRouter

Optional **XASSET** adds read-only inter-market research to the existing terminal.
It is disabled by default and cannot place orders. See the [operator guide and research evidence](docs/cross_asset/report.md).

Demo-only research terminal: broker MT5 quotes, bars and protected orders over a
backend-owned MCP connection. Jev 1.14 (default) or 1.13 through **OpenRouter only**.
No Bybit runtime data or execution. Historical records remain in SQLite.

**Trading is OFF at every startup. No orders are sent by the test suites or smoke
script to a real terminal. Model requests can incur OpenRouter charges even in observe-only mode.**

## Run from source

1. Python 3.12+, Node.js and a separately installed, already logged-in **MT5 demo**
   terminal are required. macOS uses the existing MetaTrader Wine installation and
   `../.runtime/python-windows/python.exe` with `MetaTrader5` and `mcp>=1.30,<2`.
   The application does not install MT5, log in or switch accounts.
2. Install dependencies and build the interface:

   ```sh
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   npm --prefix web-next ci
   npm --prefix web-next run build
   ```

3. Copy `.env.example` to `.env` only if you do not already have one. Preserve
   existing credentials. Choose **exact, case-sensitive broker symbol names**
   using `CTB_MT5_SYMBOLS` or UNIV. Otherwise `../desk.json` supplies the watchlist.
4. Start `.venv/bin/python -m ctb.server` and open <http://127.0.0.1:8800>.
   KEYS shows MCP status and accepts only an OpenRouter model key.
   UNIV chooses broker symbols; MODEL selects the Jev version.

The backend launches a persistent stdio MCP client; OpenCode need not be running.
Default command: `/bin/bash scripts/mt5-mcp.sh`. Override `CTB_MT5_COMMAND` and
`CTB_MT5_ARGS` (JSON string array) for a different installation. On Windows, use a
Windows Python command with `scripts/mt5_mcp_server.py`. A packaged backend still
needs an **external** deployed bridge and explicit absolute command/arguments.
Model/broker credentials are stripped from the bridge subprocess environment.

## Safety and limitations

- Read-only bridge by default (`CTB_MT5_ALLOW_TRADING=0`).
  Execution requires launch permission **and** explicit UI Auto-trade.
- Writes require a verified **demo hedging** account. Netting can be observed,
  but cannot safely isolate bot and manual exposure. Real/contest accounts cannot
  trade. Account identity is pinned; account changes require a backend restart.
- SL/TP accompany the initial native order. Broker lot steps, minimum volume,
  stop distances, margin, fresh quote and account-currency stop risk are checked.
  Before another entry, the bridge revalues the existing positions at their
  current native stops and lots. The portfolio cap counts the larger loss from
  fill or current executable price, so giving back open profit also counts.
  The bridge checks the cap again after the native order check and immediately
  before submission. An unavailable valuation blocks the new entry. Update the
  external bridge together with the backend. The original trade budget is retained
  for historical performance calculations.
  Price gaps and market execution slippage can still exceed intended stop risk.
- Commission is unknown until `CTB_MT5_COMMISSION_BP` is explicitly configured
  (round-trip bp). Unknown commission blocks entry; a partial spread/slippage
  forecast is not advertised as a complete cost estimate.
- Persisted entry IDs and SQLite close claims prevent automatic retries after
  ambiguous writes. Unresolved trades halt entries. Inspect the terminal and broker history;
  a UI `clear_halt` flag cannot bypass reconciliation.
- If a confirmed fill lacks SL or TP, the backend halts entries and claims the
  emergency close in SQLite before sending it. After a lost reply or restart,
  it checks owned positions before reading deal history. An ambiguous close is
  not resent; only complete broker deals establish the exit and its P&L.
  Standalone bridge callers have no SQLite journal: by default the bridge itself
  submits the emergency close. Only the backend sets `executor_manages_emergency_close`.
- Only this bot's tracked magic/comment/tickets on the pinned account can be
  closed. **Stop all never closes manual positions.** Read-only mode cannot
  close any position: inspect the response and use the terminal if necessary.
  A verified ticket can be closed even when another trade's deal history is
  unavailable. Stop all still reports unresolved trades until reconciled.
  A manual position blocks new entries because aggregate risk is not known.
- **Analyze now is analysis-only**, including consistency probes, even when
  Auto-trade is ON. Automatic closed-bar decisions can still execute. Additional
  mirror/probe model requests share the hourly budget. Stop all stops Auto-trade
  and closes tracked bot positions; it does not cancel broker pending orders.
  The local opening-intent count is not a broker pending-order count.
- Native fixed SL/TP and taker entries only. No synthetic stop watcher, maker
  entry, flow direction or break-even modification in this version.
- Tick volume is **ticks**, not USD turnover or actual traded quantity. Central
  book, taker flow, liquidation tape, funding and open interest are unavailable.
  The Monitor's Order book can show the selected symbol's separate MT5 broker
  depth display (raw broker sizes, not lots or currency value). If unavailable,
  it shows bid, ask and spread instead. This display never feeds the model or executor.
- Markets, the chart header and Market map share a measured 24h candle return.
  If the exact 24h anchor is missing, the map alone can show **Prev close**:
  the last fresh M5 close versus the previous completed MT5 daily candle, once
  a closed M5 bar belongs to the current broker day. Stale or missing references
  stay unknown. Relative performance omits incompatible
  histories rather than failing every series or retaining old curves.
- Evaluation downloads apply the same symbol, timeframe, time window, model,
  question-set and run filters as the screen, including embedded validation.
  Downloading a report no longer overwrites `data/model_report.md`.
- The shared long/short calibration weight stays at 0.5 until 30 independent,
  scorable windows are available. Two bracket outcomes from one decision count
  as one window. Validation resamples whole windows for its 90% interval, keeping
  the two sides together; a partial window counts once if either side is scorable.
  Walk-forward training uses only windows whose outcome was
  available at the start of the test block across **all** symbols. The report
  distinguishes skipped folds, folds using the initial weight and fitted folds.
  New labels are timestamped after their history is received; older stored
  timestamps have batch-start precision. Labels without a timestamp are excluded
  from training and may still be scored retrospectively.
- After a trading-timeframe change, decisions (including Explore) wait for the
  new timeframe's validation, drift check and calibration. Existing positions
  keep their original exits. Finish in-flight decisions and probes before switching.
- Drift is tracked separately for each question group. A historical Page-Hinkley
  breach stops blocking only after 30 consecutive scorable independent windows
  without another breach and a strictly positive 90% bootstrap lower bound on
  their mean Brier improvement over base rates. The report retains the start and
  recovery windows of each episode. Recovery removes the drift override only;
  it does not force a positive calibration weight or validate any instrument.
- When a big-move forecast is required but no available model has a positive
  weight for it, strict signals also need the proposed side's historical EV to
  clear the normal after-cost threshold. Explore cannot override this fallback.
- New MT5 entries record requested lots, a reference quote, signed slippage and
  RPC confirmation latency (not exact broker fill time). Complete exit deals
  provide VWAP, fill counts and native SL/TP reasons. Old measurements that were
  never recorded stay unknown; the dashboard displays “Not measured”.
- **MT5 Activity** replaces the old liquidation/block tape. It reports moves,
  spread widening and tick-count spikes from closed broker M1 bars over the
  last 60 minutes. These are quote observations, not executions or liquidations.
  Cross-asset/news panels remain separately attributed public context, not broker prices.
- Forecasts, calibration, validation and new runs are scoped by broker/account
  source and model. Old Bybit data stays accessible by historical run, but is not
  relabelled or reconciled through MT5. Foreign open trades block new decisions;
  resolve them at their original venue.
- Missing terminal, broker history or closed market blocks entries; no fallback.
- A future-dated broker tick is shown as **clock mismatch** and blocks forecasts/
  entries. Default `CTB_MT5_TIMEZONE=UTC` preserves native UTC timestamps.
  For a **verified server-local timestamp convention**, explicitly set an IANA
  timezone and exact `CTB_MT5_TIMEZONE_SERVER` pin. The local OANDATMS-MT5
  installation was verified as `Europe/Warsaw` using live ticks plus winter,
  summer and mismatched US/EU DST-week equity sessions. This is not a universal
  OANDA setting; do not apply it to another server without verification.
  Quotes, bars and transaction/history times are normalized at the bridge;
  raw timestamps are retained. No offset is inferred from a stale tick.
  Install `tzdata` in the **Windows bridge Python** as well as the backend.
  Ambiguous/nonexistent current times fail closed. Historical candle batches
  containing an uncertain DST hour retain only the unambiguous suffix, with an
  explicit warning in System events; older SQLite history is not rewritten.
- System events now records `model_waiting`, `model_blocked`, `model_ready`,
  `model_request`, `model_response` and `model_decision`. Request/response events
  distinguish primary/mirror analysis; responses include actual latency and
  schema validation status. Decisions include action, reason and EV. Waiting
  for a new bar is not advertised as an analysis or a paid request.

### Jev Backtest (simulation)

The Backtest tab (`F7` / `BACKTEST`) uses historical MT5 data for an exact
symbol, inclusive UTC dates, and M1, M5, M15 or H1 decisions, using the
same timeframe profiles as the Monitor without changing its settings.
M1 accepts at most seven completed UTC days. Preview imports
history in read-only demo mode and does not send Jev requests. Results use
units of risk, not account P&L. Closed trades, unknown outcomes and API
charges are separate. Runs are stored beside the live DB in a separate
`.backtests.sqlite3` file.

Preview shows frozen price candles without making Jev calls. During a run,
the chart follows each saved decision. **Pause follow** freezes the
viewer, not the worker. Use the timeline, step buttons or **Play** to
review known prices and simulated events; replaying a saved run does not
send new Jev requests. The full report and decision journal are
separate because they include outcomes beyond the current replay cursor.

The forecast score evaluates the price shown to Jev at decision time;
the simulated trading result uses executable quotes after the response.
An unprocessed control period has no result. Previously observed windows
are marked as used and cannot support a new confirmatory verdict.
Ambiguous broker times around a clock change are omitted, not converted
using an assumed offset.
Runs without a recorded tariff contract remain readable but cannot make
new paid calls; take a new preview to use current pricing.

Paid launch requires OpenRouter credentials, a supported Jev model, a
fresh estimate and explicit per-run limits. The dedicated SystemOne
client constrains provider pricing to the documented $0.042 per million
input tokens with no other charges; a 262,144-token context reserves at
most $0.011011 per call. This is a conservative reservation, not the
expected invoice. Missing billing holds the reservation; no automatic
retry. A price or routing change outside that bound cannot silently
switch to a more expensive provider.

The simulator does not infer a clear economic calendar from silence.
With `CTB_BACKTEST_CALENDAR_ARCHIVE`, supply a JSON array of sourced
snapshots with `symbol`, `start_ms`, `end_ms` (exclusive), `published_ms`
(all UTC epoch milliseconds), boolean `blocked`, and string `source`.
Each interval must reflect what was known at the recorded publication
time. Uncovered instants retain the calendar veto; unknown commission
and executable quote gaps likewise cannot create a fill. Later M1 exits
approximate the ask using the recorded bar spread. The time limit starts
at the simulated fill and uses the next M1 open at or after the deadline;
an unresolved bracket touch in the intervening partial bar is unknown.
An unknown result stays out of P&L. For new previews, the position slot
becomes available again at the first usable M1 open at or after the
deadline, so a history gap cannot by itself block the rest of the replay.

To recover coverage already observed by this terminal without a data
subscription, export its saved checks to a new file:

```bash
.venv/bin/python scripts/backtest_calendar_export.py \
  --db data/ctb.db --market-id '<MT5 market id>' --symbol EURUSD.pro \
  --from 2026-11-27 --to 2026-12-03 --output data/eurusd-calendar.json
```

Use the `market_id` shown by `/api/mt5` for the connected demo account. Set
`CTB_BACKTEST_CALENDAR_ARCHIVE` to the exported path for a separate
backtest instance, or for the next authorised deployment. A new preview
shows how many candidate instants are clear, blocked, or uncovered.
Existing runs are not rewritten. The archive is sampled coverage, not
proof that there were no unscheduled events. Exports retain the exact MT5
market scope and will not be used for a different account.

To simulate without the economic-calendar veto, choose **Calendar filter →
No calendar filter (simulation only)** and create a new preview. This mode
does not read the archive, keeps the other strategy and execution filters,
and does not reproduce the full live strategy. The mode is saved with each
run; strict remains the default and live trading settings are unaffected.

**Backtest model.** Before Preview, choose **Jev · OpenRouter** (the configured
Jev version) or **Laya classic · local** (EURUSD.pro M15). The preview freezes
that model for launch and resume. Laya answers the same complete question set
and reads the same decision-time market state via its long-input windowing API.
Its own answers and measured inference latency drive the same policy, execution
simulation, scores and P&L. Local inference has zero API cost, still respects
the call limit, and never falls back to Jev. The chart shows the recorded model's
forecast. No live model setting changes.

Laya is optional. In a macOS/Linux source checkout its worker uses a separate Python environment and a
pinned English checkpoint, not the live server's dependencies. Install once
(from the project root; on Apple Silicon use a native ARM Python):

```bash
models=data/replay-models
laya="$models/laya-classic"
revision=ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5
uv venv --python python3.12 "$laya/venv"
uv pip install --python "$laya/venv/bin/python" 'laya==0.5.12'
hf download convaiinnovations/laya --revision "$revision" --local-dir "$laya/$revision" \
  --include 'model.safetensors' --include 'rl_agent_config.json' --include 'tokenizer/*' --include 'encoder/*'
```

Use the `replay-models` directory next to `CTB_DB_PATH` when using a custom
data directory. On an Apple Silicon Mac with PyTorch MPS support,
set `CTB_BACKTEST_LAYA_DEVICE=mps` on the server to run new Laya previews on the GPU
in full precision. The default is `cpu`; a saved preview or run keeps its original
device. A GPU run does not fall back silently to CPU. This setting does not affect Jev,
live trading, or the bracket-only cache.

Separately, for offline bracket-only research on a recorded run, use
`"$laya/venv/bin/python" scripts/replay_laya.py "$models" --db data/ctb.db.backtests.sqlite3 --run <run-id>`.
The batch input is read-only. Laya receives the two saved bracket questions
and a compact projection of the decision-time state (price, horizon, stop/
target, base rates, M15/H1/H4 indicators, costs, 24-hour change and UTC
hour). This keeps market evidence within the classic checkpoint's token
budget; it does not receive Jev's answer. The UI flags truncation; cache
entries are specific to the checkpoint, adapter, state and questions.

Read-only isolated check:
`.venv/bin/python scripts/backtest_smoke.py EURUSD.pro 2026-11-26 2026-11-26`.
Add `--paid --max-cost-microusd <cap>` only with a verified tariff and
authorization to pay for at most one request.

### Position supervisor (observation only)

The engine supplies the position age and remaining minutes to the model. The
dashboard distinguishes the time left now from the time left when a review was
captured (remaining minutes rounded up). The recommendation has its own, shorter
expiry. The model should not state a numeric countdown in its reasoning.

Among reviews already due, a position gets a 30-minute head start in the queue
if it is within 15 minutes of the time-stop, within 10% of the SL-to-TP span
of its stop, or has given back at least half a gain which had reached halfway
to the target. Giveback uses recorded executable quotes for that trade and
account (bid for longs, ask for shorts). The bonuses do not stack; longer-waiting
ordinary positions still advance. The six-per-hour cap and five-minute minimum
spacing per position still apply.

### Instrument news and economic-entry pauses

- RSS titles are routed by instrument, not a global crypto/SEC/ETF flag. Forex
  uses its actual currencies; crypto-wide stories remain crypto-only. Model
  input contains at most three relevant, timestamped titles within six hours.
  Future/undated titles are excluded. The legacy RSS feeds are crypto-focused:
  an empty FX list is not proof that no relevant world news exists.
- `CTB_NEWS_MODE=shadow` shows a **World-Intel watchlist preview** in News while
  Jev and the supervisor keep the legacy context. The candidate fetches Finance,
  Energy, Europe and Asia-Pacific according to the watchlist. Source outages
  and stale copies are shown separately from an empty selection. A selection
  never substitutes for the economic calendar guard.
- `world_intel` uses the common per-instrument selection for the main Jev request
  and the dashboard; `legacy` restores the previous feed. Modes are startup
  settings. See [field comparison, blind sampling and rollback](docs/superpowers/world-intel-news-verification.md)
  before promoting from shadow; the report never changes modes itself.
- The public Forex Factory/Fair Economy current-week JSON calendar is fetched
  at most hourly, with bounded requests and backoff. Offset-aware dates become
  UTC; broker/local clock offsets are not reused. Actual release results and
  surprises are **unavailable**, not inferred from forecast/previous.
- **New bot entries pause from 15 minutes before through 15 minutes after**
  relevant high-impact events, inclusive, in both strict and Explore modes.
  Crude-oil inventories also pause WTI/Brent; natural-gas storage pauses NATGAS,
  regardless of those releases' impact labels, without blocking unrelated USD
  instruments.
  Forex Factory's `All` scope is preserved. OPEC/OPEC-JMMC meetings apply to
  WTI/Brent for the entire source date plus the same margins; other high-impact
  `All` events apply to all covered instruments. The source does not cover PLN,
  so the recognized `PL20.pro` stays blocked.
- A validated cache remains usable for at most two hours after successful fetch;
  failed requests do not renew its age. Missing, stale, invalid or uncovered
  calendars and unmapped instruments block new entries, not analysis or exits.
  Auto-trade is not switched off. Existing SL/TP/deadlines, close/reconciliation
  and broker pending orders are unaffected by this entry guard.
- Cache: the database path with `.calendar.json` suffix. It preserves original
  fetch time and is revalidated on restart. No subscription/key is required.
  An adjacent `.retry.json` file preserves attempt spacing and provider retry
  embargoes across restart. Detected wall-clock rollback/drift fails closed
  against monotonic observations rather than reviving expired data.
  Scheduler waits recheck wall deadlines within 60 seconds after host wake;
  HTTP requests still respect hourly refresh and longer provider embargoes.
  `/api/calendar`, overview and per-symbol market responses expose source
  health and risk. Log events: `calendar_status`, `calendar_risk`,
  `calendar_entry_blocked`, including recovery without duplicate minute spam.
- This is a **best-effort current-week schedule**, not comprehensive news
  intelligence or an execution-time guarantee. Source schedules can change,
  publication times are approximate, and unscheduled news is not covered.
  Missing adjacent-week coverage pauses entries near the week boundary.
  No headline-triggered orders, sentiment strategy or extra news-model calls
  are enabled. Calendar text is not falsely mirrored in consistency probes.

## Verification

```sh
.venv/bin/python -m pytest -q tests
npm --prefix web-next test
npm --prefix desktop test
# Inside web-next:
npx tsc --noEmit
npm run build
# Optional REAL terminal read-only smoke (never orders):
.venv/bin/python scripts/mt5_smoke.py
```

Offline tests use fake SDKs/MCP processes. They do not certify broker execution,
fees, protection behavior or fills. The old `testnet_smoke.py` and
`backfill_trades.py` are retired and cannot contact Bybit.

### End-to-end checks (no live orders)

```sh
.venv/bin/pip install -r requirements-e2e.txt
.venv/bin/python -m playwright install chromium
# Requires a running local demo backend, with Auto-trade OFF:
.venv/bin/python scripts/e2e_browser.py
# Full read-only desktop/mobile dashboard pass; preserves enabled Auto-trade:
.venv/bin/python scripts/dashboard_audit.py --output data/dashboard-audit
# Fully isolated HTTP/model/stdio-MCP/protected-order/close/P&L/label tests:
.venv/bin/python -m pytest -q tests/test_mt5_e2e.py
```

The browser test reads real API/WebSocket data and navigates all screens, symbol
selection, settings readback and chart timeframes. Browser mutation requests are
blocked; settings are compared before/after. Artifacts go into ignored
`data/e2e-20261126/`. Use the matching Playwright Chromium for reproducibility;
`--chrome /absolute/path/to/Chrome` optionally tests an installed browser.
The native SDK and model service are replaced only in the isolated order-path
tests; neither real MT5 orders nor real model billing are possible there.
`scripts/kairos_smoke.py EURUSD.pro` is a separate **paid** model-state probe:
MT5 is read-only and stale/future-dated quotes are rejected before any model request.

## Desktop builds and history

Electron still hosts the local backend/UI, but neither MT5, Wine nor a Windows
Python runtime is bundled or downloaded. Configure an external MCP bridge before
using a packaged app. Packaging is not certified by unit tests or a static build.
Upstream downloads/screenshots do **not** contain this branch's MT5 integration.
See [historical upstream documentation](docs/legacy-upstream-readme.md) for provenance,
not current operational instructions. This local branch is not a published release.
