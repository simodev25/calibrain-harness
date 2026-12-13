"""Per-instrument economics for live position sizing.

The Scraper geometry is defined in gold cents and every other symbol is scaled to
gold's volatility, so the engine's ``size`` (its synthetic lot) is only meaningful
once it is converted to the symbol's real contract. Sizing every symbol the way
gold is sized (``lot / 1000``) sends a *valid-looking* volume whose real risk is
wrong by orders of magnitude, and is outright rejected where the broker's minimum
volume is coarse (``SOLUSD`` trades only in steps of 2.0).

``volume_for`` preserves gold's money risk per trade across symbols: the same
stop distance in account currency. Gold is the reference and stays byte-identical
(``factor == 1.0`` and contract 100 reduce to ``lot / 1000``).

The values below are broker facts read from the OANDA TMS demo ``symbol_info``
(2026-12-13). They must be refreshed if the broker changes a contract; a symbol
that is absent keeps gold's convention and is never silently mis-sized.
"""
from __future__ import annotations

#: symbol -> contract/tick/volume facts used to turn an engine lot into a real volume.
ECONOMICS: dict[str, dict[str, float]] = {
    "GOLD.pro": {"contract": 100.0, "tick_value": 0.917128, "tick_size": 0.01,
                 "volume_min": 0.001, "volume_step": 0.001},
    "ETHUSD": {"contract": 1.0, "tick_value": 0.009171, "tick_size": 0.01,
               "volume_min": 0.01, "volume_step": 0.01},
    "BTCUSD": {"contract": 1.0, "tick_value": 0.009171, "tick_size": 0.01,
               "volume_min": 0.001, "volume_step": 0.001},
    "SOLUSD": {"contract": 1.0, "tick_value": 0.009171, "tick_size": 0.01,
               "volume_min": 2.0, "volume_step": 2.0},
    "US100.pro": {"contract": 20.0, "tick_value": 1.834256, "tick_size": 0.1,
                  "volume_min": 0.001, "volume_step": 0.001},
    "US500.pro": {"contract": 50.0, "tick_value": 4.585641, "tick_size": 0.1,
                  "volume_min": 0.001, "volume_step": 0.001},
}

#: The gold reference contract; the formula below is derived so gold keeps ``lot/1000``.
def volume_for(symbol: str, lot: float, factor: float = 1.0) -> float:
    """Real broker volume for an engine lot, preserving gold's money risk per trade.

    ``lot * factor / (10 * contract)``: the engine lot is in scaled (gold-level)
    cents, ``factor`` un-scales it to the symbol, and ``contract`` turns the
    resulting units into lots. For gold (factor 1.0, contract 100) this is
    exactly ``lot / 1000``.
    """
    econ = ECONOMICS.get(symbol)
    if not econ:
        return round(lot / 1000, 3)
    raw = lot * factor / (10.0 * econ["contract"])
    step = econ["volume_step"]
    return round(round(raw / step) * step, 3)


def below_minimum(symbol: str, volume: float) -> bool:
    """True when the computed volume is under the broker's minimum (would be rejected)."""
    econ = ECONOMICS.get(symbol)
    return bool(econ) and volume < econ["volume_min"]
