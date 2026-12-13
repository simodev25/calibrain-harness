"""Indicative Scraper Gold budget hypotheses for GOLD.pro in the USD tester.

These are comparison rules, not a reconstruction of broker margin or of the
EA's request/retcode logging. Prices are cents, sizes are 0.001 lot steps,
and budgets are compared as exact integers in thousandths of a cent.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import chain
from typing import Literal

MarginBasis = Literal['balance', 'entry', 'quote']
OrderSize = tuple[int, int]


@dataclass(frozen=True)
class OpenExposure:
    entry_cents: int
    executable_cents: int
    lot_steps: int
    sign: Literal[-1, 1]

    def __post_init__(self) -> None:
        if self.entry_cents <= 0 or self.executable_cents <= 0 or self.lot_steps <= 0 or self.sign not in (-1, 1):
            raise ValueError('Invalid position exposure')


@dataclass(frozen=True)
class Budget:
    required_milli_cents: int
    available_milli_cents: int

    @property
    def affordable(self) -> bool:
        return self.required_milli_cents <= self.available_milli_cents


def indicative_budget(
    balance_cents: int,
    pending: Iterable[OrderSize],
    candidate: OrderSize,
    *,
    positions: Iterable[OpenExposure] = (),
    basis: MarginBasis = 'balance',
) -> Budget:
    if basis not in ('balance', 'entry', 'quote'):
        raise ValueError(f'Unknown margin basis: {basis}')

    # The indicative reserve factor of 5 from E99/E100 and the hypotheses for
    # pending orders in E140/E141 are distinct from what MT5 books as margin.
    required = 0
    for price_cents, lot_steps in chain(pending, (candidate,)):
        if price_cents <= 0 or lot_steps <= 0:
            raise ValueError('Price and size must be positive')
        required += 5 * price_cents * lot_steps

    available = balance_cents * 1000
    if basis != 'balance':
        for p in positions:
            margin_price = p.entry_cents if basis == 'entry' else p.executable_cents
            unrealized = p.sign * (p.executable_cents - p.entry_cents) * 100
            available += (unrealized - 5 * margin_price) * p.lot_steps
    return Budget(required, available)
