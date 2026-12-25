"""One-month real-tick replay of GBPUSDForward in the isolated OANDA tester lab.

The deployed SBG2 source is compiled unmodified and runs solo with the shared
guard disabled (a solo tester run has no registry to serve it). Two risk
settings are replayed on the same window: the demo chart input (1.00 %) and the
current SBG3 share (0.50 %). Never touches the execution terminal, its profile
or the SBG2 exchange files.
"""
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
MAIN = (Path.home()/'Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5')
WINE = Path('/Applications/MetaTrader 5.app/Contents/SharedSupport/wine')
EA = 'GBPUSDForward'
SYMBOL = 'GBPUSD.pro'
MAGIC = 2026122108
RISKS = ('1.00', '0.50')


def copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    (shutil.copytree if src.is_dir() else shutil.copy2)(src, dest)


def wine(stage, env, exe, args, log, timeout):
    with log.open('wb') as output:
        return subprocess.run([str(WINE/'bin/wine'), f'./{exe}', '/portable', *args], cwd=stage,
                              env=env, stdout=output, stderr=subprocess.STDOUT, timeout=timeout)


def environment(prefix):
    return dict(os.environ, WINEPREFIX=str(prefix), WINEDEBUG='-all', WINEDLLOVERRIDES='mscoree,mshtml=',
                DYLD_FALLBACK_LIBRARY_PATH=str(WINE/'lib/external'), PATH=f'{WINE / "bin"}:{os.environ["PATH"]}')


def compile_ea(build, ea):
    """Compile the repo EA source unmodified in a fresh build stage."""
    stage = build/'mt5'
    env = environment(build/'wine-prefix')
    copy(MAIN/'MetaEditor64.exe', stage/'MetaEditor64.exe')
    copy(MAIN/'MQL5/Include', stage/'MQL5/Include')
    copy(ROOT/'mql5/Include/OpenCode', stage/'MQL5/Include/OpenCode')
    path = stage/'MQL5/Experts/forward-month'/f'{ea}.mq5'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text((ROOT/f'mql5/Experts/OpenCode/{ea}/{ea}.mq5').read_text())
    try:
        wine(stage, env, 'MetaEditor64.exe', [f'/compile:./{path.relative_to(stage)}', '/log'],
             build/f'{ea}.wine.log', 90)
        log = path.with_suffix('.log').read_text('utf-16', errors='replace')
        result = next((line for line in log.splitlines() if line.startswith('Result:')), '')
        print(ea, result, flush=True)
        if 'Result: 0 errors, 0 warnings' not in result or not path.with_suffix('.ex5').is_file():
            raise RuntimeError(log[-4000:])
    finally:
        subprocess.run([str(WINE/'bin/wineserver'), '-k'], cwd=stage, env=env, capture_output=True, timeout=10)
    return path.with_suffix('.ex5')


def mt5_processes():
    rows = subprocess.run(['ps', '-axo', 'pid=,command='], capture_output=True, text=True).stdout.splitlines()
    out = []
    for row in rows:
        _, sep, cmd = row.partition(' ')
        if sep and any(exe in cmd for exe in ('terminal64.exe', 'metatester64.exe', 'metaeditor64.exe')):
            out.append((int(_), cmd))
    return out


def lsof_cwd(pid):
    try:
        rows = subprocess.check_output(['lsof', '-a', '-p', str(pid), '-d', 'cwd', '-Fn'],
                                       text=True, stderr=subprocess.DEVNULL).splitlines()
        return next((r[1:] for r in rows if r.startswith('n')), '')
    except subprocess.CalledProcessError:
        return ''


def preflight(lab, require_exec=True):
    """The production terminal must be up (when required); no tester in this lab."""
    procs = mt5_processes()
    exec_pids = [pid for pid, cmd in procs if 'terminal64.exe' in cmd and lsof_cwd(pid) == str(MAIN.resolve())]
    if require_exec and not exec_pids:
        raise RuntimeError('aucun terminal d\'exécution portable (cwd = MAIN)')
    lab_testers = [p for p in procs if 'metatester64.exe' in p[1] and str(lab) in p[1]]
    if lab_testers:
        raise RuntimeError(f'tester already running in this lab: {lab_testers}')
    strays = sorted((p, c[:120]) for p, c in procs if 'metatester64.exe' in c or 'metaeditor64.exe' in c)
    return exec_pids, strays


