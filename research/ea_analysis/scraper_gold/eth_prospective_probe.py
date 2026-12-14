"""Offline paired ETHUSD execution study. No broker client or order functions."""
from array import array
from bisect import bisect_left
from dataclasses import dataclass
from math import isfinite

ARM_MS = 60 * 60_000
CONFIRM_MS = 60_000
HOLD_MS = 15 * 60_000
GAP_MS = 30_000
STALE_MS = 5_000
SPREAD_CAP_R = 0.1


@dataclass(frozen=True)
class Intent:
    """Activation index in quote order, side (+1 long/-1 short), level and 1R."""
    at: int
    sign: int
    level: float
    risk: float


@dataclass(frozen=True)
class Outcome:
    status: str
    entry_ms: int | None = None
    exit_ms: int | None = None
    net_r: float | None = None


def compare(quotes, intents, *, latency_ms=500, fee_bp=1):
    """Revalue paired shadow intents, without cross-arm knowledge or daily reset.

    Intents must already be known at their activation tick. Returns one outcome
    per intent for each arm, in input order. For prospective scoring the caller
    must separately verify source coverage and chronology of the intent log.
    """
    if latency_ms not in (500, 3000) or fee_bp not in (1, 2, 0):
        raise ValueError("Unregistered latency or fee")
    times, breaks = array("q"), array("I")
    for t, bid, ask in quotes:
        if not isinstance(t, int) or (times and t < times[-1]):
            raise ValueError("Quote timestamps must be nondecreasing UTC milliseconds")
        if not (isfinite(bid) and isfinite(ask) and 0 < bid <= ask):
            raise ValueError("Invalid bid/ask")
        breaks.append(breaks[-1] + (t - times[-1] > GAP_MS) if times else 0)
        times.append(t)
    if any(not (0 <= i.at < len(times) and i.sign in (-1, 1)
                and isfinite(i.risk) and i.risk > 0
                and isfinite(i.level) and i.level > 0) for i in intents):
        raise ValueError("Invalid activation or level")
    if any(b.at < a.at for a, b in zip(intents, intents[1:])):
        raise ValueError("Intents must be chronological")

    def price(k, side):
        return quotes[k][2 if side == 1 else 1]

    def qualified(k, sign, level, risk):
        return (sign * (price(k, -sign) - level) > 0
                and quotes[k][2] - quotes[k][1] <= SPREAD_CAP_R * risk + 1e-10)

    def run(control):
        result = [None] * len(intents)
        orders = []
        for n, intent in enumerate(intents):
            i, sign, level, risk = intent.at, intent.sign, intent.level, intent.risk
            if control:
                level = price(i, sign) + sign * .5 * risk
            expires = times[i] + ARM_MS
            seen = None
            for k in range(i, len(times)):
                limit = expires if seen is None else seen + CONFIRM_MS
                if breaks[k] != breaks[i]:
                    result[n] = Outcome("unmeasured_signal")
                    break
                if times[k] > limit:
                    result[n] = Outcome("not_triggered" if seen is None else "not_confirmed")
                    break
                if seen is None and sign * (price(k, sign) - level) >= 0:
                    seen = times[k]
                if seen is not None and qualified(k, sign, level, risk):
                    orders.append((k, n, level))
                    break
            else:
                result[n] = Outcome("unmeasured_signal")

        busy_until = -1
        # A confirmation is a decision, not a fill. Reserve the one slot while
        # waiting for the delayed quote or the subsequent exit.
        for k, n, level in sorted(orders):
            sign, risk = intents[n].sign, intents[n].risk
            if times[k] <= busy_until:
                result[n] = Outcome("busy")
                continue
            order_at = times[k] + latency_ms
            i = bisect_left(times, order_at, k + 1)
            if i == len(times) or breaks[k] != breaks[i] or times[i] - order_at > STALE_MS:
                result[n] = Outcome("unmeasured_entry")
                busy_until = order_at + STALE_MS
                continue
            if not qualified(i, sign, level, risk):
                result[n] = Outcome("requote_rejected")
                busy_until = times[i]
                continue
            entry = price(i, sign)
            deadline = times[i] + HOLD_MS
            result[n] = Outcome("unmeasured_exit", times[i])
            busy_until = deadline + STALE_MS
            for j in range(i, len(times)):
                if breaks[j] != breaks[i] or times[j] > deadline + STALE_MS:
                    break
                exit_price = price(j, -sign)
                gross = sign * (exit_price - entry)
                if gross <= -risk or times[j] >= deadline:
                    cost = (entry + exit_price) * fee_bp / 20_000
                    result[n] = Outcome("closed", times[i], times[j], (gross - cost) / risk)
                    busy_until = times[j]
                    break
        assert all(r is not None for r in result)
        return tuple(result)

    return {"pivot": run(False), "control": run(True)}
