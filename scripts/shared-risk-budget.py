"""Publish registry-driven SBG3 allocations for guarded EAs; never touches SBG2 files, MT5 or orders."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
BUDGET, JOURNAL = 'shared-stop-budget-v3.tsv', 'shared-stop-journal-v3.bin'

from ctb.portfolio_observer.dashboard import MAX_NATIVE_BYTES, decode_native_packet
from ctb.portfolio_observer.shared_budget import (BudgetReader, JOURNAL_SEAL, JOURNAL_SLOTS, TTL_MS, build_budget,
                                                  encode_budget, members)
from ctb.broker.mt5_clock import BrokerClock
from ctb.portfolio_observer.ledger import parse_registry, reconcile
from ctb.portfolio_observer.observation_sources import WallClockGuard
from ctb.portfolio_observer.policy import evaluate
from ctb.portfolio_observer.snapshot_file import decode_snapshot


def atomic_write(path, text):
    with tempfile.NamedTemporaryFile(mode='w', encoding='ascii', newline='\n', dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(text)
            handle.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def read_export(path):
    with path.open('rb') as f:
        buffer = f.read(MAX_NATIVE_BYTES+1)
    if len(buffer) > MAX_NATIVE_BYTES:
        raise ValueError('source trop volumineuse')
    return buffer.decode('utf-8')


def broker_snapshot(directory, registry, now_ms):
    text = read_export(directory/'native.json')
    snap, _ = decode_native_packet(text, registry, now_ms)
    broker_ms = json.loads(text)['server_now_ms']
    venue_utc = round(BrokerClock(registry.timezone, registry.server).to_utc(broker_ms/1000)*1000)
    if not (snap.hedging and snap.currency == 'EUR' and 0 <= now_ms-venue_utc <= TTL_MS):
        raise ValueError('cours serveur démo EUR hedging absent ou périmé')
    return snap, broker_ms


def initialize_journal(directory, registry):
    snapshot, _ = broker_snapshot(directory, registry, time.time_ns()//1_000_000)
    if snapshot.positions or snapshot.pending:
        raise ValueError('initialisation interdite avec une position ou un ordre en attente')
    # Never replace an existing journal, including a corrupt or unresolved one.
    path = directory/JOURNAL
    marker = directory.parent/f'{directory.name}.shared-stop-v3-62644067-commissioned.bin'
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_NOFOLLOW', 0)
    if path.exists() or path.is_symlink():
        raise FileExistsError('journal présent : aucun réamorçage autorisé')
    # Keep independent evidence outside the bridge directory and write it first.
    # A partial commissioning also requires manual reconciliation; never reset automatically.
    with os.fdopen(os.open(marker, flags, 0o600), 'wb') as f:
        f.write(struct.pack('<q', JOURNAL_SEAL))
        f.flush()
        os.fsync(f.fileno())
    fd = os.open(path, flags, 0o600)
    values = (JOURNAL_SEAL,)+(0,)*(5+2*JOURNAL_SLOTS)
    with os.fdopen(fd, 'wb') as f:
        f.write(struct.pack(f'<{len(values)}q', *values))
        f.flush()
        os.fsync(f.fileno())
    print('Journal v3 initial créé ; aucune allocation publiée.')
    return 0


class Publisher:
    """One publication cycle re-reads the robot list, so a list change applies at the next cycle.

    The registry is validated on every cycle: a list that becomes invalid closes new entries
    (DISABLED) instead of keeping the previous table. The wire reader keeps its monotonicity
    snapshot across a registry change, so an older allocation stays refused.
    """

    def __init__(self, bridge_dir, config_path, snapshot_path=None):
        self.bridge_dir = Path(bridge_dir)
        self.config_path = Path(config_path)
        self.snapshot_path = snapshot_path
        self.reader = None
        self.clock = WallClockGuard()

    def _registry(self):
        registry = parse_registry(json.loads(self.config_path.read_text(encoding='utf-8')))
        return registry, members(registry)

    def _reader_for(self, expected):
        if self.reader is None or self.reader.members != list(expected):
            previous = self.reader.snapshot if self.reader is not None else None
            self.reader = BudgetReader(expected)
            self.reader.snapshot = previous
        return self.reader

    def publish_once(self):
        target = self.bridge_dir/BUDGET
        try:
            now = time.time_ns()
            if not self.clock.clock_ok(now/1e9, time.monotonic()):
                raise ValueError('recul de l’horloge locale')
            now_ms = now//1_000_000
            registry, expected = self._registry()
            snap, broker_ms = broker_snapshot(self.bridge_dir, registry, now_ms)
            if self.snapshot_path:
                snap = decode_snapshot(read_export(self.snapshot_path), registry, trusted_demo_export=True, now_ms=now_ms)
                if not snap.hedging:
                    raise ValueError('instantané historique hedging requis')
            report = evaluate(registry, reconcile(snap, registry), None, snap.utc_ms)
            budget = build_budget(registry, report, snap.utc_ms, broker_ms=broker_ms)
            wire = encode_budget(budget)
            magic, symbol = next(iter(budget.targets))
            self._reader_for(budget.targets).accept(wire, time.time_ns()//1_000_000, magic, symbol,
                                                    broker_now_ms=broker_ms)
            atomic_write(target, wire)
            print(f'Allocation {budget.mode} · {budget.issued_ms}', flush=True)
            return 0
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
            atomic_write(target, 'DISABLED\n')
            print(f'Allocation indisponible : {exc}', file=sys.stderr, flush=True)
            return 2

    def run(self, follow, interval):
        while True:
            status = self.publish_once()
            if not follow:
                return status
            time.sleep(interval)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bridge-dir', type=Path, required=True)
    parser.add_argument('--snapshot', type=Path, help='optional confirmed demo export with separately attested history')
    parser.add_argument('--config', type=Path, default=ROOT/'configs/portfolio-observer.demo.json')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--follow', action='store_true')
    modes.add_argument('--once', dest='follow', action='store_false')
    modes.add_argument('--initialize-journal', action='store_true', help='one-time commissioning on a flat verified demo')
    parser.set_defaults(follow=False)
    parser.add_argument('--interval', type=int, default=30)
    args = parser.parse_args(argv)
    if not 10 <= args.interval <= 60:
        parser.error('intervalle entre 10 et 60 secondes')
    if args.initialize_journal and args.snapshot:
        parser.error('initialisation sur export natif frais uniquement')
    path = args.bridge_dir/'shared-stop-publisher-v3.lock'
    try:
        fd = os.open(path, os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0), 0o600)
        with os.fdopen(fd, 'r+') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                registry = parse_registry(json.loads(args.config.read_text(encoding='utf-8')))
                members(registry)
            except (OSError, ValueError, TypeError, KeyError):
                if not args.initialize_journal:
                    atomic_write(args.bridge_dir/BUDGET, 'DISABLED\n')
                raise
            if args.initialize_journal:
                return initialize_journal(args.bridge_dir, registry)
            try:
                return Publisher(args.bridge_dir, args.config, args.snapshot).run(args.follow, args.interval)
            except KeyboardInterrupt:
                atomic_write(args.bridge_dir/BUDGET, 'DISABLED\n')
                return 130
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
