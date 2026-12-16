"""Fixed-horizon markouts for the original ETH V1 simulated fills (offline only)."""
from dataclasses import dataclass, field
from math import fsum
from statistics import median

from ctb.eth_pilot_shadow import EXIT_TOLERANCE_MS
from ctb.eth_pilot_signal import EntryGate, Quote

MINUTES = (1, 5, 15)


@dataclass(frozen=True)
class Mark:
    ms: int
    net_r: float
    mid_r: float
    mae_r: float
    mfe_r: float


@dataclass
class TradePath:
    entered_ms: int
    side: int
    entry: float
    mid: float
    risk: float
    mae_r: float = 0.0
    mfe_r: float = 0.0
    next_horizon: int = 0
    marks: dict[int, Mark] = field(default_factory=dict)
    shadow_r: float | None = None
    stop_ms: int | None = None

    def update(self, quote: Quote) -> bool:
        """Return False after observing or missing every fixed horizon."""
        mid = (quote.bid + quote.ask) / 2
        exit_price = quote.bid if self.side == 1 else quote.ask
        gross = self.side * (exit_price - self.entry)
        self.mae_r = max(self.mae_r, -gross / self.risk)
        self.mfe_r = max(self.mfe_r, gross / self.risk)
        while self.next_horizon < len(MINUTES):
            minutes = MINUTES[self.next_horizon]
            due = self.entered_ms + minutes * 60_000
            if quote.ms < due:
                return True
            if quote.ms - due <= EXIT_TOLERANCE_MS:
                fee = (self.entry + exit_price) / 20_000
                self.marks[minutes] = Mark(quote.ms, (gross - fee) / self.risk,
                                          self.side * (mid - self.mid) / self.risk,
                                          self.mae_r, self.mfe_r)
            self.next_horizon += 1
        return False


class EntryDiagnostic:
    """Observe the replay without altering stops, entries, or portfolio occupancy."""

    def __init__(self):
        self.last_ms: int | None = None
        self.paths: dict[tuple[str, str], TradePath] = {}
        self.active: list[TradePath] = []
        self.risks: dict[tuple[str, str], float] = {}

    def observe(self, quote: Quote, events: list[dict]) -> None:
        if self.last_ms is not None and quote.ms - self.last_ms > EntryGate.GAP_MS:
            self.active.clear()   # subsequent horizons remain missing, not valued across the gap
        self.last_ms = quote.ms
        for event in events:
            key = event["arm"], event["ref"]
            kind = event["kind"]
            if kind == "armed":
                self.risks[key] = event["risk"]
            elif kind == "entry":
                if key in self.paths:
                    raise ValueError(f"Duplicate simulated entry {key}")
                path = TradePath(quote.ms, event["side"], event["price"],
                                 (quote.bid + quote.ask) / 2, self.risks.pop(key))
                self.paths[key] = path
                self.active.append(path)
            elif "net_r" in event:
                path = self.paths[key]
                path.shadow_r = event["net_r"]
                if kind == "stop":
                    path.stop_ms = quote.ms
            else:
                self.risks.pop(key, None)
        if self.active:
            self.active = [path for path in self.active if path.update(quote)]

    def report(self) -> dict:
        report = {}
        for arm in sorted({key[0] for key in self.paths}):
            paths = [path for (name, _), path in self.paths.items() if name == arm]
            horizons = {}
            for h in MINUTES:
                valid = [(path, path.marks[h]) for path in paths if h in path.marks]
                paired = [(p, m) for p, m in valid if p.shadow_r is not None]
                stopped = [m for p, m in valid if p.stop_ms is not None and p.stop_ms <= m.ms]
                marks = [m for _, m in valid]
                horizons[str(h)] = {
                    "n": len(marks), "missing": len(paths) - len(marks),
                    "net_r": fsum(m.net_r for m in marks) if marks else None,
                    "mid_r": fsum(m.mid_r for m in marks) if marks else None,
                    "positive": sum(m.net_r > 0 for m in marks),
                    "median_mae_r": median(m.mae_r for m in marks) if marks else None,
                    "median_mfe_r": median(m.mfe_r for m in marks) if marks else None,
                    "paired_n": len(paired),
                    "paired_shadow_r": fsum(p.shadow_r for p, _ in paired) if paired else None,
                    "paired_fixed_r": fsum(m.net_r for _, m in paired) if paired else None,
                    "stopped_before_mark": len(stopped),
                    "stopped_then_profitable": sum(m.net_r > 0 for m in stopped),
                }
            report[arm] = {"entries": len(paths), "horizons": horizons}
        return report
