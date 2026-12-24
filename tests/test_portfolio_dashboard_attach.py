from pathlib import Path
import re


def test_attach_helper_uses_dedicated_chart_and_exact_demo_guard():
    code = (Path(__file__).resolve().parents[1]/'mql5/Scripts/OpenCode/AttachPortfolioDashboard.mq5').read_text()
    assert all(value in code for value in ('ACCOUNT_TRADE_MODE_DEMO', '62644067', 'OANDATMS-MT5',
                                           'ChartOpen(', 'ChartIndicatorAdd(chart,0,handle)', 'ChartIndicatorName('))
    assert not re.search(r'\b(ChartClose|ChartApplyTemplate|ChartSetSymbolPeriod|SymbolSelect|OrderSend\w*|CTrade|TerminalClose)\b', code)
