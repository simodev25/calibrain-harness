"""Host launcher: obtain original market scope read-only, then use native quote_history."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
from contextlib import closing
from prepare import OUT, ROOT, prepare, sha
from scope_pin import check_scope
from ctb.config import load_settings

def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--new-dir',required=True,type=Path);dest=ap.parse_args().new_dir.resolve()
    # Relative path inside this project is portable through Wine without changing the terminal.
    relative=dest.relative_to(ROOT)
    if dest.exists():ap.error('--new-dir must not exist')
    panel=json.loads((OUT/'opportunities.json').read_bytes()); assert panel==prepare()
    ids=[r['id'] for r in panel]
    with closing(sqlite3.connect((ROOT/'data/ctb.db').as_uri()+'?mode=ro',uri=True)) as db:
        rows=list(db.execute('select id,market_id,symbol from decisions where id in ('+','.join('?'*len(ids))+')',ids))
    assert len(rows)==len(panel) and {i:s for i,m,s in rows}=={r['id']:r['symbol'] for r in panel}
    scope,={m for i,m,s in rows}; s=load_settings()
    check_scope(scope,s.mt5_timezone_server,s.mt5_timezone)
    wine='/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine'
    runtime=Path(os.environ.get('MT5_RUNTIME_ROOT',ROOT.parent))
    env={**os.environ,'WINEPREFIX':os.environ.get('MT5_WINEPREFIX',str(Path.home()/'Library/Application Support/net.metaquotes.wine.metatrader5')),
         'WINEDEBUG':'-all','MT5_ALLOW_TRADING':'0','PYTHONUNBUFFERED':'1'}
    subprocess.run([wine,str(runtime/'.runtime/python-windows/python.exe'),'-u','research/global_audit/counterfactual/native.py',
                    s.mt5_timezone,s.mt5_timezone_server,scope,sha(OUT/'PROTOCOL.md'),sha(OUT/'opportunities.json'),str(relative)],
                   env=env,cwd=ROOT,check=True)

if __name__=='__main__': main()
