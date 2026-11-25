"""Exact broker symbol catalogue through the backend's MT5 MCP connection."""
MAX_SYMBOLS = 30


async def candidates(client, selected: list[str]) -> list[dict]:
    if not client or not client.connected:
        raise RuntimeError("MT5 MCP disconnected; no fallback catalogue")
    symbols = await client.call("symbols")
    return [{**s, "selected": s["symbol"] in selected, "available": s.get("trade_mode") in (1, 2, 4),
             "asset_type": s.get("path") or "broker instrument", "turnover24h": None,
             "pct24h": None, "last": None} for s in symbols]


async def validate(client, symbols: list[str]) -> list[str]:
    if not 1 <= len(symbols) <= MAX_SYMBOLS or len(set(symbols)) != len(symbols):
        return [f"choose 1–{MAX_SYMBOLS} distinct broker symbols"]
    catalogue = {s["symbol"] for s in await candidates(client, []) if s["available"]}
    missing = [s for s in symbols if s not in catalogue]
    return [f"unknown/unavailable exact broker symbol: {', '.join(missing)}"] if missing else []
