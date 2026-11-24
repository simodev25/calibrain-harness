# OpenRouter Only Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make OpenRouter the only model provider, with selectable Jev versions and no direct TypeSafe or Kairos requests.

**Architecture:** Reuse the existing System One HTTP client against OpenRouter's compatible endpoint. Separate the fixed provider (`openrouter`) from the selected model ID, and carry both through settings, persistence, calibration, evaluation and the UI. Preserve historical data and internal compatibility names where renaming is unnecessary.

**Tech Stack:** Python 3.12, aiohttp, SQLite, pytest, Next.js 16, React, TypeScript.

**Spec:** `docs/superpowers/specs/2026-11-24-openrouter-only-design.md`

## Global Constraints

- Only model endpoint: `https://openrouter.ai/api/v1/systemone`.
- Only model credential: `OPENROUTER_API_KEY`; old model credentials are neither reused nor deleted.
- Supported models: `typesafe/jev-1.14` (default), `typesafe/jev-1.13`.
- Do not select `typesafe/jev-router`, a moving latest alias, or chat models.
- Preserve questions, probability validation, budgets, Bybit configuration and execution safeguards.
- Model changes require no open/opening bot trade, start a new run and isolate calibration/evaluation.
- No Kairos news_return calls; public news collection remains enabled.
- No new dependencies. No paid live API test without a supplied key.
- Keep historical rows, runs and secrets; never reset the database or overwrite user configuration.

## Review Focus

- Legacy environment variables, ensemble settings and explicit client overrides must not enable a direct model request.
- Model switching during an in-flight decision must not misattribute its answers or reuse validation from the previous model.
- Restarting with an old run or changing model through configuration must start a correctly identified run.
- Old database rows without model IDs must remain readable and must not contaminate new model-specific calibration.
- Missing keys, HTTP auth/budget failures and malformed responses must remain visible errors, never synthetic predictions.

## Workspace and baseline

- [x] Create branch `feat/openrouter-only` before implementation.
- [x] Run `.venv/bin/python -m pytest -q tests`: 71 passed.
- [x] Before execution, confirm isolation with the git-worktrees skill; preserve this branch and the approved documents. Execution stays in the user's requested checkout/feature branch.

## Execution status

- [x] Task 1 implemented and committed (`ff2677b`); 85 Python tests passed.
- [x] Task 2 implemented and committed (`dce961e`); 99 Python tests passed.
- [x] Task 3 implemented and committed (`6fd8301`); 104 Python tests and 2 UI tests passed; TypeScript/build passed.
- [x] Task 4 implemented and committed (`418a58e`); 112 Python tests, 3 UI tests and 1 desktop test passed; TypeScript/build passed.
- [x] Updated source server verified at `http://127.0.0.1:8800`: OpenRouter/Jev 1.14, trading off, no model key.
- [x] Independent whole-branch review and any required regression fixes. Three important findings fixed with RED→GREEN tests; one minor filtered mirror-probe count issue deferred.
- [x] Final fresh verification and branch handoff: 124 Python tests, 6 UI tests and 1 desktop test pass; TypeScript/static build and local API/UI checks pass. Branch remains local, not merged or pushed.

The task steps below are the original approved execution briefs; this status section records their completion.

### Review outcome

Independent offline review reproduced legacy-position startup failure, late-response model attribution,
and malformed connectivity responses. Added management-only recovery, identity/request gates and typed
connectivity validation. After the fix pass: 124 Python tests and 6 UI tests pass.
One minor remains: non-paired mirror probes are undercounted in filtered consistency metrics when
symmetrization is disabled. No effect on order execution.
No live model authentication, billing or Bybit trading test was performed.

### Task 1: OpenRouter-only configuration and transport

**Files:** Modify `ctb/models.py`, `ctb/config.py`, `ctb/kairos/client.py`; create `tests/test_openrouter.py`.

**Interfaces:**
- `MODELS: dict[str, ModelSpec]` keyed by the two complete OpenRouter model IDs.
- `get(model_id: str) -> ModelSpec` rejects unsupported IDs; each spec has `provider="openrouter"`, the fixed OpenRouter base URL and `key_env="OPENROUTER_API_KEY"`.
- `Settings.model_provider` is always `openrouter`; `Settings.model_id` comes from `CTB_OPENROUTER_MODEL`, default `typesafe/jev-1.14`; `Settings.model_spec` resolves that model.
- Retain internal `kairos_*` budget/timeout attributes where needed for compatibility, but expose neutral labels. Old keys and URL settings cannot change the destination.
- `SystemOneClient.ask(...) -> KairosResult` preserves the current contract and includes OpenRouter `id`, `provider`, model and `usage.cost` metadata.

