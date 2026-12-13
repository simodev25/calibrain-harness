"""Read the automatic `Bober_*` exports of a Gold Beaver tester run as ground truth.

Each run of the vendor EA writes `Bober_<SYMBOL>_<mode>_r01_Trades.csv` in the
tester agent's `MQL5/Files`, one row per executed position, with its magic,
side, open/close time and price, and the close reason. This module turns that
file into `Trade` records in the project's conventions (cents, signed side).
"""
import csv
from collections import namedtuple
from pathlib import Path

from . import short_audit as au

Trade = namedtuple(
    'Trade',
    'pos_id magic side open_time open_px volume close_time close_px reason net')

# ReasonClose in the export: 3=closed at market, 4=stop loss, 5=take profit.
REASONS = {'3': 'market', '4': 'sl', '5': 'tp'}


def read_bober(path):
    """Parse a `Bober_*_Trades.csv`; raise on an unknown magic or close reason."""
    out = []
    with Path(path).open(newline='') as stream:
        for row in csv.DictReader(stream, delimiter=';'):
            try:
                magic = int(row['Magic'])
            except (TypeError, ValueError):
                raise ValueError(f'Bad magic in Bober export: {row.get("Magic")!r}')
            reason = REASONS.get(row['ReasonClose'])
            if reason is None:
                raise ValueError(f'Unknown ReasonClose in Bober export: {row["ReasonClose"]!r}')
            out.append(Trade(
                pos_id=int(row['PosID']),
                magic=magic,
                side=au.side(row['Side']),
                open_time=au._ts(row['OpenTime']),
                open_px=au.cents(row['OpenPrice']),
                volume=float(row['Volume']),
                close_time=au._ts(row['CloseTime']),
                close_px=au.cents(row['ClosePrice']),
                reason=reason,
                net=float(row['NetProfit'])))
    return tuple(out)


def window(trades, first, last):
    """Keep the trades whose open time is in [first 00:00, last 00:00) (broker days)."""
    a, b = au._ts(first + ' 00:00:00'), au._ts(last + ' 00:00:00')
    return tuple(t for t in trades if a <= t.open_time < b)
