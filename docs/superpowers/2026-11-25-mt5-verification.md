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

Final independent review and regression-fix results are recorded below when done.
