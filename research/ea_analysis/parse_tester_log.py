"""Boîte noire : extrait le comportement d'un EA depuis le journal du Strategy Tester MT5.

Lit le log de l'agent testeur (UTF-16 ou UTF-8), récupère chaque deal
(entrée/sortie), les déclenchements SL/TP, et calcule des statistiques
comportementales : répartition horaire des entrées, volumes, durée de
détention, répartition des sorties. Lecture seule ; ne touche à rien.

Usage:
    python3 parse_tester_log.py "<chemin/agent.log>" [--from "17:43:29"] [--to "17:46:20"]
"""
from __future__ import annotations

import argparse
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
import statistics

DEAL = re.compile(
    r"(?P<ts>\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})\s+deal #(?P<id>\d+) "
    r"(?P<side>buy|sell) (?P<vol>\d+(?:\.\d+)?) (?P<sym>\S+) at (?P<price>\d+(?:\.\d+)?)"
)
ORDER_PERF = re.compile(r"(?P<ts>\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})\s+order performed (buy|sell)")
TRIGGER = re.compile(r"(?P<ts>\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})\s+(?P<kind>stop loss|take profit) triggered")
PENDING = re.compile(r"(?P<ts>\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2})\s+(?P<kind>buy stop|sell stop|buy limit|sell limit) ")
WALL = re.compile(r"^\S+\t\S+\t(?P<t>\d{2}:\d{2}:\d{2}\.\d+)")


def decode(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ("utf-16", "utf-8", "latin-1"):
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, UnicodeError):
            continue
    return raw.decode("utf-8", "replace")


def parse(text: str, t_from: str | None, t_to: str | None) -> dict:
    deals, sl, tp, pending = [], 0, 0, Counter()
    for line in text.splitlines():
        w = WALL.match(line)
        wall = w.group("t")[:8] if w else None
        if t_from and wall and wall < t_from:
            continue
        if t_to and wall and wall > t_to:
            continue
        m = DEAL.search(line)
        if m:
            deals.append(dict(ts=m.group("ts"), id=int(m.group("id")), side=m.group("side"),
                              vol=float(m.group("vol")), sym=m.group("sym"), price=float(m.group("price"))))
            continue
        if TRIGGER.search(line):
            sl += "stop loss" in line
            tp += "take profit" in line
        p = PENDING.search(line)
        if p:
            pending[p.group("kind")] += 1
    return dict(deals=deals, sl_triggered=sl, tp_triggered=tp, pending=dict(pending))


def summarize(parsed: dict) -> dict:
    deals = parsed["deals"]
    if not deals:
        return dict(deals=0, note="aucun deal dans la fenêtre — l'EA n'a pas tradé (ou test interrompu)")
    by_side = Counter(d["side"] for d in deals)
    hours = Counter(int(d["ts"][11:13]) for d in deals)
    vols = [d["vol"] for d in deals]
    per_day = {}
    for d in deals:
        per_day.setdefault(d["ts"][:10], 0)
        per_day[d["ts"][:10]] += 1
    return dict(
        deals=len(deals), syms=dict(Counter(d["sym"] for d in deals)),
        buys=by_side.get("buy", 0), sells=by_side.get("sell", 0),
        first=deals[0]["ts"], last=deals[-1]["ts"],
        entry_hour_hist={f"{h:02d}h": hours[h] for h in sorted(hours)},
        session_hint=("nuit/soir (UTC broker)" if sum(v for h, v in hours.items() if 18 <= h or h < 8) > len(deals) / 2
                      else "journée"),
        vol_min=min(vols), vol_max=max(vols), vol_median=statistics.median(vols),
        vol_distinct=len(set(vols)),
        sl_triggered=parsed["sl_triggered"], tp_triggered=parsed["tp_triggered"],
        pending=parsed["pending"], days=len(per_day), trades_per_day=round(len(deals) / max(len(per_day), 1), 2),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("log", type=Path)
    ap.add_argument("--from", dest="t_from", default=None)
    ap.add_argument("--to", dest="t_to", default=None)
    args = ap.parse_args()
    parsed = parse(decode(args.log), args.t_from, args.t_to)
    import json
    print(json.dumps(summarize(parsed), indent=2, ensure_ascii=False))
    print("\n5 premiers deals:")
    for d in parsed["deals"][:5]:
        print(" ", d)


if __name__ == "__main__":
    main()
