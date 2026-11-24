#!/bin/bash
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
RUNTIME="${MT5_RUNTIME_ROOT:-$(dirname "$REPO")}"
WINE="/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine"
export WINEPREFIX="${MT5_WINEPREFIX:-$HOME/Library/Application Support/net.metaquotes.wine.metatrader5}"
export WINEDEBUG=-all
export PYTHONUNBUFFERED=1
if [[ ! -x "$WINE" || ! -f "$RUNTIME/.runtime/python-windows/python.exe" ]]; then
  echo "MT5 Wine/Python runtime missing. Configure CTB_MT5_COMMAND and CTB_MT5_ARGS for your installation." >&2
  exit 1
fi
exec "$WINE" "$RUNTIME/.runtime/python-windows/python.exe" -u "$REPO/scripts/mt5_mcp_server.py"
