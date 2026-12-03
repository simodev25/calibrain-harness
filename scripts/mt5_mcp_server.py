"""Demo-safe MCP tools backed by the already logged-in MT5 terminal. No login."""
import os
from pathlib import Path
import site
import sys

site.addsitedir(str(Path(sys.executable).parent / "site-packages"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    import MetaTrader5 as mt5
    from mcp.server.fastmcp import FastMCP
    from ctb.broker.mt5_bridge import Mt5Bridge

    terminal = os.environ.get("MT5_TERMINAL_PATH", r"C:\Program Files\MetaTrader 5\terminal64.exe")
    if not mt5.initialize(terminal, timeout=15000):
        raise RuntimeError(f"Cannot attach to existing MT5 terminal: {mt5.last_error()}")
    bridge = None
    try:
        bridge = Mt5Bridge(mt5, allow_trading=os.environ.get("MT5_ALLOW_TRADING") == "1",
                          timezone_name=os.environ.get("MT5_TIMEZONE", "UTC"),
                          timezone_server=os.environ.get("MT5_TIMEZONE_SERVER", ""))
        server = FastMCP("Calibrain MT5 Demo")
        for name in ("account", "symbols", "symbol_info", "quote", "candles", "quote_history", "positions", "deals", "size_order",
                     "market_depth", "release_depth"):
            server.add_tool(getattr(bridge, name), name=name)
        if bridge.allow_trading:
            server.add_tool(bridge.place_protected_order, name="place_protected_order")
            server.add_tool(bridge.close_position_result, name="close_position")
        server.run(transport="stdio")
    finally:
        try:
            if bridge is not None:
                bridge.release_depth()
        finally:
            mt5.shutdown()


if __name__ == "__main__":
    main()
