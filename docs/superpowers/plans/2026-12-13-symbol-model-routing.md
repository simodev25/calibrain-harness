# Symbol Model Routing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:executing-plans for inline execution. Steps use checkbox syntax for tracking.

**Goal:** Add a persistent, hot-applied model override to Markets → Edit list.

**Architecture:** Keep `Settings.model_id` as the default. Dispatch the effective model per symbol before charging the Jev budget. A separate local Gold route cannot borrow Jev's classifier, trade executor, validation or default fallback.

**Tech Stack:** Python, aiohttp, SQLite, Next.js/React, pytest and Node.

**Spec:** [Model by symbol](../specs/2026-12-13-symbol-model-routing-design.md).

## Global Constraints

- Auto-trade state, global model, watchlist, and Backtest unchanged by a model-only save. No commits or pushes.
- Exact `GOLD.pro`, M15, verified MT5 demo only. Never launch the EX5. The historical M1 engine is not an order executor.
- Use a separate gate for readiness, not a second user-facing Auto-trade control. No Gold broker writes until tick ordering, reconciliation and protection are qualified.

## Review Focus

- A route switch while a decision/probe or position is active must conflict, not reassign the trade.
- Unknown, unselected, unsupported or unverified Gold selections never silently route through Jev.
- A delayed bar callback must not trade under a model selected after that bar.
- A pinned Jev version must use its own client, calibration, validation and attribution.
- A model-only edit must not call the restarting watchlist endpoint, even with Auto-trade ON.

## Plan A — Model selection and fail-closed routing

### Task 1: Persist and validate overrides

**Files:** `ctb/symbol_models.py`, `ctb/config.py`, `ctb/engine.py`, `ctb/server.py`, `tests/test_symbol_models.py`.

**Interface:** Update only the provided symbols using `POST /api/symbol-models`
with `{"models":{"GOLD.pro":"scraper-gold","EURUSD.pro":null}}`; null restores
inheritance. `GET /api/universe` supplies `model_options`, `model_overrides`,
`default_model_id` and `gold_status`. `Settings.model_for(symbol)` returns
the explicit ID or the current global model. Persist as a JSON object in
`CTB_SYMBOL_MODELS`; ignore saved entries outside the current watchlist in
the view, and prune removed entries on normal watchlist writes.

- [x] Tests: selecting Gold with a verified demo snapshot returns `200`, saves only the override, Auto-trade stays ON, and the run ID stays the same. Inheritance follows global changes. Unknown/invalid/foreign Gold is rejected; a changed symbol with a trade or work in flight conflicts.
- [x] Run `.venv/bin/python -m pytest -q tests/test_symbol_models.py`; observed `404` on the absent route.
- [x] Implement the API, synchronous validation/save section, model-only route, and route-specific configuration.
- [x] Rerun API tests and verify no new mutation of unrelated settings.

### Task 2: Separate decision paths and keep attribution correct

**Files:** `ctb/engine.py`, `ctb/server.py`, `tests/test_symbol_models.py`.

**Interface:** `Engine.decision_client(symbol)` returns a Jev client for a
Jev symbol only. Gold reports `not_qualified` on its own local route, uses no
quota, and never reaches a Jev request or the market-entry executor. Jev
validation/calibration scopes include model ID, market and timeframe;
preserve the existing default-model path.

- [x] Tests: automatic and manual Gold never call OpenRouter or open a trade, even with Auto-trade ON; delayed callbacks for an old route do not fire; explicit Jev uses its own client/model attributes in the journal and scope.
- [x] Implement early Gold dispatch, model-scoped Jev requests/probes and validation selection, and symbol-based decision generations.
- [x] Run symbol-model, OpenRouter, MT5 API and backtest regressions.

### Task 3: Wire the Edit list control

**Files:** `web-next/components/Modals.tsx`, `web-next/lib/symbol-models.ts`,
`web-next/tests/symbol-models.cjs`, `web-next/package.json` if needed.

