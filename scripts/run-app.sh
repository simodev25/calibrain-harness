#!/usr/bin/env bash
# Start one Calibrain checkout/release. Commission, clock and execution settings
# come from the operator's environment or .env, not from this script.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RELEASE="$(cd "${CTB_RELEASE:-$ROOT}" && pwd -P)"
PY="${CTB_PYTHON:-$ROOT/.venv/bin/python}"

if [[ ! -x "$PY" || ! -f "$RELEASE/ctb/server.py" || ! -f "$RELEASE/scripts/mt5-mcp.sh" ||
      ! -f "$RELEASE/research/ea_analysis/scraper_gold/engine.py" ]]; then
    echo "Missing Python or incomplete Calibrain release: $RELEASE" >&2
    exit 1
fi

export CTB_HOME="$RELEASE"
export CTB_ENV_FILE="${CTB_ENV_FILE:-$ROOT/.env}"
export CTB_DB_PATH="${CTB_DB_PATH:-$ROOT/data/ctb.db}"
export MT5_RUNTIME_ROOT="${MT5_RUNTIME_ROOT:-$(dirname "$ROOT")}"

# Auto-trade is deliberately not armed by the launcher. Keep the existing
# broker/account reconciliation and dashboard arming path.

cd "$RELEASE"
exec "$PY" -m ctb.server
