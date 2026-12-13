"""Capture GOLD.pro H1 history (read-only) for the reconstruction backtest."""
import json
import site
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
site.addsitedir(str(Path(sys.executable).parent / "site-packages"))
import MetaTrader5 as mt5  # noqa: E402

OUT = Path("research/ea_analysis/gold_H1.json")


def main():
    if not mt5.initialize(r"C:\Program Files\MetaTrader 5\terminal64.exe", timeout=15000):
        raise SystemExit(f"no terminal: {mt5.last_error()}")
    try:
        sym = "GOLD.pro"
        mt5.symbol_select(sym, True)
        r = mt5.copy_rates_range(sym, mt5.TIMEFRAME_H1,
                                 datetime(2020, 1, 1, tzinfo=timezone.utc),
                                 datetime(2026, 12, 6, tzinfo=timezone.utc))
        if r is None:
            raise SystemExit(f"no history: {mt5.last_error()}")
        bars = [[int(x["time"]), float(x["open"]), float(x["high"]), float(x["low"]),
                 float(x["close"]), int(x["tick_volume"]), int(x["spread"])] for x in r]
        OUT.write_text(json.dumps({"symbol": sym, "timeframe": "H1", "bars": bars}))
        print(f"{sym} H1: {len(bars)} bars", datetime.utcfromtimestamp(bars[0][0]).date(),
              "->", datetime.utcfromtimestamp(bars[-1][0]).date())
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    main()
