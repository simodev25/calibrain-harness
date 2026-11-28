# MT5 Position Supervisor V1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Independently review open bot-owned demo positions and surface auditable, never-executed hold, SL/TP adjustment or full-close recommendations.

**Architecture:** A background Python worker receives immutable snapshots of cached MT5 state, calls a model with no tools, validates the answer against current state, and writes a separate SQLite journal. A dedicated dashboard panel manages the supervisor and reads its journal; a separate local replay estimates how recommendations would have compared to baseline exits.

**Tech Stack:** Python 3.12, aiohttp, SQLite, existing MT5 MCP read caches, OpenRouter structured outputs, Next.js/React, pytest, node:test, Playwright.

**Spec:** [`docs/superpowers/specs/2026-12-01-position-supervisor-design.md`](../specs/2026-12-01-position-supervisor-design.md)

## Global Constraints

- In V1 there is **no MT5 write path**, no execute button, no new broker tool and no change to Auto-trade, native SL/TP, Stop all, deadlines or Jev's entry logic.
- Disabled by default; enabling only permits observation. Use confirmed bot-owned demo positions, not manual positions, pending orders or history replay.
- Only OpenRouter, server-side key, separate model allowlist, no arbitrary URLs/IDs, no silent fallback; Jev stays on its existing System One path.
- Only keep, abstain, move SL and/or TP, and full-close recommendations. Never remove protections, widen SL, resize, reverse or extend the original deadline. TP extension needs new evidence.
- Use data known at decision time; no raw logs, credentials, raw account IDs or order tickets sent to OpenRouter. Treat normalized headlines as data, not instructions.
- Non-blocking background operation with bounded input, concurrency, cadence, budgets and retention. No added broker polling.
- Prove behavior first offline, without a paid call or live MT5 operation. Any real-model benchmark or activation requires explicit configuration and activation. Local commits only.

## File Map

| Boundary | New files | Existing files |
| --- | --- | --- |
| Decision rules and input | `ctb/supervisor/{__init__,contract,context}.py` | None |
| Supervisor worker and observations | `ctb/supervisor/{worker,journal}.py` | `ctb/engine.py`, `ctb/db.py` |
| Provider and settings/API | `ctb/supervisor/provider.py`, `scripts/supervisor_benchmark.py` | `ctb/engine.py`, `ctb/server.py`, `ctb/config.py` |
| Read-only UI | `web-next/components/PositionSupervisor.tsx`, `web-next/lib/position-supervisor.ts` | `web-next/components/Views.tsx`, `web-next/app/globals.css` if needed |
| Offline analysis | `ctb/supervisor/replay.py`, `scripts/supervisor_replay.py` | None |
| Verification | Focused tests listed below, `docs/superpowers/2026-12-01-position-supervisor-verification.md` | This plan |

## Review Focus

1. A slow answer after account/position/model changes or Stop all is never published as current.
2. Position modification is never reachable, including from a malformed or adversarial provider answer.
3. Price rounding, wrong quote side and repeated TP extensions cannot turn a recommendation into a riskier or invalid one.
4. A restarted worker respects the observation budget and does not starve Jev or spend on observed closures.
5. Replay does not retroactively apply slow suggestions before they were available, or count missed intervals as gains.

---

### Task 1: Snapshot and recommendation contracts

**Files:** `ctb/supervisor/{__init__,contract,context}.py`, `tests/test_supervisor_contract.py`, `tests/test_supervisor_context.py`.

**Produces:**

- `PositionSnapshot`: frozen dataclass, containing local `market_id`, `trade_id`, `ticket`, `symbol`, `side`, `qty`, `opened_ts`, `deadline_ts`, `entry`, `sl`, `tp`, `bid`, `ask`, `quote_ts`, `tick_size`, `point`, `stops_level`, `freeze_level`, `upnl`, `currency`, optional `risk_amount`. Times are UTC seconds. `snapshot.fingerprint()` compares identity, size, SL, TP and expiry, not live quotes/P&L.
- `EvidenceItem(id, kind, at, fields)` and `Dossier(version, captured_at, snapshot, evidence, missing)`. `build_dossier(snapshot, *, now, decision, bars, events, headlines, calendar) -> Dossier` and `Dossier.model_payload() -> dict`. Inputs are plain data, not engine/client references.
- `parse_proposal(raw: object) -> Proposal` rejects invalid input with `ValueError`. `validate_proposal(p: Proposal, dossier: Dossier, live: PositionSnapshot, *, now: float, previously_used_extension_ids: frozenset[str]) -> Verdict`. `Verdict(status, reason, proposal)` keeps normalized proposals only when valid. `valid_until = min(captured_at + 120, deadline_ts)`, computed locally, not by the provider.