def postflight(lab, strays_before):
    """Lab clean (no terminal/tester/editor left); the production terminal is
    the owner's business — it may be restarted concurrently, so only recorded."""
    for _ in range(20):
        if not any('terminal64.exe' in cmd and str(lab) in cmd for _, cmd in mt5_processes()):
            break
        time.sleep(1)
    procs = mt5_processes()
    leftovers = [cmd[:120] for _, cmd in procs
                 if ('metatester64.exe' in cmd or 'metaeditor64.exe' in cmd) and str(lab) in cmd]
    if leftovers:
        subprocess.run([str(WINE/'bin/wineserver'), '-k'], cwd=lab, env=environment(lab/'wine-prefix'),
                       capture_output=True, timeout=10)
        time.sleep(2)
        procs = mt5_processes()
    still = [cmd[:120] for _, cmd in procs if str(lab) in cmd
             and any(exe in cmd for exe in ('metatester64.exe', 'metaeditor64.exe', 'terminal64.exe'))]
    if still:
        raise RuntimeError(f'lab processes left behind: {still}')
    exec_pids, strays_after = preflight(lab, require_exec=False)
    if [p for p, _ in strays_after] != [p for p, _ in strays_before]:
        raise RuntimeError(f'stray set changed: before={strays_before} after={strays_after}')
    print(f"terminal d'exécution : {len(exec_pids)} incarnations présentes (redémarrages du propriétaire tolérés)",
          flush=True)


def run_tester(stage, prefix, out, binary, start, end, report, inputs, symbol):
    tag = 'fwdmonth_'+out.name.rsplit('-', 1)[1]
    folder = stage/'MQL5/Experts'/tag
    if folder.resolve() != folder:
        raise ValueError('lab destination is linked elsewhere')
    folder.mkdir(exist_ok=True)
    shutil.copy2(binary, folder/binary.name)
    ini = out/f'{report}.ini'
    ini.write_text('[Experts]\nEnabled=0\nAllowLiveTrading=0\nAllowDllImport=0\n[Tester]\n'
                   f'Expert={tag}\\{binary.name}\nSymbol={symbol}\nPeriod=M15\nOptimization=0\nModel=4\n'
                   f'FromDate={start}\nToDate={end}\nForwardMode=0\nDeposit=10000\nCurrency=EUR\nLeverage=100\n'
                   f'ExecutionMode=100\nVisual=0\nUseLocal=1\nUseRemote=0\nUseCloud=0\nReport={tag}_{report}\n'
                   'ReplaceReport=0\nShutdownTerminal=1\n'
                   f'[TesterInputs]\n{inputs}\n', encoding='ascii')
    logs = stage/'Tester'
    before = {p: p.stat().st_size for p in logs.glob('**/*.log')}
    exec_pids, strays = preflight(stage.parent, require_exec=False)
    if not exec_pids:
        print("avertissement : terminal d'exécution momentanément absent (redémarrage en cours) — "
              "le lab est isolé, le test continue", flush=True)
    try:
        with (out/f'{report}.wine.log').open('wb') as log:
            result = subprocess.run([str(WINE/'bin/wine'), './terminal64.exe', '/portable',
                                     '/config:Z:'+str(ini).replace('/', '\\')], cwd=stage,
                                    env=environment(prefix), stdout=log, stderr=subprocess.STDOUT, timeout=600)
    finally:
        postflight(stage.parent, strays)
    journal = '\n'.join(p.read_bytes()[before.get(p, 0):].decode('utf-16-le', errors='replace')
                        for p in sorted(logs.glob('**/*.log')))
    (out/f'{report}.journal.log').write_text(journal)
    html = stage/f'{tag}_{report}.htm'
    if result.returncode or not html.is_file():
        raise RuntimeError(f'{report}: no tester report (code {result.returncode}): {out}')
    shutil.copy2(html, out/f'{report}.htm')
    return journal


