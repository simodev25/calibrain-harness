"""Registre SBG3 : un robot peut déclarer plusieurs magics (OANDA reste le défaut)."""
import pytest

from ctb.portfolio_observer.ledger import parse_registry

BASE = {"login": 62644067, "server": "OANDATMS-MT5", "timezone": "Europe/Warsaw",
        "since": "2026-12-01T00:00:00+01:00", "conversion_symbols": ["EURUSD"]}


def _reg(rows):
    return parse_registry({**BASE, "robots": rows})


def test_single_magic_still_works():
    r = _reg([{"name": "A", "magic": 2026122010, "symbols": ["XAUUSD"], "currencies": ["USD"]}])
    assert r.owners == {(2026122010, "XAUUSD"): "A"}


def test_multiple_magics_one_robot():
    r = _reg([{"name": "A", "magics": [2026123001, 2026123002], "symbols": ["XAUUSD"],
               "currencies": ["USD"]}])
    assert r.owners == {(2026123001, "XAUUSD"): "A", (2026123002, "XAUUSD"): "A"}


def test_magic_and_magics_are_mutually_exclusive():
    with pytest.raises(ValueError):
        _reg([{"name": "A", "magic": 2026122010, "magics": [2026122011], "symbols": ["XAUUSD"],
               "currencies": ["USD"]}])


def test_duplicate_magic_across_robots_rejected():
    with pytest.raises(ValueError):
        _reg([{"name": "A", "magics": [2026123001], "symbols": ["XAUUSD"], "currencies": ["USD"]},
              {"name": "B", "magics": [2026123001], "symbols": ["XAUUSD"], "currencies": ["USD"]}])


def test_distinct_magics_across_robots_accepted():
    r = _reg([{"name": "A", "magics": [2026123001], "symbols": ["XAUUSD"], "currencies": ["USD"]},
              {"name": "B", "magics": [2026123002], "symbols": ["XAUUSD"], "currencies": ["USD"]}])
    assert len(r.owners) == 2
