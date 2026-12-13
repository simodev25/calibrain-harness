"""Offline GOLD.pro minute history and completed tester-run calibration. No SDK."""
import hashlib
import math
import re
import statistics
import struct
from datetime import datetime, timezone


INDEX = struct.Struct('<HHIHII')
RATE = struct.Struct('<qddddqiq')
START_LINE = ('GOLD.pro,M15: testing of Experts\\Market\\Gold Beaver.ex5 from '
              '2018.01.01 00:00 to 2025.12.31 00:00 started with inputs:')
PLACED = re.compile(r'(20\d\d)\.\d\d\.\d\d \d\d:\d\d:\d\d\s+(buy|sell) stop [\d.]+ GOLD\.pro at '
                    r'([\d.]+) sl: ([\d.]+) tp: ([\d.]+) \(([\d.]+) / ([\d.]+) / [\d.]+\)')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def minutes(path):
    """Strict reader for this cached layout only. All timestamps are raw broker time."""
    buf = path.read_bytes()
    header = buf[164:200].decode('utf-16le').rstrip('\x00')
    plausible = 2 <= len(header) <= 40 and all(c.isalnum() or c in '._-#' for c in header)
    if (len(buf) < 15144 or struct.unpack_from('<I', buf)[0] != 502 or
            buf[132:146].decode('utf-16le') != 'History' or not plausible):
        raise ValueError(f'Unknown {header or "?"} HCC header: {path.name}')
    blocks = []
    for ix in range(228, 15144 - INDEX.size + 1, INDEX.size):
        day_id, n, _, _, size, off = INDEX.unpack_from(buf, ix)
        if not day_id:
            break
        if (not 0 < n <= 1440 or size != 189 + n * RATE.size or off < 15144 or off + size > len(buf)
                or struct.unpack_from('<H', buf, off)[0] != 129):
            raise ValueError(f'Invalid M1 block in {path.name} at {ix}')
        blocks.append((off, size))
    cursor = 15144
    for off, size in sorted(blocks):
        if off != cursor:
            raise ValueError(f'Unaccounted block bytes: {path.name}')
        cursor += size
    if not blocks or cursor != len(buf):
        raise ValueError(f'Incomplete block directory: {path.name}')
    year = int(path.stem)
    lo, hi = (int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp()) for y in (year, year+1))
    prev = 0
    for off, size in sorted(blocks, key=lambda pair: struct.unpack_from('<q', buf, pair[0]+189)[0]):
        for t, op, high, low, close, volume, spread, _ in RATE.iter_unpack(memoryview(buf)[off+189:off+size]):
            if not lo <= t < hi or t % 60 or t <= prev:
                raise ValueError(f'Invalid M1 time: {path.name} {t}')
            if not (0 < low <= min(op, close) <= max(op, close) <= high < 1e6 and volume >= 0 and spread >= 0):
                raise ValueError(f'Invalid M1 OHLC/volume/spread: {path.name} {t}')
            prev = t
            yield t, round(op*100), round(high*100), round(low*100), round(close*100), spread, volume


def fit_offset(path):
    """Orders only, not outcomes. Ignore interrupted runs and later-period placements."""
    active = False
    found = []
    with path.open(encoding='utf-16') as f:
        for line in f:
            fields = line.rstrip().split('\t', 4)
            if len(fields) != 5:
                continue
            _, _, _, source, msg = fields
            if source == 'Tester' and ' started with inputs:' in msg:
                active = msg == START_LINE
                if active:
                    distances = []
                    tranche = hashlib.sha256((msg+'\n').encode())
            elif source == 'Tester' and 'thread finished' in msg:
                active = False
            elif active and source == 'Trade' and ' stop ' in msg:
                m = PLACED.fullmatch(msg)
                if m and 2018 <= int(m[1]) <= 2021:
                    tranche.update((msg+'\n').encode())
                    price, bid, ask = (round(float(m[i])*100) for i in (3, 6, 7))
                    if not 0 < bid <= ask:
                        raise ValueError('Invalid placement quote')
                    distances.append(price - ask if m[2]=='buy' else bid - price)
            elif active and source == 'Gold Beaver (GOLD.pro,M15)' and 'GBSTATS net=2002296.15 ' in msg and 'trades=10472' in msg:
                found.append((distances,tranche.hexdigest()))
                active = False
    if not found or not found[0][0] or any(ds != found[0] for ds in found):
        raise ValueError('No unique completed reference calibration in agent journal')
    ds = sorted(found[0][0])
    x = math.floor(statistics.median(ds) + .5)
    if x <= 0:
        raise ValueError('Nonpositive calibration; cannot place straddle')
    return {'training_placements': len(ds), 'offset_cents': x, 'q25_cents': ds[len(ds)//4],
            'q75_cents': ds[3*len(ds)//4], 'nonpositive_distances': sum(v <= 0 for v in ds),
            'fit_period': '2018-01-01..2021-12-31', 'source_run': START_LINE,
            'training_journal_rows_sha256': found[0][1]}
