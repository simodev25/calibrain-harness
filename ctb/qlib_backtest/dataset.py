"""Calibrain's offline input contract; no Qlib or broker dependency."""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

BAR, SYMBOL, SOURCE = 900, 'EURUSD.pro', 'OANDATMS-MT5'
NY = ZoneInfo('America/New_York')


@dataclass(frozen=True, slots=True)
class Snapshot:
    digest: str
    start: str
    end: str
    bars: tuple[tuple, ...]


@dataclass(frozen=True, slots=True)
class Observation:
    signal: int
    entry: int
    exit: int
    features: tuple[float, ...]
    label: int


@dataclass(frozen=True, slots=True)
class Window:
    train: tuple[Observation, ...]
    test: tuple[Observation, ...]
    test_start: int
    excluded: int


def _utc_day(stamp: int) -> str:
    return datetime.fromtimestamp(stamp, UTC).date().isoformat()


def _weekday_session(stamp: int) -> bool:
    local = datetime.fromtimestamp(stamp, NY)
    # V1 EURUSD weekly schedule. Do not infer other closures from missing rows.
    return local.weekday() < 4 or local.weekday() == 4 and local.hour < 17 or (
        local.weekday() == 6 and local.hour >= 17)


def write_snapshot(path: Path, bars, *, archive_digest: str = '') -> None:
    payload = {'source': SOURCE, 'symbol': SYMBOL, 'timeframe': '15',
               'archive_digest': archive_digest, 'bars': bars}
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(payload, separators=(',', ':'), allow_nan=False))
    temp.replace(path)


def load(path: Path) -> Snapshot:
    with path.open('rb') as stream:
        raw = stream.read(6_000_001)
    if len(raw) > 6_000_000:
        raise ValueError('Export trop volumineux')
    document = json.loads(raw)
    if not isinstance(document, dict) or (document.get('source'), document.get('symbol'), document.get('timeframe')) != (SOURCE, SYMBOL, '15'):
        raise ValueError('Export OANDA EURUSD.pro M15 requis')
    bars = document.get('bars')
    if not isinstance(bars, list) or not 1 <= len(bars) <= 35_000:
        raise ValueError('Nombre de bougies invalide')
    previous = None
    for row in bars:
        if not isinstance(row, list) or len(row) != 6:
            raise ValueError('Bougie invalide')
        stamp, op, high, low, close, volume = row
        if (type(stamp) is not int or not 946684800 <= stamp < 4102444800 or stamp % BAR or
                (previous is not None and stamp <= previous) or type(volume) is not int or volume < 0 or
                not all(type(v) in (float, int) and math.isfinite(v) and v > 0 for v in (op, high, low, close)) or
                not low <= min(op, close) <= max(op, close) <= high):
            raise ValueError('Bougie invalide, désordonnée ou en double')
        if previous is not None and (stamp - previous > 3 * 86400 or any(
                _weekday_session(t) for t in range(previous + BAR, stamp, BAR))):
            raise ValueError(f'Barres attendues manquantes (missing) après {datetime.fromtimestamp(previous, UTC).isoformat()}')
        previous = stamp
    return Snapshot(hashlib.sha256(raw).hexdigest(), _utc_day(bars[0][0]), _utc_day(bars[-1][0]),
                    tuple(tuple(row) for row in bars))


def split(snapshot: Snapshot, start: str, end: str, *, minimum=(1000, 200)) -> Window:
    if type(start) is not str or type(end) is not str:
        raise ValueError('Dates UTC requises')
    a, b = date.fromisoformat(start), date.fromisoformat(end)
    if (a.isoformat(), b.isoformat()) != (start, end) or not (
            snapshot.start <= start <= end <= snapshot.end and 0 <= (b - a).days < 180):
        raise ValueError('Choisir 1 à 180 jours dans la couverture exportée')
    lo = int(datetime.combine(a, datetime.min.time(), UTC).timestamp())
    hi = int(datetime.combine(b + timedelta(days=1), datetime.min.time(), UTC).timestamp())
    bars = [row for row in snapshot.bars if lo <= row[0] < hi]
    if len(bars) < sum(minimum):
        raise ValueError('Historique insuffisant pour séparer entraînement et test')
    if any(_weekday_session(t) for t in range(lo, bars[0][0], BAR)) or any(
            _weekday_session(t) for t in range(bars[-1][0] + BAR, hi, BAR)):
        raise ValueError('Couverture incomplète au début ou à la fin de la période UTC')
    train, test = [], []
    boundary = bars[len(bars) * 7 // 10][0]
    for i in range(4, len(bars) - 3):
        t, op, high, low, close, _ = bars[i]
        # History, signal, entry and exit must stay in the same continuous session.
        if bars[i + 3][0] - bars[i - 4][0] != 7 * BAR:
            continue
        signal, entry, exit = t + BAR, t + 2 * BAR, t + 3 * BAR
        row = Observation(signal, entry, exit, (close / bars[i-1][4] - 1, close / bars[i-4][4] - 1,
                                                (high-low) / op, (close-op) / op),
                          int(bars[i + 3][1] > bars[i + 2][1]))
        if exit < boundary:
            train.append(row)
        elif signal >= boundary:
            test.append(row)
    if len(train) < minimum[0] or len(test) < minimum[1] or (minimum[0] >= 1000 and len({r.label for r in train}) != 2):
        raise ValueError('Historique insuffisant : minimum 1 000 observations d’entraînement et 200 de test, deux classes')
    return Window(tuple(train), tuple(test), boundary, len(bars) - len(train) - len(test))
