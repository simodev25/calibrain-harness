import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from scripts.nikkei_residual_report import summarize
from scripts.nikkei_residual_watch import server_ms


def packet(**changes):
    t = datetime(2026, 12, 24, 9, 15, tzinfo=ZoneInfo('Asia/Tokyo'))
    a, b = server_ms(t), server_ms(t.replace(minute=30))
    return dict(day='2026-12-24', observed_jst='2026-12-24T09:30:01.100+09:00',
                no_orders=True, lab_only=True, status='unsynced_control_quotes',
                controls={'EURUSD.pro':[{'ms':a-5000},{'ms':b-500}],
                          'GBPUSD.pro':[{'ms':a-2999},{'ms':b-1000}]}) | changes


def test_reports_ages_and_a_split_above_two_seconds():
    q=summarize(packet())
    a,b=q['bounds']
    assert (a['eur_age_ms'],a['gbp_age_ms'],a['gap_ms'],a['status'])==(5000,2999,2001,'unsynced')
    assert (b['eur_age_ms'],b['gbp_age_ms'],b['gap_ms'],b['status'])==(500,1000,500,'aligned')


def test_null_quote_and_no_base_signal_are_distinct():
    p=packet(status='missing_control_quote')
    p['controls']['EURUSD.pro'][0]=None
    assert summarize(p)['bounds'][0]['status']=='missing'
    p.pop('controls')
    a=summarize(p|{'status':'no_base_signal'})
    assert a['bounds']==[] and a['status']=='no_base_signal'


def test_post_anchor_quote_is_not_reported_as_fresh():
    p=packet()
    p['controls']['EURUSD.pro'][0]['ms']+=5000
    assert summarize(p)['bounds'][0]['status']=='invalid_timestamp'


def test_late_packet_is_not_reported_as_prospective_decision():
    with pytest.raises(ValueError,match='deadline'):
        summarize(packet(observed_jst='2026-12-24T09:30:05+09:00',status='keep'))


def test_not_yet_collected_is_not_a_bad_tick(tmp_path,capsys):
    from scripts.nikkei_residual_report import main
    p=tmp_path/'signal-2026-12-24.json'
    main([str(p),'--json']); assert json.loads(capsys.readouterr().out)['status']=='pending_record'
    p.write_text(json.dumps(packet()))
    main([str(p),'--json']); assert json.loads(capsys.readouterr().out)['bounds'][0]['gap_ms']==2001
