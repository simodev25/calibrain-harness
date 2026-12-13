def test_enrichment_rewards_opens_that_coincide_with_placements():
    from research.ea_analysis.beaver.entry_trigger import enrich
    # 10 changed opens, 1 placed; 100 unchanged opens, 1 placed -> enrichment 10x
    pairs = [(True, i == 0) for i in range(10)] + [(False, i == 0) for i in range(100)]
    out = enrich(pairs)
    assert out['changed_opens'] == 10 and out['unchanged_opens'] == 100
    assert abs(out['enrichment'] - 10.0) < 1e-9


def test_enrichment_is_none_without_placements():
    from research.ea_analysis.beaver.entry_trigger import enrich
    assert enrich([(True, False), (False, False)])['enrichment'] is None
