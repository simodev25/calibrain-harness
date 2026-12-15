"""Compare an EXUNU analysis with ours; CLI prints a table over all captures."""
from __future__ import annotations

import json
import sys
from pathlib import Path

PRICE_TOL = 0.0004  # 0.04 %
CAPTURES = Path(__file__).resolve().parent / "captures"


def _liq_match(a: dict, items: list[dict]) -> bool:
    return any(
        b.get("side") == a.get("side") and b.get("timeframe") == a.get("timeframe")
        and abs(b["price"] - a["price"]) <= PRICE_TOL * abs(a["price"])
        for b in items
    )


def _range_delta(a: dict | None, b: dict | None) -> float | None:
    if not a or not b:
        return None
    return max(abs(b["high"] - a["high"]) / a["high"],
               abs(b["low"] - a["low"]) / a["low"]) * 100


def _overlap(a: dict | None, b: dict | None) -> float:
    if not a or not b:
        return 0.0
    inter = min(a["high"], b["high"]) - max(a["low"], b["low"])
    union = max(a["high"], b["high"]) - min(a["low"], b["low"])
    if union <= 0:
        return 1.0 if inter == 0 else 0.0
    return max(0.0, inter) / union


_BIAS = {"ranging": "sideways"}


def _bias(r: dict) -> str | None:
    b = _status(r).get("htf")
    return _BIAS.get(b, b)


def _status(r: dict) -> dict:
    return r.get("marketStatus") or {}


def compare(exunu: dict, ours: dict) -> dict:
    theirs = exunu.get("liquidityTargets") or []
    mine = ours.get("liquidityTargets") or []
    se, so = _status(exunu), _status(ours)
    return {
        "liquidity_matched": sum(_liq_match(a, mine) for a in theirs),
        "liquidity_total": len(theirs),
        "range_delta_pct": _range_delta(exunu.get("dealingRange"), ours.get("dealingRange")),
        "ote_overlap": _overlap(exunu.get("ote"), ours.get("ote")),
        "stage_equal": se.get("stage") == so.get("stage"),
        "bias_equal": _bias(exunu) == _bias(ours),
        "plan_equal": (exunu.get("direction") == ours.get("direction")
                       and se.get("direction") == so.get("direction")),
    }


def meets(c: dict) -> bool:
    total = c["liquidity_total"]
    ratio = c["liquidity_matched"] / total if total else 1.0
    return c["stage_equal"] and ratio >= 0.6


def main(paths: list[Path]) -> int:
    rows = []
    for p in paths:
        cap = json.loads(p.read_text())
        if not cap.get("ours"):
            continue
        rows.append((p.name, compare(cap["exunu"], cap["ours"]),
                     _status(cap["exunu"]).get("stage"), _status(cap["ours"]).get("stage")))
    print(f"{'capture':44} {'liq':>6} {'rngΔ%':>7} {'ote':>5} {'stage(exunu/ours)':32} bias plan ok")
    for name, c, st_e, st_o in rows:
        rd = "-" if c["range_delta_pct"] is None else f"{c['range_delta_pct']:.3f}"
        print(f"{name:44} {c['liquidity_matched']:>2}/{c['liquidity_total']:<3} {rd:>7} "
              f"{c['ote_overlap']:5.2f} {st_e + '/' + str(st_o):32} "
              f"{'Y' if c['bias_equal'] else 'N':>4} {'Y' if c['plan_equal'] else 'N':>4} "
              f"{'Y' if meets(c) else 'N'}")
    ok = sum(meets(c) for _, c, _, _ in rows)
    share = ok / len(rows) if rows else 0.0
    print(f"\ncaptures meeting criterion (stage equal and liquidity ≥ 60 %): {ok}/{len(rows)} = {share:.0%}")
    return 0


if __name__ == "__main__":
    args = [Path(a) for a in sys.argv[1:]]
    sys.exit(main(args or sorted(CAPTURES.glob("*.json"))))
