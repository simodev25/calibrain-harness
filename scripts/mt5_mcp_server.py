"""Demo-safe MCP tools backed by the already logged-in MT5 terminal. No login."""
import os
from pathlib import Path
import site
import sys

site.addsitedir(str(Path(sys.executable).parent / "site-packages"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def connect(mt5, terminal_path: str, timeout_ms: int = 15000) -> bool:
    """Attach to an already-running terminal; never launch one.

    Passing a path to initialize() makes the MT5 API *launch* the terminal when it is absent, and
    that terminal then belongs to this process — so it dies whenever the bridge restarts, which
    made the terminal flap. A separate keeper owns the terminal lifecycle; the bridge only
    attaches. `terminal_path` is kept for callers but is deliberately not used to launch."""
    return bool(mt5.initialize(timeout=timeout_ms))


def main():
    import MetaTrader5 as mt5
    from mcp.server.fastmcp import FastMCP
    from ctb.broker.mt5_bridge import Mt5Bridge

    terminal = os.environ.get("MT5_TERMINAL_PATH", r"C:\Program Files\MetaTrader 5\terminal64.exe")
    if not connect(mt5, terminal):
        raise RuntimeError(f"Cannot attach to existing MT5 terminal: {mt5.last_error()}")
    bridge = None
    try:
        bridge = Mt5Bridge(mt5, allow_trading=os.environ.get("MT5_ALLOW_TRADING") == "1",
                          timezone_name=os.environ.get("MT5_TIMEZONE", "UTC"),
                          timezone_server=os.environ.get("MT5_TIMEZONE_SERVER", ""))
        server = FastMCP("Calibrain MT5 Demo")
        for name in ("account", "symbols", "symbol_info", "quote", "candles", "quote_history", "positions", "deals", "size_order",
                     "market_depth", "release_depth", "scraper_gold_ticks", "pending_orders"):
            server.add_tool(getattr(bridge, name), name=name)
        if bridge.allow_trading:
            server.add_tool(bridge.place_protected_order, name="place_protected_order")
            server.add_tool(bridge.place_eth_v1_order, name="place_eth_v1_order")
            server.add_tool(bridge.close_eth_v1_position, name="close_eth_v1_position")
            server.add_tool(bridge.close_position_result, name="close_position")
            server.add_tool(bridge.place_pending, name="place_pending")
            server.add_tool(bridge.place_exunu_pending, name="place_exunu_pending")
            server.add_tool(bridge.exunu_order_state, name="exunu_order_state")
            server.add_tool(bridge.cancel_pending, name="cancel_pending")
            server.add_tool(bridge.modify_position_stop, name="modify_position_stop")
        server.run(transport="stdio")
    finally:
        try:
            if bridge is not None:
                bridge.release_depth()
        finally:
            mt5.shutdown()


if __name__ == "__main__":
    main()
