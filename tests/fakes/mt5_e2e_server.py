"""Offline MCP process. This module imports no native MetaTrader5 SDK."""
import sys
import os
from pathlib import Path
from types import SimpleNamespace as NS
from datetime import datetime
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/"tests")]
from test_mt5_bridge import SDK
from ctb.broker.mt5_bridge import Mt5Bridge
from mcp.server.fastmcp import FastMCP


class FakeSDK(SDK):
    def __init__(self, epoch):
        super().__init__()
        self.epoch = epoch
        self.history = []

    def symbol_info_tick(self, symbol):
        self.tick.time_msc = int(time.time()*1000)
        return self.tick

    def copy_rates_from_pos(self, symbol, tf, pos, count):
        end = self.epoch//(tf*60)*(tf*60)
        return [self.bar(end-i*tf*60) for i in range(count-1, -1, -1)]

    def copy_rates_range(self, symbol, tf, start, end):
        step = tf*60
        stamp = int(start.timestamp())//step*step
        return [self.bar(t) for t in range(stamp, int(end.timestamp())+1, step)]

    def bar(self, stamp):
        return {"time": stamp, "open": 1.1, "high": 1.1004, "low": 1.0996,
                "close": 1.1, "tick_volume": 100, "real_volume": 0, "spread": 20}

    def order_send(self, request):
        if "position" in request:
            self.sent.append(request.copy())
            p = next(p for p in self.pos if p.ticket == request["position"])
            self.history.append(self.deal(p, 1, 25., -.2))
            self.pos.remove(p)
            return NS(retcode=10009, order=201, deal=202, volume=request["volume"], price=request["price"], comment="fake close")
        result = super().order_send(request)
        self.history.append(self.deal(self.pos[-1], 0, 0., 0.))
        return result

    def deal(self, position, entry, profit, swap):
        return NS(position_id=position.identifier, entry=entry, magic=position.magic, comment=position.comment,
                  symbol=position.symbol, volume=position.volume, profit=profit, commission=-.5, fee=0.,
                  swap=swap, price=position.price_open, time=self.epoch)

    def history_deals_get(self, *args, **kwargs):
        return tuple(self.history)


if __name__ == "__main__":
    sdk = FakeSDK(int(sys.argv[1]))
    bridge = Mt5Bridge(sdk, allow_trading=os.environ.get("MT5_ALLOW_TRADING") == "1")
    server = FastMCP("offline-E2E-no-native-SDK")
    for name in ("account", "symbols", "symbol_info", "quote", "candles", "positions", "deals", "size_order"):
        server.add_tool(getattr(bridge, name), name=name)
    if bridge.allow_trading:
        server.add_tool(bridge.place_protected_order, name="place_protected_order")
        server.add_tool(bridge.close_position_result, name="close_position")

    @server.tool()
    def audit() -> dict:
        return {"submissions": sdk.sent, "positions": len(sdk.pos)}

    server.run(transport="stdio")