- [x] Tests: default label follows global selection; local Gold appears only on `GOLD.pro`; sparse changes send the intended null reset, not unrelated settings.
- [x] Read the installed Next.js client-component guide. Add the controlled
      dropdown and independent **Apply model changes** action; do not restart,
      alter watchlist behavior, or change Auto-trade for model-only saves.
      Render explicit Gold unavailability instead of pretending it trades.
- [x] Run web tests and production export checks; verify current service state
      with a GET only.

## Plan B — Qualify the Gold execution path before enabling broker writes

This is a distinct release unit: the selection from Plan A can be validated
without trading. No unqualified real-time strategy is shipped by assumption.

- [x] Add bounded `scraper_gold_ticks` and `pending_orders` read-only primitives
      in the MT5 bridge. Tests preserve original same-millisecond order and
      identical consecutive ticks; reversed sequences, unknown orders and
      account changes fail closed. No existing Backtest reader changed.
- [ ] Prove stream continuity across requests and reconnects against a pinned
      demo sample. Boundary witnesses are necessary but not a gap guarantee;
      retain the raw server stamps and flags and compare overlapping windows.
- [ ] Build an incremental, causal Gold engine. Preserve the existing
      historical M1 regression suite; compare ordered intents against an
      independent real-ticks native reference before claiming support.
- [ ] Reconcile persistent owned tickets, fills, rejects and ambiguous
      results. Verify risk, Auto-trade OFF and KILL cover pending orders,
      that manual analysis does not submit orders and Jev never touches
      Gold-owned tickets. Verify on a fake broker before any demo write.
- [ ] Run on the verified OANDA demo account only after those checks pass.
      If a gate is unmet, retain `not_qualified` and report the evidence and
      missing capability.

## Execution notes

- Ruling: work inline on the existing feature branch to retain the uncommitted
  Scraper Gold and UI work. No new worktree, commit or deployment.
- Ruling: refresh live decision history by each symbol's effective model
  (`scope=effective`). Without it the dashboard can retain an old Jev signal
  after choosing Gold. Existing unscoped exports and Backtest are unchanged.
- The project test command is `python -m pytest -q tests` (see README).
  Unscoped discovery also visits archived release/rollback copies and fails
  with duplicate modules. No user data or archived releases were removed.
- Isolated browser command: `PYTHONPATH="$PWD" .venv/bin/python -B tests/browser_symbol_models.py`.
  It exercises the real API against a fake MT5 demo, including save, reopen,
  reset and Auto-trade still ON. No requests to the running app.
- The running app on port 8800 is not the build under test. Its verified
  demo bridge exposes protected market entries but no pending-order
  placement/cancellation or Gold stop-edit capability, and the Python engine
  still models fills from historical M1. Gold therefore has no execution
  path to arm yet; no live orders were sent.
- Any changed assignment needs a fresh verified-demo account snapshot
  and an empty native pending-order snapshot for the affected symbol.
  A bridge without the read capability must be updated before trying
  that switch; the watchlist and Auto-trade settings are not altered.
- Controlled timing probe on the sealed December OHLC window: unchanged
  input produced 37 placements and 13 fills. Shifting only the generated
  quotes by one second kept these two aggregate counts but changed the very
  first placement. A two-second shift produced zero placements because the
  replay runs placement logic only on exact slots. This is a diagnostic of
  the replay clock, not a result on real ticks. Next: capture overlapping
  true-tick samples and compare decision and fill timing to the native
  reference before designing the live scheduler.

### Independent review

- Fixed delayed candle delivery by passing the trigger's close time from the
  feed and rejecting closes at or before a symbol's route change.
- Updated policy evaluation to consume calibration weights and drift from
  the same post-response snapshot.
- Bound poll and label reads to the pinned demo account after reconnect.
  Added a terminal identity-change regression.
- Extended the pending-read guard to all model assignment changes and
  reject model saves during a watchlist restart. The snapshot is raw input,
  not lot/price evidence for order reconciliation.
- Updated the Monitor's selected-symbol model and explicit unavailable
  state; the browser verifies Gold does not advertise an OpenRouter call.
