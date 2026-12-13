"""Frozen design shared by the native extractor and the offline calculation."""
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
import hashlib
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
PIN = '7f49a023ecee2925c44d898f77fb2fdf2e93c0492f5b075906d1980ceb2e57de'
SYMBOLS = ('GBPUSD.pro', 'EURUSD.pro')
CLOCKS = ('14:30','14:35','15:00','15:30','15:35','16:00','16:05','16:30','17:05')
HOLIDAYS = set('''
2021-01-01 2021-04-02 2021-04-05 2021-05-03 2021-05-31 2021-08-30 2021-12-27 2021-12-28
2022-01-03 2022-04-15 2022-04-18 2022-05-02 2022-06-02 2022-06-03 2022-08-29 2022-09-19 2022-12-26 2022-12-27
2023-01-02 2023-04-07 2023-04-10 2023-05-01 2023-05-08 2023-05-29 2023-08-28 2023-12-25 2023-12-26
2024-01-01 2024-03-29 2024-04-01 2024-05-06 2024-05-27 2024-08-26 2024-12-25 2024-12-26
2025-01-01 2025-04-18 2025-04-21 2025-05-05 2025-05-26 2025-08-25 2025-12-25 2025-12-26
'''.split())

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def pin():
    assert digest(HERE/'PROTOCOL.md') == PIN, 'Protocole modifié'

def dates():
    d = date(2021,1,1)
    while d < date(2026,1,1):
        if d.weekday() < 5 and str(d) not in HOLIDAYS:
            yield d
        d += timedelta(days=1)

def anchor(d, hhmm):
    local = datetime.combine(d,time.fromisoformat(hhmm),ZoneInfo('Europe/London'))
    return round(local.timestamp()*1000)

def offset(utc_ms):
    utc = datetime.fromtimestamp(utc_ms/1000, timezone.utc)
    return int(utc.astimezone(ZoneInfo('Europe/Warsaw')).utcoffset().total_seconds()*1000)
