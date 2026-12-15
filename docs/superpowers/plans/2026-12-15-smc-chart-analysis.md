# SMC Chart Analysis (EXUNU replica) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A "New analysis" button on the Monitor chart that runs a deterministic smart-money analysis on MT5 bars, narrates it with DeepSeek V4.1 Flash, draws it with EXUNU's exact layers and animations, and tracks the resulting plan server-side.

**Architecture:** Pure Python engine `ctb/smc/` → EXUNU-shaped `result` dict. `SmcService` persists it (own SQLite file), narrates in the background, re-runs on bar close and tracks plans on live quotes. aiohttp routes under `/api/smc`. Front: `lib/smc.ts` (pure logic ported from EXUNU) + `components/smc/` (lightweight-charts v5 primitives ported from EXUNU) wired into `PriceChart`/`ChartHeader`.

**Tech Stack:** Python 3.12, aiohttp, sqlite3, pytest; Next 16 / React 19, lightweight-charts ^5.3, `node --test` with the TS shim used by `web-next/tests/*.cjs`.

**Spec:** `docs/superpowers/specs/2026-12-15-smc-chart-analysis-design.md`

## Global Constraints

- Never send, modify or close an MT5 order. No call to executor/broker write methods anywhere in `ctb/smc/`.
- Model: `deepseek/deepseek-v4.1-flash` via `https://openrouter.ai/api/v1/chat/completions`, key from `OPENROUTER_API_KEY`, `reasoning: {"effort": "none"}`, json_schema strict, `provider.max_price {"prompt": .15, "completion": .70}`, timeout 20 s.
- Every price shown must come from the engine; narration citing an unknown price is discarded.
- Supported chart timeframes: `"15"`, `"60"`, `"240"` only (EXUNU `15m`, `1H`, `4H`). HTF: `15→240`, `60→240`, `240→1D`. 1D = `"240"` bars aggregated by New-York 17:00 rollover.
- Sessions (America/New_York): Asia 19:00–03:00, London 03:00–08:00, New York 08:00–17:00. Labels `AS H/L`, `LO H/L`, `NY H/L`; swings `Swing H/L`.
- OTE: SELL → `[low+0.618·r, low+0.79·r]`, BUY → `[high−0.79·r, high−0.618·r]`, `r = high−low`; equilibrium `(high+low)/2`.
- Dark palette (EXUNU `57047`): `trade 255,255,255`, `tradeRed 246,70,93`, `tradeGreen 46,189,133`, `tradeFill [.015,.2]`, `bull 52,211,153`, `bear 240,92,108`, `ob 96,165,250`, `fvg 148,163,184`.
- EXUNU reference sources (read, port, do not import): `research/exunu/chart-primitives.js`, `chart-layers.js`, `signals-page.js`, `signal-card.js`, `last_analysis.json`. Module ids below refer to those files.
- Next.js: read `web-next/node_modules/next/dist/docs/` before front-end code (`web-next/AGENTS.md`).
- Commit only files this plan touches (`git add <paths>`); the branch has unrelated uncommitted user changes. Never push.

## Review Focus

1. Market closed / no fresh quote (weekend): tracker must not transition a plan on a stale ticker (age > 60 s) → test in Task 8.
2. Symbol switch mid-animation: overlay must detach all primitives and cancel RAF/timeouts, no ghost drawings on the new symbol → test in Task 11.
3. Server restart with a `running` plan: state, breakeven and levels restored identically from SQLite → test in Task 8.
4. Too few bars right after start-up (MT5 still warming) → 409 with readable error, button shows it, no partial result → test in Task 9.
5. Narration returns while the user already cleared or re-ran the analysis → stale narration must not overwrite the newer record (match on `result.id`) → test in Task 9.

---

### Task 1: Inputs — bars, 1D aggregation, pip/decimals, sessions

**Files:**
- Create: `ctb/smc/__init__.py`, `ctb/smc/inputs.py`
- Test: `tests/test_smc_inputs.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class Candle: time: int  # open, unix s; open: float; high: float; low: float; close: float`
  - `def candles_from_bars(bars: list[Bar]) -> list[Candle]` (closed bars only, `Bar.t` ms → s)
  - `def aggregate_daily(h4: list[Candle]) -> list[Candle]` (day = 17:00 NY → 17:00 NY, `time` = day open)
  - `def pip_size(symbol: str, digits: int, point: float) -> float`
  - `def session_of(ts: int) -> str | None` returning `"AS"|"LO"|"NY"`
  - `def last_sessions(candles: list[Candle], now: int) -> dict[str, tuple[float, int, float, int]]` → per completed session `(high, high_time, low, low_time)`
  - `def next_session(now: int) -> str` → `"Asia"|"London"|"New York"`
  - `SUPPORTED_TF = {"15": "15m", "60": "1H", "240": "4H"}`, `HTF = {"15": "240", "60": "240", "240": "1D"}`

