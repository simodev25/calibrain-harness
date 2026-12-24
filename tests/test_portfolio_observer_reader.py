from datetime import datetime
from types import SimpleNamespace as NS

import pytest

from ctb.portfolio_observer.ledger import parse_registry, reconcile
from ctb.portfolio_observer.mt5_reader import read_snapshot
from test_portfolio_observer_ledger import config


NOW = int(datetime.fromisoformat('2026-12-22T17:32:00+01:00').timestamp()*1000)
RAW_OFFSET = 3600*1000


class ReadSDK:
    ACCOUNT_TRADE_MODE_DEMO = 0
    ACCOUNT_MARGIN_MODE_RETAIL_HEDGING = 2
    COPY_TICKS_INFO = 1

    def __init__(self):
        self.login_number, self.server, self.mode = 62644067, 'OANDATMS-MT5', 0
        self.calls = []
        self.positions, self.pending, self.deals, self.orders = (), (), (), ()
        self.disconnect_after_history = False

    def __getattr__(self, name):
        raise AssertionError(f'not a read interface: {name}')

    def terminal_info(self):
        return NS(connected=True)

    def account_info(self):
        return NS(login=self.login_number, server=self.server, trade_mode=self.mode,
                  margin_mode=2, currency='EUR', equity=50000)

    def positions_get(self):
        self.calls.append('positions')
        return self.positions

    def orders_get(self):
        return self.pending

    def history_deals_get(self, first, last):
        self.calls.append('history')
        assert int(last.timestamp()*1000) == NOW + RAW_OFFSET
        return self.deals

    def history_orders_get(self, first, last):
        if self.disconnect_after_history:
            self.login_number = 1
        return self.orders

    def symbol_info(self, name):
        assert name == 'EURUSD.pro'
        return NS(name=name, currency_base='EUR', currency_profit='USD', trade_contract_size=100000,
                  trade_calc_mode=0)

    def copy_ticks_range(self, symbol, first, last, flags):
        return [{'time_msc': int(last.timestamp()*1000)+d, 'bid': bid, 'ask': bid+0.001}
                for d, bid in ((-10, 1.25), (10, 2.0))]

    def symbol_info_tick(self, symbol):
        return NS(time_msc=NOW+RAW_OFFSET-100, bid=1.2480, ask=1.2490)

    def order_calc_profit(self, side, symbol, volume, price, stop):
        return -80 if side == 0 else -125


@pytest.mark.parametrize('bad', [{'mode': 2}, {'server': 'OTHER'}])
def test_refuse_account_before_reading_any_orders_or_history(bad):
    sdk = ReadSDK()
    vars(sdk).update(bad)
    with pytest.raises(PermissionError, match='demo'):
        read_snapshot(sdk, parse_registry(config()), NOW)
    assert sdk.calls == []


def test_account_boundaries_hold_on_empty_and_incomplete_reads():
    sdk, reg = ReadSDK(), parse_registry(config())
    assert read_snapshot(sdk, reg, NOW).deals == ()
    sdk.deals = None
    with pytest.raises(RuntimeError, match='history deals'):
        read_snapshot(sdk, reg, NOW)
    sdk.deals = ()
    sdk.disconnect_after_history = True
    with pytest.raises(PermissionError):
        read_snapshot(sdk, reg, NOW)


def test_warsaw_timestamp_and_last_prefill_fx_tick():
    sdk, reg = ReadSDK(), parse_registry(config())
    t = NOW + RAW_OFFSET - 1000
    e = dict(ticket=10, type=0, entry=0, magic=2, order=100, time_msc=t, position_id=5,
             symbol='EURUSD.pro', volume=1.0, fee=0, profit=0, swap=0, commission=-1.0, price=1.25)
    sdk.deals = (NS(**e), NS(**(e | dict(ticket=11, type=1, entry=1, magic=0, time_msc=t+500, profit=100))))
    sdk.orders = (NS(ticket=100, symbol='EURUSD.pro', position_id=5, magic=2, sl=1.249),)
    snap = read_snapshot(sdk, reg, NOW)
    assert snap.conversions[10].utc_ms == NOW-1010
    trade, = reconcile(snap, reg).closed
    assert trade.closed_utc_ms == NOW-500 and trade.initial_risk == pytest.approx(80)


def test_open_and_pending_stop_are_valued_without_mutating_them():
    sdk, reg = ReadSDK(), parse_registry(config())
    sdk.positions = (NS(ticket=10, identifier=5, symbol='EURUSD.pro', magic=2, type=1, sl=1.26,
                        price_open=1.25, volume=1),)
    sdk.deals = (NS(ticket=7, type=1, entry=0, magic=2, symbol='EURUSD.pro', order=10,
                    time_msc=NOW+RAW_OFFSET-1000, position_id=5, volume=1),)
    sdk.pending = (NS(ticket=11, symbol='EURUSD.pro', magic=2, type=4, sl=1.24,
                      price_open=1.26, volume_current=1),
                   NS(ticket=12, symbol='EURUSD.pro', magic=2, type=6, sl=1.24,
                      price_open=1.26, volume_current=1))
    out = reconcile(read_snapshot(sdk, reg, NOW), reg)
    assert out.positions[0]['risk_amount'] == 125
    assert [i['risk_amount'] for i in out.pending] == [80, None]
    assert sdk.positions[0].sl == 1.26 and sdk.pending[0].sl == 1.24


def test_fresh_quote_is_measured_when_observed_not_at_history_cutoff():
    sdk, reg = ReadSDK(), parse_registry(config())
    sdk.positions = (NS(ticket=10, identifier=5, symbol='EURUSD.pro', magic=2, type=1, sl=1.26,
                        price_open=1.25, volume=1),)
    sdk.symbol_info_tick = lambda symbol: NS(time_msc=NOW+RAW_OFFSET+500, bid=1.24, ask=1.242)
    snap = read_snapshot(sdk, reg, NOW, quote_clock_ms=lambda: NOW+600)
    assert snap.positions[0]['risk_amount'] == 125
    assert snap.utc_ms == NOW


def test_reader_does_not_export_deals_after_snapshot_or_attest_coverage():
    sdk, reg = ReadSDK(), parse_registry(config())
    later = NS(ticket=70, magic=0, type=1, entry=1, symbol='EURUSD.pro',
               time_msc=NOW+RAW_OFFSET+1, position_id=5)
    sdk.deals = (later,)
    snap = read_snapshot(sdk, reg, NOW)
    assert snap.deals == ()
    assert snap.history_coverage is None
