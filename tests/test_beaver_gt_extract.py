import pytest

from research.ea_analysis.beaver import short_audit as au


HEADER = ('PosID;Magic;Symbol;Side;OpenTime;OpenPrice;Volume;CloseTime;ClosePrice;'
          'Profit;Swap;Commission;NetProfit;ReasonClose;Balance')


def _csv(*rows):
    return HEADER + '\n' + '\n'.join(rows) + '\n'


def test_read_bober_parses_fields(tmp_path):
    from research.ea_analysis.beaver.gt_extract import read_bober
    p = tmp_path / 't.csv'
    p.write_text(_csv('7;962;GOLD.pro;SELL;2026.12.01 01:09:40;3608.37;0.12;'
                      '2026.12.01 01:10:59;3607.44;11.16;0.00;-0.66;10.50;4;10010.54'))
    t, = read_bober(p)
    assert t.magic == 962 and t.side == -1
    assert t.open_px == 360837 and t.close_px == 360744
    assert t.open_time == au._ts('2026.12.01 01:09:40')
    assert t.volume == 0.12 and t.reason == 'sl'


def test_read_bober_maps_reasons(tmp_path):
    from research.ea_analysis.beaver.gt_extract import read_bober
    rows = [
        '2;909;GOLD.pro;BUY;2026.12.01 00:05:00;3628.69;0.01;2026.12.01 00:05:40;3629.19;0.05;0;0;0.04;5;10000.04',
        '3;909;GOLD.pro;BUY;2026.12.01 00:05:00;3628.69;0.01;2026.12.01 00:06:00;3628.00;-0.69;0;0;-0.70;4;10000.03',
        '4;909;GOLD.pro;BUY;2026.12.01 00:05:00;3628.69;0.01;2026.12.01 00:07:00;3629.00;0.31;0;0;0.30;3;10000.04',
    ]
    p = tmp_path / 't.csv'
    p.write_text(_csv(*rows))
    assert [t.reason for t in read_bober(p)] == ['tp', 'sl', 'market']


def test_read_bober_rejects_bad_magic(tmp_path):
    from research.ea_analysis.beaver.gt_extract import read_bober
    p = tmp_path / 't.csv'
    p.write_text(_csv('1;abc;GOLD.pro;BUY;2026.12.01 00:05:00;3628.69;0.01;'
                      '2026.12.01 00:05:40;3629.19;0.05;0;0;0.04;5;10000.04'))
    with pytest.raises(ValueError):
        read_bober(p)


def test_read_bober_rejects_unknown_reason(tmp_path):
    from research.ea_analysis.beaver.gt_extract import read_bober
    p = tmp_path / 't.csv'
    p.write_text(_csv('1;909;GOLD.pro;BUY;2026.12.01 00:05:00;3628.69;0.01;'
                      '2026.12.01 00:05:40;3629.19;0.05;0;0;0.04;9;10000.04'))
    with pytest.raises(ValueError):
        read_bober(p)


def test_window_keeps_only_entries_inside(tmp_path):
    from research.ea_analysis.beaver.gt_extract import read_bober, window
    rows = [
        '1;962;GOLD.pro;BUY;2026.06.30 23:00:00;3600.00;0.12;2026.06.30 23:10:00;3601.00;1;0;0;1;4;10001',
        '2;962;GOLD.pro;BUY;2026.07.01 00:10:00;3600.00;0.12;2026.07.01 00:20:00;3601.00;1;0;0;1;4;10002',
        '3;962;GOLD.pro;BUY;2026.08.01 00:10:00;3600.00;0.12;2026.08.01 00:20:00;3601.00;1;0;0;1;4;10003',
    ]
    p = tmp_path / 't.csv'
    p.write_text(_csv(*rows))
    got = window(read_bober(p), '2026.07.01', '2026.08.01')
    assert [t.pos_id for t in got] == [2]
