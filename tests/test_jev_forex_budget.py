from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from research import jev_forex_budget as spend

START = datetime(2027, 1, 4, 8, tzinfo=UTC)


def test_paid_budget_reserves_two_attempts_and_never_resends(tmp_path):
    with spend.BudgetLedger(tmp_path / "study.db", cap_calls=2) as book:
        assert book.reserve("EURUSD.pro", START)
        assert not book.reserve("EURUSD.pro", START)
        assert not book.reserve("EURUSD.pro", START + timedelta(minutes=15))
        book.settle("EURUSD.pro", START, "A", Decimal("0.000022218"))
        book.settle("EURUSD.pro", START, "B", Decimal("0.000023"))
        assert book.summary() == {"reserved_calls": 2, "known_cost_usd": "0.000045218", "unresolved": 0, "halted": False}
        assert not book.reserve("EURJPY.pro", START)


@pytest.mark.parametrize("price", [None, Decimal("NaN"), Decimal("-0.01"), Decimal("0.001000001")])
def test_paid_budget_latches_on_unknown_or_out_of_bounds_bill(tmp_path, price):
    with spend.BudgetLedger(tmp_path / "study.db", cap_calls=6) as book:
        assert book.reserve("EURUSD.pro", START)
        assert book.settle("EURUSD.pro", START, "A", price) is False
        assert book.summary()["halted"]
        assert not book.reserve("EURJPY.pro", START)


def test_paid_budget_persists_unresolved_reservations_instead_of_resending(tmp_path):
    p = tmp_path / "study.db"
    with spend.BudgetLedger(p, cap_calls=6) as book:
        assert book.reserve("EURUSD.pro", START)
        book.settle("EURUSD.pro", START, "A", Decimal("0.00001"))
    with spend.BudgetLedger(p, cap_calls=6, resume=True) as book:
        assert book.summary()["unresolved"] == 1
        assert book.summary()["halted"]
        assert not book.reserve("EURJPY.pro", START)


@pytest.mark.parametrize("close", [START - timedelta(days=3), START + timedelta(hours=10),
                                    START + timedelta(seconds=1), START.replace(tzinfo=None)])
def test_budget_does_not_reserve_outside_frozen_session(tmp_path, close):
    with spend.BudgetLedger(tmp_path / "study.db") as book:
        with pytest.raises(ValueError):
            book.reserve("EURUSD.pro", close)
        assert book.summary()["reserved_calls"] == 0


def test_budget_never_writes_to_an_unrelated_db(tmp_path):
    path = tmp_path / "other.db"
    path.write_bytes(b"not the study journal")
    with pytest.raises(FileExistsError):
        spend.BudgetLedger(path)
    assert path.read_bytes() == b"not the study journal"
