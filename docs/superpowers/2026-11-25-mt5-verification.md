# MT5 migration verification

Branch `feat/mt5-mcp`, based on OpenRouter commit `4e455c5`.

## Offline evidence before final review

- Python: 174 tests passed.
- UI: 9 render/loader tests passed.
- Desktop: 1 environment-isolation test passed.
- `npx tsc --noEmit`, Next.js production/static build and `git diff --check`: pass.
- Build emits the environment's Rosetta performance warning; no build failure.

## Actual terminal, read-only only

`scripts/mt5_smoke.py` connected through the repository's stdio MCP bridge:
verified demo, hedging, EUR; read-only; `can_trade=false`. Exposed capabilities
were `account`, `candles`, `deals`, `positions`, `quote`, `size_order`,
`symbol_info`, `symbols`. No write tools were exposed.

Replaced only the known prior project server after verifying its PID and cwd.
The backend was launched with explicit `CTB_MT5_ALLOW_TRADING=0` and
`CTB_TRADING_ENABLED=0`. Real HTTP checks at `127.0.0.1:8800` returned:

- health/UI 200;
- overview: MT5, Jev 1.14/OpenRouter, trading off, 23 exact broker symbols,
  no model recovery, no executor error;
- MT5 status: connected, demo hedging, EUR, read-only, cannot trade;
- EURUSD.pro: broker source, 300 chart bars, volume unit ticks;
- metrics/validation: current MT5 account identity, zero new requests/decisions,
  no inherited Bybit observations.

**Operational blocker:** the terminal supplies quotes approximately 3,600 seconds
ahead of wall-clock UTC. They are rejected as stale/future. No automatic timezone
correction is guessed. The monitor explicitly identifies this clock mismatch.

No order was placed, modified or closed. No automatic trading was enabled. This
does not certify broker fills, actual protection retention, costs, OpenRouter
billing/authentication, or a packaged Electron build.

## Independent review and single regression-fix pass

One independent read-only whole-branch review of `4e455c5..4756afe` reported
no Critical, nine Important findings and one Minor. All nine Important findings
were reproduced in offline tests and fixed. The currency/source-report finding
was regraded Important (misleading financial units) and also fixed.

- KILL/disable during sizing cannot submit; KILL waits for already-started writes
  and reports unresolved exposure rather than premature success.
- Original filled quantity stays immutable; partial exits cannot finalize
  incomplete P&L. Volume changes pause entries until deal accounting settles.
- Ambiguous entries already closed by protection recover position identity from
  reserved entry magic/comment, without resubmission.
- Close results distinguish definitely-not-sent refusals from uncertain writes;
  only the former permit another attempt. Close-only/direction-restricted
  symbols can reduce owned ticket exposure.
- Dynamic sizing consumes validated correlation numbers, not dictionary keys.
- Labels and base-rate windows require contiguous, complete horizons; missing
  sessions stay unknown. Backfilled closes never emit historical live signals.
  New signals expire 30 seconds after bar close, including during model/sizing latency.
- All live UI request gates include account/model/timeframe identity.
  Explicit historical-run selections remain historical.
- Reports/run summaries preserve actual currency/source; old metric JSON field
  names remain for compatibility, not as displayed monetary units.

Final offline verification: **189 Python, 12 UI, 1 desktop tests passed**;
TypeScript/static production build and whitespace checks pass.
No second review was dispatched; fixes are author-verified through regressions.
No minors from this review remain deferred.

Final corrected backend relaunched in explicit read-only mode at
<http://127.0.0.1:8800>. Health, overview, MT5 status, monitor, metrics, validation,
symbol catalogue and static UI all returned HTTP 200. Demo hedging/EUR,
auto-trade off, eight read-only capabilities, 23 watched symbols and 1,759 broker
catalogue entries were verified. The future-tick clock mismatch remains visible
and blocks live decisions (zero new requests/decisions). Source tree is left on
the local feature branch; nothing was merged or pushed.

## Decisions and external limitations

- Existing checkout/feature branch retained rather than a second worktree:
  preserves the running user installation; isolation is by branch only.
- Demo hedging execution only; netting remains observation-only:
  avoids merged manual/bot exposure; excludes netting execution.
- Unknown commission blocks execution until explicitly configured:
  avoids inventing free trading; forecasts remain partial cost estimates.
- Packaged app requires an explicitly deployed external bridge:
  no terminal/Wine/Windows Python bundled or installed; setup remains manual.
- Historical model recovery test migrated to same-account MT5:
  foreign-venue trades are not managed; external resolution can block new decisions.
- Currency/report mismatch treated as Important, with legacy JSON keys retained:
  avoids misleading EUR-as-USDT exports without breaking existing API consumers.
- Actual fills, protection retention and settlement timing remain unverified:
  tests never trade; broker execution is not certified.
- No clock/timezone correction guessed:
  prevents stale-data laundering; the observed terminal remains blocked for live decisions.
- No netting/live-account execution, maker entries, synthetic stops or break-even
  management: intentional demo-only fixed-native-protection scope.
- Dormant Bybit modules retained only for history/tests:
  no active fallback, though source searches still find old names.
- Public news/macro relevance is not certified:
  clearly attributed supplemental context may be irrelevant to individual FX instruments.
- Profitability, model predictive skill and optimal risk parameters are not certified:
  passing correctness tests does not imply returns.
- No cosmetic redesign:
  existing terminal structure is preserved and visual polish is outside scope.
- Operational changes after the review snapshot are regression-tested by the author:
  one independent review plus one fix pass, not a second independent certification.
