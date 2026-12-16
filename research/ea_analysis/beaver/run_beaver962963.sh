#!/bin/bash
# Lance le testeur MT5 (GOLD.pro M15, 1 minute OHLC) sur la fenetre d'acceptation.
# MT5 est mono-instance : on ferme un eventuel terminal64 (le testeur ne trade
# pas ; verifier que le compte demo est a plat) puis on relance via /config.
set -u
export WINEPREFIX="${WINEPREFIX:-$HOME/Library/Application Support/net.metaquotes.wine.metatrader5}"
APP="/Applications/MetaTrader 5.app/Contents/SharedSupport/wine"
export DYLD_FALLBACK_LIBRARY_PATH="$APP/lib/external"
export PATH="$APP/bin:$PATH"
MT5="$WINEPREFIX/drive_c/Program Files/MetaTrader 5"
# Chemin Windows (Z: = /) vers la config du depot ; ne doit pas contenir d'espace.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"          # .../calibrain-harness
INI="${ROOT}/ea_analysis/tester_beaver962963.ini"
WININI="Z:${INI//\//\\}"

echo "== fermeture du terminal en cours =="
pkill -f 'terminal64.exe' 2>/dev/null
sleep 8
if pgrep -f 'terminal64.exe' >/dev/null; then pkill -9 -f 'terminal64.exe'; sleep 3; fi
pgrep -f 'terminal64.exe' >/dev/null && { echo "terminal encore vivant"; exit 3; }

echo "== lancement du testeur ($WININI) =="
cd "$MT5" || exit 2
wine terminal64.exe "/config:$WININI" >/tmp/term_beaver.out 2>&1
echo "== testeur termine, code=$? =="
