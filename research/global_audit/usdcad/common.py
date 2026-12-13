"""Frozen constants and deterministic I/O shared by the read-only research stages."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CACHE = ROOT / 'data' / 'global_audit_usdcad_2025'
PROTOCOL = 'c413bd487baa9c6a06c8474be57ec949b1aad0cad99cb4a6d9e3f4bca55745f7'
START = int(datetime(2025, 6, 2, tzinfo=timezone.utc).timestamp() * 1000)
Q = 900_000
DAY = 96 * Q
END = START + 16 * 7 * DAY
SYMBOL = 'USDCAD.pro'


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def pin():
    assert sha(HERE / 'PROTOCOL.md') == PROTOCOL


def read(path):
    return json.loads(path.read_bytes())


def encode(obj):
    return (json.dumps(obj, separators=(',', ':'), allow_nan=False) + '\n').encode()


def save(path, obj):
    data = encode(obj)
    if path.exists():
        assert path.read_bytes() == data, f'Pinned file differs: {path}'
    else:
        with path.open('xb') as f:
            f.write(data)