- [ ] Write parameterized contract tests. `test_adjustment_respects_quote_side_and_tick_grid`: long uses Bid, short uses Ask; normalize conservatively (SL rounds toward less risk, TP toward nearer exit), then recheck reference side and `max(stops_level, freeze_level) * point`. Long `SL 104 → 105` at Bid `110` is valid with a distance of `2`; long `SL 104 → 103` is rejected. Add mirrored short and rounding-to-invalid fixtures. `test_extension_requires_new_unused_evidence` rejects unknown IDs, evidence at/before entry, and reuse of a previously accepted extension ID. `test_parser_rejects_order_arguments` rejects extra fields (size, ticket, tool calls), booleans as numbers, `NaN`, excessive text, `adjust` without a changed level, and any non-adjust action carrying levels. `test_deadline_change_cannot_keep_reply_current` checks fingerprint mismatch and expiry.
- [ ] Write `test_model_payload_minimizes_and_time_bounds_context`: future bars/events/headlines and pre-entry news are omitted, missing portions are marked, allowlisted numbers survive, and secrets, broker ticket, raw IDs, unselected events and manual-position data do not. No foreign decision context may pass the local market/trade linkage.
- [ ] Run `.venv/bin/python -m pytest -q tests/test_supervisor_contract.py tests/test_supervisor_context.py`. Expected: new contracts not yet importable.
- [ ] Implement the contracts. Provider JSON has exactly `action` (`hold|adjust|close|abstain`), `sl` and `tp` (positive finite numbers or `null`, meaning unchanged), `reason` (1–400 chars), and `evidence_ids` (≤5 unique local evidence references). Do not interpret prose as an action. Require non-missing protection/metadata for an adjustment; neither a crossed stop nor a proposed unchanged bracket becomes a fallback close. Limit context to 20 recent completed bars, 10 relevant events and 5 headlines; use normalized fields, 160-character headline titles and 16 KiB maximum serialized payload. Store originals and validated levels locally; do not provide a false P&L projection if a trustworthy conversion is missing.
- [ ] Re-run targeted pytest. Expected: all pass. Commit listed files: `feat: add read-only position supervisor contracts`.

### Task 2: Isolated scheduling, budget and journal

**Files:** `ctb/supervisor/{worker,journal}.py`, `ctb/engine.py`, `ctb/db.py`, `tests/test_supervisor_worker.py`.

**Consumes:** Task 1 contract.
**Produces:**

- `SupervisorConfig(enabled: bool = False, model_id: str | None = None)` and `ModelReply(payload, attempts, latency_ms, cost_usd)` in `worker.py`. `ModelClient.analyze(model_id: str, payload: dict) -> ModelReply` is async. `PositionSupervisor(*, journal, snapshots, dossier, client, entry_busy, observation_quotes, clock)` receives functions for cached snapshots, dossier construction and quote evidence and has `configure(config)`, `async run()`, `async step()` (one deterministic wake), `async stop()`, `view() -> dict`. `client=None` means unavailable and makes no claim; Task 3 wires the real client.
- `SupervisorJournal(db)`: `claim(market_id, model_id, trade_id, captured_at, context_version) -> int | None`; `finish(id, outcome) -> None`; `history(market_id, trade_id, *, limit=25, before_id=None) -> list[dict]`; `used_since(ts) -> int`; `append_quotes(samples: list[dict], *, now: float) -> None`; `quote_path(market_id, trade_id) -> list[dict]`. `claim` enforces and persists the logical admission atomically. Finished rows include `captured_at`, `finished_at`, `expires_at`, `position_before`, `proposal`, `status`, `reason`, `model_id`, `attempts`, `latency_ms`, `cost_usd`; local quote samples are separate. Do not insert into Jev `decisions`.

