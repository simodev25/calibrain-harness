import pytest

from ctb.portfolio_observer.restart_profile import forward_chart


AUD_CHART = ('<chart>\nid=55\nsymbol=AUDUSD.pro\ndescription=AUD/USD\nperiod_type=0\nperiod_size=15\ndigits=5\n'
    'position_time=122\nscale_fix=0\none_click=0\nwindows_total=1\n<window>\nheight=100.000000\nobjects=2\n'
    '<indicator>\nname=Main\npath=\n</indicator>\n<indicator>\npath=PortfolioDashboard.ex5\n</indicator>\n'
    '<object>\nname=Existing user object\n</object>\n</window>\n</chart>\n')


def test_restored_chart_carries_exact_approved_ea_without_inheriting_other_objects():
    preset = 'InpRiskPercent=1.00||0||1||2||N\nInpAllowChart=true\nInpMagic=2026122010\n'
    chart = forward_chart(AUD_CHART, 'GoldForward', preset, 777, 2)
    assert 'id=777\nsymbol=GOLD.pro\ndescription=Gold\n' in chart
    assert 'expertmode=1\n<inputs>\nInpRiskPercent=1.00\n' in chart
    assert 'path=Experts\\OpenCode\\GoldForward\\GoldForward.ex5' in chart
    assert 'objects=0' in chart and '<object>' not in chart and 'PortfolioDashboard.ex5' not in chart


def test_restart_profile_cannot_change_existing_risk_or_chart_guard():
    for preset in ('InpRiskPercent=2\nInpAllowChart=true\nInpMagic=2026122108',
                   'InpRiskPercent=1\nInpAllowChart=false\nInpMagic=2026122108'):
        with pytest.raises(ValueError):
            forward_chart(AUD_CHART, 'GBPUSDForward', preset, 777, 5)
