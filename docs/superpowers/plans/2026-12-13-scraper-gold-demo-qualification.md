# Scraper Gold Demo Qualification Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:executing-plans for inline execution.

**Goal:** Qualify a separate Scraper Gold execution path for `GOLD.pro` on the MT5 demo, without changing Jev or the shared Auto-trade setting.

**Architecture:** Establish an overlapping native quote tape first. Compare a frozen offline tick-driven candidate with the sealed native real-ticks run. A simulated event is never a broker order; a later writer needs its own reconciled broker state and the shared risk, Auto-trade and emergency-stop guards.

**Tech stack:** Python, MT5 Windows SDK under Wine, pytest.

**Spec:** [Symbol model routing](../specs/2026-12-13-symbol-model-routing-design.md), [qualification gates](2026-12-13-symbol-model-routing.md#plan-b--qualify-the-gold-execution-path-before-enabling-broker-writes).

## Global constraints

- MT5 demo on `MT5-sg` only; no EX5 on a chart, no real account, no change to the terminal principal, live application, existing Auto-trade state, or Backtest.
- Preserve time and order below the second, preserve repeated identical records, no silent gap, no native output enters the candidate, no commits.
- No writes without an independently tested strategy path, owned-ticket reconciliation and existing portfolio protections. Open-loop replay intents must never be submitted to a connected account.

## Tasks and checks

- [ ] `ctb/scraper_gold_ticks.py`: `TickSampler.accept(batch)` verifies exact shared interval against the previous accepted window and returns only new ticks, retaining same-ms duplicates. Reject holes, rollback, mutation and unbracketed replies; state unchanged on failure. `tests/test_scraper_gold_tick_stream.py` covers overlap and recovery.
- [x] `research/ea_analysis/scraper_gold/capture_tick_sample.py`: read via a pinned, already-running portable `MT5-sg`, with read-only broker bridge. Captured the December opening slots and a 12-hour daytime sequence, with overlapping bounded windows and one SDK detach/reattach, then an independent repeat of the last sample. Exact ordered rows and counts preserved; manifests and hashes recorded. Never targeted the principal terminal.
- [x] `research/ea_analysis/scraper_gold/engine.py`: added an opt-in `observed_ticks` diagnostic path, keeping the default M1 route and regression behavior. It trails on every quote, consumes a decision minute once on its first quote, uses the bar-open boundary for the scheduler and the quote timestamp for emitted requests. No execution bridge.
- [x] Compared the frozen diagnostic to the sealed native ticks over 00:11–13:20 (722 332 ticks): **16/16 native events reproduced** on time, kind, ref, price, lot, engine, side, SL and TP, including a fill, a stop modification and a stop exit. Remaining differences: the native report's journal quote columns, and a 3-cent exit fill price. See [GOLD_TICK_QUALIFICATION.md](../../../research/ea_analysis/scraper_gold/GOLD_TICK_QUALIFICATION.md). The Gold execution gate stays closed.
- [x] `ctb/broker/mt5_bridge.py`: added `place_pending`, `cancel_pending` and
      `modify_position_stop`, all behind the same demo/hedging/permission checks
      and owned-comment rule as `place_protected_order`, with no automatic retry.
      Registered them in the bridge only when trading is allowed. `tests/test_scraper_gold_execution.py`
      (SDK doubles only) proves native protection travels with the pending order,
      wrong-side prices and foreign tickets are refused, duplicates are detected
      and an uncertain reply is not retried. No real order was sent.
- [x] `ctb/scraper_gold_executor.py`: the execution boundary. It maps the
      engine's ordered intents (place / cancel / modify / close) to broker
      calls, keeps the ref -> ticket map reconciled with the broker's owned
      comments, refuses any entry a gate blocks (KILL/halt, Auto-trade OFF,
      unknown commission), and `kill()` cancels owned pending orders and closes
      owned positions whatever Auto-trade says. `tests/test_scraper_gold_executor.py`
      (fake bridge only) proves each mapping, the gates, idempotent duplicates,
      recovery from owned comments and the kill sweep. No real order was sent.
- [x] `ctb/scraper_gold_driver.py`: the live decision loop. Each cycle it
      replays the validated engine over the accepted ticks and executes only
      the broker-touching intents (place / cancel / modify / market_close)
      through the executor, once each; the engine's simulated fills, triggers
      and deals are ignored. `tests/test_scraper_gold_driver.py` (fake bridge
      only) proves the intents are emitted once, idempotently, and that no
      simulated fill becomes a broker call. No real order was sent.
- [x] `ctb/scraper_gold_journal.py` + `GoldLiveService` (`ctb/scraper_gold_driver.py`):
      a durable ref -> comment/ticket journal on SQLite (recovery across a
      restart), and a service that owns the accepted-tick cursor and the
      executor. Observation is always on; broker writes happen only when
      `execution` is True and the executor's gates allow them.
      `tests/test_scraper_gold_executor.py` and `tests/test_scraper_gold_driver.py`
      (fake bridge only) prove restart recovery and that observation never
      writes. No real order was sent.
- [x] Deployed and wired live (observe-only). The scraper-gold release bundle was
      refreshed from source (UI rebuilt) and the MT5 bridge the app actually uses
      (`CTB_MT5_ARGS` → `deploy-backtest-mps-zb9acw38/release`) was updated with
      the new `mt5_bridge.py` / `mt5_mcp_server.py`. The app restarted on the
      verified demo with `CTB_GOLD_EXECUTION=0`; `GOLD.pro` is routed to Scraper
      Gold and the loop runs observe-only with no errors and no orders. Auto-trade
      was restored ON. The gold market was closed at deploy time, so no live ticks
      have been observed yet.
- [x] Execution enabled. `CTB_GOLD_EXECUTION=1` is set persistently in `.env`;
      the app restarted on the verified demo with Auto-trade ON and `GOLD.pro`
      routed to Scraper Gold. The loop runs `execution=on` with no errors. The
      shared guards now cover Gold: the dashboard KILL cancels owned Gold pending
      orders and closes owned Gold positions, and turning Auto-trade off cancels
      owned Gold pending orders. The gold market was closed at enable time, so no
      order has been placed yet.
- [ ] Watch the first live cycles when the gold market reopens: confirm the loop
      accepts live ticks (cursor advances, no errors) and that the pending orders
      it places match the engine's intent, then reconcile fills and exits.