- [ ] Write `test_slow_result_invalidated` for close-in-flight, stopped/disabled, reconnect to a different account, stale synchronization/quotes, changed SL/TP, changed size or original deadline, on/off/on of the same model, and switching model. Only `hold|adjust|close|abstain` with a matching generation can be recorded as accepted. Assert a stale formerly accepted row is no longer current at read time. Write `test_worker_reads_confirmed_owned_demo_only` including opening intents, pending closes and mismatched tickets; assert duplicates do not start a second call, and absent account/caches produce no request. Write `test_delayed_model_does_not_delay_entry_or_reconciliation`: hold the fake model pending while the real engine/fake executor continues its existing work; fail any broker call made by the supervisor. Write budget/retention fixtures including six admissions in a rolling hour across worker restart, a seventh refused, no network during busy Jev or off state, and occupied worker slots revisited fairly.
- [ ] Run `.venv/bin/python -m pytest -q tests/test_supervisor_worker.py`. Expected: worker/journal or new behavior missing.
- [ ] Implement the separate journal and Engine wiring. Join existing cached positions and tracked rows by account/ticket, require verified demo identity, connected feed and sync age ≤30s, reject pending closes and stale quotes (`quote_display`). No new MCP RPC or references to broker mutation methods in the worker. Start a supervised background task after initial reconciliation; scan cached state every 5s and dispatch new positions promptly or existing positions every 300s, oldest-due first, concurrency 1 and timeout 75s. Re-check scope and readiness after await and on status reads; generation includes supervisor configuration and invalidates on account change, disable and stop. Never replace an expired result with an older result. The existing kill flag and executor halt/reconciliation states suppress scheduling/current proposals; ordinary Auto-trade OFF is not itself a halt. Use `Engine.stop()` cleanup to cancel and await worker tasks before session teardown.
- [ ] Implement a separate, persisted rolling-hour allowance of **six logical supervisor analyses globally** (including failed/unfinished claims), with Jev's existing allowance reserved in full. Their combined admission ceiling is the configured Jev cap plus these six, not a promise about retries or billed spend. Pick a free supervisor slot only when the existing entry work is idle; do not change the Jev rate limiter, semaphore, retries or HTTP client. Journal starts before provider access; abandoned rows from restart count toward the cap but cannot be displayed as active. Record usage only when reported, and do not infer the cost of failed requests.
- [ ] Save cached quote evidence at most once per 5s per watched position, only if fresh and changed, from monitoring start through the original deadline even if the actual trade closes first. Include local observation time and broker quote time; stop and mark gaps when unavailable, on account change or when disabled. Batch the bounded writes off the market polling path; retain at most 7 days and 200,000 quote rows and at most 30 days and 5,000 analysis rows. Protect the last hour of start records from pruning. No extra history fetch solely for replay.
- [ ] Re-run targeted tests plus `.venv/bin/python -m pytest -q tests/test_mt5_e2e.py tests/test_mt5_executor.py`. Expected: all pass with broker/entry behavior unchanged. Commit: `feat: schedule and journal shadow-only position reviews`.

### Task 3: OpenRouter adapter, finite catalogue and settings API

**Files:** `ctb/supervisor/provider.py`, `ctb/engine.py`, `ctb/config.py`, `ctb/server.py`, `scripts/supervisor_benchmark.py`, `tests/test_supervisor_provider.py`, `tests/test_supervisor_routes.py`, `tests/fixtures/supervisor/` (synthetic evaluation cases).

**Consumes:** `ModelClient`, `ModelReply`, `SupervisorConfig`, `PositionSupervisor.configure/view`, `SupervisorJournal.history`.
**Produces:** `OpenRouterSupervisorClient(session, key_getter, *, catalogue)` implementing `ModelClient`; `SupervisorModel(id, label)` and `SUPERVISOR_MODELS: tuple[SupervisorModel, ...]` (explicit shipped allowlist). Routes:

