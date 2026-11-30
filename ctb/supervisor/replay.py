"""Conservative estimates from locally observed quotes, never broker fills."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from statistics import median

from .contract import number, parse_proposal, positive


@dataclass(frozen=True)
class Exit:
    at: float
    price: float
    reason: str
    pnl: float | None


@dataclass(frozen=True)
class ReplayResult:
    baseline: Exit | None
    shadow: Exit | None
    status: str
    reason: str | None
    giveback: dict[str, float | None]
    early_exit: bool | None
    tp_extensions: int
    latency_ms: tuple[float, ...]
    skipped_proposals: int


def _valid_levels(side: int, price: float, sl: float, tp: float, proposal, metadata: dict) -> bool:
    tick, point, stops, freeze = (metadata.get(k) for k in ("tick_size", "point", "stops_level", "freeze_level"))
    if not (positive(tick) and positive(point) and number(stops) and stops >= 0 and number(freeze) and freeze >= 0):
        return False
    d = lambda v: Decimal(str(v))
    sl_gap, tp_gap = (d(price)-d(sl))*side, (d(tp)-d(price))*side
    minimum = d(max(stops, freeze))*d(point)
    return (sl_gap > 0 and tp_gap > 0
            and (proposal.sl is None or (d(sl) % d(tick) == 0 and sl_gap >= minimum))
            and (proposal.tp is None or (d(tp) % d(tick) == 0 and tp_gap >= minimum)))


def compare_trade(original, analyses, quotes, *, fees, max_gap_s: float = 10) -> ReplayResult:
    opened, deadline, entry, sl, tp = (original.get(k) for k in ("opened_ts", "deadline_ts", "entry", "sl", "tp"))
    cash = original.get("cash_per_price")
    comparable = positive(cash) and number(fees) and fees >= 0
    exits: dict[str, Exit] = {}
    high: dict[str, float] = {}
    latencies = tuple(a["latency_ms"] for a in analyses if number(a.get("latency_ms")))
    tp_extensions = skipped = 0

    def result(reason=None):
        base, shadow = exits.get("baseline"), exits.get("shadow")
        return ReplayResult(base, shadow, "estimated" if reason is None else "indeterminate", reason,
                            {name: high.get(name, exit.pnl)-exit.pnl if exit and exit.pnl is not None else None
                             for name, exit in (("baseline", base), ("shadow", shadow))},
                            shadow.at < base.at and base.pnl > 0 and base.pnl > shadow.pnl
                            if not reason and base and shadow else None, tp_extensions, latencies, skipped)

    if not (all(positive(v) for v in (opened, deadline, entry, sl, tp, max_gap_s)) and opened < deadline
            and original.get("side") in ("long", "short")):
        return result("invalid_original_trade")
    direction = 1 if original["side"] == "long" else -1
    if (entry-sl)*direction <= 0 or (tp-entry)*direction <= 0:
        return result("invalid_original_bracket")
    levels = {"baseline": (sl, tp), "shadow": (sl, tp)}
    tape = []
    for q in quotes:
        t, stamp, bid, ask = (q.get(k) for k in ("observed_at", "quote_ts", "bid", "ask"))
        if not all(positive(v) for v in (t, stamp, bid, ask)) or not stamp <= t or bid > ask:
            return result("invalid_quote")
        if opened <= stamp and t <= deadline+max_gap_s:
            # Order stops using broker time, not the later polling timestamp.
            tape.append((stamp, 0, q))
    for a in analyses:
        t, captured, expires = (a.get(k) for k in ("finished_at", "captured_at", "expires_at"))
        if (a.get("status") == "accepted" and all(number(x) for x in (t, captured, expires))
                and opened <= captured <= t < min(expires, deadline)):
            tape.append((t, 1, a))
    tape.sort(key=lambda x:(x[0], x[1]))
    collisions = Counter(t for t, _, _ in tape)
    last_seen, last_tick, price = opened, opened, None
    pending_close: tuple[float, float] | None = None
    close_candidate: tuple[float, float] | None = None
    used_extensions: set[str] = set()

    def pnl(value):
        return (value-entry)*direction*cash-fees if comparable else None

    def exit_policy(name, at, value, cause):
        exits[name] = Exit(at, value, cause, pnl(value))
        if comparable:
            high[name] = max(high.get(name, pnl(value)), pnl(value))

    for t, kind, row in tape:
        if close_candidate and t > close_candidate[0]:
            if "shadow" not in exits:
                exit_policy("shadow", *close_candidate, "supervisor_close")
            close_candidate = None
        if len(exits) == 2:
            break
        if collisions[t] > 1 and "shadow" not in exits:
            return result("ambiguous_order")
        if kind == 0:
            observed = row["observed_at"]
            if (t-last_tick > max_gap_s or (price is not None and t <= last_tick)
                    or not 0 <= observed-last_seen <= max_gap_s or observed-t > max_gap_s):
                return result("quote_gap")
            last_seen, last_tick = observed, t
            price = row["bid" if direction > 0 else "ask"]
            for name, (stop, target) in levels.items():
                if name in exits:
                    continue
                if comparable:
                    high[name] = max(high.get(name, pnl(entry)), pnl(price))
                cause = "sl" if (price-stop)*direction <= 0 else "tp" if (target-price)*direction <= 0 else None
                if name == "shadow" and cause and close_candidate and t == close_candidate[0]:
                    return result("ambiguous_order")
                if t >= deadline:
                    exit_policy(name, observed, price, "deadline")
                elif cause:
                    exit_policy(name, t, price, cause)
            if pending_close and "shadow" not in exits and t > pending_close[0]:
                # A hypothetical close needs a quote available after completion.
                if observed < pending_close[1]:
                    # Other ticks may have triggered a native exit before this quote was observed.
                    close_candidate = (observed, price)
                else:
                    skipped += 1
                pending_close = None
        elif "shadow" not in exits:
            try:
                p = parse_proposal(row.get("proposal"))
            except ValueError:
                skipped += 1
                continue
            if p.action == "close" and close_candidate is None:
                if pending_close is None or t >= pending_close[1]:
                    pending_close = (t, min(row["expires_at"], deadline))
            elif p.action == "adjust":
                if price is None or t-last_tick > max_gap_s:
                    return result("quote_gap")
                if last_seen > t:
                    return result("ambiguous_order")
                old_sl, old_tp = levels["shadow"]
                new_sl, new_tp = p.sl if p.sl is not None else old_sl, p.tp if p.tp is not None else old_tp
                extended = (new_tp-old_tp)*direction > 0
                if ((new_sl-old_sl)*direction < 0 or (extended and (not row.get("extended_tp")
                        or not set(p.evidence_ids)-used_extensions))
                        or not _valid_levels(direction, price, new_sl, new_tp, p, row.get("position_before") or {})):
                    skipped += 1
                    continue
                levels["shadow"] = new_sl, new_tp
                if extended:
                    tp_extensions += 1
                    used_extensions.update(p.evidence_ids)
    if close_candidate and "shadow" not in exits:
        exit_policy("shadow", *close_candidate, "supervisor_close")
    if len(exits) < 2:
        # When coverage ends before the deadline, the terminal interval is not reconstructed.
        return result("incomplete_quote_path")
    return result(None if comparable else "missing_cost_or_conversion")


def summarize(results: list[ReplayResult]) -> dict:
    comparable = [r for r in results if r.status == "estimated"]
    latencies = [v for r in results for v in r.latency_ms]
    return {"trades":len(results), "estimated":len(comparable), "indeterminate":len(results)-len(comparable),
            "coverage":len(comparable)/len(results) if results else None,
            "indeterminate_reasons":dict(Counter(r.reason for r in results if r.reason)),
            "net_delta":sum(r.shadow.pnl-r.baseline.pnl for r in comparable) if comparable else None,
            "giveback":{k:sum(r.giveback[k] for r in comparable) if comparable else None for k in ("baseline","shadow")},
            "early_exits":sum(bool(r.early_exit) for r in comparable),
            "tp_extensions":sum(r.tp_extensions for r in results), "skipped_proposals":sum(r.skipped_proposals for r in results),
            "median_latency_ms":median(latencies) if latencies else None}
