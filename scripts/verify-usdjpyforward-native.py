"""Qualify the USDJPYForward EA in isolated MT5 labs: compile, then annual trade parity.

Never touches the execution terminal or its files. The parity run compares the EA's tester
deals, guard disabled, with the published annual report of Tokyo Nikkei v0.1 + dollar filter.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
MAIN = (Path.home()/'Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5')
WINE = Path('/Applications/MetaTrader 5.app/Contents/SharedSupport/wine')
EA = ROOT/'mql5/Experts/OpenCode/USDJPYForward'
RELEASE = ROOT/'mql5/releases/TokyoNikkei-v0.1-filtre-dollar'
LAB = 'us500-cadences-qvn4fsid'
ARCHIVE = 'us500-tick-proof-caq7c80g'
SPAN = ('2025.12.24', '2026.12.24')
DEAL_KEYS = ('Time', 'Symbol', 'Type', 'Direction', 'Volume', 'Price', 'Commission', 'Swap', 'Profit', 'Balance')


def sha(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def copy(src, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.is_dir():
        shutil.copytree(src, dest, dirs_exist_ok=True)
    else:
        shutil.copy2(src, dest)


def wine(stage, env, exe, args, log, timeout):
    with log.open('wb') as output:
        return subprocess.run([str(WINE/'bin/wine'), f'./{exe}', '/portable', *args], cwd=stage,
                              env=env, stdout=output, stderr=subprocess.STDOUT, timeout=timeout)


def environment(prefix):
    return dict(os.environ, WINEPREFIX=str(prefix), WINEDEBUG='-all', WINEDLLOVERRIDES='mscoree,mshtml=',
                DYLD_FALLBACK_LIBRARY_PATH=str(WINE/'lib/external'), PATH=f'{WINE / "bin"}:{os.environ["PATH"]}')


def terminals():
    """PIDs of running MetaTrader terminals, identified by their executable name.

    Matching the command line would also match shells and scripts that merely mention
    terminal64.exe, so the executable name is used instead.
    """
    rows = subprocess.run(['ps', '-axo', 'pid=,comm='], capture_output=True, text=True).stdout.splitlines()
    return [int(row.split(None, 1)[0]) for row in rows
            if row.split(None, 1)[-1].strip().endswith('terminal64.exe')]


def preflight():
    """Exactly one execution terminal using the installed data directory; no lab terminal."""
    rows = terminals()
    if len(rows) != 1:
        raise RuntimeError(f'expected a single execution terminal, found: {rows}')
    pid = str(rows[0])
    opened = subprocess.run(['lsof', '-a', '-p', pid, '-Fn'], capture_output=True, text=True).stdout.splitlines()
    if f'n{MAIN.resolve()}/terminal64.exe' not in opened:
        raise RuntimeError('execution terminal identity changed')
    return pid


def tail_logs(logs, before):
    """New text in the tester logs since `before`, tolerant of rotated or truncated files."""
    chunks = []
    for path in sorted(logs.glob('**/*.log')):
        raw = path.read_bytes()
        offset = before.get(path, 0)
        chunks.append(raw[offset if offset <= len(raw) else 0:].decode('utf-16-le', errors='replace'))
    return '\n'.join(chunks)


def substitutions_allowed(strict):
    """A strict replay refuses any substitution; the exploratory run assumes the current month grows."""
    return not strict


SENT = re.compile(r'(\d{4}\.\d{2}\.\d{2}) (\d{2}:\d{2}:\d{2})\s+NK_SENT side=(-?\d+) entry=([\d.]+) '
                  r'stop=([\d.]+) lots=([\d.]+) loss=(-?[\d.]+) equity=([\d.]+)')
DECISION = re.compile(r'(\d{4}\.\d{2}\.\d{2}) \d{2}:\d{2}:\d{2}\s+TR_DECISION (keep|skip) side=(-?\d+)')
COUNTS = re.compile(r'NK_COUNTS observed=(\d+) fx_gaps=(\d+) jp_gaps=(\d+) timing_gaps=(\d+) agreed=(\d+) '
                    r'keep=(\d+) skip=(\d+) missing=(\d+) unsynced=(\d+) sent=(\d+) opened=(\d+) errors=(\d+) '
                    r'close_errors=(\d+) closed_races=(\d+)')


def audit_guarded_run(rows, journal):
    """Audit a guarded tester run against the invariants the note claims.

    The guard may only reduce the EA's request, every entry must be a logged send,
    every logged send must be an entry, and every exit must be the timed one or the stop.
    """
    sends = []
    for match in SENT.finditer(journal):
        row = (match.group(1), match.group(3), float(match.group(4)), float(match.group(5)),
               float(match.group(6)), float(match.group(7)), float(match.group(8)))
        if row not in sends:
            sends.append(row)
    counters = [tuple(int(g) for g in m.groups()) for m in COUNTS.finditer(journal)]
    assert counters, 'aucun compteur NK_COUNTS dans le journal du banc'
    observed, fx_gaps, jp_gaps, timing_gaps, agreed, keep, skip, missing, unsynced, sent, opened, errors, \
        close_errors, closed_races = counters[-1]
    entries = [row for row in rows if row[3] == 'in']
    exits = [row for row in rows if row[3] == 'out']
    refusal_lines = {line.split('\t')[-1].strip() for line in journal.splitlines()
                     if 'SBG entrée refusée' in line or 'NK_OPEN_REFUSED' in line}
    refusals = len(refusal_lines)
    assert agreed == keep + skip + missing + unsynced, \
        f'signaux accordes mal decomptes : {agreed} != {keep}+{skip}+{missing}+{unsynced}'
    assert keep == len(entries) + refusals, \
        f'chaque entree doit etre appariee a un envoi ou a un refus : retenus={keep} entrees={len(entries)} refus={refusals}'
    assert sent == opened == len(entries) == len(sends), \
        f'chaque envoi doit etre apparie a une entree : sent={sent} opened={opened} entrees={len(entries)} envois={len(sends)}'
    assert len(exits) == len(entries), f'chaque entree doit avoir sa sortie : {len(exits)} sorties, {len(entries)} entrees'
    assert errors == 0 and close_errors == 0, (errors, close_errors)
    for day, side, entry, stop, lots, loss, equity in sends:
        assert abs(stop - (entry - int(side) * 0.20)) < 1e-6, f'stop a 20 pips attendu : {day} {entry} {stop}'
        assert loss <= equity * 0.005 + 1e-6, f'risque au-dessus de la part : {day} {loss} > {equity * 0.005}'
        assert loss <= equity * 0.02 + 1e-6, f'risque au-dessus du plafond global : {day}'
        assert lots > 0
    for entry, exit_ in zip(entries, exits):
        assert entry[0][:10] == exit_[0][:10], f'cloture hors de la seance : {entry[0]} {exit_[0]}'
        delta = (seconds(exit_[0]) - seconds(entry[0]))
        price, level = float(exit_[5]), float(entry[5])
        stopped = abs(price - (level - 0.20)) < 0.05 or abs(price - (level + 0.20)) < 0.05
        assert 0 < delta, f'sortie avant entree : {entry[0]} {exit_[0]}'
        assert stopped or 895 <= delta <= 915, f'sortie ni stop ni temporisee : {entry[0]} delta={delta}'
    return dict(entries=len(entries), refusals=refusals, agreed=agreed, keep=keep, sent=sent)


def seconds(stamp):
    from datetime import datetime
    return int(datetime.strptime(stamp, '%Y.%m.%d %H:%M:%S').timestamp())


def retained_days(journal):
    """(jour, sens) des signaux retenus par le filtre dollar, dedupliques."""
    return {(match.group(1), match.group(3)) for match in DECISION.finditer(journal) if match.group(2) == 'keep'}


def deals(html):
    spec = importlib.util.spec_from_file_location('ny45', Path.home()/'projetPreso/mt5/tests/check_ny45_report.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows = module.extract_ny45(html)['deals']
    return [tuple(row[k] for k in DEAL_KEYS) for row in rows]


FIXTURE_SETUP = '''
bool FixtureBudget()
  {
   // The tester clock advances; the allocation must be refreshed at every attempt.
   const long stamp=(long)TimeGMT()*1000,broker=(long)TimeCurrent()*1000;
   const string wire="SBG3\\t62644067\\tOANDATMS-MT5\\tEUR\\t"+(string)stamp+"\\t2000000\\tneutral\\t"+
                     (string)broker+"\\t4\\n2026122010\\tGOLD.pro\\t500000\\n2026122007\\tEURUSD.pro\\t500000\\n"
                     "2026122108\\tGBPUSD.pro\\t500000\\n2026122401\\tUSDJPY.pro\\t500000\\nEND\\n";
   const int budget=FileOpen(SBG_DIR+SBG_BUDGET_FILE,FILE_WRITE|FILE_BIN|FILE_ANSI);
   if(budget==INVALID_HANDLE) return false;
   const bool written=FileWriteString(budget,wire)==(uint)StringLen(wire);
   FileClose(budget);
   return written;
  }

bool FixtureBoot()
  {
   const int marker=FileOpen(SBG_MARKER,FILE_WRITE|FILE_BIN);
   if(marker==INVALID_HANDLE) return false;
   const bool sealed=FileWriteLong(marker,SBG_SEAL)==8;
   FileClose(marker);
   if(!sealed) return false;
   CSBGJournal boot;
   if(!boot.Open(SBG_DIR+SBG_JOURNAL_FILE,true)) return false;
   boot.Release();
   return true;
  }

'''


def guard_run(stage, env, out, pid, source):
    """Annual window with the guard active and a four-robot fixture budget (tester-only build)."""
    text = source.read_text()
    assert text.count('#include <OpenCode/SharedStopBudgetV3.mqh>') == 1
    text = text.replace('#include <OpenCode/SharedStopBudgetV3.mqh>',
                        '#define SBG_GATE_TESTER_ONLY\n#include <OpenCode/SharedStopBudgetV3.mqh>')
    assert text.count('void OnTick()') == 1
    text = text.replace('void OnTick()\n  {\n', 'void OnTick()\n  {\n   static bool ready=false;\n'
                        '   if(!ready) { ready=true; if(!FixtureBoot()) { Print("FIXTURE_SETUP_FAIL"); return; } }\n')
    old_entry = '   if(GuardRequired())\n     {\n      lots=g_shared_budget.Begin('
    assert text.count(old_entry) == 1
    text = text.replace(old_entry, '   if(GuardRequired())\n     {\n'
                        '      if(!FixtureBudget()) { Print("FIXTURE_SETUP_FAIL"); return; }\n'
                        '      lots=g_shared_budget.Begin(')
    text = text.replace('CTrade            g_trade;', FIXTURE_SETUP + 'CTrade            g_trade;')
    guarded = stage/'MQL5/Experts/RiskLabV3/USDJPYForward/USDJPYForwardGuard.mq5'
    guarded.write_text(text)
    (out/'USDJPYForwardGuard.mq5').write_text(text)
    # Le journal du garde est local au laboratoire : on repart d'un etat neuf a chaque essai.
    fixture_dir = stage/'MQL5/Files/SBGGateFixture'
    if fixture_dir.is_dir():
        shutil.rmtree(fixture_dir)
    wine(stage, env, 'MetaEditor64.exe', [f'/compile:./{guarded.relative_to(stage)}', '/log'],
         out/'guard-compile.wine.log', 120)
    log = guarded.with_suffix('.log').read_text('utf-16', errors='replace')
    (out/'guard-compile.log').write_text(log)
    result = next((line for line in log.splitlines() if line.startswith('Result:')), '')
    print('USDJPYForward garde', result, flush=True)
    if 'Result: 0 errors, 0 warnings' not in result:
        raise RuntimeError(log[-4000:])
    tag = 'nkguard_'+out.name.rsplit('-', 1)[1]
    folder = stage/'MQL5/Experts'/tag
    folder.mkdir()
    shutil.copy2(guarded.with_suffix('.ex5'), folder/'USDJPYForwardGuard.ex5')
    ini = out/'guard.ini'
    ini.write_text('[Experts]\nEnabled=0\nAllowLiveTrading=0\nAllowDllImport=0\n[Tester]\n'
                   f'Expert={tag}\\USDJPYForwardGuard.ex5\nSymbol=USDJPY.pro\nPeriod=M15\nOptimization=0\nModel=4\n'
                   f'FromDate={SPAN[0]}\nToDate={SPAN[1]}\nForwardMode=0\nDeposit=10000\nCurrency=EUR\n'
                   'Leverage=100\nExecutionMode=100\nVisual=0\nUseLocal=1\nUseRemote=0\nUseCloud=0\n'
                   f'Report={tag}\nReplaceReport=0\nShutdownTerminal=1\n'
                   '[TesterInputs]\nInpSharedStopBudget=true||true||0||true||B\n', encoding='ascii')
    logs = stage/'Tester'
    before = {p: p.stat().st_size for p in logs.glob('**/*.log')}
    assert preflight() == pid
    status = wine(stage, env, 'terminal64.exe', ['/config:Z:'+str(ini).replace('/', '\\')],
                  out/'guard.wine.log', 1800)
    assert status.returncode == 0 and preflight() == pid
    journal = tail_logs(logs, before)
    (out/'guard.journal.log').write_text(journal)
    assert 'FIXTURE_SETUP_FAIL' not in journal
    report = stage/f'{tag}.htm'
    if not report.is_file():
        raise RuntimeError(f'no guarded tester report: {out}')
    shutil.copy2(report, out/'guard.htm')
    rows = deals(report)
    entries = [row for row in rows if row[3] == 'in']
    # The guard may only reduce the EA's own request; the tester account is EUR, the
    # published reference is USD, so sizes are compared with the EA's logged request.
    requested = {}
    for line in journal.splitlines():
        if 'NK_SIGNAL' not in line:
            continue
        stamp = line.split('\t')[3].strip().split()[0]
        lots = line.rsplit('lots=', 1)[-1].strip()
        requested[stamp] = float(lots)
    assert requested, 'no NK_SIGNAL line in the guarded journal'
    oversized = [(row[0][:10], row[4], requested.get(row[0][:10]))
                 for row in entries
                 if row[0][:10] in requested and float(row[4]) > requested[row[0][:10]] + 1e-9]
    counts = [line for line in journal.splitlines() if 'NK_COUNTS' in line]
    assert counts, 'the guarded run logged no counters'
    assert not oversized, f'le garde a depasse la demande de l\'EA : {oversized[:3]}'
    print('garde : ' + counts[-1].split('\t')[-1].strip()[:160], flush=True)
    for line in journal.splitlines():
        if 'SBG_RECONCILIATION_REQUIRED' in line:
            raise RuntimeError(f'reconciliation required during the guarded run: {out}')
    refusals = [line.split('\t')[-1].strip() for line in journal.splitlines()
                if 'SBG entrée refusée' in line or 'NK_OPEN_REFUSED' in line]
    for reason in dict.fromkeys(refusals[:4]):
        print('garde :', reason[:120], flush=True)
    audited = audit_guarded_run(rows, journal)
    print(f'garde activé : {audited["entries"]} entrées admises sur {audited["keep"]} signaux retenus '
          f'({audited["agreed"]} accordés), {audited["refusals"]} refus ; rapport {report.name}', flush=True)
    assert audited['entries'], 'the guard admitted nothing at all'
    (out/'guard.txt').write_text(json.dumps(audited, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--temp-root', type=Path, required=True)
    parser.add_argument('--skip-parity', action='store_true', help='compile only')
    parser.add_argument('--strict-data', action='store_true',
                        help='refuse any substitution: the replay must use exactly the frozen files')
    parser.add_argument('--guard-tester', action='store_true',
                        help='also run the annual window with the guard active and a four-robot fixture budget')
    args = parser.parse_args()
    temp = args.temp_root.resolve(strict=True)
    pid = preflight()
    lab_spec = importlib.util.spec_from_file_location('fixture', ROOT/'scripts/run-forward-risk-tester-fixture.py')
    lab_module = importlib.util.module_from_spec(lab_spec)
    lab_spec.loader.exec_module(lab_module)
    stage, prefix = lab_module.get_lab(temp, temp/LAB)
    out = Path(tempfile.mkdtemp(prefix='usdjpyforward-', dir=temp))
    print('Preuves :', out, flush=True)

    # Frozen data: the same files as the published annual run, verified by SHA-256.
    pins = [line.split() for line in (RELEASE/'data.sha256').read_text().splitlines()]
    sources = [temp/ARCHIVE/'mt5', MAIN, stage]
    origin = {}
    substituted = []
    effective = []
    for digest, relative in pins:
        destination = stage/relative
        if destination.is_file() and sha(destination) == digest:
            origin[relative] = str(destination)
            effective.append((sha(destination), relative))
            continue
        source = next((candidate/relative for candidate in sources
                       if (candidate/relative).is_file() and sha(candidate/relative) == digest), None)
        if source is None:
            # Only the current month's tick file keeps growing; record any substitution.
            assert substitutions_allowed(args.strict_data), f'rejeu strict : {relative} n\'est pas figé'
            assert relative.endswith(('202612.tkc', '202612.hcc')), relative
            source = next(candidate/relative for candidate in sources if (candidate/relative).is_file())
            substituted.append(relative)
        if source != destination:
            copy(source, destination)
        origin[relative] = str(source)
        effective.append((sha(destination), relative))
    if substituted:
        print('avertissement : fichiers du mois en cours non figés,', substituted, flush=True)
    (out/'data.sha256').write_text((RELEASE/'data.sha256').read_text())
    # Les empreintes EFFECTIVES du rejeu, distinctes du manifeste attendu.
    (out/'data-effective.sha256').write_text(''.join(f'{d}  {r}\n' for d, r in effective))
    (out/'data-origin.txt').write_text(''.join(f'{k}\t{v}\n' for k, v in origin.items()))
    print('données figées', len(pins), 'fichiers,', len(substituted), 'substitutions', flush=True)

    # Compile the EA with the v3 guard available in the lab.
    copy(MAIN/'MetaEditor64.exe', stage/'MetaEditor64.exe')
    copy(MAIN/'MQL5/Include', stage/'MQL5/Include')
    for name in ('SharedStopBudgetMathV3.mqh', 'SharedStopBudgetV3.mqh'):
        copy(ROOT/'mql5/Include/OpenCode'/name, stage/'MQL5/Include/OpenCode'/name)
    dest = stage/'MQL5/Experts/RiskLabV3/USDJPYForward'
    dest.mkdir(parents=True, exist_ok=True)
    for name in ('USDJPYForward.mq5', 'TokyoRules.mqh', 'JapanHolidays.mqh', 'JapanHolidays2027.mqh'):
        shutil.copy2(EA/name, dest/name)
        shutil.copy2(EA/name, out/name)
    env = environment(prefix)
    source = dest/'USDJPYForward.mq5'
    try:
        wine(stage, env, 'MetaEditor64.exe', [f'/compile:./{source.relative_to(stage)}', '/log'],
             out/'compile.wine.log', 120)
    finally:
        pass
    log = source.with_suffix('.log').read_text('utf-16', errors='replace')
    (out/'compile.log').write_text(log)
    result = next((line for line in log.splitlines() if line.startswith('Result:')), '')
    print('USDJPYForward', result, flush=True)
    if 'Result: 0 errors, 0 warnings' not in result:
        raise RuntimeError(log[-4000:])
    if not args.skip_parity:
        parity(stage, env, out, pid, source)
    if args.guard_tester:
        guard_run(stage, env, out, pid, source)
    # Fidelite du filtre dollar entre la reference (compte USD) et l'execution sous garde
    # (compte EUR, ou le plafond de notionnel lit EUR/USD). Les signaux retenus doivent
    # etre exactement les memes ; seul le motif d'abstention peut differer.
    reference_file, guarded_file = out/'parity.journal.log', out/'guard.journal.log'
    if reference_file.is_file() and guarded_file.is_file():
        reference = retained_days(reference_file.read_text())
        guarded = retained_days(guarded_file.read_text())
        print(f'filtre dollar : {len(reference)} signaux retenus en reference, {len(guarded)} sous garde, '
              f'identiques={reference == guarded}', flush=True)
        if reference != guarded:
            raise RuntimeError(f'le filtre dollar ne retient pas les memes signaux : {sorted(reference ^ guarded)[:5]}')
        (out/'filter-fidelity.txt').write_text(f'{len(reference)} retained signals identical\n')


def parity(stage, env, out, pid, source):
    tag = 'nkforward_'+out.name.rsplit('-', 1)[1]
    folder = stage/'MQL5/Experts'/tag
    folder.mkdir()
    shutil.copy2(source.with_suffix('.ex5'), folder/'USDJPYForward.ex5')
    ini = out/'parity.ini'
    ini.write_text('[Experts]\nEnabled=0\nAllowLiveTrading=0\nAllowDllImport=0\n[Tester]\n'
                   f'Expert={tag}\\USDJPYForward.ex5\nSymbol=USDJPY.pro\nPeriod=M15\nOptimization=0\nModel=4\n'
                   f'FromDate={SPAN[0]}\nToDate={SPAN[1]}\nForwardMode=0\nDeposit=10000\nCurrency=USD\n'
                   'Leverage=100\nExecutionMode=100\nVisual=0\nUseLocal=1\nUseRemote=0\nUseCloud=0\n'
                   f'Report={tag}\nReplaceReport=0\nShutdownTerminal=1\n'
                   '[TesterInputs]\nInpSharedStopBudget=false||false||0||true||B\n', encoding='ascii')
    logs = stage/'Tester'
    before = {p: p.stat().st_size for p in logs.glob('**/*.log')}
    assert preflight() == pid
    status = wine(stage, env, 'terminal64.exe', ['/config:Z:'+str(ini).replace('/', '\\')],
                  out/'parity.wine.log', 1800)
    assert status.returncode == 0 and preflight() == pid
    journal = tail_logs(logs, before)
    (out/'parity.journal.log').write_text(journal)
    report = stage/f'{tag}.htm'
    if not report.is_file():
        raise RuntimeError(f'no tester report: {out}')
    shutil.copy2(report, out/'parity.htm')
    for line in journal.splitlines():
        if 'NK_COUNTS' in line or 'TR_COUNTS' in line:
            print(line, flush=True)
    mine = deals(report)
    published = deals(RELEASE/'TRYear_zh97i5x3_residu.htm')
    entries = sum(1 for row in mine if row[3] == 'in')
    same = mine == published
    print(f'parité annuelle : {entries} entrées, deals identiques={same}', flush=True)
    if not same:
        first = next((i for i, (a, b) in enumerate(zip(mine, published)) if a != b), min(len(mine), len(published)))
        raise RuntimeError(f'parity mismatch at deal {first}: {mine[first:first+2]} vs {published[first:first+2]}')
    (out/'parity.txt').write_text(f'{entries} entries, deals identical to the published report\n')


if __name__ == '__main__':
    main()
