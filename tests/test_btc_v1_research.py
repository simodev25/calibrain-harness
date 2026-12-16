"""BTC V1 research harness — reproducibility lock.

These tests only run when the archived BTC tick cache is present; they replay a
small, fixed window and pin the numbers the published verdict reports. They
never contact MT5, never order, and never touch production code.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from research.btc_v1 import baseline

CACHE = Path("data/tick-cache/BTCUSD")
pytestmark = pytest.mark.skipif(not CACHE.exists(), reason="BTC tick archive not available")

#: Published verdict, reproduced by this harness (2026-12-01..2026-12-11).
LOCKED = {"days": 9, "trades": 49, "net_r": 11.145}


def test_the_harness_reproduces_the_locked_window():
    got = baseline.measure(dt.date(2026, 12, 1), dt.date(2026, 12, 11))
    assert got["days"] == LOCKED["days"]
    assert got["trades"] == LOCKED["trades"]
    assert got["net_r"] == pytest.approx(LOCKED["net_r"], abs=1e-3)


def test_the_edge_is_positive_and_survives_one_basis_point_in_the_locked_window():
    got = baseline.measure(dt.date(2026, 12, 1), dt.date(2026, 12, 11))
    assert got["net_r"] > 0
    assert got["net_r_after_1bp"] > 0
    assert got["signed_edge_pct"] > 0
