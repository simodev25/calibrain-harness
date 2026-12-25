"""Compile the dashboard and optionally render a synthetic chart in a fresh Wine prefix."""
import argparse
from dataclasses import replace
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ctb.market.economic_calendar import parse_weekly
from ctb.portfolio_observer.dashboard import render_panel
from ctb.portfolio_observer.ledger import ClosedTrade, HistoryCoverage, parse_registry, reconcile
from ctb.portfolio_observer.policy import evaluate
from ctb.portfolio_observer.snapshot_file import decode_snapshot

REL = Path('MQL5/Indicators/OpenCode/PortfolioDashboard')
DRIVER = Path('MQL5/Scripts/PortfolioDashboardPreview.mq5')
WIRE_TEST = Path('MQL5/Experts/PortfolioDashboardWireFixture.mq5')


def build_preview(directory):
    now = time.time_ns()//1_000_000_000*1000
    registry = parse_registry(json.loads((ROOT/'configs/portfolio-observer.demo.json').read_text()))
    layout = (ROOT/'configs/portfolio-observer.fixture.json').read_text()
    ledger = reconcile(decode_snapshot(layout, registry, trusted_demo_export=False, now_ms=now), registry)
    week = evaluate(registry, ledger, None, now)['review_utc_ms']
    closed = tuple(ClosedTrade(name, 100+idx*100+i, week-900000+i*3000, pnl, 80)
                   for idx, (name, count, pnl) in enumerate((('GoldForward', 20, -32),
                   ('EURUSDForward', 20, 49), ('GBPUSDForward', 12, 19))) for i in range(count))
    ledger = replace(ledger, closed=closed, history_coverage=HistoryCoverage(registry.since_ms, now, True))
    news = parse_weekly([{'title': 'Inflation américaine (exemple fictif)', 'country': 'USD', 'impact': 'High',
                        'date': datetime.fromtimestamp(now/1000, timezone.utc).isoformat(),
                        'forecast': '', 'previous': ''}], fetched_at=now/1000)
    report = evaluate(registry, ledger, news, now)
    report.update(status='observed', snapshot_utc_ms=now, run_id='1-2-3-4')
    text = render_panel(report, registry, now, version=2)
    (directory/'pd-preview.tsv').write_text(text, encoding='utf-8')
    head, *body = text.splitlines()
    columns = head.split('\t')
    columns[3] = str(now-121000)
    (directory/'pd-expired.tsv').write_text('\n'.join(['\t'.join(columns), *body])+'\n', encoding='utf-8')
    (directory/'pd-preview.enabled').touch()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--temp-root', type=Path, required=True, help='existing parent for the new isolated lab')
    parser.add_argument('--preview', action='store_true', help='run an isolated terminal with Login=0 and trading disabled')
    parser.add_argument('--mt5-install', type=Path, default=Path.home()/
                        'Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5')
    parser.add_argument('--wine', type=Path, default=Path('/Applications/MetaTrader 5.app/Contents/SharedSupport/wine'))
    args = parser.parse_args()
    lab = Path(tempfile.mkdtemp(prefix='vigie-mql5-', dir=args.temp_root.resolve(strict=True)))
    mt5 = lab/'editor'
    mt5.mkdir()
    env = dict(os.environ, WINEPREFIX=str(lab/'wine-prefix'), WINEDEBUG='-all', WINEDLLOVERRIDES='mscoree,mshtml=',
               DYLD_FALLBACK_LIBRARY_PATH=str(args.wine/'lib/external'), PATH=f'{args.wine / "bin"}:{os.environ["PATH"]}')
    exe = args.wine/'bin/wine'
    print('Laboratoire :', lab, flush=True)
    shutil.copy2(args.mt5_install/'MetaEditor64.exe', mt5/'MetaEditor64.exe')
    shutil.copytree(args.mt5_install/'MQL5/Include', mt5/'MQL5/Include')
    shutil.copytree(ROOT/'mql5/Indicators/OpenCode/PortfolioDashboard', mt5/REL, ignore=shutil.ignore_patterns('*.ex5'))

    def compile_target(target):
        with (lab/(target.stem+'-wine.txt')).open('wb') as log:
            subprocess.run([str(exe), './MetaEditor64.exe', '/portable', f'/compile:./{target}', '/log'],
                           cwd=mt5, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=60)
        artifact = (mt5/target).with_suffix('.ex5')
        log = (mt5/target).with_suffix('.log').read_text('utf-16', errors='replace')
        result = next((line for line in log.splitlines() if line.startswith('Result:')), '')
        print(target.name, result, flush=True)
        if not artifact.is_file() or 'Result: 0 errors, 0 warnings' not in result:
            raise RuntimeError(log[-4000:])

    compile_target(REL/'PortfolioDashboard.mq5')
    (mt5/WIRE_TEST).parent.mkdir(exist_ok=True)
    shutil.copy2(ROOT/'mql5/tests'/WIRE_TEST.name, mt5/WIRE_TEST)
    compile_target(WIRE_TEST)
    if not args.preview:
        return 0
    (mt5/DRIVER).parent.mkdir(exist_ok=True)
    shutil.copy2(ROOT/'mql5/tests/PortfolioDashboardPreview.mq5', mt5/DRIVER)
    compile_target(DRIVER)
    shutil.copy2(args.mt5_install/'terminal64.exe', mt5/'terminal64.exe')
    files = mt5/'MQL5/Files'
    files.mkdir(exist_ok=True)
    build_preview(files)
    ini = lab/'preview.ini'
    ini.write_text('[Common]\r\nLogin=0\r\n[Experts]\r\nEnabled=0\r\nAllowLiveTrading=0\r\nAllowDllImport=0\r\n'
                   '[StartUp]\r\nSymbol=EURUSD\r\nPeriod=M15\r\nScript=PortfolioDashboardPreview\r\nShutdownTerminal=1\r\n',
                   encoding='utf-16')
    try:
        with (lab/'terminal-preview.txt').open('wb') as output:
            subprocess.run([str(exe), './terminal64.exe', '/portable', '/config:Z:'+str(ini).replace('/', '\\')],
                           cwd=mt5, env=env, stdout=output, stderr=subprocess.STDOUT, timeout=34)
    except subprocess.TimeoutExpired:
        pass
    finally:
        # Stop only this brand-new, explicitly selected test prefix, never the main prefix.
        subprocess.run([str(args.wine/'bin/wineserver'), '-k'], cwd=mt5, env=env,
                       capture_output=True, timeout=5)
    proof = files/'pd-proof.txt'
    if not proof.is_file():
        for log in sorted((mt5/'logs').glob('*.log'))+sorted((mt5/'MQL5/Logs').glob('*.log')):
            print('\n'.join(log.read_text('utf-16', errors='replace').splitlines()[-12:]))
        raise RuntimeError(f'Le graphique isolé n’a pas exécuté l’aperçu : {lab}')
    result = proof.read_text().strip()
    print('Aperçu natif :', result)
    for name in ('pd-wide.png', 'pd-narrow.png', 'pd-expired.png'):
        if not (files/name).is_file() or (files/name).stat().st_size <= 500:
            raise RuntimeError(f'Capture visuelle absente : {name}')
    return 0 if 'wide=1 narrow=1 stale=1 retired=1' in result else 2


if __name__ == '__main__':
    raise SystemExit(main())
