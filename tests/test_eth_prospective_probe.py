import pytest

from research.ea_analysis.scraper_gold import eth_prospective_probe as probe


def tape(overrides):
    return [(t, *overrides.get(t, (101, 101.05))) for t in range(0, 3_605_001, 500)]


def test_ask_only_cross_is_not_a_long_entry_and_uses_actual_bid_exit():
    quotes = tape({0: (99.5, 99.55), 500: (99.97, 100.02), 1000: (100.02, 100.07),
                   1500: (100.04, 100.10), 901500: (101.25, 101.30)})
    r = probe.compare(quotes, [probe.Intent(0, 1, 100, 1)])
    trade, = r["pivot"]
    assert trade.status == "closed"
    assert trade.entry_ms == 1500
    assert trade.exit_ms == 901500
    assert trade.net_r == pytest.approx(1.15 - (100.10 + 101.25) / 20_000)


def test_control_ignores_pivot_but_both_arms_obey_spread_at_entry():
    quotes = tape({0: (99.5, 99.55), 500: (100.06, 100.09), 1000: (100.06, 100.20)})
    r = probe.compare(quotes, [probe.Intent(0, 1, 150, 1)])
    assert r["pivot"][0].status == "not_triggered"
    assert r["control"][0].status == "requote_rejected"


def test_gap_after_entry_is_unknown_not_a_profit_or_an_exit_at_old_quote():
    q = tape({0: (99, 99.05), 500: (100.1, 100.12)})
    quotes = [tick for tick in q if tick[0] <= 1500 or tick[0] > 45_000]
    r = probe.compare(quotes, [probe.Intent(0, 1, 100, 1)])
    assert r["pivot"][0].status == "unmeasured_exit"
    assert r["pivot"][0].net_r is None


def test_short_stop_uses_ask_at_first_crossing_even_if_beyond_stop():
    q = tape({0: (101, 101.05), 500: (99.8, 99.84), 1000: (99.72, 99.75),
              1500: (100.80, 101.02)})
    r = probe.compare(q, [probe.Intent(0, -1, 100, 1)], fee_bp=0)
    trade, = r["pivot"]
    assert (trade.entry_ms, trade.exit_ms) == (1000, 1500)
    assert trade.net_r == pytest.approx(-1.30)


def test_rejects_rewound_tape():
    with pytest.raises(ValueError):
        probe.compare([(1, 1, 2), (0, 1, 2)], [])


def test_failed_requote_cannot_be_retried_with_future_prices():
    q = tape({0: (100.5, 100.55), 500: (99.5, 99.55)})
    r = probe.compare(q, [probe.Intent(0, 1, 100, 1)])
    assert r["pivot"][0].status == "requote_rejected"
    assert r["pivot"][0].entry_ms is None
