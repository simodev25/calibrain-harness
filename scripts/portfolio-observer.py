"""Local MT5 portfolio observer consuming normalized snapshots without starting MT5."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ctb.portfolio_observer.ledger import parse_registry, reconcile
from ctb.portfolio_observer.observation_sources import CalendarSource, WallClockGuard
from ctb.portfolio_observer.policy import evaluate
from ctb.portfolio_observer.snapshot_file import decode_snapshot

def _read_file(path, registry, *, trusted_demo_export):
    snap = decode_snapshot(path.read_text(encoding='utf-8'), registry, trusted_demo_export=trusted_demo_export,
                           now_ms=time.time_ns()//1_000_000)
    return snap.utc_ms, reconcile(snap, registry)


def _publish(line, path):
    if path:
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, 'O_NOFOLLOW', 0)
        with os.fdopen(os.open(path, flags, 0o600), 'a', encoding='utf-8') as journal:
            journal.write(line+'\n')
    print(line, flush=True)


async def _observe(args, registry):
    calendar = CalendarSource()
    export_clock = WallClockGuard()
    last_stamp = None
    source = 'fixture' if args.fixture else 'local_demo_snapshot'
    while True:
        code = 0
        try:
            if args.fixture:
                stamp, ledger = _read_file(args.fixture, registry, trusted_demo_export=False)
                snapshot, report_at = None, stamp
            elif args.snapshot:
                if not export_clock.clock_ok(time.time_ns()/1_000_000_000, time.monotonic()):
                    raise ValueError('recul de l’horloge locale ; analyse suspendue')
                stamp, ledger = _read_file(args.snapshot, registry, trusted_demo_export=True)
                if last_stamp is not None and stamp < last_stamp:
                    raise ValueError('instantané antérieur au dernier rapport accepté')
                snapshot = None if args.no_calendar else await calendar.get()
                report_at = time.time_ns()//1_000_000
                if not export_clock.clock_ok(time.time_ns()/1_000_000_000, time.monotonic()):
                    raise ValueError('recul de l’horloge locale ; analyse suspendue')
            else:
                raise RuntimeError('aucune source MT5 sans lancement disponible ; fournir --snapshot')
            report = evaluate(registry, ledger, snapshot, stamp, calendar_now_ms=report_at)
            report.update(status='observed', snapshot_utc_ms=stamp, source=source, calendar_feed=calendar.state)
            line = json.dumps(report, allow_nan=False, ensure_ascii=False)
            last_stamp = stamp
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, OverflowError) as exc:
            code = 2
            report = {'observation_only': True, 'source': source, 'status': 'unavailable',
                      'as_of_utc_ms': time.time_ns()//1_000_000, 'reason': str(exc)}
            line = json.dumps(report, allow_nan=False, ensure_ascii=False)
        _publish(line, args.output)
        if not args.follow:
            return code
        await asyncio.sleep(args.interval)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=ROOT/'configs/portfolio-observer.demo.json')
    parser.add_argument('--output', type=Path, help='optional local append-only JSONL journal')
    parser.add_argument('--no-calendar', action='store_true')
    data = parser.add_mutually_exclusive_group()
    data.add_argument('--fixture', type=Path, help='offline normalized snapshot (no MT5 or network)')
    data.add_argument('--snapshot', type=Path, help='fresh normalized export from a trusted demo source')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--once', dest='follow', action='store_false', default=False)
    mode.add_argument('--follow', action='store_true')
    parser.add_argument('--interval', type=int, default=60)
    args = parser.parse_args(argv)
    if args.follow and (not args.snapshot or args.interval < 30):
        parser.error('follow needs --snapshot and an interval of at least 30 seconds')
    try:
        raw = json.loads(args.config.read_text(encoding='utf-8'))
        registry = parse_registry(raw)
        return asyncio.run(_observe(args, registry))
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