| Route | Contract |
| --- | --- |
| `GET /api/supervisor` | `{enabled, model_id, configured, models:[{id,label}], mode:"observation", analyses_last_hour, hourly_limit, positions:[{trade_id,ticket,symbol,currency,upnl,latest}]}`. `latest` is `null` or the journal's public row (Task 2) with `current:bool`; never serialize raw provider responses. |
| `POST /api/supervisor/settings` | Exact full body `{enabled:bool,model_id:string\|null}`; returns the updated view. Invalid type or model → `400`; enabling without configured allowlisted model/key → `409`. No call to provider or broker. |
| `GET /api/supervisor/history?trade_id=N&before_id=M` | `{items,next_before_id}`; `before_id` optional, limit 25; only current verified market and owned trade history; unknown/foreign → `404`; invalid ids → `400`. |

- [ ] Write `test_provider_uses_only_approved_model_with_strict_schema`: fake HTTP validates fixed URL, auth position, exact model ID, strict JSON schema, `provider.require_parameters=true`, no tools, no redirects, no fallback, and no auth/token in a browser or response. Test timeout, refusal, 429/5xx, oversized/malformed output and usage fields. Write `test_supervisor_settings_isolated_and_persisted` for validation, write failure leaving settings unchanged, restart reload, and absence of changes to Jev and Auto-trade. `test_history_is_paged_and_market_scoped` includes an account transition and unknown or foreign IDs. `test_cached_status_failed_is_not_a_current_recommendation` verifies that malformed and expired responses are not presented as actionable.
- [ ] Run `.venv/bin/python -m pytest -q tests/test_supervisor_provider.py tests/test_supervisor_routes.py`. Expected: adapter/routes missing.
- [ ] Implement a single explicit `/api/v1/chat/completions` request per claim, fixed OpenRouter HTTPS host, server-side existing key, schema from Task 1, 1,500 max completion tokens, bounded response read, no automatic retries V1. Wire it into Engine after its aiohttp session is initialized, before starting the supervisor. Treat upstream error strings as untrusted and expose stable reason codes. Persist only dedicated config keys using existing environment persistence (`CTB_SUPERVISOR_ENABLED`, `CTB_SUPERVISOR_MODEL`), with `false`/`null` defaults and rejection/disabled state for removed models. Use the real app with injected fake catalogue and HTTP boundary in tests, not a selectable production fake ID.
- [ ] Prepare a benchmark with at least 12 synthetic dossiers (long/short, continue/exit, missing sources, tempting but invalid changes), score validity, use of evidence and usefulness against a fixed rubric, and record response validity, median latency and observed charge. Candidate IDs verified in the public catalogue for support of reasoning and structured outputs: `deepseek/deepseek-v4.1-flash`, `openai/gpt-5.4-mini`, `anthropic/claude-sonnet-4.6`. These are candidates, not verified selections. Run the harness with fake HTTP first; a real shortlist check is an explicit opt-in step with a capped number of requests using synthetic data only. Only add candidates that meet the schema/guardrail checks and have documented comparison results. If paid benchmarking is not authorized, keep the real catalogue empty, report the limitation, and deliver the runnable offline milestone without presenting real supervision as available.
- [ ] Re-run targeted tests. Expected: all pass. Commit: `feat: add isolated OpenRouter supervisor settings and API`.

### Task 4: Supervisor panel in Trades

**Files:** `web-next/components/PositionSupervisor.tsx`, `web-next/lib/position-supervisor.ts`, `web-next/components/Views.tsx`, `web-next/app/globals.css` if needed, `web-next/tests/position-supervisor.cjs`.

**Consumes:** Task 3 routes exactly as documented. **Produces:** `PositionSupervisorPanel({marketId}: {marketId:string | null})`, mounted in live Trades only, and typed DTOs/API helpers in `lib/position-supervisor.ts`.

- [ ] Write `test("supervisor selection is local and separate from Jev", ...)` around the actual request helper and render: settings body only touches supervisor, no model call on selection, enable is unavailable without key/catalogue, observation warning/possible model charges visible, and no trading action controls. `test("late history cannot leak after account or position changes", ...)` uses delayed API responses and the existing `createRequestGate`. `test("recommendation status separates abstain, expired and error", ...)` renders levels as prices, current P&L in account currency and unknown projections as unavailable.
- [ ] Run `npm --prefix web-next test`. Expected: new module/render checks fail.
- [ ] Implement existing UI conventions: read installed Next client-component guidance first, use English labels consistent with Trades (`Position supervisor`, `Observation — not executed`, `Supervisor model`, `History`), show a read-only recommendation line per position with reasons and old/new SL/TP. Save via explicit supervisor settings action, poll status at 5s while mounted, load history on demand, invalidate old requests on unmount/account change and show explicit offline/error/empty states. No application link from a recommendation to close or modify.
- [ ] Run `npm --prefix web-next test` and `cd web-next && npx tsc --noEmit`. Expected: all pass. Commit: `feat: display shadow position recommendations in Trades`.

