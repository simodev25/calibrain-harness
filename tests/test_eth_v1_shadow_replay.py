from research.ea_analysis.scraper_gold import eth_v1_shadow_replay as replay


def test_summary_does_not_count_an_unmeasured_position_as_a_zero_return():
    events = [
        {"arm": "range", "kind": "armed", "session": "08–13"},
        {"arm": "range", "kind": "entry", "session": "08–13"},
        {"arm": "range", "kind": "unmeasured_exit", "session": "08–13"},
        {"arm": "pivot", "kind": "stop", "session": "00–08", "net_r": -1.2},
    ]
    report = replay.summarize(events)
    assert report["range"]["all"] == {
        "counts": {"armed": 1, "entry": 1, "unmeasured_exit": 1}, "closed": 0, "net_r": None}
    assert report["pivot"]["00–08"]["net_r"] == -1.2
