# Trade Entry Sound Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans for native implementation and one final independent review.

**Goal:** Play a user-enabled beep once for each newly confirmed bot entry, never for a signal or historical position.
**Architecture:** Add a structured confirmed `trade` event at the MT5 executor boundary. A client-only notification gate/audio manager consumes it, and a small header component handles activation/mute/Test.
**Tech Stack:** Existing Python/SQLite/aiohttp, Next/React/TypeScript, Web Audio, node:test, pytest, Playwright.
**Spec:** `docs/superpowers/specs/2026-11-28-trade-entry-sound-design.md`

## Global Constraints

- No deliberate live trades, model calls, new dependencies or trading-policy changes.
- Notify only after owned broker position confirmation is persisted; no repeat sync/history alerts.
- A notification/audio failure must not alter order outcome, Auto-trade, reconciliation or live socket handling.
- Initial user gesture is mandatory; display locked/unsupported state honestly.
- Muted/locked events are discarded, not replayed on activation.
- Bounded per-tab account/ticket deduplication persists across reload; no cross-window or closed-app guarantee.
- Preserve current demo settings/Auto-trade/native SL/TP through any required rollout.
- Read installed Next client-component guidance before code changes; local commits only.

## Review Focus

- A broker fill is confirmed but later sync fails: notification must not change execution certainty.
- Live uncertain-entry recovery notifies once, but restart recovery/old open rows stay silent.
- Duplicate, malformed, wrong-account, stale or future events never produce extra sound.
- Browser/storage/autoplay/audio errors and enable/mute races never break trading UI or cause delayed playback.
- Reload/reconnect does not replay entries; Sound/Test cannot issue a trading request.

### Task 1: Broker-confirmed entry events

**Files:** modify `ctb/broker/mt5_executor.py`; create `tests/test_mt5_entry_notifications.py`; extend `tests/test_mt5_e2e.py` only where needed.

**Interface:** existing emitter `emit("trade", payload)` with
`{action:"opened", id:int, market_id:str, broker_ticket:int, symbol:str, side:str, opened_ts:float, confirmed_ts:float}`.
Record executor session start. A private best-effort notifier is called after
the normal opening→open update and on live recovered opening→open transitions;
it is never awaited or allowed to propagate an exception into order handling.

- [x] Add failing fake-executor tests: one structured event after a successful protected entry, none for refusal/unconfirmed write, no repeat after sync, one live recovered confirmation, silence for restart history/manual positions. Simulate throwing emit callback and prove the order stays confirmed without notification-induced halt.
- [x] Run `.venv/bin/python -m pytest -q tests/test_mt5_entry_notifications.py`; expect missing-event failures.
- [x] Implement minimal session-scoped transition notification, preserving all existing writes/guards/account checks.
- [x] Run new tests, existing executor/E2E tests and full Python suite. Commit only scoped backend/tests/design/plan files locally.

### Task 2: Client sound gate and controls

**Files:** create `web-next/lib/trade-sound.ts`, `web-next/components/TradeSoundControl.tsx`, `web-next/tests/trade-sound.cjs`; modify `web-next/lib/data.ts` and `web-next/components/TopBar.tsx`.

**Interfaces:**
- `createTradeEntryGate(startedAt:number, seen?:readonly string[])`: produces `accept(event:unknown, marketId:string|null, now:number):boolean` and bounded `seenKeys():string[]` for production sessionStorage persistence.
- `handleTradeEntry(event:unknown, marketId:string|null):void`: never throws; validates/deduplicates events even while muted, plays only when audio is ready.
- Sound manager exports activation, mute, Test and stable status subscription/snapshot for the client control; no React dependency in the pure gate.
- `TradeSoundControl`: client component with user-gesture activation, honest disabled/locked/error state and an explicit Test action, using current header styling.

- [x] Write failing node tests for event validation/account identity, duplicate ticket/reconnect, stale/future events, bounded persisted keys and fresh events after account changes. Use a fake audio boundary for oscillator start/stop, mute/locked discard, storage failures, resume rejection and activation cancellation.
- [x] Run `node --test tests/trade-sound.cjs` in `web-next`; confirm expected missing behavior.
- [x] Implement Web Audio tone with a quiet gain envelope and ~180 ms duration. Persist only local preference/bounded seen keys; no network or audio initialization during SSR. Wire handler into the existing `trade` socket branch and add the header controls.
- [x] Verify actual socket-handler integration with simulated WebSocket messages, plus no sound from account/history/decision/error events. Run full frontend tests, TypeScript, full Python and desktop tests; commit scoped client changes locally.

### Task 3: Build, independent review and demo verification

**Files:** verification record `docs/superpowers/2026-11-28-trade-entry-sound-verification.md`; ignored evidence under `data/trade-entry-sound-20261128/`.

- [x] Run production frontend build and offline real-engine/fake-MCP event proof; no real order.
- [x] Independent whole-change review against the approved spec; fix Important/Critical findings with RED/GREEN regressions and rerun full suites.
- [x] Browser fixture: activate/test/mute controls through real clicks, inject live confirmed/repeated/refused/stale/wrong-account messages, verify one scheduled tone and no history/reconnect/reload replay. Exercise denied audio/storage cases without mutating the live account.
- [x] Verify actual demo identity, snapshot current public/editable settings/native positions and reconcile status; safely deploy the backend event/frontend and preserve the actual Auto-trade setting. Do not force a live fill to prove sound.
- [x] Read-only browser desktop/mobile checks, zero unintended mutation requests or JS errors; document that mechanical audio proof is not human confirmation of speaker loudness.
- [x] Record exact evidence, mark progress, final diff/whitespace checks and local commits; no push/merge.

## Self-review

Task 1 owns truthful confirmation and non-interference with execution; Task 2
owns sound preference, event gating and live client integration; Task 3 owns
offline/browser proof and preservation during rollout. All Review Focus paths
have tests above. No database migration, OS notification or audio asset is needed.
Completed with 69 frontend / 428 Python / 1 desktop tests, TypeScript, static build,
real-engine/fake-MCP WebSocket proof and desktop/mobile browser checks.
Independent review findings fixed with RED/GREEN regressions; no deferred minors.
Persistent backend PID65416, actual Auto-trade ON/settings/native protections preserved.
See `docs/superpowers/2026-11-28-trade-entry-sound-verification.md`.
