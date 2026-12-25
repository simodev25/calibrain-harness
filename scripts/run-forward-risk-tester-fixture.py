"""Run an allowlisted tester-only fixture in an existing authenticated OANDA demo lab."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
WINE = Path('/Applications/MetaTrader 5.app/Contents/SharedSupport/wine')
FIXTURES = {'journal': ('SharedStopBudgetQualification', 'SBG_SELF_TEST'),
            'orders': ('SharedStopBudgetBrokerFixture', 'SBG_BROKER_FIXTURE'),
            'gate': ('SharedStopBudgetGateFixture', 'SBG_GATE')}


def get_lab(parent, lab):
    lab = lab.resolve(strict=True)
    stage, prefix = lab/'mt5', lab/'wine-prefix'
    for path in (lab, stage, prefix, stage/'terminal64.exe', stage/'config/common.ini'):
        if not path.is_relative_to(parent) or path.resolve(strict=True) != path:
            raise ValueError(f'not an isolated tester path: {path}')
    cfg = (stage/'config/common.ini').read_text('utf-16').splitlines()
    i = cfg.index('[Experts]')+1
    end = next((j for j in range(i, len(cfg)) if cfg[j].startswith('[')), len(cfg))
    gates = {'Enabled', 'AllowLiveTrading', 'AllowDllImport'}
    if ({s for s in cfg[i:end] if s.partition('=')[0] in gates} != {f'{k}=0' for k in gates} or
            not {'Login=62644067', 'Server=OANDATMS-MT5'} <= set(cfg)):
        raise ValueError('tester lab must use the exact OANDA demo and forbid chart trading')
    for path in (stage/'MQL5/Profiles/Charts').rglob('*.chr'):
        if '<expert>' in path.read_text('utf-16', errors='replace'):
            raise ValueError(f'lab has a chart EA: {path}')
    return stage, prefix


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--temp-root', type=Path, required=True)
    parser.add_argument('--build', type=Path, required=True, help='isolated MetaEditor build root')
    parser.add_argument('--lab', type=Path, required=True, help='existing authorized portable tester lab; never the execution terminal')
    parser.add_argument('--fixture', choices=FIXTURES, required=True)
    args = parser.parse_args()
    parent = args.temp_root.resolve(strict=True)
    stage, prefix = get_lab(parent, args.lab)
    build = args.build.resolve(strict=True)/'mt5'
    if parent not in build.parents:
        parser.error('the fixture build must be in the laboratory temporary root')
    name, marker = FIXTURES[args.fixture]
    source = build/f'MQL5/Experts/RiskLab/{name}.mq5'
    if source.read_bytes() != (ROOT/f'mql5/tests/{name}.mq5').read_bytes() or any(
        path.read_bytes() != (build/'MQL5/Include/OpenCode'/path.name).read_bytes()
        for path in (ROOT/'mql5/Include/OpenCode').glob('SharedStopBudget*.mqh')
    ) or 'Result: 0 errors, 0 warnings' not in source.with_suffix('.log').read_text('utf-16'):
        raise ValueError('the fixture does not match the current verified source build')
    out = Path(tempfile.mkdtemp(prefix='partage-risque-testeur-', dir=parent))
    tag = 'sbg_fixture_'+out.name.rsplit('-', 1)[1]
    fixture_path = stage/'MQL5/Experts'/tag
    if fixture_path.resolve() != fixture_path:
        raise ValueError('test destination is linked outside the lab')
    fixture_path.mkdir()
    artifact = source.with_suffix('.ex5')
    shutil.copy2(artifact, fixture_path/artifact.name)
    end = '2024.09.06' if args.fixture=='orders' else '2024.09.03'
    ini = out/'tester.ini'
    ini.write_text(f'[Experts]\nEnabled=0\nAllowLiveTrading=0\nAllowDllImport=0\n[Tester]\n'
                   f'Expert={tag}\\{artifact.name}\nSymbol=EURUSD.pro\nPeriod=M15\n'
                   f'Optimization=0\nModel=4\nFromDate=2024.09.02\nToDate={end}\n'
                   'ForwardMode=0\nDeposit=10000\nCurrency=EUR\nLeverage=100\nExecutionMode=100\n'
                   f'Visual=0\nUseLocal=1\nUseRemote=0\nUseCloud=0\nReport={tag}\nReplaceReport=0\n'
                   'ShutdownTerminal=1\n', encoding='ascii')
    logs = stage/'Tester'
    before = {p: p.stat().st_size for p in logs.glob('**/*.log')}
    pids = subprocess.run(['pgrep', '-lf', r'^\./terminal64\.exe '], capture_output=True, text=True).stdout.splitlines()
    if len(pids)>1 or (pids and ' /profile:VigieDemo' not in pids[0]):
        raise RuntimeError('another tester appears to be running; run fixtures serially')
    env = dict(os.environ, WINEPREFIX=str(prefix), WINEDEBUG='-all', WINEDLLOVERRIDES='mscoree,mshtml=',
               DYLD_FALLBACK_LIBRARY_PATH=str(WINE/'lib/external'), PATH=f'{WINE / "bin"}:{os.environ["PATH"]}')
    print('Preuves banc MT5 :', out, flush=True)
    with (out/'wine.log').open('wb') as log:
        result = subprocess.run([str(WINE/'bin/wine'), './terminal64.exe', '/portable',
                                 '/config:Z:'+str(ini).replace('/', '\\')], cwd=stage, env=env,
                                stdout=log, stderr=subprocess.STDOUT, timeout=100)
    journal = '\n'.join(p.read_bytes()[before.get(p, 0):].decode('utf-16-le', errors='replace')
                        for p in sorted(logs.glob('**/*.log')))
    (out/'tester-journal.log').write_text(journal)
    print('\n'.join(line for line in journal.splitlines() if marker in line), flush=True)
    report = stage/(tag+'.htm')
    if report.is_file():
        shutil.copy2(report, out/'result.htm')
    if result.returncode or not report.is_file() or f'{marker}_PASS' not in journal or f'{marker}_FAIL' in journal:
        raise RuntimeError(f'the simulated test did not pass: {out}')


if __name__ == '__main__':
    main()
