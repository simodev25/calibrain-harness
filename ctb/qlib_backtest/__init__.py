"""Backtests run by the upstream Microsoft Qlib runtime, isolated from live trading.

The engine imports nothing from here. The web dashboard talks to ``routes``, which
supervises a worker process; ``dataset`` validates the offline OANDA input and
``worker`` adapts that input to Qlib without replacing any Qlib component.
"""
