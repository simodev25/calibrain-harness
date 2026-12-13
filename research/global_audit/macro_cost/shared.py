from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

HERE=Path(__file__).resolve().parent
PIN='5ac433760b85e2ecd19031f4a159c981a66975e3338352e8446888a61b250b65'
NY=ZoneInfo('America/New_York')
UTC=timezone.utc


def anchor(d):return datetime(d.year,d.month,d.day,8,30,tzinfo=NY)
def enc(x):return (json.dumps(x,ensure_ascii=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def sha(name):return digest((HERE/name).read_bytes())
def load(name):return json.loads((HERE/name).read_bytes())
def write(name,raw):
    p=HERE/name
    if p.exists():assert p.read_bytes()==raw,p
    else:
        with p.open('xb') as f:f.write(raw)
def save(name,data):write(name,enc(data))
def pin():assert sha('PROTOCOL.md')==PIN
