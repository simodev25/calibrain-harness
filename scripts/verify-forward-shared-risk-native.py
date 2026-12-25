"""Compile shared-budget EAs and the no-order tester harness in a fresh Wine prefix."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MAIN = Path.home()/'Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5'
WINE = Path('/Applications/MetaTrader 5.app/Contents/SharedSupport/wine')
EAS = ('GoldForward', 'EURUSDForward', 'GBPUSDForward')
HARNESSES = ('SharedStopBudgetQualification', 'SharedStopBudgetBrokerFixture', 'SharedStopBudgetGateFixture')


def copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(src, dest)
    else:
        shutil.copy2(src, dest)


def run_binary(stage, env, exe, args, log, timeout):
    with log.open('wb') as output:
        return subprocess.run([str(WINE/'bin/wine'), f'./{exe}', '/portable', *args], cwd=stage,
                              env=env, stdout=output, stderr=subprocess.STDOUT, timeout=timeout)


def compile_targets(stage, lab, env):
    copy(MAIN/'MetaEditor64.exe', stage/'MetaEditor64.exe')
    copy(MAIN/'MQL5/Include', stage/'MQL5/Include')
    for path in (ROOT/'mql5/Include/OpenCode').glob('SharedStopBudget*.mqh'):
        copy(path, stage/'MQL5/Include/OpenCode'/path.name)
    sources = [ROOT/f'mql5/Experts/OpenCode/{ea}/{ea}.mq5' for ea in EAS]
    sources.extend(ROOT/f'mql5/tests/{name}.mq5' for name in HARNESSES)
    for source in sources:
        path = Path('MQL5/Experts/RiskLab')/source.name
        copy(source, stage/path)
        run_binary(stage, env, 'MetaEditor64.exe', [f'/compile:./{path}', '/log'], lab/(source.stem+'.wine.log'), 60)
        log = (stage/path).with_suffix('.log').read_text('utf-16', errors='replace')
        result = next((line for line in log.splitlines() if line.startswith('Result:')), '')
        print(source.name, result, flush=True)
        if 'Result: 0 errors, 0 warnings' not in result or not (stage/path).with_suffix('.ex5').is_file():
            raise RuntimeError(log[-4000:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--temp-root', type=Path, required=True)
    args = parser.parse_args()
    temp = args.temp_root.resolve(strict=True)
    lab = Path(tempfile.mkdtemp(prefix='partage-risque-', dir=temp))
    stage = lab/'mt5'
    stage.mkdir()
    print('Laboratoire :', lab, flush=True)
    env = dict(os.environ, WINEPREFIX=str(lab/'wine-prefix'), WINEDEBUG='-all', WINEDLLOVERRIDES='mscoree,mshtml=',
               DYLD_FALLBACK_LIBRARY_PATH=str(WINE/'lib/external'), PATH=f'{WINE / "bin"}:{os.environ["PATH"]}')
    try:
        compile_targets(stage, lab, env)
    finally:
        subprocess.run([str(WINE/'bin/wineserver'), '-k'], cwd=stage, env=env, capture_output=True, timeout=6)


if __name__ == '__main__':
    main()
