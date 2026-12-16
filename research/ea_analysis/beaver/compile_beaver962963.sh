#!/bin/bash
# Compile l'expert Beaver962963 via MetaEditor sous Wine, sans GUI.
# Un chemin contenant un espace empeche la compilation -> on compile en relatif
# depuis le dossier MT5 (le nom du fichier et ses sous-dossiers n'ont pas d'espace).
set -u
export WINEPREFIX="${WINEPREFIX:-$HOME/Library/Application Support/net.metaquotes.wine.metatrader5}"
APP="/Applications/MetaTrader 5.app/Contents/SharedSupport/wine"
export DYLD_FALLBACK_LIBRARY_PATH="$APP/lib/external"
export PATH="$APP/bin:$PATH"
MT5="$WINEPREFIX/drive_c/Program Files/MetaTrader 5"
D="$MT5/MQL5/Experts/OpenCode/Beaver962963"
REL="./MQL5/Experts/OpenCode/Beaver962963/Beaver962963.mq5"

pkill -f MetaEditor64.exe 2>/dev/null
sleep 1
rm -f "$D/Beaver962963.ex5" "$D/Beaver962963.log"
cd "$MT5" || exit 2
wine MetaEditor64.exe "/compile:$REL" /log >/tmp/me_rel.out 2>&1 &
PID=$!
for i in $(seq 1 90); do kill -0 "$PID" 2>/dev/null || break; sleep 1; done
kill -0 "$PID" 2>/dev/null && kill "$PID"
sleep 1
echo "=== resultat ==="
iconv -f UTF-16 -t UTF-8 "$D/Beaver962963.log" 2>/dev/null | tr -d '\r' | grep -E 'error|warning|Result' | tail -50
echo "=== ex5 ==="
ls -la "$D"/*.ex5 2>/dev/null || echo "PAS DE EX5"