def load_deals_module():
    spec = importlib.util.spec_from_file_location('ny45', Path.home()/'projetPreso/mt5/tests/check_ny45_report.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def deals(html):
    rows = load_deals_module().extract_ny45(html)['deals']
    keys = ('Time', 'Symbol', 'Type', 'Direction', 'Volume', 'Price', 'Commission', 'Swap', 'Profit', 'Balance')
    return [tuple(row[k] for k in keys) for row in rows]


def stats(rows):
    def num(text):
        return float(str(text).replace('\u202f', '').replace('\xa0', '').replace(' ', ''))
    ins = [r for r in rows if r[3] == 'in']
    outs = [r for r in rows if r[3] == 'out']
    def money(row):
        return sum(num(row[i]) for i in (6, 7, 8))
    net = sum(money(r) for r in outs)
    wins = [r for r in outs if money(r) > 0]
    losses = [r for r in outs if money(r) < 0]
    gross_win = sum(money(r) for r in wins)
    gross_loss = sum(money(r) for r in losses)
    pf = gross_win/abs(gross_loss) if gross_loss else float('inf')
    deposit = num(outs[0][9]) - money(outs[0]) if outs else 0.0
    peak, dd = deposit, 0.0
    for row in outs:
        balance = num(row[9])
        peak = max(peak, balance)
        dd = max(dd, peak - balance)
    by_day = {}
    for row in ins:
        by_day[row[0][:10]] = by_day.get(row[0][:10], 0) + 1
    return dict(deposit=deposit, entries=len(ins), closed=len(outs), net=net, pf=pf,
                wins=len(wins), losses=len(losses), dd=dd, dd_pct=100*dd/peak if peak else 0.0,
                days=by_day, volume=sum(num(r[4]) for r in outs))


def check_journal(journal, risk, ea, version, symbol):
    assert 'SBG_MODE' not in journal, 'le garde ne doit pas tourner en solo testeur'
    assert f'v{version}: risque={risk}%' in journal, 'bannière absente'
    sync = [line for line in journal.splitlines() if 'history ticks synchronized' in line and symbol in line]
    print('  ticks :', sync[-1].split('\t')[-1][:120] if sync else '?', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--temp-root', type=Path, required=True)
    parser.add_argument('--lab', type=Path, required=True)
    parser.add_argument('--start', default='2026.11.01')
    parser.add_argument('--end', default='2026.12.01')
    parser.add_argument('--risks', default=','.join(RISKS), help='risques à rejouer, séparés par des virgules')
    parser.add_argument('--ea', default=EA)
    parser.add_argument('--symbol', default=SYMBOL)
    parser.add_argument('--magic', type=int, default=MAGIC)
    parser.add_argument('--version', default='1.15')
    args = parser.parse_args()
    temp = args.temp_root.resolve(strict=True)
    lab = args.lab
    spec = importlib.util.spec_from_file_location('fixture', ROOT/'scripts/run-forward-risk-tester-fixture.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    stage, prefix = module.get_lab(temp, lab)
    build = Path(tempfile.mkdtemp(prefix='forward-month-build-', dir=temp))
    print('Compilation :', build, flush=True)
    binary = compile_ea(build, args.ea)
    out = Path(tempfile.mkdtemp(prefix='forward-month-testeur-', dir=temp))
    print('Preuves Testeur :', out, flush=True)
    risks = args.risks.split(',')
    results = {}
    for risk in risks:
        report = f'{args.ea.lower()}-{args.start[5:7]}{args.start[:4]}-r{risk.replace(".", "")}'
        inputs = (f'InpRiskPercent={risk}||0.05||0.05||5.0||N\n'
                  f'InpMagic={args.magic}||1||1||{args.magic}||N\n'
                  'InpSharedStopBudget=false||false||0||true||N')
        journal = run_tester(stage, prefix, out, binary, args.start, args.end, report, inputs, args.symbol)
        check_journal(journal, risk, args.ea, args.version, args.symbol)
        rows = deals(out/f'{report}.htm')
        results[risk] = (rows, stats(rows))
        s = results[risk][1]
        print(f"risque {risk} % : {s['entries']} entrées, {s['closed']} sorties, net {s['net']:+.2f} EUR, "
              f"PF {s['pf']:.2f}, gains {s['wins']}, pertes {s['losses']}, "
              f"DD {s['dd']:.2f} EUR ({s['dd_pct']:.2f} %), volume total {s['volume']:.2f} lots", flush=True)
        print('  jours :', ' '.join(f'{d[5:]}:{n}' for d, n in sorted(s['days'].items())), flush=True)
    if len(risks) == 2:
        ident = lambda rows: [(r[0], r[2], r[3], r[5]) for r in rows]
        if ident(results[risks[0]][0]) != ident(results[risks[1]][0]):
            raise RuntimeError('les deux risques ne produisent pas les mêmes entrées/sorties')
        print('deals identiques entre les deux risques : oui', flush=True)
    (out/'resume.txt').write_text(
        '\n'.join(f"risque {r} % : {results[r][1]['entries']} entrées, net {results[r][1]['net']:+.2f} EUR, "
                  f"PF {results[r][1]['pf']:.2f}, DD {results[r][1]['dd']:.2f} EUR" for r in risks),
        encoding='utf-8')


if __name__ == '__main__':
    main()
