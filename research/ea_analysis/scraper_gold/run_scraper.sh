#!/bin/bash
# Run the Scraper Gold expert headless in the MT5 tester (isolated, demo).
# MT5 is mono-instance: close any terminal64 first (user-approved), then relaunch
# with /config. ShutdownTerminal=1 closes it when the test finishes.
# Set INI/REPORT via env to run a different window or slot.
set -u
export WINEPREFIX="${WINEPREFIX:-$HOME/Library/Application Support/net.metaquotes.wine.metatrader5}"
APP="/Applications/MetaTrader 5.app/Contents/SharedSupport/wine"
export DYLD_FALLBACK_LIBRARY_PATH="$APP/lib/external"
export PATH="$APP/bin:$PATH"
MT5="$WINEPREFIX/drive_c/Program Files/MetaTrader 5"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"          # .../calibrain-harness
INI="${INI:-${ROOT}/ea_analysis/tester_scraper_gold_6m.ini}"
WININI="Z:${INI//\//\\}"

echo "== close running terminal =="
pkill -f 'terminal64.exe' 2>/dev/null
sleep 6
pgrep -f 'terminal64.exe' >/dev/null && { pkill -9 -f 'terminal64.exe'; sleep 3; }
pgrep -f 'terminal64.exe' >/dev/null && { echo "terminal still alive"; exit 3; }

echo "== launch tester ($WININI) =="
cd "$MT5" || exit 2
wine terminal64.exe "/config:$WININI" >/tmp/term_scraper.out 2>&1
echo "== tester finished, code=$? =="