- [ ] **Step 1: Write failing tests** — `test_pip_table`: `pip_size("EURUSD.pro",5,1e-5)==1e-4`, `("USDJPY.pro",3,1e-3)==0.01`, `("GOLD.pro",2,0.01)==0.1`, `("OILWTI.pro",2,0.01)==0.01`, `("US100.pro",1,0.1)==1.0`, `("FOO",4,1e-4)==1e-3` (fallback `point*10`). `test_daily_rollover_17_ny`: six 4H candles spanning 17:00 NY split into two days with correct OHLC (winter UTC−5 and summer UTC−4 cases). `test_sessions`: 2026-12-15 14:00 UTC → `"NY"`, 09:00 UTC → `"LO"`, 01:00 UTC → `"AS"`; `next_session` at 22:30 UTC Dec → `"Asia"` (00:00 UTC = 19:00 NY). `test_candles_skip_open_bar`.
- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_smc_inputs.py -q` → FAIL (module missing).
- [ ] **Step 3: Implement** with `zoneinfo.ZoneInfo("America/New_York")`. Pip table by symbol prefix (`XAU|GOLD`→0.1, `OIL|WTI|BRENT`→0.01, `US|NAS|SPX|GER|UK|JP` index names→1.0), else digits 5→1e-4, 3→1e-2, else `point*10`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `git add ctb/smc/__init__.py ctb/smc/inputs.py tests/test_smc_inputs.py && git commit -m "feat(smc): candle inputs, daily rollover, pip and sessions"`

### Task 2: Swings and liquidity

**Files:**
- Create: `ctb/smc/liquidity.py`
- Test: `tests/test_smc_liquidity.py`

**Interfaces:**
- Consumes: `Candle`, `last_sessions` (Task 1)
- Produces:
  - `@dataclass(frozen=True) class Swing: kind: Literal["high","low"]; price: float; time: int; index: int`
  - `def swings(c: list[Candle], k: int) -> list[Swing]` — high at i if `high[i] > max(high[i-k:i])` and `high[i] >= max(high[i+1:i+k+1])` (mirror for lows).
  - `def liquidity(by_tf: dict[str, list[Candle]], chart_tf: str, price: float, now: int) -> list[dict]` — items exactly `{price, label: "BSL"|"SSL", side: "buy"|"sell", timeframe: "15m"|"1H"|"4H"|"1D", primary: False, state: "untapped", time, external: bool, name: "Swing H"|"Swing L"|"AS H"|…}`; only untapped (no later bar trades through); BSL above price, SSL below; ≤3 per side on chart tf, ≤2 per side per higher tf; `external = tf != chart tf`; session levels of the chart tf replace a swing within 0.04 % (name becomes the session name). Sorted by `time`. `primary` is set later (Task 5).
  - `SWING_K = {"15": 3, "60": 3, "240": 2, "1D": 2}`
  - `def sweeps(c: list[Candle], levels: list[Swing], lookback: int = 20) -> list[dict]` → `{side, level, time, extreme, extreme_time}` where a wick crosses a swing and the close returns inside.

- [ ] **Step 1: Failing tests** — `test_fractal_k3` on a hand-built 15-candle series (one high at index 7 expected, equal-high tie on the right still counts); `test_swept_level_excluded` (later high above a swing high removes it); `test_caps_and_external` (4 untapped chart-tf BSL → 3 nearest kept, 4H items `external=True`, label/side mapping); `test_session_name_overrides_swing` (NY low within 0.04 % of a swing low → `name == "NY L"`); `test_sweep_detects_wick_and_close_back`.
- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_smc_liquidity.py -q` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(smc): swings, liquidity pools and sweeps`.

### Task 3: Structure — bias, trend, BOS/MSS markers

**Files:**
- Create: `ctb/smc/structure.py`
- Test: `tests/test_smc_structure.py`

**Interfaces:**
- Consumes: `Candle`, `Swing`, `swings` (Task 2)
- Produces:
  - `def breaks(c: list[Candle], k: int) -> list[dict]` — a close beyond the latest unbroken swing. Item `{kind: "bos"|"mss", time: break_bar_time, price: swing_price, bias: "bull"|"bear", fromTime: swing_time, label: "BOS"|"MSS"}`; `mss` when against the previous break's bias (first break = `bos`).
  - `def bias(c: list[Candle], k: int) -> Literal["bullish","bearish","sideways"]` — bias of the last break; `sideways` if no break in the last `60` candles.

- [ ] **Step 1: Failing tests** — `test_bos_then_mss` (uptrend series breaks two highs → two `bos` bull, then a close under the last higher low → `mss` bear with `fromTime` = that low's time); `test_wick_is_not_a_break` (wick through, close inside → no marker); `test_sideways_when_no_recent_break`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(smc): structure breaks and bias`.

