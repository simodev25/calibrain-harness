"""Parse the MT5 HTML report's Orders table (with the engine comment).

The report `SG_*.htm` carries a Comment column the tester log lacks: the engine
label (`Scrap A`..`Scrap D`). This is the engine->order mapping used for the
scheduler analysis. Orders rows have 11 <td> cells.
"""
from __future__ import annotations

import re

ROW = re.compile(r"<tr[^>]*align=right>(.*?)</tr>", re.S)
CELL = re.compile(r"<td[^>]*>(.*?)</td>", re.S)
TAG = re.compile(r"<[^>]+>")
TYPES = ("buy stop", "sell stop")


def _cells(row):
    return [TAG.sub("", c).strip() for c in CELL.findall(row)]


def read_orders(path):
    """Return list of dicts: open, ticket, type, price, sl, tp, close, state, engine."""
    with open(path, encoding="utf-16") as fh:
        txt = fh.read()
    out = []
    for row in ROW.findall(txt):
        c = _cells(row)
        if len(c) != 11 or c[3] not in TYPES:
            continue
        out.append({
            "open": c[0], "ticket": int(c[1]), "type": c[3],
            "price": float(c[5]), "sl": float(c[6]), "tp": float(c[7]),
            "close": c[8], "state": c[9], "engine": c[10],
        })
    return out


def main():
    import sys
    from collections import Counter
    orders = read_orders(sys.argv[1])
    print(f"{len(orders)} orders")
    print("engines:", Counter(o["engine"] for o in orders))
    print("states :", Counter(o["state"] for o in orders))


if __name__ == "__main__":
    main()
