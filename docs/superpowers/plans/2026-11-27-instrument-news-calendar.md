# Instrument News and Economic Calendar Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for native execution in the existing branch, or superpowers:subagent-driven-development if the user chooses delegated implementation. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Route relevant headlines to each instrument and block only new bot entries around scheduled economic risks or an unusable calendar.

**Architecture:** A shared instrument-relevance module serves RSS, model inputs and per-symbol APIs. A pure calendar state/risk component receives validated weekly data from an isolated async HTTP/cache feed. Policy records risk; the executor independently rechecks it immediately before order intent.

**Tech Stack:** Existing Python 3.12, aiohttp, SQLite, pytest and Playwright. Standard-library datetime/zoneinfo/JSON; no new dependency or subscription.

**Spec:** `docs/superpowers/specs/2026-11-27-instrument-news-calendar-design.md`

## Global Constraints

- Pause new entries **15 minutes before through 15 minutes after**, inclusive.
- Validated cached data usable for at most **2 hours** after successful fetch.
- Poll no more frequently than **60 minutes**; honor longer Retry-After.
- Missing/stale/invalid/uncovered calendar or unmapped symbol blocks new entries.
- Apply to strict and Explore; do not toggle Auto-trade on calendar transitions.
- Preserve SL/TP, closes, reconciliation, deadlines, pending orders and history.
- Only verified current-week JSON; no fabricated actuals, surprise or next-week coverage.
- Existing maximum three model headlines within six hours, with known publication time.
- No paid model requests or deliberate broker orders for verification.
- Keep changes local on `feat/mt5-mcp`; no merge/push or unrelated cleanup.

## Review Focus

- A model call, lock wait or sizing RPC crosses a pause boundary: reject before intent.
- A successful HTTP response contains denial HTML or old-week data: preserve last valid snapshot without refreshing its age.
- Asset aliases or USD-labelled inventory reports accidentally spread risk/news to unrelated instruments: use the shared scoped rules.
- Restart/clock rollback/week rollover makes cached data ambiguous: expose unknown and fail closed without interrupting exits.
- All displayed and recorded risk uses the same evaluator, but state text is never falsely mirrored or treated as released actuals.

## File Responsibilities

- Create `ctb/market/relevance.py`: instrument classification, headline relevance and publication-age selection.
- Create `ctb/market/economic_calendar.py`: pure weekly parsing, validated state and synchronous risk/status views.
- Create `ctb/market/calendar_feed.py`: bounded HTTP refresh/backoff and atomic local cache.
- Modify `ctb/market/context.py`: route RSS through relevance; keep source attribution.
- Modify `ctb/features.py`: relevant headlines and optional calendar state/meta; strip economic text from mirror inputs.
- Modify `ctb/engine.py`: lifecycle, state building, guard wiring and deduplicated events.
- Modify `ctb/policy.py`: calendar hard gate.
- Modify `ctb/broker/mt5_executor.py`: fail-closed entry guard inside lock and at final submission boundary.
- Modify `ctb/server.py`: additive read-only calendar status and consistent per-symbol news.
- Tests: new focused modules plus existing executor, engine, API and fake-MCP E2E fixtures.
- Docs: README behavior/limits and dated verification record. No frontend layout change.

## Execution Progress

- [x] Task 1 — `8aeba42`; 83 focused tests, 346 full Python tests passed.
- [x] Task 2 — `091ffb4`; 70 focused tests, 377 full Python tests passed.
- [x] Task 3 — `7ee1379`; 84 focused tests, 391 full Python tests passed.
- [x] Task 4 — `a5e8af6`; 98 focused tests, 405 full Python tests passed.
- [x] Task 5 — `b84bf78`; APIs and fake-MCP E2E pass. One independent review's
  four Important findings reproduced RED→GREEN; 421 Python / 25 frontend /
  1 desktop pass. No Critical, Minor or declined-to-judge items.
- [x] Task 6 — deployed to verified demo; healthy source, 77 events, 22 mappings.
  Browser verified four screens with no mutation/JS/HTTP errors. Current Auto-trade
  OFF preserved, all settings and four native protections/deadlines unchanged.
  Live prepared context verified; no natural paid cycle claimed at recorded check.
  Details: `docs/superpowers/2026-11-27-instrument-news-calendar-verification.md`.
  Prolonged runtime verification added the suspend/wall-deadline scheduler
  regression and fix `1eebae1`: final **422 Python tests**. Redeployed 2026-11-28
  with healthy source and repeated settings/protection/browser checks.

