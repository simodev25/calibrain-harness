"""Comparateur journal EA ↔ exports natifs, pour le rapport d'écarts du Combo.

Lit le journal de décisions de l'expert (`time;magic;event;side;price;sl;tp`) et
les exports natifs `Bober_*_Trades.csv` (Hoggy Mode 37, UBS Mode 35), puis mesure
par branche le taux de décisions reproduites (niveaux/poses) et le volume
d'écarts (extras). Aucune exception codée en dur : les extras sont listés.
"""
import argparse
import json
from collections import Counter, namedtuple
from pathlib import Path

from . import short_audit as au
from .gt_extract import read_bober

Record = namedtuple('Record', 'magic side time price')

HEADER = ('time', 'magic', 'event', 'side', 'price', 'sl', 'tp')
EVENTS = ('place', 'refused', 'reject', 'cancel', 'entry', 'edit',
          'exit_sl', 'exit_tp', 'exit_market')

# Fenêtre des datasets natifs scellés (2026.06.01–2026.12.01).
DATA = Path(__file__).with_name('data')
NATIVE_UBS = DATA / 'gb_m35_2026' / 'Bober_GOLD.pro_Mode35_r01_Trades.csv'
NATIVE_HOGGY = DATA / 'gb_m37_2026' / 'Bober_GOLD.pro_Mode37_r01_Trades.csv'

UBS = (987, 988, 989)
HOGGY = (945, 946, 947, 948, 949, 950, 951, 952, 953, 959)


def branch_of(magic):
    if magic in UBS:
        return 'UBS'
    if magic in HOGGY:
        return 'Hoggy'
    if magic in (962, 963):
        return 'Titan'
    if magic == 909:
        return '909'
    raise ValueError(f'magic inconnu : {magic}')


def load_journal(text):
    """Journal EA -> listes de Records (entrées) + compteurs d'événements."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        return (), Counter()
    header = tuple(lines[0].split(';'))
    if header != HEADER:
        raise ValueError(f'En-tête de journal inattendue : {header}')
    entries, events = [], Counter()
    for ln in lines[1:]:
        time, magic, event, side, price, sl, tp = ln.split(';')
        if event not in EVENTS:
            raise ValueError(f'Événement inconnu : {event}')
        events[event] += 1
        if event == 'entry':
            entries.append(Record(int(magic), au.side(side), au._ts(time),
                                  int(round(float(price) * 100))))
    return tuple(entries), events


def match_entries(native, ea, tol_s, tol_c):
    """Apparie chaque natif à l'entrée EA la plus proche (magic, sens, Δt, Δp).

    Appariement glouton : pour chaque natif, l'entrée EA la plus proche en temps
    parmi celles encore libres et dans les tolérances. Renvoie matched, missing,
    extra (listes de tuples).
    """
    used = [False] * len(ea)
    matched = 0
    missing = []
    for n in sorted(native, key=lambda r: r.time):
        best = -1
        for i, e in enumerate(ea):
            if used[i] or e.magic != n.magic or e.side != n.side:
                continue
            if abs(e.time - n.time) > tol_s or abs(e.price - n.price) > tol_c:
                continue
            if best < 0 or abs(e.time - n.time) < abs(ea[best].time - n.time):
                best = i
        if best < 0:
            missing.append(tuple(n))
        else:
            used[best] = True
            matched += 1
    extra = [tuple(e) for i, e in enumerate(ea) if not used[i]]
    return dict(matched=matched, missing=missing, extra=extra)


def native_records():
    """Entrées natives par source (UBS Mode 35, Hoggy Mode 37)."""
    out = {}
    for src, path in (('UBS', NATIVE_UBS), ('Hoggy', NATIVE_HOGGY)):
        out[src] = [Record(t.magic, t.side, t.open_time, t.open_px)
                    for t in read_bober(path)]
    return out


def summarize(entries, tol_s, tol_c):
    """Rapport par branche/magic : taux de poses reproduites et extras."""
    nat = native_records()
    rep = {}
    for branch, magics in (('UBS', UBS), ('Hoggy', HOGGY),
                           ('Titan', (962, 963)), ('909', (909,))):
        rows = {}
        for m in magics:
            n = [r for r in nat.get(branch, nat.get('Hoggy', [])) if r.magic == m]
            e = [r for r in entries if r.magic == m]
            if not n and not e:
                continue
            res = match_entries(n, e, tol_s, tol_c)
            rows[m] = dict(native=len(n), ea=len(e), matched=res['matched'],
                           extra=len(res['extra']), missing=len(res['missing']))
        tot_n = sum(r['native'] for r in rows.values())
        tot_e = sum(r['ea'] for r in rows.values())
        tot_m = sum(r['matched'] for r in rows.values())
        rep[branch] = dict(per_magic=rows, native=tot_n, ea=tot_e, matched=tot_m,
                           rate=(tot_m / tot_n if tot_n else None))
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--journal', type=Path, required=True)
    ap.add_argument('--tol-s', type=int, default=300)
    ap.add_argument('--tol-c', type=int, default=200)
    ap.add_argument('--out', type=Path)
    args = ap.parse_args(argv)
    entries, events = load_journal(args.journal.read_text())
    rep = summarize(entries, args.tol_s, args.tol_c)
    report = dict(window='2026.06.01..2026.12.01', tol_s=args.tol_s, tol_c=args.tol_c,
                  event_counts=dict(events), branches=rep)
    print(json.dumps(report, indent=1, sort_keys=True, default=str))
    if args.out:
        args.out.write_text(json.dumps(report, indent=1, sort_keys=True, default=str))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
