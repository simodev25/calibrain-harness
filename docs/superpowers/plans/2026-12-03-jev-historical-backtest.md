# Historical Jev Backtest Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a Backtest terminal tab that runs fresh Jev predictions on selected MT5 history and compares the resulting simulated strategy, a bounded Explore variant, and a historical reference.

**Architecture:** Import and freeze account-scoped MT5 history, run a deterministic virtual clock and execution simulator backed by a dedicated SQLite journal, and expose the reports through the existing aiohttp/Next.js terminal. The worker has a read-only history adapter and an independently budgeted Jev client; it has no live engine, executor, or settings-write capability.

**Tech Stack:** Python/asyncio, aiohttp, SQLite, MT5 MCP, OpenRouter SystemOne, Next.js/React/TypeScript and the existing CSS tokens.

**Spec:** [Jev historical backtest design](../specs/2026-12-03-jev-historical-backtest-design.md).

## Global Constraints

- One exact broker symbol, one local position at a time, risk normalized to 1 R; M5/M15, inclusive UTC dates, `1 week` / `1 month` / `Custom`, optional `Control starts (UTC)`.
- Preview sends zero model requests. Run only on a frozen manifest with token/cost rules known, `Max calls` and `Max API cost (USD)` enforced before sending; no silent retries or usage of live budgets.
- No writes to the live journal or strategy, no live orders, no tests involving live money, no activation or deployment to `8800` as part of implementation.
- No lookahead, no recycled replies under a different model input, and no fabricated results for missing price data; clearly distinguish projected, estimated, and confirmed figures.
- Use the terminal graphite UI and its existing components; label `Simulation`; `Backtest` / `F7` / `BACKTEST`. No new UI library.

### Two constraints discovered in planning

1. **Entry timing:** `MAX_CLOSE_LAG_S = 30` in `ctb/market/mt5.py` is measured from the signal bar close, not from response receipt. With positive latency, the spec's first-M1-after-response entry would systematically miss that window on a normal minute boundary. Preserve the 30 seconds; use the first historical executable bid/ask tick after response availability and within the expiry, using ticks also to resolve events in the entry minute. M1 can be used for later full minutes with explicit spread assumptions and conservative double-touch handling. If MT5 cannot return verified tick coverage for an instant, do not claim a fill or a no-fill there. This is a proposed correction to the execution clause of the spec, not a relaxation of the live limit.
2. **Provider cost:** `SystemOneClient.ask()` sends `{model, state, questions}` and currently does not enforce a max-output bound. Supervisor chat-completions pricing is not evidence of SystemOne pricing. Real sending requires a verified fixed charge or a verified price and enforced bound for this endpoint and model, including paid failures. Missing evidence disables **paid launch**, not the UI or offline/fake-provider tests. Keep unknown calendar/commission gates as specified, and make the absence visible even if it means zero admissible trades.

## Review Focus

- DST/history ambiguity or weekend gaps must not look like a confirmed closure: Task 1.
- 400 ms Jev latency must not force a 60 s execution delay or create a synthetic fill: Task 2.
- Unknown-charge timeout, duplicate launch, or crash after send must never spend again automatically: Task 3.
- A changed position path must never silently share a mismatched reply or validate a known holdout: Task 4.
- Out-of-order preview responses, paid actions inside dialog/field focus, and phone horizontal overflow: Task 5.

---

### Task 1: Frozen historical dataset and causal feature inputs

**Files:** Create `ctb/backtest/history.py`, `ctb/backtest/context.py`; modify `ctb/features.py`, `ctb/broker/mt5_bridge.py`, `scripts/mt5_mcp_server.py`; test `tests/test_backtest_history.py`, `tests/test_backtest_context.py`.

**Interfaces:** `parse_period(start: str, end: str, *, now_ms: int) -> Period` (UTC millisecond `start_ms`, `end_ms`); `async freeze_history(source: HistorySource, request: HistoryRequest) -> Dataset`; `Mt5Bridge.quote_history(symbol: str, start_ms: int, end_ms: int) -> dict` (canonical timestamped bid/ask ticks and coverage diagnostics); `build_replay_context(dataset: Dataset, at_ms: int, settings: Settings, *, position: dict | None) -> tuple[dict, dict] | None`; `build_state(..., as_of_s: float | None = None)` keeps the live default.