### Task 1: Instrument and headline relevance

**Files:** create `ctb/market/relevance.py`, `tests/test_news_relevance.py`; modify `ctb/market/context.py`, `ctb/features.py`, `ctb/server.py`.

**Interfaces:**
- `instrument_profile(symbol: str, instrument: dict | None = None) -> dict | None`: `{kind, currencies, crypto_asset, commodity}`; explicit aliases precede fiat-pair inference.
- `headline_relevance(title: str, summary: str, symbol: str, instrument: dict | None = None) -> list[str]`: empty means not relevant.
- `relevant_headlines(items: list[dict], symbol: str, instrument: dict | None = None, *, now: float, limit: int = 3) -> list[dict]`: sorted, deduplicated originals plus `relevance_reasons`.

- [ ] Write failing tests parameterizing every current alias from the spec; assert BTCUSD is crypto, EURJPY.pro exposes EUR/JPY, unknown symbols are unknown. Assert Bitcoin-only/crypto-wide articles never reach GBPJPY.pro; Bitcoin-only does not reach ADAUSD; Fed interest-rate wording reaches USD-exposed instruments. `sec` inside another word is not an economic signal.
- [ ] Add age tests: known published times at now and now-21600 accepted, older/future/undated items rejected, first_seen never substitutes for publication. Latest three unique items selected consistently.
- [ ] Run `.venv/bin/python -m pytest -q tests/test_news_relevance.py`; confirm failures identify absent routing/selection behavior.
- [ ] Implement the three interfaces and use them in ingestion, model headlines and per-symbol API. Remove downstream `market_wide` bypass; do not erase raw news history. Preserve source/title/publication/reasons and bound text length.
- [ ] Add a feature/API parity regression with the same mixed RSS fixture; run focused tests and existing `tests/test_mt5_market.py tests/test_core.py`. All pass, with no network.
- [ ] Record targeted RED/GREEN evidence; commit only completed relevance files locally after review of the diff.

### Task 2: Pure calendar parser and risk evaluator

**Files:** create `ctb/market/economic_calendar.py`, `tests/test_economic_calendar.py`.

**Interfaces:**
- `parse_weekly(payload: object, *, fetched_at: float) -> dict`: validated snapshot `{source, fetched_at, coverage_start, coverage_end, events}`; invalid/empty/wrong-week payload raises ValueError.
- `EconomicCalendar()`: starts unavailable with `snapshot=None`, `last_error=None`.
- `calendar.install(snapshot: dict, *, now: float) -> None`: validate whole snapshot before atomic replacement.
- `calendar.risk(symbol: str, instrument: dict | None = None, *, now: float) -> dict`: `{available, status, blocked, reason, currencies, age_s, coverage_start, coverage_end, events, actuals_available, context_version}`.
- `calendar.status(*, now: float) -> dict`: source/fetch/age/coverage/error status, distinct from each symbol's blocked flag.

- [ ] Write failing offset tests for winter/summer dates representing the same UTC instant; reject naive/invalid timestamps, unsupported impacts/currencies, empty exports, non-list responses, any malformed row and dates outside the expected Sunday-to-Sunday America/New_York week.
- [ ] Write risk tests at event minus/plus 900 seconds (blocked), just outside (clear), overlapping events, and unrelated currencies (clear). Verify both FX legs; the complete alias table; oil/gas Low-impact overrides affect only their own commodities; sector inventories do not block US indices.
- [ ] Test missing snapshot, age=7200 (usable), age>7200 (blocked), negative age, unknown mapping, week rollover and missing adjacent coverage. Coverage must contain the full current +/-900-second interval even if no events are listed near it.
- [ ] Run `.venv/bin/python -m pytest -q tests/test_economic_calendar.py`; confirm failures.
- [ ] Implement parser/evaluator using UTC epoch seconds and Task 1 profiles. Guard all matching events before truncating display context. Preserve forecast/previous as attributed strings; mark actuals unavailable rather than manufacturing values.
- [ ] Run both new modules' tests; require all pass. Commit scoped domain code/tests locally.

