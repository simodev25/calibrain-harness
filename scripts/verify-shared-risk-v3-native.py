"""Compile and qualify the registry-driven shared guard (SBG3) in isolated MT5 labs only.

Never touches the execution terminal, its profiles or the SBG2 exchange files. EA sources
are copied into the lab and only their guard include line is switched to SharedStopBudgetV3.mqh.
"""
import argparse
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MAIN = (Path.home()/'Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5')
WINE = Path('/Applications/MetaTrader 5.app/Contents/SharedSupport/wine')
EAS = {'GoldForward': 'GOLD.pro', 'EURUSDForward': 'EURUSD.pro', 'GBPUSDForward': 'GBPUSD.pro'}
HARNESSES = {'SharedStopBudgetV3Qualification': 'SBG_SELF_TEST', 'SharedStopBudgetV3GateFixture': 'SBG_GATE'}
ARCHIVE = ROOT/'mql5/releases/SharedStopBudget-SBG2-deploye'
OLD_INCLUDE, NEW_INCLUDE = '#include <OpenCode/SharedStopBudget.mqh>', '#include <OpenCode/SharedStopBudgetV3.mqh>'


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


def v3_source(ea):
    text = (ROOT/f'mql5/Experts/OpenCode/{ea}/{ea}.mq5').read_text()
    if text.count(OLD_INCLUDE) != 1:
        raise ValueError(f'{ea}: guard include not found exactly once')
    return text.replace(OLD_INCLUDE, NEW_INCLUDE)


def compile_all(build):
    stage = build/'mt5'
    env = environment(build/'wine-prefix')
    copy(MAIN/'MetaEditor64.exe', stage/'MetaEditor64.exe')
    copy(MAIN/'MQL5/Include', stage/'MQL5/Include')
    for name in ('SharedStopBudgetMathV3.mqh', 'SharedStopBudgetV3.mqh'):
        copy(ROOT/'mql5/Include/OpenCode'/name, stage/'MQL5/Include/OpenCode'/name)
    targets = {ea: v3_source(ea) for ea in EAS}
    targets.update({name: (ROOT/f'mql5/tests/{name}.mq5').read_text() for name in HARNESSES})
    binaries = {}
    try:
        for name, text in targets.items():
            path = stage/'MQL5/Experts/RiskLabV3'/f'{name}.mq5'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            wine(stage, env, 'MetaEditor64.exe', [f'/compile:./{path.relative_to(stage)}', '/log'],
                 build/f'{name}.wine.log', 90)
            log = path.with_suffix('.log').read_text('utf-16', errors='replace')
            result = next((line for line in log.splitlines() if line.startswith('Result:')), '')
            print(name, result, flush=True)
            if 'Result: 0 errors, 0 warnings' not in result or not path.with_suffix('.ex5').is_file():
                raise RuntimeError(log[-4000:])
            binaries[name] = path.with_suffix('.ex5')
    finally:
        subprocess.run([str(WINE/'bin/wineserver'), '-k'], cwd=stage, env=env, capture_output=True, timeout=10)
    return binaries