- [ ] **Red:** Test inclusive December 1–3 → `[Dec 1 00:00, Dec 4 00:00)` UTC, reject partial current day, duplicate/unknown symbols, conflicting duplicate bars and ambiguous UTC ticks. Assert an unsourced Saturday gap is unknown, not closed. Assert `history` accepts only account/catalogue/instrument/candle/tick reads. Move a future M1, M5 and H4 bar by 50% and assert earlier state and questions are byte-identical.
- [ ] **Verify red:** `.venv/bin/python -m pytest -q tests/test_backtest_history.py tests/test_backtest_context.py` fails for absent interfaces.
- [ ] **Implement:** Validate and canonicalize bounded time chunks and inspect the bridge response for truncation/clock warnings. `Dataset` records digest, model-independent data provenance, candidate instants, missing intervals and exact warmup/end-tail bounds. A quote history method uses the existing broker timezone normalization and only a verified demo identity; advertise read-only history without exposing write methods to the worker. Build state from an isolated rolling store truncated by `end_t <= at_ms`, with broker, not current live, features. Propagate historical clock to session, news filtering and time-dependent feature paths. Unknown session/calendar/macro are not read from today's store.
- [ ] **Verify green:** Run the two new suites and `tests/test_mt5_bridge.py`; commit only files owned by the task.

### Task 2: Pure execution replay

**Files:** Create `ctb/backtest/execution.py`; test `tests/test_backtest_execution.py`.

**Interfaces:** `simulate_entry(dataset: Dataset, signal: Signal, latency_ms: float) -> EntryResult`; `simulate_exit(dataset: Dataset, entry: Entry, signal: Signal) -> ExitResult`; outcomes distinguish `filled`, `expired`, `no_trade`, `indeterminate`; a closed exit carries `exit_ms`, `reason`, `gross_r`, `cost_r`, `net_r`, `ambiguous`. Costs and signal expiry are versioned in the run profile.

- [ ] **Red:** At `10:00:00.400` availability, consume a `10:00:00.500` ask/bid, never a tick at `10:00:00.300`; at `10:00:30.001` the signal is expired. Assert absent verified coverage gives `indeterminate`, a pre-entry extreme cannot stop the trade, simultaneous later M1 stop/target is a flagged stop, a gap before exit prevents treating a position as free, and `gross_r - cost_r == net_r` without double-counting spread. Verify an exit after the final signal still uses frozen tail data.
- [ ] **Verify red:** `.venv/bin/python -m pytest -q tests/test_backtest_execution.py` fails on missing simulator.
- [ ] **Implement:** Consume actual side-adjusted quotes first; if later exits use bid-based M1, document the spread approximation for the ask side and reject missing parameters. Skip post-entry partial-minute OHLC unless tick ordering resolves it. Use 1 R initial stop risk, explicit deadlines and deterministic ordering by broker timestamp. Use existing outcomes/cost math only where conventions match and keep paid inference costs out of trading R.
- [ ] **Verify green:** Run the task suite plus `tests/test_labeler.py`; commit.

### Task 3: Dedicated journal, launch control and Jev adapter

**Files:** Create `ctb/backtest/journal.py`, `ctb/backtest/provider.py`, `ctb/backtest/service.py`; test `tests/test_backtest_jobs.py`, `tests/test_backtest_provider.py`.

**Interfaces:** `BacktestJournal.admit(preview_id: str, idempotency_key: str, budget: Budget) -> Run`; `reserve_call(run_id: str, ordinal: int, cap_microusd: int) -> bool`; `record_call(run_id: str, ordinal: int, outcome: CallOutcome) -> None`; `BacktestService.preview`, `launch`, `stop`, `resume`, `close`; `async JevProvider.ask(payload: CallInput) -> CallOutcome`.

- [ ] **Red:** Assert preview makes no provider calls; two identical launch keys yield one job, a reused key with a different body conflicts. Reject fake pricing and stale or changed preview. For a 100-microusd cap and 60/40 budget fixture, never send a second 60-microusd call. Timeout retains uncertain charge and restart does not resend it. Stop permits only the current request to return, never the next; explicit resume reuses only committed results.
- [ ] **Verify red:** `.venv/bin/python -m pytest -q tests/test_backtest_jobs.py tests/test_backtest_provider.py`.
- [ ] **Implement:** Separate SQLite path, atomic state transitions, one worker/run admission at a time initially, integer money, durable reservation before send, commit response and cursor before further dispatch, one attempt via registered `SystemOneClient(max_retries=0)`. Use the same Jev answer validator as live, storing usage, latency and error status without secrets. Do not retry unknown billing; interrupt incomplete runs on startup. A server-owned tariff contract and call/rate caps are prerequisites to enabling real transport. The model worker yields to live demand using a read-only priority signal, not the live model client or queue.
- [ ] **Verify green:** Run both task suites; commit.

### Task 4: Strategy scenarios and reproducible reports

**Files:** Create `ctb/backtest/replay.py`, `ctb/backtest/report.py`; test `tests/test_backtest_replay.py`, `tests/test_backtest_report.py`.

**Interfaces:** `async replay(manifest: Manifest, dataset: Dataset, journal: BacktestJournal, provider: JevProvider) -> Report`; `compare_rules(run_id: str, variant: str) -> Comparison`; report includes scenario metrics, ordered realized-R points, progress/missing counts, independent-window forecast scores and immutable holdout metadata.