### Task 3: HTTP refresh, durable cache and lifecycle

**Files:** create `ctb/market/calendar_feed.py`, `tests/test_calendar_feed.py`; modify `ctb/engine.py`.

**Interfaces:**
- `CalendarFeed(calendar: EconomicCalendar, session: aiohttp.ClientSession, cache_path: Path, on_change: Callable)`.
- `await feed.refresh(*, now: float | None = None) -> bool`: true only when a validated new snapshot is accepted, false for an error or refresh not yet due.
- `feed.load_cache(*, now: float) -> bool`, `await feed.loop() -> None`, `feed.stop() -> None`.
- Cache path is `s.db_path.with_suffix(".calendar.json")`, never a global test/user shared path. Source URL is fixed to the verified JSON export, not editable through HTTP.
- `Engine.calendar_risk(symbol: str) -> dict` uses current time and broker metadata with Task 2 evaluator; `Engine.calendar_status() -> dict` exposes aggregate status.

- [ ] Write offline tests using local aiohttp responses for valid data, denial HTML with status 200, malformed JSON, empty/oversized (>1 MiB) body, HTTP failures/timeouts and 429 with seconds/date Retry-After. Assert 15-second request deadline and >=3600 seconds between attempts (longer Retry-After wins).
- [ ] Test cache load/restart retains original fetched_at; failed refresh never rejuvenates it; corrupted/future/wrong-week snapshots remain unavailable; disk-write failure is reported separately and cannot silently claim restart durability.
- [ ] Test a completed refresh atomically replaces the snapshot, rejected input leaves it intact, and stopping cancels/ends the loop without affecting broker tasks.
- [ ] Run `.venv/bin/python -m pytest -q tests/test_calendar_feed.py`; confirm meaningful failures.
- [ ] Implement bounded HTTP, atomic cache writes and hourly retry/backoff. Wire a separate engine task and cancellation into existing lifecycle. Cache loading may run at startup; source HTTP never blocks broker polling/reconciliation.
- [ ] Emit deduplicated calendar source-health and per-symbol risk transitions, not a success event every request. Use existing DB/emit event path. Keep last source error visible while a valid cache is used.
- [ ] Run Task 1-3 tests; commit transport/lifecycle scope locally after verification.

### Task 4: Non-bypassable policy and last-moment execution guard

**Files:** modify `ctb/features.py`, `ctb/engine.py`, `ctb/policy.py`, `ctb/broker/mt5_executor.py`; create `tests/test_calendar_guard.py`; update isolated fixtures in `tests/test_mt5_executor.py` and any tests constructing executors.

**Interfaces:**
- Add optional `calendar_risk: dict | None = None` keyword to `build_state`; all engine callers (preview and decisions) pass the current evaluator output.
- Model field `economic_calendar` contains source/freshness/relevant scheduled events, explicitly unknown actuals. Decision metadata gets `calendar_risk` and `context_version="instrument-news-calendar-v1"`.
- Executor `entry_guard: Callable[[str], dict] | None` defaults to None. Engine wires `self.calendar_risk` before executor start.
- Executor `_entry_guard_reason(symbol: str) -> str | None`: return None only for a valid risk dictionary with `blocked is False`; missing/raising/invalid evaluator returns an explicit unavailable reason.

- [ ] Write strict/Explore policy tests asserting blocked calendar appears in `gate_kinds["hard"]` and action stays flat even with strongly favorable model answers. A current healthy unrelated calendar adds no gate.
- [ ] Write executor tests with deterministic guard: blocked/missing/raising/malformed evaluator causes no `opening` row and no broker submission. An explicitly clear fake guard allows existing executor tests to exercise their original safety rules.
- [ ] Add asynchronous race tests: time enters a pause during model response, during waiting for `_entry_lock`, or during `size_order`; all reject before submission intent. Repeat with cache expiring during sizing.
- [ ] Add exit tests opening an isolated fake position with clear guard, then making calendar unavailable; close/time-stop/reconciliation still work, native protection remains, and calendar transitions never change `trading_enabled`.
- [ ] Run the new tests and confirm failures before implementation.
- [ ] Add the hard gate, refresh risk after model awaits, and record metadata truthfully. Check guard synchronously inside entry lock before sizing and again after the last quote/sizing await, immediately before intent persistence; no await between final control checks and intent.
- [ ] Strip economic event text from mirrored states and mirror-base probes, as with headlines; do not claim the current mirror leg is a with/without-news experiment. Retain execution risk outside model transformations.
- [ ] Run `.venv/bin/python -m pytest -q tests/test_calendar_guard.py tests/test_mt5_executor.py tests/test_mt5_market.py tests/test_core.py`; require pass. Commit scoped changes locally.