### Task 4: Zones — order blocks and FVG

**Files:**
- Create: `ctb/smc/zones.py`
- Test: `tests/test_smc_zones.py`

**Interfaces:**
- Consumes: `Candle`, `breaks` (Task 3)
- Produces: `def zones(c: list[Candle], brk: list[dict], tf_label: str) -> list[dict]` — items `{type: "ob"|"fvg", bias: "bull"|"bear", top, bottom, time, timeframe: tf_label, primary: False}`.
  - FVG bull at i: `low[i] > high[i-2]` → `top=low[i], bottom=high[i-2], time=c[i-1].time`; bear mirrored. Minimum height `0.1 × ATR14`.
  - OB: for each break, the last opposite-colour candle before the displacement leg that produced it; `top=high, bottom=low`.
  - Keep only unmitigated (bull: no later close below `bottom`; bear: no later close above `top`); FVG also dropped once fully filled by a wick. Max 4 per bias, nearest to price first.

- [ ] **Step 1: Failing tests** — `test_bull_fvg_bounds`, `test_fvg_filled_is_dropped`, `test_ob_is_last_opposite_candle_before_break`, `test_mitigated_ob_dropped`, `test_tiny_gap_ignored`.
- [ ] **Step 2–4:** run → FAIL, implement, run → PASS.
- [ ] **Step 5: Commit** `feat(smc): order blocks and fair value gaps`.

### Task 5: Range, OTE, stage and plan

**Files:**
- Create: `ctb/smc/plan.py`
- Test: `tests/test_smc_plan.py`

**Interfaces:**
- Consumes: Tasks 2–4 outputs.
- Produces:
  - `def dealing_range(sw: list[Swing], tf_label: str) -> dict | None` → `{high, low, equilibrium, from, highFrom, lowFrom, timeframe}` from the latest swing high and swing low; `from = min(highFrom, lowFrom)`.
  - `def ote(rng: dict, direction: str) -> dict` → `{low, high}` (Global Constraints formula), rounded to `decimals`.
  - `def stage(ctx: StageInput) -> StageOutput` where
    `@dataclass class StageInput: htf_bias: str; chart: list[Candle]; liquidity: list[dict]; sweeps: list[dict]; breaks: list[dict]; zones: list[dict]; rng: dict | None; price: float; pip: float; decimals: int`
    `@dataclass class StageOutput: stage: str; direction: str | None; draw: dict | None; awaiting_sweep: dict | None; shift: dict; zone: dict | None; plan: dict | None; confluences: list[str]`
  - Stage machine: `htf_bias == "sideways"` → `no_direction`. Else direction `SELL`/`BUY`; `draw` = nearest untapped liquidity in direction (marks it `primary=True`). No sweep of opposing liquidity in the last 20 candles → `awaiting_sweep` (`awaiting_sweep` = nearest opposing untapped liquidity). Sweep but no `mss` in direction after it → `awaiting_shift`; `shift = {direction, confirmed: False, kind: None, sweepTime, sweepLevel, raidExtremeTime, raidExtreme}` and the confirm level = latest opposite swing after the sweep. Shift but no unmitigated zone formed after it in direction → `awaiting_zone`. Zone exists, last close outside it → `awaiting_retrace` (plan computed, exposed as planned levels). Last candle touched zone → `ready`.
  - Plan: entry = zone proximal edge (SELL `bottom`, BUY `top`); SL = raid extreme ± `max(2·pip, 0.1·ATR14)`; TP1 = nearest internal liquidity in direction beyond entry; TP2 = `draw.price`; `riskReward = |TP2−entry| / |entry−SL|` rounded to 1 decimal; plan rejected (stage stays `awaiting_retrace` with `plan=None`) if `riskReward < 2`.
  - Confluences (strings, exact): `"HTF bias aligned"`, `"Liquidity swept"`, `"Structure shift confirmed"`, `"Zone inside OTE"`, `"OB and FVG overlap"`.

