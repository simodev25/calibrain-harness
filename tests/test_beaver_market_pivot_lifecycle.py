def test_minute_gate_discriminates_off_grid_entries():
    from research.ea_analysis.beaver.market_pivot_lifecycle import loss_time
    assert loss_time(60, 'elapsed') == loss_time(60, 'next_open') == 120
    assert loss_time(80, 'elapsed') == 140
    assert loss_time(80, 'next_open') == 120
    assert loss_time(80, 'second_open') == 180


def test_journal_matches_terminal_position_id_not_outgoing_order_id():
    from research.ea_analysis.beaver.market_pivot_lifecycle import extract
    rows = [
        ('Trade', '2026.10.09 06:29:20   market buy 15 GOLD.pro sl: 4167.40 (4181.71 / 4181.84 / 4181.71)'),
        ('Trades', '2026.10.09 06:29:20   deal #21661 buy 15 GOLD.pro at 4181.84 done (based on order #353572)'),
        ('Trade', '2026.10.09 06:30:00   market sell 15 GOLD.pro, close #353572 (4181.20 / 4181.21 / 4181.20)'),
        ('Trades', '2026.10.09 06:30:00   deal #21662 sell 15 GOLD.pro at 4181.20 done (based on order #353573)'),
    ]
    ledger=extract(rows,'2026.09.07','2026.11.01')
    assert list(ledger)==[353572]
    assert (ledger[353572]['fill'],ledger[353572]['exit'][1:])==(418184,(418120,'market'))


def test_percent_profit_lock_has_separate_trigger_and_uses_fill_not_quote():
    from research.ea_analysis.beaver.market_pivot import Signal
    from research.ea_analysis.beaver.market_pivot_lifecycle import model

    s = Signal(60,-1,434254,435900,434400,434135,0)
    tape = [(60,434254,434255),(120,434123,434124),(180,433724,433725),
            (240,433171,433172),(280,432749,432750)]
    assert model(s,tape,1360,'next_open',False,profit_lock='relative') == (
        (280,432750,'market'),[(120,435759),(240,434109)])