### Task 5: API observability and isolated end-to-end proof

**Files:** modify `ctb/server.py`, `tests/test_mt5_e2e.py`; create `tests/test_calendar_api.py`; modify relevant engine/API test fixtures to seed isolated calendar data rather than contact the public source.

**Interfaces:**
- `/api/overview`: additive `data.economic_calendar` from engine status.
- `/api/market/{symbol}`: additive `economic_calendar` risk for that symbol plus Task 1 filtered news.
- New GET `/api/calendar`: `{status, symbols: {symbol: risk}}` for the selected watchlist, read-only.
- `calendar_status`, `calendar_risk` and `calendar_entry_blocked` Log events report health/block/recovery; messages must not imply Auto-trade was switched off.

- [ ] Write tests proving API/model metadata parity, unknown vs healthy/no-event distinction, correct source/fetch/coverage/reason, no fabricated actuals, and stale cached risk re-aged at response time.
- [ ] Extend fake-MCP E2E with installed valid weekly fixture and disabled public context/calendar loops. Verify manual analysis remains order-free, automatic blocked signals record risk without a trade, then time/source recovery permits an isolated automatic protected order. Verify source outage does not prevent its normal close.
- [ ] Test deduplicated transitions: repeated same block emits once; recovery then new block emits again; one symbol's risk never mutates another's state.
- [ ] Run `.venv/bin/python -m pytest -q tests/test_calendar_api.py tests/test_mt5_e2e.py`; confirm failures, implement read-only views/events, rerun to pass. No mutation endpoint for calendar bypass.
- [ ] Run full `.venv/bin/python -m pytest -q tests`, `npm test` in `web-next` and `desktop`, and `git diff --check`. Independently review safety/source boundaries, fix findings with regressions and rerun.
- [ ] Commit integrated API/tests locally after review.

### Task 6: Demo deployment and truthful verification

**Files:** modify `README.md`; create `docs/superpowers/2026-11-27-instrument-news-calendar-verification.md`. Runtime evidence under ignored `data/news-calendar-20261127/`.

- [ ] Document approved behavior and limits: crypto-focused RSS, current-week best-effort schedule, approximate source times, no actual results/unscheduled-event guarantee, two-hour-cache entry-only outage block.
- [ ] Verify live connected account still OANDA TMS demo. Snapshot complete settings, process identity, tracked/native positions and SL/TP/deadlines without credentials. Do not restart with imminent exits or unresolved writes.
- [ ] Read real source once, report true date coverage/fetch health, and validate all selected-symbol mappings. Do not inject fake announcements into the running strategy.
- [ ] Deploy backend, preserve Auto-trade setting and every other existing setting, verify native protections and normal close/reconciliation machinery. Calendar risk may block new entries but never disables the setting itself.
- [ ] Browser read-only verification: Log source status and existing decision gate reasons are visible; existing screens load; no mutation requests or JavaScript errors. Record limitations if no natural live pause occurs.
- [ ] Verify actual model inputs on the next natural cycle if one occurs; do not force paid requests merely to obtain evidence. Report unobserved cases honestly, backed by offline race tests.
- [ ] Update this plan's checkboxes and verification record with exact counts/status; final diff/whitespace/status check, scoped local commit, no push/merge.

## Plan Self-Review

All spec sections map to tasks: routing (1), clock/coverage/risk (2), failure/cache
(3), policy/order-boundary/exit isolation (4), observable consistency (5), and
preservation/evidence/limitations (6). Every Review Focus condition has explicit
tests above. No schema migration, new UI layout, model budget or unrelated
strategy change is required. All six tasks completed; the Execution Progress
section records the outcomes of the original step checklists above.