- [ ] **Step 1: Failing tests**
  - `test_range_and_ote_match_exunu_sample`: swings high 3832.07 @1796909400, low 3641.37 @1796961600, SELL, decimals 2 → `equilibrium == 3736.72`, `ote == {"low": 3759.22, "high": 3792.03}`, `from == 1796909400`.
  - `test_stage_progression` with one synthetic SELL scenario advanced candle by candle: `awaiting_sweep` → `awaiting_shift` → `awaiting_zone` → `awaiting_retrace` → `ready`, asserting `direction == "SELL"` and `draw["primary"] is True`.
  - `test_plan_levels_sell`: entry == zone bottom, SL above raid extreme by the buffer, TP2 == draw price, `riskReward` value.
  - `test_low_rr_rejected`, `test_sideways_is_no_direction`.
- [ ] **Step 2–4:** run → FAIL, implement, run → PASS.
- [ ] **Step 5: Commit** `feat(smc): dealing range, OTE, stage machine and plan`.

### Task 6: Engine assembly, templates, merge

**Files:**
- Create: `ctb/smc/engine.py`, `ctb/smc/templates.py`, `ctb/smc/merge.py`
- Test: `tests/test_smc_engine.py`

**Interfaces:**
- Consumes: Tasks 1–5.
- Produces:
  - `def analyze(symbol: str, tf: str, bars: dict[str, list[Bar]], price: float, digits: int, point: float, now: int, id: str) -> dict` — full EXUNU `result` (keys exactly as `research/exunu/last_analysis.json` `result`, plus `pip`, `name` on liquidity). Raises `InsufficientBars` if chart tf < 200 closed candles or HTF < 100.
  - `direction` is `"BUY"|"SELL"` only when stage `ready`, else `"NEUTRAL"` with `entry/stopLoss/takeProfit1/takeProfit2/riskReward = 0`, `levels = []`, `plannedLevels` = `{entry, stopLoss, takeProfit1, takeProfit2}` in `awaiting_retrace` else `None`. When ready: `levels = [{kind:"entry",price,label:"Entry"},{kind:"sl",…,"SL"},{kind:"tp1",…,"TP1"},{kind:"tp2",…,"TP2"}]`, `entryZone` = the zone.
  - `confidence = 0` unless ready, then `min(95, 50 + 10·len(confluences))`. `basedOnClose = True`. `drawnWait = "running"` if ready else `"withheld"`. `headlineFrom = "engine"`. `marketStatus.phases = ["Market Context","Liquidity Mapping","Structure Validation","Execution Planning"]`, `nextSession` from Task 1, `htf` = bias, `drawLabel/drawPrice/drawSide` from draw, `awaitingSweepLabel/Price`, `structureShift`.
  - `templates.texts(result: dict) -> dict` fills `setupName, headline, insights, recommendation, recommendationDetail, verdictLabel, marketStatus.{title, headline, detail, focus, statusTag, waitingFor}`. Exact copy for `awaiting_shift` SELL (from the capture): title `"AI is validating structure"`, headline `"Liquidity has been taken."`, statusTag `"Liquidity taken"`, focus `"Structure shift"`, waitingFor `"Liquidity taken. Waiting for price to confirm the down move."`, detail `"Needs a close below {level} to confirm the down move toward {drawLabel} {drawPrice}."` (prices formatted `en-US` with `decimals`); no-plan setupName `"Watching the market"`, headline `"No plan to share yet."`, verdictLabel `"WAIT"`, recommendation `"wait_for_retracement"`, recommendationDetail `"When a plan is ready it appears here, with its levels drawn on the chart."`. Other stages: same tone, written by the implementer.
  - `merge.merge_previous(prev: dict | None, new: dict, price: float) -> dict` — port of `signals-page.js` ≈ l.7191–7249: keep ≤4 previous still-valid liquidity per side (`primary=False`) and ≤4 previous valid zones not already present (tolerance `max(4e-4·|price|, eps)`).

- [ ] **Step 1: Failing tests** — `test_result_keys_match_exunu_capture` (key set of `result` and `marketStatus` ⊇ keys in `research/exunu/last_analysis.json` XAU result); `test_deterministic` (two calls same input → equal except `id`/`createdAt`); `test_neutral_zeroes_levels`; `test_awaiting_shift_template_text` (exact strings above, `"3,692.62"` formatting); `test_merge_keeps_valid_previous_and_drops_swept`; `test_insufficient_bars_raises`.
- [ ] **Step 2–4:** run → FAIL, implement, run → PASS.
- [ ] **Step 5: Commit** `feat(smc): assemble EXUNU-shaped result, templates and merge`.

### Task 7: DeepSeek narration

**Files:**
- Create: `ctb/smc/narrate.py`
- Test: `tests/test_smc_narrate.py`

