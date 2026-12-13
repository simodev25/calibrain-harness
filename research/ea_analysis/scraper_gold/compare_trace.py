"""Strict ordered comparator for canonical Scraper Gold traces.

Compares two JSONL event streams produced by `native_trace.py` (reference) and by
the Python model (candidate). Comparison is exact on the fields that are stable
across runs; raw ticket/deal numbers are never compared (they are run-local).

Exit codes: 0 = equal, 1 = divergence, 2 = invalid input (e.g. empty trace).
"""
from __future__ import annotations

import argparse
import json
from collections import Counter

# Stable comparison key per event kind. Ticket/deal numbers are deliberately
# excluded: they are not comparable between runs.
KEYS = {
    "place_stop": ("time", "side", "px", "sl", "tp", "lot"),
    "place_failed": ("time", "side", "px", "sl", "tp"),
    "cancel": ("time", "side", "px", "lot"),
    "cancel_failed": ("time", "side", "px", "sl", "tp", "lot", "reason"),
    "cancel_eot": ("time", "side", "px", "lot"),
    "trigger": ("time", "side", "px", "lot"),
    "deal": ("time", "side", "px", "lot"),
    "modify": ("time", "side", "open", "sl", "tp"),
    "sl_trigger": ("time", "side", "sl", "tp", "cpx"),
    "tp_trigger": ("time", "side", "sl", "tp", "cpx"),
    "market_close": ("time", "side"),
    "margin_refused": ("time", "engine", "side", "retcode", "error", "free_margin"),
    "ea": ("time", "what"),
}


def load(path):
    out = []
    with open(path) as fh:
        for ln in fh:
            ln = ln.strip()
            if ln:
                out.append(json.loads(ln))
    return out


def key_of(ev):
    if hasattr(ev, "as_dict"):
        ev = ev.as_dict()
    kind = ev["kind"]
    if kind not in KEYS:
        raise ValueError(f"kind inconnu : {kind}")
    d = ev["data"]
    fields = (ev[k] if k == "time" else d[k] for k in KEYS[kind])
    result = (kind, *fields)
    # A printed suppression count is evidence attached to this one logged
    # refusal, not an ordered trace of the unprinted requests.
    if kind == "margin_refused" and "similar_messages_suppressed" in d:
        result += (d["similar_messages_suppressed"],)
    if any(v is None for v in result):
        raise ValueError(f"champ de comparaison nul : {kind}")
    return result


def chronological(events):
    previous_time = None
    previous_seq = None
    has_seq = None
    for event in events:
        ev = event.as_dict() if hasattr(event, "as_dict") else event
        stamp, seq = ev["time"], ev.get("seq")
        if previous_time is not None and stamp < previous_time:
            raise ValueError("horloge de marché non chronologique")
        if has_seq is not None and has_seq != ("seq" in ev):
            raise ValueError("couverture de séquence incohérente")
        if "seq" in ev and (type(seq) is not int or (previous_seq is not None and seq <= previous_seq)):
            raise ValueError("séquence non strictement croissante")
        previous_time, previous_seq, has_seq = stamp, seq, "seq" in ev
        yield ev


def compare(ref, cand):
    """Return (exit_code, report)."""
    if not ref or not cand:
        return 2, {"error": "trace vide (preuve invalide)"}
    try:
        ref_keys = list(map(key_of, chronological(ref)))
        cand_keys = list(map(key_of, chronological(cand)))
        rc, cc = Counter(ref_keys), Counter(cand_keys)
    except (KeyError, TypeError, ValueError) as exc:
        return 2, {"error": f"trace invalide : {exc}"}
    missing = rc - cc
    extra = cc - rc
    # first divergence in strict order
    first = None
    for i, (a, b) in enumerate(zip(ref_keys, cand_keys)):
        if a != b:
            first = {"index": i, "reference": a, "candidate": b}
            break
    if first is None and len(ref) != len(cand):
        i = min(len(ref), len(cand))
        first = {"index": i,
                 "reference": ref_keys[i] if i < len(ref) else None,
                 "candidate": cand_keys[i] if i < len(cand) else None,
                 "note": "longueurs differentes"}
    report = {
        "n_reference": len(ref), "n_candidate": len(cand),
        "missing_total": sum(missing.values()), "extra_total": sum(extra.values()),
        "first_divergence": first,
        "missing": [list(k) for k, n in missing.items() for _ in range(n)][:50],
        "extra": [list(k) for k, n in extra.items() for _ in range(n)][:50],
    }
    return (0 if first is None else 1), report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("reference")
    ap.add_argument("candidate")
    args = ap.parse_args(argv)
    code, report = compare(load(args.reference), load(args.candidate))
    print(json.dumps(report, indent=1, sort_keys=True, default=str))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
