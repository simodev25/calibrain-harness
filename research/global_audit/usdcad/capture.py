"""Host launcher for bound, read-only MT5 SDK capture; run from repo root."""
import argparse
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

from common import CACHE, HERE, ROOT, pin

sys.path.insert(0, str(ROOT))
from ctb.config import load_settings


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode', choices=['bars', 'quotes'])
    args = ap.parse_args()
    pin()
    s = load_settings()
    assert (s.mt5_timezone, s.mt5_timezone_server) == ('Europe/Warsaw', 'OANDATMS-MT5')
    with sqlite3.connect((ROOT / 'data/ctb.db').as_uri() + '?mode=ro', uri=True) as db:
        (scope,), = db.execute("select distinct market_id from trades where venue='mt5'")
    CACHE.mkdir(parents=True, exist_ok=True)
    runtime = Path(os.getenv('MT5_RUNTIME_ROOT', ROOT.parent))
    cmd = ['/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine',
           str(runtime / '.runtime/python-windows/python.exe'), '-u', str(HERE / 'history.py'),
           args.mode, s.mt5_timezone, s.mt5_timezone_server, scope]
    env = dict(os.environ, WINEDEBUG='-all', WINEPREFIX=os.getenv('MT5_WINEPREFIX', str(
        Path.home() / 'Library/Application Support/net.metaquotes.wine.metatrader5')))
    subprocess.run(cmd, env=env, cwd=ROOT, check=True, timeout=900)