**Interfaces:**
- Produces:
  - `class SmcNarrator: __init__(self, session: aiohttp.ClientSession, key_getter: Callable[[], str], timeout_s: float = 20)`; `async def narrate(self, result: dict) -> dict` returning only `{setupName, headline, insights: list[str] (≤3), recommendationDetail, marketStatus: {title, headline, detail, waitingFor}}`; raises `NarrationUnavailable(reason)` on missing key, HTTP ≠200, timeout, invalid JSON, `finish_reason != "stop"`, or citation check failure.
  - `def cited_prices_ok(texts: dict, result: dict) -> bool` — every number in the texts with a decimal point or ≥4 digits (commas stripped) must equal, within `10**-decimals`, some price in the result (`entry, stopLoss, takeProfit1/2`, liquidity, zones top/bottom, range high/low/equilibrium, ote, marketStatus prices).
  - Transport copied from `ctb/supervisor/provider.py` (Global Constraints values). System prompt: English, analysis-only, "use only prices present in the JSON", "no advice to trade real money", ≤ 400 chars per field. User content = `result` with text fields removed.

- [ ] **Step 1: Failing tests** (fake aiohttp session like `tests/fakes`): `test_valid_reply_returns_texts`; `test_invented_price_rejected` (headline cites `3,700.00` absent → `NarrationUnavailable("invented_price")`); `test_timeout_raises`; `test_missing_key_raises_without_http`; `test_request_body_uses_deepseek_flash_no_reasoning`.
- [ ] **Step 2–4:** run → FAIL, implement, run → PASS.
- [ ] **Step 5: Commit** `feat(smc): DeepSeek narration with price citation guard`.

### Task 8: Journal and plan tracker

**Files:**
- Create: `ctb/smc/journal.py`, `ctb/smc/tracker.py`
- Test: `tests/test_smc_tracker.py`

**Interfaces:**
- Produces:
  - `class SmcJournal: __init__(self, path: Path)`; `save(record: dict) -> None` (upsert active row by `symbol` + append to `smc_history`); `active(symbol: str) -> dict | None`; `all_active() -> list[dict]`; `clear(symbol: str) -> None`. Tables `smc_active(symbol TEXT PRIMARY KEY, record_json TEXT, updated_ms INTEGER)`, `smc_history(id INTEGER PRIMARY KEY, symbol TEXT, at_ms INTEGER, record_json TEXT)`.
  - Record shape (shared with routes and front): `{symbol, tf, result, narration: "pending"|"done"|"fallback", plan: PlanState | None, updatedAt}`; `PlanState = {state: "pending"|"running"|"tp1"|"tp2"|"stopped"|"cancelled"|"withdrawn", direction, entry, stopLoss, takeProfit1, takeProfit2, entryReached: bool, issuedAt, outcome: None|"tp1"|"tp2"|"sl"|"breakeven", hitPrice, partialThenStopped: bool, breakeven: None | {movedAt, previousStopLoss, barAtMove}, pips: float}`.
  - `def plan_from_result(result: dict, now_ms: int) -> PlanState | None` (only when `direction in BUY/SELL`).
  - `def step(plan: PlanState, bid: float, ask: float, quote_ms: int, now_ms: int, pip: float, bar_time: int) -> PlanState` — pure. Ignore quotes older than 60 s. BUY uses `ask` for entry, `bid` for exits; SELL `bid` entry, `ask` exits. `pending`→`running` when entry touched; `pending`→`cancelled` if SL or TP1 touched first. `running`→`tp1` (outcome `tp1`, SL moved to entry, `breakeven` filled) →`tp2` (outcome `tp2`); `running`→`stopped` (outcome `sl`); `tp1`→`stopped` (outcome `breakeven`, `partialThenStopped=True`). Terminal states never change. `pips` = signed `(exit_or_current − entry)/pip`.

- [ ] **Step 1: Failing tests** — `test_buy_lifecycle_tp1_breakeven_then_stopped`; `test_sell_uses_ask_for_exits`; `test_pending_cancelled_when_tp1_first`; `test_stale_quote_ignored` (Review Focus 1); `test_terminal_state_frozen`; `test_journal_survives_reopen` (save running plan with breakeven, reopen `SmcJournal` on same path, equal record — Review Focus 3); `test_clear_removes_active_keeps_history`.
- [ ] **Step 2–4:** run → FAIL, implement, run → PASS.
- [ ] **Step 5: Commit** `feat(smc): persistent journal and plan tracker`.

### Task 9: Service, routes, server wiring