### Task 5: Offline replay and verification

**Files:** `ctb/supervisor/replay.py`, `scripts/supervisor_replay.py`, `tests/test_supervisor_replay.py`, `docs/superpowers/2026-12-01-position-supervisor-verification.md`.

**Consumes:** Task 2 analysis rows and quote paths. **Produces:** `compare_trade(original, analyses, quotes, *, fees, max_gap_s: float = 10) -> ReplayResult`. `ReplayResult` includes `baseline`, `shadow`, `status`, `reason`, `giveback`, `early_exit`, `tp_extensions` and latency metadata; numeric P&L is nullable when unobservable. CLI: `.venv/bin/python scripts/supervisor_replay.py --db PATH --market-id ID --from UTC --to UTC`, opens DB read-only and emits JSON aggregate counts, costs/coverage and comparison metrics. No requests to MT5 or OpenRouter.

- [ ] Write `test_shadow_does_not_use_result_before_it_arrives`: at time 11 an original stop is touched, proposal finishing at 12 cannot undo it. `test_counterfactual_quote_path_after_actual_close` follows both policies to original deadline or applied exit; use same original fill, correct executable quote side, and include known costs. `test_sparse_ambiguous_missing_cost_or_fx_is_not_promoted_to_gain` covers missing/unsafe gaps, simultaneous timing collisions and no FX, plus coverage accounting. `test_replay_preserves_shadow_stop_monotonicity` includes a later proposal based on a different actual bracket; it cannot widen simulated SL or implicitly revert TP.
- [ ] Run `.venv/bin/python -m pytest -q tests/test_supervisor_replay.py`. Expected: replay module missing.
- [ ] Implement the event-ordered replay. An accepted fresh proposal is eligible only after its `finished_at` and before expiry, then revalidate it against shadow protections and latest eligible quote before applying; unknown ordering is indeterminate. Compare against unchanged original SL/TP and original deadline on identical fills and quote path; use Bid for long exits and Ask for short. Sampled quotes estimate outcomes, never certify actual broker fills. Keep tune and evaluation date windows disjoint in the verification record. Replay runs independently, not inside the application scheduler.
- [ ] Re-run the full offline suite: `.venv/bin/python -m pytest -q tests`, `npm --prefix web-next test`, `npm --prefix desktop test`, `npm --prefix web-next run build`. Expected: green suites, static export successful. Use isolated fake-MCP/HTTP browser fixtures on desktop/mobile to change model, enable, check journal/history, simulate a stale response, and prove no broker write. Genuine provider testing is only the conditional opt-in from Task 3; no live deployment or deliberate order is part of this plan.
- [ ] Record actual tests, selected models or pending benchmark, measured coverage and limitations; obtain the independent review required by the execution skill. Check `git diff --check`, commit scoped verification and leave branch local: `test: verify position supervisor observation and offline replay`.

## Self-review

- **Coverage:** position identity, bounded evidence and safe action contract (1–2); runnable offline observation and paid-call admission (2–3); finite model selection and journal UI (3–4); retrospective limits and isolation proof (5). Future broker execution is expressly excluded.
- **Cross-task contracts:** Tasks 2 and 5 share epoch seconds, persisted local quote time and the journal schema; Task 3 owns settings/DTOs consumed by Task 4. Model output never supplies account, trade or action authority.
- **Open milestone, not a placeholder:** shipped IDs depend on documented benchmark results; fixtures test the full selection flow without enabling an unbenchmarked real model. The user selected `deepseek/deepseek-v4.1-flash` as the future default, subject to qualification; it replaces DeepSeek V3.2 in the three-candidate benchmark.
