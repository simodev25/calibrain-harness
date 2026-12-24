"""Static source boundary checks; native compilation and chart test are separate."""
from pathlib import Path
import re
import shutil
import subprocess

import pytest

NATIVE = Path(__file__).resolve().parents[1] / 'mql5/Indicators/OpenCode/PortfolioDashboard'


def sources():
    paths = [NATIVE/name for name in ('PortfolioDashboard.mq5', 'PortfolioCapture.mqh', 'PortfolioView.mqh')]
    return '\n'.join(path.read_text(encoding='utf-8') for path in paths)


def test_native_observer_has_no_execution_or_click_surface():
    text = sources()
    assert '#property indicator_chart_window' in text and 'OnCalculate(' in text
    assert not re.search(r'\b(CTrade|OrderSend\w*|PositionClose\w*|SymbolSelect|CButton|OBJ_BUTTON|CHARTEVENT_CLICK)\b|#import', text)
    assert 'OBJPROP_SELECTABLE' in text and 'CCanvas' in text


def test_native_checks_account_timers_and_only_terminal_local_files():
    text = sources()
    assert all(value in text for value in ('ACCOUNT_TRADE_MODE_DEMO', '62644067', 'OANDATMS-MT5',
        'TERMINAL_CONNECTED', 'EventKillTimer', 'EventSetTimer(2)', 'CHARTEVENT_CHART_CHANGE', 'OnDeinit'))
    assert 'FILE_COMMON' not in text


def test_native_source_defaults_match_the_bridge_contract():
    text = sources()
    assert all(path in text for path in ('PortfolioObserver', 'dashboard-v1', 'native.json', 'panel.tsv'))
    assert 'PO_DASHBOARD_V1' in text and 'captured_utc_ms' in text and 'history_coverage' in text


def test_native_source_does_not_request_fx_history_or_keep_figures_after_failed_capture():
    text = sources()
    assert 'CopyTicksRange(' not in text
    assert all(value in text for value in ('PD_CAPTURE_FAILED', 'm_recovery_floor', 'run_id', 'PDSameTickets'))


def test_canvas_uses_pixel_fonts_and_measures_actual_line_boxes():
    text = (NATIVE/'PortfolioView.mqh').read_text(encoding='utf-8')
    assert 'FontSet("Segoe UI",-pixels' not in text
    assert 'TextHeight(' in text and 'PDBuildLayout(' in text
    assert text.index('f.cards[i+1]') < text.index('f.cards[0].value')


def test_canvas_measures_and_draws_the_same_larger_robot_text():
    text = (NATIVE/'PortfolioView.mqh').read_text(encoding='utf-8')
    assert 'body_size=compact ? 16 : 18' in text
    assert 'Font(body_size); metrics.body=MeasuredLine();' in text
    start = text.index('for(int i=0;i<layout.visible;i++)')
    end = text.index('if(layout.visible<ArraySize(f.rows))', start)
    assert 'Font(body_size);' in text[start:end] and 'f.rows[i].action' in text[start:end]


def test_native_renders_stop_risk_and_simulated_share_without_exec():
    text = (NATIVE/'PortfolioView.mqh').read_text(encoding='utf-8')
    start = text.index('bool Draw(')
    end = text.index('bool Present(', start)
    draw = text[start:end]
    assert all(value in draw for value in ('RISQUE ENGAGÉ', 'PART SIMULÉE', '.risk_amount', '.risk_pct', '.target'))
    assert not re.search(r'\b(CTrade|OrderSend\w*|PositionClose\w*|CButton|OBJ_BUTTON|CHARTEVENT_CLICK)\b', sources())


def test_native_geometry_fits_large_text_and_never_reserves_partial_rows(tmp_path):
    compiler = shutil.which('c++')
    if not compiler:
        pytest.skip('no C++ compiler for the layout header shared with MQL5')
    source = tmp_path/'layout.cpp'
    source.write_text(r'''
    #include "PortfolioLayout.mqh"
    #include <cassert>
    void verify(const PDTextMetrics &m, int height, int requested, int expected, bool alerts, bool stacked=false) {
        PDLayout d;
        assert(PDBuildLayout(height, requested, alerts, m, d, stacked));
        assert(d.status_y >= d.title_y + m.title);
        assert(d.risks_y >= d.status_y + m.small);
        assert(d.value_y >= d.risk_label_y + m.label);
        assert(d.risks_bottom >= d.value_y + m.value);
        assert(d.table_y >= d.risks_bottom);
        assert(d.rows_y >= d.table_y + m.body);
        assert(d.primary_y + m.name <= d.detail_y && d.primary_y + m.body <= d.detail_y);
        if(stacked) assert(d.primary_y + m.body <= d.risk_pct_y && d.risk_pct_y + m.body <= d.detail_y);
        assert(d.detail_y + m.body <= d.row_h);
        assert(d.visible == expected);
        assert(d.rows_y + d.row_h*d.visible <= d.more_y);
        assert(d.more_y + (d.visible < requested ? m.small : 0) <= d.simulation_y);
        assert(d.simulation_y + m.body <= d.alert_y);
        assert(d.alert_y + (alerts ? m.body : 0) <= d.footer_y);
        assert(d.footer_y + m.small <= d.bottom && d.bottom <= height);
    }
    int main() {
        const PDTextMetrics normal={28,16,15,24,16,17};
        const PDTextMetrics enlarged={64,28,30,58,27,34};
        verify(normal,620,3,3,true);
        verify(normal,620,3,3,true,true);
        verify(enlarged,620,3,2,true);
        verify(enlarged,530,15,1,true);
        verify(normal,620,0,0,false);
        PDLayout shorter;
        assert(PDBuildLayout(340,3,true,normal,shorter) && shorter.visible==1 && shorter.footer_y==shorter.alert_y);
        PDLayout smallest;
        assert(PDBuildLayout(260,3,true,normal,smallest) && smallest.visible==1 && smallest.table_y==smallest.risks_y);
        PDLayout d; assert(!PDBuildLayout(140,3,true,enlarged,d));
    }
    ''', encoding='utf-8')
    binary = tmp_path/'layout'
    subprocess.run([compiler, '-std=c++11', '-I', str(NATIVE), str(source), '-o', str(binary)],
                   check=True, capture_output=True, text=True, timeout=15)
    subprocess.run([str(binary)], check=True, timeout=5)