**Files:**
- Create: `ctb/smc/service.py`, `ctb/smc/routes.py`
- Modify: `ctb/server.py` (in `make_app`, next to `register_backtest_routes` ≈ l.117; start/stop tasks with the app lifecycle), engine feed hook (`engine.feed.on_bar_close`, `ctb/engine.py:163` pattern)
- Test: `tests/test_smc_routes.py`

**Interfaces:**
- Consumes: Tasks 6–8.
- Produces:
  - `class SmcService: __init__(self, store: MarketStore, journal: SmcJournal, narrator: SmcNarrator | None, clock: Callable[[], float] = time.time)`; `async analyze(symbol: str, tf: str) -> dict` (record; raises `UnknownSymbol`, `Unsupported`, `InsufficientBars`); `get(symbol) -> dict | None`; `clear(symbol) -> None`; `async on_bar_close(symbol: str, tf: str, close_ms: int | None = None) -> None`; `tick() -> None` (steps every active plan from `store[symbol].ticker` `bid1Price/ask1Price` and quote time); `async run_ticker(interval_s: float = 1.0)`; `async close()`.
  - Behaviour: `analyze` merges with the previous active record (Task 6), creates `plan` if ready, saves with `narration="pending"`, schedules narration task keyed by `result.id`; when it completes, it applies texts only if the active record still has that `result.id` (Review Focus 5), sets `headlineFrom="model"`, `narration="done"` (or `"fallback"` on `NarrationUnavailable`). `on_bar_close` re-runs only for symbols with an active record of that `tf`; if plan state is `pending|running|tp1`, keep `levels/entryZone/plan` and refresh other layers only; a `pending` plan becomes `withdrawn` if the new `marketStatus.direction` differs.
  - `def register_smc_routes(app: web.Application, service: Callable[[], SmcService | None]) -> None`: `POST /api/smc/analyze` `{symbol, tf}` → 200 record | 400 bad body | 404 unknown symbol | 409 `{"error": "Available on 15m, 1H and 4H"}` or `{"error": "Not enough bars yet (need 200 on chart, 100 on HTF)"}` | 503 service not ready; `GET /api/smc/{symbol}` → record | 404; `DELETE /api/smc/{symbol}` → `{"cleared": true}`.
  - Server: journal at `s.db_path.resolve().parent / "smc.db"`; narrator uses the app's aiohttp session and `lambda: os.environ.get("OPENROUTER_API_KEY", "").strip()`; register `service.on_bar_close` only when `engine.feed` exposes `on_bar_close`.

- [ ] **Step 1: Failing tests** (aiohttp `TestClient`, fake store with synthetic bars, fake narrator): `test_analyze_returns_record_then_narration_applies`; `test_unsupported_tf_409`; `test_insufficient_bars_409_message` (Review Focus 4); `test_unknown_symbol_404`; `test_stale_narration_ignored_after_rerun` (Review Focus 5); `test_bar_close_keeps_running_plan_levels`; `test_delete_clears`; `test_no_executor_calls` (service built with a store only; assert no attribute named `executor` is accessed — use a store double that raises on unknown attributes).
- [ ] **Step 2: Run** `.venv/bin/pytest tests/test_smc_routes.py -q` → FAIL.
- [ ] **Step 3: Implement + wire into `server.py`.**
- [ ] **Step 4: Run** the new tests and `.venv/bin/pytest tests/test_smc_*.py -q` → PASS; then `.venv/bin/pytest -q -x tests/test_backtest_routes.py` → still PASS.
- [ ] **Step 5: Commit** `feat(smc): service, routes and server wiring`.

### Task 10: Front logic `lib/smc.ts`

**Files:**
- Create: `web-next/lib/smc.ts`, `web-next/tests/smc.cjs`
- Modify: `web-next/package.json` only if the `test` glob needs it (it already runs `tests/*.cjs`).

**Interfaces:**
- Produces (TypeScript, exported):
  - Types `SmcResult`, `SmcRecord`, `PlanState` mirroring Tasks 6/8.
  - `toLayers(result: SmcResult, chartTf: "15m"|"1H"|"4H"): Layers` — exact port of `signals-page.js` function `y` (≈ l.5595–5667); `Layers = {liquidity, markers, zones, range, levels, plannedOnly}`.
  - `REVEAL = { liquidity: 0, markers: 1, zones: 2, range: 3, levels: 4 }`, `LEVEL_ORDER = { entry: 0, sl: 1, be: 1, tp1: 2, tp2: 3 }`.
  - Ports of `chart-primitives.js` module `29711`: `pipResult(plan, price, pip)` (`VA`), `progress(a, b, price)` (`i6`), `sameLevel(a, b, decimals)` (`in`), `tradeStage(plan, price)` (`P3`), `ratchet(direction, prev, price)` (`qe`), `FLAT = 0.05`.
  - `TF_LABEL = { "15": "15m", "60": "1H", "240": "4H" }`.
  - Client calls: `analyzeSmc(symbol, tf)`, `fetchSmc(symbol)`, `clearSmc(symbol)` using `post`/`api` from `lib/api.ts`.

