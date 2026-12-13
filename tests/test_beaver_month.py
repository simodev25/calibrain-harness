from pathlib import Path

REPORT = Path.home() / ('Library/Application Support/net.metaquotes.wine.metatrader5/'
                        'drive_c/Program Files/MetaTrader 5/gb_month_2026_11.htm')


def test_report_placements_have_signed_three_ten_signature():
    from research.ea_analysis.beaver.month import report_placements
    placements = report_placements(REPORT)
    assert placements, 'report should contain stop orders'
    # every placement is a stop on the tested symbol
    assert all(side in ('buy stop', 'sell stop') for _, side, _, _, _ in placements)


def test_report_net_is_positive_for_the_profitable_month():
    from research.ea_analysis.beaver.month import report_net
    assert report_net(REPORT) > 0
