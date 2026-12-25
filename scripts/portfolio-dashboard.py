"""Project a native read-only MT5 export for the button-free chart dashboard."""
import argparse
import asyncio
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ctb.portfolio_observer.dashboard import MAX_NATIVE_BYTES, TTL_MS, decode_native_packet, publish_panel, render_panel
from ctb.portfolio_observer.ledger import parse_registry, reconcile
from ctb.portfolio_observer.observation_sources import CalendarSource, WallClockGuard
from ctb.portfolio_observer.policy import evaluate


def load_registry(path):
    return parse_registry(json.loads(path.read_text(encoding='utf-8')))


async def follow(args, registry):
    calendar, clock = CalendarSource(), WallClockGuard()
    latest = None

    def checked_now():
        now = time.time_ns()
        if not clock.clock_ok(now/1_000_000_000, time.monotonic()):
            raise ValueError('Horloge locale non fiable')
        return now//1_000_000

    while True:
        status = 0
        try:
            # La liste des robots est relue a chaque cycle : ajouter ou retirer un robot
            # prend effet au cycle suivant, sans redemarrage. Une liste invalide ferme le
            # rapport au lieu de garder silencieusement l'ancienne.
            registry = load_registry(args.config)
            now = checked_now()
            with (args.bridge_dir/'native.json').open('rb') as f:
                payload = f.read(MAX_NATIVE_BYTES+1)
            snap, run_id = decode_native_packet(payload.decode('utf-8'), registry, now)
            if latest is not None and snap.utc_ms < latest:
                raise ValueError('Export antérieur au dernier rapport accepté')
            news = None if args.no_calendar else await calendar.get()
            now = checked_now()
            if not 0 <= now-snap.utc_ms <= TTL_MS:
                raise ValueError('Export MT5 périmé pendant l’analyse')
            report = evaluate(registry, reconcile(snap, registry), news, snap.utc_ms, calendar_now_ms=now)
            report.update(status='observed', snapshot_utc_ms=snap.utc_ms, run_id=run_id)
            frame = render_panel(report, registry, now, version=args.panel_version)
            latest = snap.utc_ms
        except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError) as exc:
            status = 2
            now = time.time_ns()//1_000_000
            reason = 'En attente de l’export MT5' if isinstance(exc, FileNotFoundError) else str(exc)
            frame = render_panel({'status': 'unavailable', 'reason': reason}, registry, now, version=args.panel_version)
        publish_panel(args.bridge_dir, frame)
        if not args.follow:
            return status
        await asyncio.sleep(args.interval)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=ROOT/'configs/portfolio-observer.demo.json')
    parser.add_argument('--bridge-dir', type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--once', dest='follow', action='store_false', default=False)
    mode.add_argument('--follow', action='store_true')
    parser.add_argument('--interval', type=int, default=30)
    parser.add_argument('--no-calendar', action='store_true')
    parser.add_argument('--panel-version', type=int, choices=(1, 2), default=1)
    args = parser.parse_args(argv)
    if args.interval < 30:
        parser.error('intervalle minimal : 30 secondes')
    try:
        registry = load_registry(args.config)
        return asyncio.run(follow(args, registry))
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