- [ ] **Step 1: Failing tests** in `tests/smc.cjs` (same TS shim header as `tests/backtest-playback.cjs`): `toLayers` on `research/exunu/last_analysis.json` XAU result with `"15m"` → 11 liquidity sorted by time → after filtering by timeframe ≥ chart: all 11, `range.equilibrium === 3736.72`, `range.bias === null` (NEUTRAL), `plannedOnly === false`; with `"4H"` → only 4H and 1D liquidity (6). `pipResult({direction:"SELL",entry:1.1,stopLoss:1.101},1.0990,1e-4)` → `{pips: 10, r: 1, tone: "up"}` (float-tolerant). `tradeStage` BUY cases (stopped/tp1/tp2/running). `ratchet("SELL", 2, 1) === 1`.
- [ ] **Step 2: Run** `cd web-next && node --test tests/smc.cjs` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS; `npm test` → all PASS.
- [ ] **Step 5: Commit** `feat(web): SMC layer model and trade math ported from EXUNU`.

### Task 11: Chart primitives and staged reveal

**Files:**
- Create: `web-next/components/smc/theme.ts` (dark palette of `chart-layers.js` `57047`), `levels.ts` (`58760` `Gu`), `zones.ts` (class `v` + `eF`/`eI` in `chart-primitives.js` `81895`), `range.ts` (class `D`), `markers.ts` (class `A`), `liquidity.ts` (`62347` `Pw`), `tradeBox.ts` (`91053` `n$` incl. `c`, `m`, axis views `y`, 26-candle width, paths `approach/first/second`), `reveal.ts` (`e3`/`e4` ≈ l.1816–1860: direction `ltr|rtl|ttb`, durations zones 850, range 900, markers 550/320, liquidity 650, levels 550, plan box 700), `overlay.ts`
- Test: `web-next/tests/smc-overlay.cjs`

**Interfaces:**
- Consumes: `Layers`, `toLayers` (Task 10).
- Produces: `attachSmc(chart: IChartApi, series: ISeriesApi<"Candlestick">, opts: { decimals: number; chartTf: "15m"|"1H"|"4H" }): SmcOverlay` with `SmcOverlay = { show(result: SmcResult, animate: boolean): void; detach(): void; onStage?: (s: {layer: keyof typeof REVEAL; label: string}) => void }`. `show` detaches previous primitives, then reveals layers in `REVEAL` order (liquidity only on `"15m"`), ending with `tradeBox` (when `levels` has entry+sl) or `levels` (otherwise, `plannedOnly` styling as in `81895` l.3540–3583). `detach` removes every primitive and price line and cancels all pending RAF/timeouts.

- [ ] **Step 1: Failing tests** with a fake series (`attachPrimitive/detachPrimitive/createPriceLine/removePriceLine/priceToCoordinate/data` recorders) and fake timers: `test_reveal_order_and_liquidity_only_on_15m`; `test_detach_removes_everything_and_cancels_timers` (Review Focus 2: call `detach()` mid-reveal, advance timers, zero attached primitives and no further attach calls); `test_tradebox_autoscale_covers_levels` (`autoscaleInfo` min/max = SL/TP2).
- [ ] **Step 2: Run** `node --test tests/smc-overlay.cjs` → FAIL.
- [ ] **Step 3: Port** each primitive faithfully (same geometry, alphas, fonts, label texts `SL`, `TP1`, `TP2`, `R:R 1:x`, `Plan …`), replacing EXUNU theme getter with `theme.ts`.
- [ ] **Step 4: Run** → PASS; `npx tsc --noEmit -p .` → no errors.
- [ ] **Step 5: Commit** `feat(web): EXUNU chart primitives and staged reveal`.

### Task 12: Monitor integration — button, agent cursor, tracking card