- [ ] Write `test_openrouter_registry_and_key`: assert exactly the two supported IDs, default model, provider, endpoint, OpenRouter-only credential lookup, and `get("typesafe/jev-router")` raises `ValueError`.
- [ ] Write `test_legacy_settings_cannot_enable_direct_calls`: use subprocesses for import-time settings; set old provider, URLs, keys and ensemble values; assert effective endpoint/provider never use those values and no old secret becomes the OpenRouter key.
- [ ] Write fake-session HTTP tests for the exact URL, Bearer header, unchanged questions/state, cost metadata, missing key, 401/402/429, retry bounds, malformed JSON and missing `answers`. Use `asyncio.run`, without adding pytest plugins.
- [ ] Run `.venv/bin/python -m pytest -q tests/test_openrouter.py`; confirm failures prove the old direct-provider behavior.
- [ ] Implement the interfaces above. Remove or reject direct-provider constructor paths and non-OpenRouter URL overrides; preserve existing safe request/response validation.
- [ ] Rerun targeted tests, then the current suite; preserve pure historical-format helpers where they cannot issue requests.
- [ ] Commit only the task's implementation, tests and approved specification.

### Task 2: Model identity, switching and historical isolation

**Files:** Modify `ctb/engine.py`, `ctb/db.py`, `ctb/runs.py`, `ctb/calibration.py`, `ctb/evaluation/metrics.py`, `ctb/evaluation/validation.py`, `ctb/evaluation/report.py`; extend `tests/test_openrouter.py`.

**Interfaces:**
- Add nullable `decisions.model_id TEXT` using the existing additive migration mechanism. Stamp new requests, including probes and errors, with provider and requested model ID.
- `Engine.set_model(model_id: str) -> dict[str, Any]` validates the allowlist, requires a configured key and no open/opening trades or in-flight decisions, saves `CTB_OPENROUTER_MODEL`, rebuilds the client, clears validation/drift and refits calibration before publishing the new settings.
- `Engine.set_model_key(provider: str, api_key: str)` accepts only `openrouter`, saves only `OPENROUTER_API_KEY` and tests the selected model. A failed test is reported without claiming the key works.
- `Calibrator(..., model_fn: Callable[[], str] | None = None)` filters by `model_id` in addition to provider and timeframe and invalidates weights when the model changes.
- Add optional `model_id: str | None = None` to model-filtered metrics/validation entry points and propagate it throughout their queries and callers.
- `runs.ensure` compares venue, provider and model ID, not venue alone; preserve old runs and start a new run on identity mismatch.
- Disable unsupported news forecasts and legacy ensemble members; mirrored/repeat probes still use the selected Jev through OpenRouter.

- [ ] Write migration tests opening a pre-change SQLite database twice: old rows and runs survive; new nullable column is present; unknown historical model identity stays unknown.
- [ ] Write model-switch tests: valid switch/new run, same model no-op, unknown model rejection, missing key rejection, open/opening trade rejection and in-flight decision rejection.
- [ ] Write restart tests: matching identity resumes; old provider or changed model starts a new run without mutating historical decisions.
- [ ] Write mixed-data calibration/evaluation/validation tests: Jev 1.13, Jev 1.14 and historical rows are not pooled when a model ID filter is provided; historical run filters still work.
- [ ] Write tests confirming no auxiliary direct calls occur with legacy ensemble/news configuration and stale validated-symbol/drift state is cleared on switch.
- [ ] Run the new tests and confirm the relevant failures before implementing.
- [ ] Implement the interfaces above; ensure scheduled decisions/probes cannot be stamped with a newly selected identity after a switch.
- [ ] Run `.venv/bin/python -m pytest -q tests` and commit the task.

### Task 3: API and interface for one provider and selectable Jev

