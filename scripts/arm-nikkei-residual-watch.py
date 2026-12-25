"""Arm one next Tokyo observation in the verified, non-trading Wine lab."""

import argparse
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from nikkei_residual_watch import TOKYO, arm_day, read_holidays


def terminals():
    p = subprocess.run(['pgrep','-lf',r'^\./terminal64\.exe '],capture_output=True,text=True)
    if p.returncode not in (0,1):
        raise RuntimeError(p.stderr)
    return p.stdout.splitlines()


def check_lab(base):
    lab=base/'us500-tick-proof-caq7c80g'
    mt,prefix=lab/'mt5',lab/'wine-prefix'
    for path in (lab,mt,prefix,mt/'config/common.ini',mt/'terminal64.exe'):
        if path.resolve(strict=True)!=path or not path.is_relative_to(base):
            raise RuntimeError('not the isolated tester copy')
    cfg=(mt/'config/common.ini').read_text('utf-16').splitlines()
    i=cfg.index('[Experts]')+1
    j=next((k for k in range(i,len(cfg)) if cfg[k].startswith('[')),len(cfg))
    gates={'Enabled','AllowLiveTrading','AllowDllImport'}
    if ({s for s in cfg[i:j] if s.partition('=')[0] in gates}!={f'{k}=0' for k in gates} or
            not {'Login=62644067','Server=OANDATMS-MT5'}<=set(cfg)):
        raise RuntimeError('tester configuration is not trading-disabled')
    if any('<expert>' in p.read_text('utf-16',errors='replace') for p in (mt/'MQL5/Profiles/Charts').rglob('*.chr')):
        raise RuntimeError('a chart in the isolated lab has an EA')
    return mt,prefix


def main(args):
    root=Path(__file__).resolve().parents[1]
    base=args.temp_root.resolve(strict=True)
    out=args.out.resolve(strict=True)
    holidays=args.holidays.resolve(strict=True)
    if not out.is_relative_to(base) or any(out.glob('signal-*.json')):
        raise RuntimeError('use a fresh observation directory under the temporary root')
    supplied=datetime.fromisoformat(args.target)
    if supplied.utcoffset() is None:
        raise ValueError('target must state a timezone or UTC offset')
    target=supplied.astimezone(TOKYO)
    if target.hour!=9 or target.minute!=30 or target.second or target.microsecond:
        raise ValueError('target must be exactly 09:30 Tokyo')
    arm_day(target,read_holidays(holidays,target.date()))
    delay=target.timestamp()-time.time()
    if not 120<=delay<=16*3600:
        raise ValueError('arm just one next Tokyo session, 2 minutes to 16 hours ahead')
    check_lab(base)
    print('ARMÉ :',target.isoformat(),'; dossier',out,'; terminal isolé non démarré',flush=True)
    time.sleep(delay-90)
    if not 0<target.timestamp()-time.time()<=120:
        raise RuntimeError('missed startup window: no catch-up')
    mt,prefix=check_lab(base)
    before=terminals()
    if len(before)!=1 or '/profile:VigiePartage2' not in before[0]:
        raise RuntimeError('unexpected running terminals: no isolated observer started')
    pid=before[0].split()[0]
    prod=(Path.home()/'Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5').resolve(strict=True)
    cwd=subprocess.check_output(['lsof','-a','-p',pid,'-d','cwd','-Fn'],text=True).splitlines()
    if f'n{prod}' not in cwd or mt==prod:
        raise RuntimeError('execution terminal identity changed')
    wine=Path('/Applications/MetaTrader 5.app/Contents/SharedSupport/wine')
    py=Path.home()/'projetPreso/mt5/.runtime/python-windows/python.exe'
    if not py.is_file():raise RuntimeError('Windows Python is unavailable')
    env=dict(os.environ,WINEPREFIX=str(prefix),WINEDEBUG='-all',WINEDLLOVERRIDES='mscoree,mshtml=',
             DYLD_FALLBACK_LIBRARY_PATH=str(wine/'lib/external'),PATH=f'{wine / "bin"}:{os.environ["PATH"]}')
    win=lambda p:'Z:'+str(p).replace('/','\\')
    packet=out/f'signal-{target.date()}.json'
    with (out/'terminal.wine.log').open('xb') as log:
        child=subprocess.Popen([str(wine/'bin/wine'),'./terminal64.exe','/portable'],cwd=mt,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            time.sleep(2)
            subprocess.run([str(wine/'bin/wine'),str(py),'-B',win(root/'scripts/nikkei_residual_watch.py'),
                            '--lab-terminal',win(mt),'--out',win(packet),'--holidays',win(holidays)],
                           env=env,check=True,timeout=140)
        finally:
            if child.poll() is None:child.terminate();child.wait(timeout=20)
    if terminals()!=before or not packet.is_file():
        raise RuntimeError('terminal identity or observation output could not be verified')
    print('RELEVÉ :',packet,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--temp-root',type=Path,required=True)
    p.add_argument('--target',required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--holidays',type=Path,required=True)
    main(p.parse_args())