**Files:**
- Create: `web-next/components/smc/AgentCursor.tsx` (port of the cursor driven by `ry({...})` in `signals-page.js` ≈ l.7341–7366 and its renderer; labels `Placing {name}`, `Drawing range`, `Drawing entry zone`, `Measuring the leg`, `Drawing the path`), `web-next/components/smc/TradeTrack.tsx` (port of `signal-card.js` `ee`/`et` ≈ l.4496–4935 incl. `D` 900 ms counter, `X` track rows, colours `#03f59f`/`#fb2a3a`/`#f59e0b`), `web-next/lib/smc-store.ts` (hook `useSmc(symbol)` polling `fetchSmc` every 10 s while a record exists; exposes `{record, busy, error, run(tf), clear()}`)
- Modify: `web-next/components/Charts.tsx` `PriceChart` (create `attachSmc` after the candlestick series; call `show(record.result, isNewResultId)` when `record.result.id` changes; `detach` on symbol/tf change and unmount), `web-next/components/Monitor.tsx` `ChartHeader` (button `New analysis`, class `mini`, disabled when `tf ∉ {15,60,240}` with `data-tip="Available on 15m, 1H and 4H"`, spinner text `Analyzing…`, error shown in `data-tip`; small `×` button to clear when a record exists), section `a-chart` (render `<TradeTrack>` under `<PriceChart>` when `record.plan`), `web-next/app/globals.css` (styles needed by the ported components only).
- Test: `web-next/tests/smc-store.cjs`

- [ ] **Step 1: Failing tests** — `useSmc` logic extracted as pure `nextPoll(record, now)` and `mergeRecord(prev, next)` (ignores a record whose `result.id` is older than the displayed one): tests for both.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** `npm test` and `npx tsc --noEmit -p .` → PASS; `npm run build` → success.
- [ ] **Step 5: Commit** `feat(web): New analysis button, agent cursor and trade tracking card`.

### Task 13: Browser end-to-end

**Files:**
- Create: `tests/browser_smc_analysis.py` (same harness style as `tests/browser_position_supervisor.py`)

- [ ] **Step 1: Write the test**: start the app with a fake MT5 feed holding a synthetic `ready` SELL scenario on `EURUSD.pro` 15m and a stub narrator; open Monitor, select 15m, click `New analysis`; assert within 6 s that the chart canvas has changed (pixel diff in the plot area), the `TradeTrack` card shows `PIPS`, and `GET /api/smc/EURUSD.pro` returns `narration == "done"`; switch to 5m → button disabled with the tip; click `×` → card gone, `GET` → 404.
- [ ] **Step 2: Run** `.venv/bin/python tests/browser_smc_analysis.py` → PASS (fix wiring until it does).
- [ ] **Step 3: Commit** `test(smc): browser end-to-end for the analysis button`.

### Task 14: EXUNU capture and fidelity report

**Files:**
- Create: `research/exunu/capture.py`, `research/exunu/compare.py`, `research/exunu/README.md`
- Test: `tests/test_smc_compare.py`

**Interfaces:**
- `capture.py`: AppleScript `do JavaScript` on the Safari tab whose URL starts with `https://www.exunu.com/signals` (requires "Allow JavaScript from Apple Events"); reads `localStorage` keys `exunu:last-analysis:*`; for each new `result.id`, immediately calls `POST http://127.0.0.1:8800/api/smc/analyze` for the mapped MT5 symbol (`XAU/USD→GOLD.pro`, `EUR/USD→EURUSD.pro`) and same tf, and writes `{exunu, ours, captured_at}` to `research/exunu/captures/<ts>-<pair>.json`. Never clicks EXUNU buttons unless run with `--trigger`, which clicks "New analysis" in that tab once per pair.
- `compare.py`: `def compare(exunu: dict, ours: dict) -> dict` → `{liquidity_matched: int, liquidity_total: int, range_delta_pct: float | None, ote_overlap: float, stage_equal: bool, bias_equal: bool, plan_equal: bool}`; liquidity matched when same side, same timeframe label and `|Δprice| ≤ 0.04 %`. CLI prints a table over all captures and the share of captures with `stage_equal and liquidity_matched/liquidity_total ≥ 0.6`.

- [ ] **Step 1: Failing test** `test_compare_on_identity` (compare the XAU capture with itself → all matched, `stage_equal`), `test_compare_price_tolerance`.
- [ ] **Step 2–4:** run → FAIL, implement, run → PASS.
- [ ] **Step 5: Live run**: with backend + Safari tab open, `python research/exunu/capture.py --trigger --pairs XAU/USD,EUR/USD`, then `python research/exunu/compare.py`; tune `SWING_K`, caps and session/zone thresholds (Tasks 2–5 constants only, keeping their tests green) until a majority of captures meet the criterion; write the final table in `research/exunu/README.md`.
- [ ] **Step 6: Commit** `research(smc): EXUNU capture, comparison and calibration report`.
