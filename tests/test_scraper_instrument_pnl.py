from ctb.backtest import scraper_clone


TERMS = {
    "trade_contract_size": 1.0, "currency_profit": "USD", "volume_min": 0.01,
    "volume_max": 50.0, "volume_step": 0.01, "trade_tick_size": 0.01,
    "trade_calc_mode": 2, "swap_mode": 0, "account_currency": "EUR",
}


def test_clone_reports_hypothetical_profit_currency_cash_with_contract_and_commission():
    # 100 synthetic steps at factor 2 -> 20.00 lots; a $5 move with
    # a one-unit contract earns $100 gross. 10bp round trip costs $2.05.
    events = [(100, "place_stop", 1, 20000, 100, "A", "buy", 19000, 22000, 19900, 19910),
              (120, "deal_in", 1, 20000, 100), (180, "deal_out", 1, 21000, 100)]
    result = scraper_clone.instrument_cash(events, 2, TERMS, commission_bp=10)
    assert result["currency"] == "USD"
    assert result["gross"] == 100
    assert result["commission"] == 2.05
    assert result["net"] == 97.95
    assert result["account_net"] is None


def test_clone_does_not_claim_net_when_financing_is_unknown():
    events = [(100, "place_stop", 1, 20000, 100, "A", "buy", 19000, 22000, 19900, 19910),
              (120, "deal_in", 1, 20000, 100), (86460, "deal_out", 1, 21000, 100)]
    result = scraper_clone.instrument_cash(events, 2, {**TERMS, "swap_mode": 5}, commission_bp=0)
    assert result["gross"] == 100
    assert result["net"] is None
