"""Identity and execution boundary for EXUNU M15 orders."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json


@dataclass(frozen=True)
class ExunuIntent:
    market_id: str
    symbol: str
    close_ms: int
    direction: str
    entry: float
    stop_loss: float
    take_profit: float

    @property
    def request_id(self) -> str:
        key = json.dumps([self.market_id, self.symbol, self.close_ms], separators=(",", ":"))
        return hashlib.sha256(key.encode()).hexdigest()

    @property
    def comment(self) -> str:
        return "cb:EXUNU SMC:" + self.request_id[:16]
