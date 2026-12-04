"""Summaries of the simulated ledger and separate paired forecast evidence."""
from __future__ import annotations

from ..calibration import MIN_FIT
from ..evaluation.validation import bootstrap_ci, skill


def performance(outcomes: list[dict], *, incomplete=False) -> dict:
    closed = sorted((x for x in outcomes if x.get("status") == "closed"), key=lambda x: x["exit_ms"])
    unknown = sum(x.get("status") in ("indeterminate", "unavailable") for x in outcomes)
    total = peak = drawdown = 0.0
    curve = []
    for row in closed:
        total += row["net_r"]
        peak = max(peak, total)
        drawdown = max(drawdown, peak - total)
        curve.append([row["exit_ms"], round(total, 6)])
    known = bool(closed) or bool(outcomes) and not unknown
    return {"net_r": round(total, 6) if known else None,
            "drawdown_r": round(drawdown, 6) if known else None, "closed": len(closed),
            "indeterminate": unknown, "partial": incomplete or bool(unknown) or not known, "curve": curve,
            "win_rate": sum(x["net_r"] > 0 for x in closed) / len(closed) if closed else None}


def forecast_verdict(pairs: list[tuple[float, float]]) -> dict:
    lo, hi = bootstrap_ci(pairs)
    n = len(pairs)
    verdict = ("insufficient" if n < MIN_FIT else "skill" if lo is not None and lo > 0 else
               "no_skill" if hi is not None and hi < 0 else "inconclusive")
    return {"windows": n, "skill": skill(pairs), "interval": [lo, hi], "verdict": verdict}


def make_report(rows: list[dict], control_ms: int | None, total: int, *, candidates=None) -> dict:
    groups = {"all": rows} if control_ms is None else {
        "tuning": [r for r in rows if r["at_ms"] < control_ms],
        "control": [r for r in rows if r["at_ms"] >= control_ms],
    }
    results = {}
    for segment, rr in groups.items():
        expected = (total if segment == "all" else
                    sum((a < control_ms) == (segment == "tuning") for a in candidates)
                    if candidates is not None else len(rr))
        pairs, next_free = [], 0
        for r in rr:
            if r["at_ms"] < next_free or r.get("mature_ms") is None:
                continue
            if segment == "tuning" and r["mature_ms"] > control_ms:
                continue
            next_free = r["mature_ms"]  # reserve before looking at outcome
            if r.get("score") is not None:
                pairs.append(tuple(r["score"]))
        results[segment] = {
            "forecast": forecast_verdict(pairs),
            "processed": len(rr), "total": expected,
            "scenarios": {k: performance([r.get("outcomes", {}).get(k, {"status": "unavailable"}) for r in rr
                                          if r.get("model_status") != "skipped_boundary"],
                                         incomplete=len(rr) < expected)
                          for k in ("original", "positive_explore", "reference")},
        }
    errors = sum(r.get("model_status") not in ("ok", "skipped_boundary", "skipped_context") for r in rows)
    skipped = sum(r.get("model_status") == "skipped_context" for r in rows)
    return {"segments": results, "processed": len(rows), "total": total, "model_errors": errors,
            "skipped_context": skipped,
            "partial": len(rows) < total or bool(errors or skipped) or
            any(x["partial"] for group in results.values() for x in group["scenarios"].values())}