**Files:** Modify `ctb/server.py`, `web-next/components/Modals.tsx`, `web-next/components/TopBar.tsx`, `web-next/components/ui.tsx`, `web-next/components/Monitor.tsx`, `web-next/components/Views.tsx`, `web-next/lib/store.ts`; create `tests/test_openrouter_api.py`. Check `web-next/components/Validation.tsx` and `web-next/lib/types.ts` if their shapes need updating.

**Interfaces:**
- `GET /api/keys`: one model-provider entry `openrouter`, with only configured status/hint; preserve Bybit entries.
- `POST /api/keys/openrouter` with `{api_key: string}` and `POST /api/keys/openrouter/test`; remove direct-provider write/test routes.
- `POST /api/model` with `{model_id: string}`; response includes provider/model/run.
- Public settings expose `model_provider="openrouter"`, `model_id`, and `models` keyed by supported model IDs; each option describes its Jev version, OpenRouter vendor and shared key status.
- Existing overview's internal `kairos` field may remain compatible, but visible wording and key links use OpenRouter/Jev; no selectable direct providers.
- KEYS shows a single OpenRouter card; MODEL shows Jev 1.14/1.13 and fixed OpenRouter attribution. Explain that tests use a request and API calls can cost money.
- Model-specific evaluation/validation routes default to current provider plus selected model ID, while explicit historical run queries preserve their historical scope.

- [ ] Write API tests with aiohttp's built-in test utilities and a stub engine (no market startup): key hints do not reveal secrets, Bybit entries remain, valid/invalid model selection, retired endpoints cannot call an engine or write credentials.
- [ ] Write assertions for the settings catalogue and current-model evaluation defaults, including explicit historical run queries.
- [ ] Run `.venv/bin/python -m pytest -q tests/test_openrouter_api.py` and confirm expected failures.
- [ ] Implement the API contracts, preserving JSON/origin/host guards.
- [ ] Read relevant Next.js guides under `web-next/node_modules/next/dist/docs/` before editing UI code, as required by `web-next/AGENTS.md`.
- [ ] Implement the single-provider key form and Jev selector using the current components and visual style. Remove Kairos-only news messaging/settings where not applicable; keep public news.
- [ ] Run Python API tests; run `npx tsc --noEmit` and `npm run build` in `web-next`; commit the task.

### Task 4: Documentation, launch and whole-branch verification

**Files:** Modify `.env.example`, `README.md`, `scripts/kairos_smoke.py`; update approved spec/plan progress. Review `desktop/` startup copy/configuration for direct-provider assumptions.

**Interfaces:**
- Source and desktop startup default to OpenRouter/Jev without requiring direct provider keys.
- `.env.example` documents `OPENROUTER_API_KEY` and `CTB_OPENROUTER_MODEL=typesafe/jev-1.14`; retain unchanged Bybit settings and observe-only startup.
- Smoke script's model argument accepts only supported Jev IDs and always uses OpenRouter. Its historical filename may remain.

- [ ] Add an offline smoke-script configuration test proving old direct model selections cannot reach a direct endpoint; run and confirm failure before changing the script.
- [ ] Update setup instructions, supported-model table, provider selection, API cost notes, limitations and desktop key guidance; remove claims of active Kairos/direct TypeSafe support, preserving clearly historical research results.
- [ ] Run `.venv/bin/python -m pytest -q tests`, `npx tsc --noEmit`, and `npm run build`; all must succeed.
- [ ] Review `git diff --check`, the full branch diff, and all production model-client construction sites for direct endpoint bypasses and leaked secrets.
- [ ] Review the branch independently before declaring the feature complete; fix any findings and repeat affected tests.
- [ ] Stop only the known running project server before launching the updated one; never use broad process-kill commands. Verify `/api/health`, `/`, public settings and single-provider key-status responses.
- [ ] Do not run a paid Jev call without a supplied key. Report separately that offline checks passed and live authentication remains unverified.
- [ ] Commit the task and report branch, verification results and any remaining limitations.

## Plan self-review

- Spec coverage: unique endpoint/key, selector, historical isolation, direct-call prevention, public news, Bybit safeguards and docs are assigned to tasks.
- Interfaces: provider and model ID are separate throughout; historical SQL filters remain optional for explicit historical views.
- Review focus: each listed failure mode has tests in Tasks 1–3.
- No new dependencies or generic chat-model adapter required.
