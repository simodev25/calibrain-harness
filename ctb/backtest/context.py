"""Build a Jev dossier from past candles only, using the same feature math as live."""
from __future__ import annotations

from bisect import bisect_left, bisect_right

from ..config import Settings
from ..features import build_state
from ..market.store import MAX_BARS, Bar, MarketStore
from .history import Dataset


def build_replay_context(dataset: Dataset, at_ms: int, settings: Settings, *,
                         position: dict | None, costs: dict | None = None,
                         calendar_risk: dict | None = None, models_factory=None) -> tuple[dict, dict] | None:
    symbol = dataset.request.symbol
    if settings.decision_tf != dataset.request.timeframe:
        raise ValueError("Replay profile must match the frozen cadence")
    store = MarketStore([symbol])
    state = store[symbol]
    state.source = "mt5"
    state.instrument = dataset.instrument.copy()
    boundary = bisect_right(dataset.clock_breaks, at_ms)
    since = dataset.clock_breaks[boundary - 1] if boundary else None
    for tf, series in dataset.bars.items():
        end = bisect_right(series, at_ms, key=lambda bar: bar.end_ms)
        first = bisect_left(series, since, key=lambda bar: bar.start_ms) if since is not None else 0
        state.bars[tf] = [
            Bar(b.start_ms, b.open, b.high, b.low, b.close, b.tick_volume, None,
                end_t=b.end_ms, spread_points=b.spread_points)
            for b in series[max(first, end - MAX_BARS):end]
        ]
    closed = state.bars[settings.decision_tf]
    if not closed or closed[-1].end_t != at_ms:
        return None
    last = closed[-1]
    if last.spread_points is not None:
        spread = dataset.point * last.spread_points
        state.ticker.update(bid1Price=last.c, ask1Price=last.c + spread, lastPrice=last.c + spread / 2)
    else:
        state.ticker.update(lastPrice=last.c)
    result = build_state(store, symbol, settings, position=position, include_news=False,
                         costs=costs, calendar_risk=calendar_risk,
                         models=models_factory(store) if models_factory is not None else None,
                         as_of_s=at_ms / 1000)
    if result:
        dossier, _ = result
        dossier["market_data"].update(source="Historical MT5", price_basis="completed bid candle and recorded bar spread"
                                      if last.spread_points is not None else "completed bid candle; spread unavailable")
        dossier["market_data"]["unavailable"].extend(["historical macro", "archived headlines"])
    return result
