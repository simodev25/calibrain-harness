from research.ea_analysis.scraper_gold import portfolio_budget as b


def test_a_same_level_is_affordable_after_pending_is_filled_and_closed():
    pending = [(261717, 100), (264785, 99), (265927, 99), (266235, 99),
               (272212, 99), (271471, 99), (269178, 99)]

    refused = b.indicative_budget(994431, pending, (271123, 99))
    assert refused.required_milli_cents == 1061919345
    assert not refused.affordable

    later = b.indicative_budget(986263, pending[:-1], (271123, 98))
    assert later.required_milli_cents == 927320620
    assert later.affordable


def test_a_d_silent_sell_is_funded_on_balance_but_not_on_free_margin():
    pending = [(261717, 100), (264785, 98), (265927, 98), (266235, 98),
               (272212, 98), (272212, 98)]
    short = b.OpenExposure(entry_cents=269253, executable_cents=269237, lot_steps=98, sign=-1)

    cash = b.indicative_budget(980605, pending, (265837, 98),
                               positions=(short,), basis='balance')
    at_entry = b.indicative_budget(980605, pending, (265837, 98),
                                   positions=(short,), basis='entry')
    at_quote = b.indicative_budget(980605, pending, (265837, 98),
                                   positions=(short,), basis='quote')

    assert cash.required_milli_cents == 918390420
    assert cash.affordable
    assert at_entry.available_milli_cents == 848827830
    assert at_quote.available_milli_cents == 848835670
    assert not at_entry.affordable and not at_quote.affordable


def test_budget_does_not_round_before_comparing():
    assert b.indicative_budget(1000, (), (200000, 1)).affordable
    assert not b.indicative_budget(1000, (), (200001, 1)).affordable