def load_lab(temp, lab):
    spec = importlib.util.spec_from_file_location('fixture', ROOT/'scripts/run-forward-risk-tester-fixture.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.get_lab(temp, lab)


def preflight():
    """Only the demo execution terminal may run, and it must stay the production one."""
    rows = subprocess.run(['pgrep', '-lf', r'^\./(terminal64|metatester64|metaeditor64)\.exe '],
                          capture_output=True, text=True).stdout.splitlines()
    if len(rows) != 1 or ' /profile:VigiePartage2' not in rows[0]:
        raise RuntimeError(f'unexpected MT5 processes: {rows}')
    pid = rows[0].split()[0]
    cwd = subprocess.check_output(['lsof', '-a', '-p', pid, '-d', 'cwd', '-Fn'], text=True).splitlines()
    if f'n{MAIN.resolve()}' not in cwd:
        raise RuntimeError('execution terminal identity changed')
    return pid


def run_tester(stage, prefix, out, binary, symbol, start, end, report, inputs=''):
    tag = 'sbg3_'+out.name.rsplit('-', 1)[1]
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
                   'ReplaceReport=0\nShutdownTerminal=1\n' + (f'[TesterInputs]\n{inputs}\n' if inputs else ''),
                   encoding='ascii')
    logs = stage/'Tester'
    before = {p: p.stat().st_size for p in logs.glob('**/*.log')}
    pid = preflight()
    with (out/f'{report}.wine.log').open('wb') as log:
        result = subprocess.run([str(WINE/'bin/wine'), './terminal64.exe', '/portable',
                                 '/config:Z:'+str(ini).replace('/', '\\')], cwd=stage, env=environment(prefix),
                                stdout=log, stderr=subprocess.STDOUT, timeout=600)
    if preflight() != pid:
        raise RuntimeError('execution terminal changed during the lab run')
    journal = '\n'.join(p.read_bytes()[before.get(p, 0):].decode('utf-16-le', errors='replace')
                        for p in sorted(logs.glob('**/*.log')))
    (out/f'{report}.journal.log').write_text(journal)
    html = stage/f'{tag}_{report}.htm'
    if html.is_file():
        shutil.copy2(html, out/f'{report}.htm')
    return result.returncode, journal, out/f'{report}.htm'


def deals(html):
    spec = importlib.util.spec_from_file_location('ny45', Path.home()/'projetPreso/mt5/tests/check_ny45_report.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows = module.extract_ny45(html)['deals']
    keys = ('Time', 'Symbol', 'Type', 'Direction', 'Volume', 'Price', 'Commission', 'Swap', 'Profit', 'Balance')
    return [tuple(r[k] for k in keys) for r in rows]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--temp-root', type=Path, required=True)
    parser.add_argument('--lab', type=Path, help='existing authorized isolated tester lab with the September 2024 data')
    parser.add_argument('--window', nargs=2, default=('2024.09.02', '2024.09.07'))
    args = parser.parse_args()
    temp = args.temp_root.resolve(strict=True)
    build = Path(tempfile.mkdtemp(prefix='partage-risque-v3-', dir=temp))
    print('Compilation :', build, flush=True)
    binaries = compile_all(build)
    if not args.lab:
        return
    stage, prefix = load_lab(temp, args.lab)
    out = Path(tempfile.mkdtemp(prefix='partage-risque-v3-testeur-', dir=temp))
    print('Preuves Testeur :', out, flush=True)
    for name, marker in HARNESSES.items():
        code, journal, _ = run_tester(stage, prefix, out, binaries[name], 'EURUSD.pro', '2024.09.02', '2024.09.03', name)
        lines = [line for line in journal.splitlines() if marker in line or 'robot absent du registre' in line]
        print(name, *lines[-3:], sep='\n', flush=True)
        if code or f'{marker}_PASS' not in journal or f'{marker}_FAIL' in journal:
            raise RuntimeError(f'{name} did not pass: {out}')
        if name.endswith('GateFixture') and 'robot absent du registre' not in journal:
            raise RuntimeError('absent robot refusal not journaled')
    for ea, symbol in EAS.items():
        old_bin = out/'deployed'/f'{ea}.ex5'
        copy(ARCHIVE/f'{ea}.ex5', old_bin)
        results = []
        for label, binary in (('deploye', old_bin), ('v3', binaries[ea])):
            code, _, html = run_tester(stage, prefix, out, binary, symbol, *args.window, f'{ea}-{label}',
                                       'InpSharedStopBudget=false||false||0||true||N')
            if code or not html.is_file():
                raise RuntimeError(f'{ea} {label}: no tester report')
            results.append(deals(html))
        same = results[0] == results[1]
        trades = sum(1 for r in results[0] if r[3] == 'in')
        print(f'{ea}: {trades} entrées, deals identiques={same}', flush=True)
        if not same:
            raise RuntimeError(f'{ea}: v3 build differs from the deployed binary with the guard disabled')


if __name__ == '__main__':
    main()
