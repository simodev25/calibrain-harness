from research.ea_analysis.scraper_gold import scheduler as s


def test_lifecycle_comparison_does_not_ignore_price_or_volume():
    from research.ea_analysis.scraper_gold.e107_replay import compare_lifecycle

    place = s.TradeEvent(1, 'place_stop', 1, 4250, 100, 5150, 2950, 4500, 4502)
    cancel = s.TradeEvent(2, 'cancel', 1, 4250, 100)
    for changed in (cancel._replace(price=4251), cancel._replace(lot_steps=99)):
        witness = compare_lifecycle([place, cancel], [place, changed])
        assert witness['equal_prefix'] == 1
        assert witness['first_candidate'] == changed._asdict()
        assert witness['missing'] == witness['extra'] == 1


def test_lifecycle_comparison_detects_permutation_within_a_tick():
    from research.ea_analysis.scraper_gold.e107_replay import compare_lifecycle

    trigger = s.TradeEvent(1, 'trigger', 1, 4250, 100)
    deal = s.TradeEvent(1, 'deal_in', 1, 4250, 100)
    witness = compare_lifecycle([trigger, deal], [deal, trigger])
    assert witness['equal_prefix'] == 0
    assert witness['missing'] == witness['extra'] == 0


def test_buy_only_reference_normalizes_entry_and_exit_deals_by_order_identity():
    from research.ea_analysis.scraper_gold.e107_replay import observed_events

    start, fill, stop = '2025.01.06 08:00:00', '2025.01.06 08:01:00', '2025.01.06 08:02:00'
    fields = dict(sym='GOLD.pro', side='buy', lot=.1)
    events = [
        dict(seq=1, time=start, kind='place_stop', data=dict(fields, px=2600., sl=2590.5, tp=2625., bid=2599., ask=2599.1)),
        dict(seq=2, time=fill, kind='trigger', data=dict(fields, ticket=27, px=2600.)),
        dict(seq=3, time=fill, kind='deal', data=dict(fields, deal=12, order=27, px=2600.)),
        dict(seq=4, time=stop, kind='sl_trigger', data=dict(fields, ticket=27, close=29, open=2600., cpx=2590.5, sl=2590.5, tp=2625.)),
        dict(seq=5, time=stop, kind='deal', data=dict(fields, side='sell', deal=14, order=29, px=2590.5)),
    ]
    report = {'orders': [{'Open Time': start, 'Time': fill, 'Order': '27', 'Type': 'buy stop',
                          'Comment': 'Scrap C', 'Price': '2600', 'S / L': '2590.5', 'T / P': '2625', 'State': 'filled'}],
              'deals': [{'Type': 'balance', 'Balance': '10000.00'},
                        {'Time': fill, 'Type': 'buy', 'Direction': 'in', 'Deal': '12', 'Order': '27', 'Price': '2600.00',
                         'Symbol': 'GOLD.pro', 'Volume': '0.1', 'Profit': '0', 'Swap': '0', 'Commission': '0', 'Balance': '10000.00'},
                        {'Time': stop, 'Type': 'sell', 'Direction': 'out', 'Deal': '14', 'Order': '29', 'Price': '2590.50',
                         'Symbol': 'GOLD.pro', 'Volume': '0.1', 'Profit': '-95', 'Swap': '0', 'Commission': '0', 'Balance': '9905.00'}],
              'footer_totals': ['9905.00']}
    normalized, balance = observed_events(events, report, side='buy')
    assert [(e.kind, e.order_ref, e.price) for e in normalized] == [
        ('place_stop', 1, 260000), ('trigger', 1, 260000), ('deal_in', 1, 260000),
        ('sl_trigger', 1, 259050), ('deal_out', 1, 259050),
    ]
    assert balance == 990500
    # The shared-book projection derives side from each order, not the run name.
    shared, shared_balance = observed_events(events, report, side='both')
    assert shared == normalized and shared_balance == balance
