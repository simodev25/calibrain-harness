#!/usr/bin/env bash
# Restart the Calibrain engine on a given release, with a CLEAN environment.
#
# Why this exists: the engine is not supervised by launchd, so killing it leaves
# the system down. An earlier ad-hoc restart rebuilt the environment by splitting
# `ps eww` output on spaces; the result broke the dynamic linker and every attempt
# died with a pydantic_core ImportError. The engine must be started with a small,
# explicit environment — the rest of the settings come from .env.
#
# Usage:  scripts/restart-engine.sh [RELEASE_DIR]
#         RELEASE_DIR defaults to the release the running engine uses.
set -euo pipefail

H="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${CTB_PYTHON:-/Library/Frameworks/Python.framework/Versions/3.11/Resources/Python.app/Contents/MacOS/Python}"
API="http://127.0.0.1:8800/api/health"
LOG="$H/data/engine-restart.log"

running_pid() { curl -s -m 5 "$API" | sed -E 's/.*"pid": *([0-9]+).*/\1/'; }

OLD_PID="$(running_pid || true)"
RELEASE="${1:-}"
if [[ -z "$RELEASE" && -n "${OLD_PID:-}" ]]; then
    RELEASE="$(lsof -p "$OLD_PID" -a -d cwd 2>/dev/null | tail -1 | awk '{print $NF}')"
fi
[[ -d "$RELEASE/ctb" ]] || { echo "release introuvable : $RELEASE" >&2; exit 1; }
echo "release : $RELEASE"
echo "ancien pid : ${OLD_PID:-aucun}"

[[ -n "${OLD_PID:-}" ]] && kill "$OLD_PID" 2>/dev/null || true
for _ in $(seq 1 60); do kill -0 "${OLD_PID:-0}" 2>/dev/null || break; sleep 1; done

env -i \
  PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:/Library/Frameworks/Python.framework/Versions/3.11/bin" \
  HOME="$HOME" PYTHONDONTWRITEBYTECODE=1 \
  CTB_HOME="$H" CTB_ENV_FILE="$H/.env" CTB_DB_PATH="$H/data/ctb.db" \
  MT5_RUNTIME_ROOT="$(dirname "$H")" \
  CTB_MT5_COMMAND=/bin/bash \
  CTB_MT5_ARGS="[\"$H/data/deploy-smc-review-0_m2gaoq/release/scripts/mt5-mcp.sh\"]" \
  CTB_UI_DIR="$H/data/deploy-smc-m15.XGY5pZvY/release/web-next/out" \
  CTB_WORLD_NEWS_COMMAND="$(dirname "$H")/.runtime/world-intel/venv/bin/world-intel-mcp" \
  CTB_SYMBOL_MODELS='{"GOLD.pro":"scraper-gold","US100.pro":"scraper-us100","US500.pro":"scraper-us500"}' \
  CTB_MT5_SYMBOLS="EURUSD.pro,GBPUSD.pro,CADCHF.pro,EURCAD.pro,EURCHF.pro,EURGBP.pro,EURJPY.pro,GBPCAD.pro,GBPCHF.pro,CHFJPY.pro,AUDCHF.pro,AUDCAD.pro,USDJPY.pro,USDCHF.pro,EURAUD.pro,AUDUSD.pro,USDCAD.pro,GOLD.pro,OILWTI.pro,US100.pro,US500.pro,NATGAS.pro,OILBRNT.pro" \
  CTB_GOLD_EXECUTION=1 CTB_ETH_PILOT_EXECUTION=1 CTB_ETH_PILOT_SHADOW=0 \
  CTB_MT5_ALLOW_TRADING=1 CTB_VENUE=demo CTB_TRADING_ENABLED=0 \
  CTB_DECISION_TF=15 CTB_EXPLORATION=1 CTB_SUPERVISOR_ENABLED=1 \
  CTB_SUPERVISOR_MODEL=deepseek/deepseek-v4.1-flash CTB_NEWS_MODE=shadow \
  CTB_KAIROS_MAX_RPH=2838 CTB_MAX_POSITIONS=20 CTB_MAX_SAME_SIDE=5 \
  CTB_MT5_TIMEZONE=Europe/Warsaw CTB_MT5_TIMEZONE_SERVER=OANDATMS-MT5 CTB_MT5_COMMISSION_BP=0.0 \
  CTB_OPENROUTER_MODEL=typesafe/jev-1.14 CTB_HORIZON_BARS=16 CTB_ATR_TF=60 \
  bash -c "cd '$RELEASE' && exec '$PY' -m ctb.server" >>"$LOG" 2>&1 &
NEW_BG=$!

for _ in $(seq 1 90); do
    PID="$(running_pid || true)"
    if [[ -n "${PID:-}" && "$PID" != "${OLD_PID:-}" ]]; then
        echo "OK — nouveau pid $PID"
        echo "ATTENTION : Auto-trade démarre désarmé ; réarmer via POST /api/trading"
        exit 0
    fi
    sleep 1
done
echo "ÉCHEC : l'API ne répond pas (processus lancé : $NEW_BG). Voir $LOG" >&2
exit 1