- [ ] **Red:** Fake valid answers on synthetic history yield expected signal/entry/exit trace, including flat, invalid response, vetoed market, ordinary Explore and Explore with EV ≤ 0. Check that the variants' occupancy diverges without crossing replies with unequal hashed inputs; no additional calls from comparison. Future labels cannot train earlier steps; a window crossing control start is purged, control portfolio starts flat, and a consulted range cannot be presented as pristine. Verify 29 scored windows → insufficient; 30 with interval crossing 0 → inconclusive; known 0 R ≠ missing R; net/drawdown reconcile to closed ledger.
- [ ] **Verify red:** `.venv/bin/python -m pytest -q tests/test_backtest_replay.py tests/test_backtest_report.py`.
- [ ] **Implement:** Use `build_questions`, `decide`, and causal calibration/validation helpers; keep the base EV comparator on the same timeline and execution constraints without Jev-only gates. Advance each scenario's portfolio from prior outcomes, not the live ledger. Hash exact state+questions+model/options; mismatch in a cached comparison means `new_run_required` at the first missing input. Separate performance before and during control. Use independent windows and paired interval for forecast/edge comparisons; use all admissible simulated closes for the ledger.
- [ ] **Verify green:** Run the task suites and the existing policy/calibration/validation tests using paths confirmed by `git ls-files 'tests/*policy*' 'tests/*calibrat*' 'tests/*validat*'`; commit.

### Task 5: HTTP routes and terminal experience

**Files:** Create `ctb/backtest/routes.py`, `web-next/lib/backtest.ts`, `web-next/components/Backtest.tsx`, `tests/test_backtest_routes.py`, `web-next/tests/backtest.cjs`; modify `ctb/server.py`, `web-next/{app/globals.css,lib/store.ts,components/{TopBar,Terminal,Modals,ui}.tsx}`.

**Interfaces:** `GET /api/backtests/catalog`, `POST /api/backtests/preview`, `POST /api/backtests/runs`, `GET /api/backtests/runs`, `GET /api/backtests/runs/{id}`, `GET /api/backtests/runs/{id}/journal?limit=&cursor=`, `POST .../{id}/{stop,resume,compare}`. Launch body carries `preview_id`, `idempotency_key`, `max_calls`, `max_cost_microusd`. Preview replies expose `launchable` and structured blocker codes.

- [ ] **Red:** Routes reject invalid scope, stale estimate, unknown price, missing limits, duplicate mismatched key, and oversized pagination. UI tests assert `Simulation`, all date/symbol/cadence fields, zero vs unknown/partial result, visible coverage and cost waiver absent, stale response rejected with `createRequestGate`, pending launch disabled, restored run on reload, F7 unaffected in a focused input or dialogue, and expanding a decision exposes input separately from the outcome.
- [ ] **Verify red:** `.venv/bin/python -m pytest -q tests/test_backtest_routes.py` and `cd web-next && node --test tests/backtest.cjs`.
- [ ] **Implement:** Register isolated service lifecycle with aiohttp; use the existing origin protections and avoid adding any broker write paths. Use existing responsive panel/grid/strip/table/icon primitives, a scoped scroll container, sign/labels for all status colors, and a comparable zero line on the realized-R curve. Guard async UI updates, pause polling when hidden, include status/cost units and keyboard-operable controls and details. Read the local Next.js client-component guide required by `web-next/AGENTS.md` before editing the frontend.
- [ ] **Verify green:** Run the same focused suites plus a browser test at 1440/900/390 px against a fixture backend; assert no page overflow, working keyboard flow and current run recovery; commit.

### Task 6: Acceptance and bounded real-call readiness

**Files:** Create `scripts/backtest_smoke.py`, `tests/test_backtest_integration.py`; edit `README.md`.

- [ ] **Red:** Test full fixture flow catalogue → preview → run → restart/report → compare; assert the live DB and settings are unchanged and zero executor calls. A fixture with absent tariff triggers `price_unavailable` and makes zero network calls. Document which coverage, cost and context limits keep a real run disabled.
- [ ] **Implement:** Opt-in smoke accepts exact MT5 demo symbol, dates and explicit cost cap; defaults to preview and never sends without the explicit opt-in plus verified provider bound. In paid mode allow at most one real call, then verify recorded model, elapsed time, cost status and output schema. Run against an isolated instance, not `8800`; if verified cost or market history is unavailable, report the real smoke as blocked rather than switching transport or faking success.
- [ ] **Verify:** Run `.venv/bin/python -m pytest -q tests`, `npm test` and `npm run build` in `web-next`, isolated browser checks, and `git diff --check`. Run the read-only preview smoke; run the paid smoke only within the approved cap and if the prerequisites are met. Record results distinctly and commit only implementation-owned paths.
