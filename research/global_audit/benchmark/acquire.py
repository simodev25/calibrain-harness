"""Public read-only Dukascopy archive downloader; never contacts a trading terminal."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import io
import lzma
from pathlib import Path
import struct
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
RAW = ROOT / 'raw'
MANIFEST = ROOT / 'raw_manifest.csv'
PROTOCOL = ROOT / 'PROTOCOL_2026-12-06.md'
PIN = '809601a7d445d0c15b3fcc77ca9d047fa0306b1dc3d9291ccfbea727a947de86'
PAIRS = ('EURUSD', 'GBPUSD', 'AUDUSD')
SIDES = ('BID', 'ASK')
RECORD = struct.Struct('>5If')  # seconds from month start, open, close, low, high, volume


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pin():
    if sha(PROTOCOL.read_bytes()) != PIN:
        raise ValueError('The protocol differs from the pre-score SHA-256')


def names():
    return [f'{s}/{y}/{m:02}/{side}_candles_hour_1.bi5' for s in PAIRS
            for y in range(2018, 2026) for m in range(12) for side in SIDES]


def manifest():
    rows = list(csv.DictReader(io.StringIO(MANIFEST.read_text())))
    if [r['file'] for r in rows] != names():
        raise ValueError('Incomplete or misordered raw manifest')
    return rows


def get(name, prior):
    path = RAW / name
    url = 'http://datafeed.dukascopy.com/datafeed/' + name
    old = prior.get(name)
    if path.exists():
        blob = path.read_bytes()
        if old and sha(blob) == old['sha256']:
            return old
        if old:
            raise ValueError(f'Archive checksum mismatch: {name}')
        # Last run interrupted before publishing a manifest: fetch afresh for headers.
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=45) as res:
                blob = res.read()
                modified = res.headers.get('Last-Modified', '')
            plain = lzma.decompress(blob)
            if not plain or len(plain) % RECORD.size:
                raise ValueError(f'Invalid BI5 payload: {name}')
            digest = sha(blob)
            if old and old['sha256'] != digest:
                raise ValueError(f'Supplier reissued a pinned file: {name}')
            path.parent.mkdir(exist_ok=True, parents=True)
            tmp = path.with_suffix('.part')
            tmp.write_bytes(blob)
            tmp.replace(path)
            return old or dict(file=name, url=url, sha256=digest, bytes=len(blob),
                               records=len(plain)//RECORD.size, last_modified=modified,
                               fetched_utc=datetime.now(timezone.utc).isoformat(timespec='seconds'))
        except (OSError, EOFError, lzma.LZMAError) as exc:
            if attempt == 4:
                raise RuntimeError(name) from exc
            time.sleep(1 + attempt)


def verify():
    pin()
    rows = manifest()
    for row in rows:
        if sha((RAW / row['file']).read_bytes()) != row['sha256']:
            raise ValueError(row['file'])
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-only', action='store_true')
    parser.add_argument('--workers', type=int, default=8)
    args = parser.parse_args()
    pin()
    if not args.verify_only:
        prior = {r['file']: r for r in manifest()} if MANIFEST.exists() else {}
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            rows = list(pool.map(lambda n: get(n, prior), names()))
        if not prior:
            with MANIFEST.open('x', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
    rows = verify()
    print(f'{len(rows)} archives verified, {sum(int(r["bytes"]) for r in rows):,} bytes')
