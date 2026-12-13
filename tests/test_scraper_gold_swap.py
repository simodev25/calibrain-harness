from decimal import Decimal

from research.ea_analysis.scraper_gold import scheduler
from research.ea_analysis.scraper_gold.rank_audit import PivotBook, ts


def _run(close_at):
    start = ts('2026.06.01 00:00:00')  # Monday
    placed = start + 20 * 3600
    before_midnight = start + 22 * 3600 + 58 * 60 + 59
    reopen = start + 86400 + 5 * 60
    book = PivotBook([(270000, 265500 if i == 8 else 270000, start + i * 3600)
                      for i in range(33)], 7, 5)
    ticks = [(placed, 265900, 265920), (placed + 20, 265748, 265768)]
    if close_at == 'same_day':
        ticks.append((before_midnight, 266648, 266670))
    else:
        ticks.extend([(before_midnight, 266301, 266356), (reopen, 266440, 266487)])
        if close_at == 'next_day':
            ticks.append((reopen + 20, 266648, 266670))
    terms = scheduler.ShortInterestSwap(Decimal('0.93'), (1, 1, 3, 1, 1, 0, 0))
    return scheduler.replay_c_sell(book, {}, ticks, balance_cents=990_000, swap_terms=terms)


def test_no_overnight_cost_on_same_day_exit():
    result = _run('same_day')
    assert result.events[-1].kind == 'deal_out'
    assert result.balance_cents == 981_090
    assert result.settled_swap_cents == 0


def test_e107_rate_applies_68_c_only_when_overnight_short_closes():
    result = _run('next_day')
    assert result.events[-1].kind == 'deal_out'
    assert result.balance_cents == 981_158
    assert result.settled_swap_cents == 68


def test_overnight_cost_does_not_change_cash_while_position_open():
    result = _run(None)
    assert result.unclosed_position == 1
    assert result.balance_cents == 990_000
    assert result.settled_swap_cents == 0


def test_wednesday_short_swap_uses_last_ask_not_last_bid_or_reopen_quote():
    start = ts('2026.06.03 00:00:00')  # Wednesday
    placed = start + 19 * 3600
    reopen = start + 86400 + 5 * 60
    book = PivotBook([(270000, 265421 if i == 8 else 270000, start + i * 3600)
                      for i in range(33)], 7, 5)
    result = scheduler.replay_c_sell(
        book, {}, [(placed, 265800, 265808), (placed + 20, 265671, 265680),
                   (start + 22 * 3600 + 58 * 60 + 59, 266163, 266170),
                   (reopen, 266231, 266290), (reopen + 20, 266572, 266575)],
        balance_cents=1_990_000, swap_terms=scheduler.ShortInterestSwap(Decimal('0.93'), (1, 1, 3, 1, 1, 0, 0)),
    )
    assert result.settled_swap_cents == 411
    assert result.balance_cents == 1_972_501
