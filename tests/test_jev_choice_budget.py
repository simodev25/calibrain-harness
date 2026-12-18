import sqlite3
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from research import jev_choice_budget as spend

START = datetime(2027, 1, 4, 8, tzinfo=UTC)


def test_budget_reserves_one_call_per_opportunity(tmp_path):
    with spend.ChoiceBudgetLedger(tmp_path / "study.db", cap_calls=6) as book:
        assert book.reserve("EURUSD.pro", START)
        assert not book.reserve("EURUSD.pro", START)
        book.settle("EURUSD.pro", START, Decimal("0.000022218"))
        assert book.summary() == {
            "reserved_calls": 1,
            "known_cost_usd": "0.000022218",
            "unresolved": 0,
            "halted": False,
        }


def test_budget_rejects_same_pair_inside_four_hours_and_allows_exactly_four_hours(tmp_path):
    with spend.ChoiceBudgetLedger(tmp_path / "study.db") as book:
        assert book.reserve("EURUSD.pro", START)
        book.settle("EURUSD.pro", START, Decimal("0.00002"))
        assert not book.reserve("EURUSD.pro", START + timedelta(hours=4) - timedelta(minutes=15))
        assert book.reserve("EURUSD.pro", START + timedelta(hours=4))


def test_budget_allows_two_pairs_on_the_same_close(tmp_path):
    with spend.ChoiceBudgetLedger(tmp_path / "study.db") as book:
        assert book.reserve("EURUSD.pro", START)
        assert book.reserve("EURJPY.pro", START)


@pytest.mark.parametrize(
    "close",
    [
        datetime(2027, 1, 3, 8, tzinfo=UTC),
        datetime(2027, 1, 30, 8, tzinfo=UTC),
        datetime(2027, 1, 4, 17, 45, tzinfo=UTC),
        datetime(2027, 1, 4, 8, 1, tzinfo=UTC),
        datetime(2027, 1, 4, 8, 0, 1, tzinfo=UTC),
        datetime(2027, 1, 4, 8, tzinfo=UTC).replace(tzinfo=None),
    ],
)
def test_budget_refuses_out_of_window_or_off_grid_closes(tmp_path, close):
    with spend.ChoiceBudgetLedger(tmp_path / "study.db") as book:
        with pytest.raises(ValueError):
            book.reserve("EURUSD.pro", close)
        assert book.summary()["reserved_calls"] == 0


def test_budget_refuses_unknown_symbol(tmp_path):
    with spend.ChoiceBudgetLedger(tmp_path / "study.db") as book:
        with pytest.raises(ValueError):
            book.reserve("BTCUSD.pro", START)


def test_budget_enforces_the_exact_call_ceiling(tmp_path):
    with spend.ChoiceBudgetLedger(tmp_path / "study.db", cap_calls=3) as book:
        assert book.reserve("EURUSD.pro", START)
        assert book.reserve("EURJPY.pro", START)
        assert book.reserve("GBPUSD.pro", START)
        assert not book.reserve("USDCAD.pro", START)


@pytest.mark.parametrize("cost", [None, Decimal("NaN"), Decimal("-0.01"), Decimal("0.001000001")])
def test_budget_latches_on_unknown_or_out_of_bounds_bill(tmp_path, cost):
    with spend.ChoiceBudgetLedger(tmp_path / "study.db", cap_calls=6) as book:
        assert book.reserve("EURUSD.pro", START)
        assert book.settle("EURUSD.pro", START, cost) is False
        assert book.summary()["halted"]
        assert not book.reserve("EURJPY.pro", START)


def test_budget_resume_with_unresolved_cost_halts_without_resending(tmp_path):
    path = tmp_path / "study.db"
    with spend.ChoiceBudgetLedger(path, cap_calls=6) as book:
        assert book.reserve("EURUSD.pro", START)
    with spend.ChoiceBudgetLedger(path, cap_calls=6, resume=True) as book:
        assert book.summary() == {
            "reserved_calls": 1,
            "known_cost_usd": "0",
            "unresolved": 1,
            "halted": True,
        }
        assert not book.reserve("EURJPY.pro", START)


def test_budget_resume_refuses_changed_cap(tmp_path):
    path = tmp_path / "study.db"
    with spend.ChoiceBudgetLedger(path, cap_calls=6):
        assert True
    with pytest.raises(ValueError, match="budget changed"):
        spend.ChoiceBudgetLedger(path, cap_calls=8, resume=True)


def test_budget_never_writes_to_an_unrelated_db(tmp_path):
    path = tmp_path / "other.db"
    path.write_bytes(b"not the study journal")
    with pytest.raises(FileExistsError):
        spend.ChoiceBudgetLedger(path)
    assert path.read_bytes() == b"not the study journal"

    empty = tmp_path / "empty.db"
    sqlite3.connect(empty).close()
    with pytest.raises(ValueError, match="not a Choice budget journal"):
        spend.ChoiceBudgetLedger(empty, resume=True)
