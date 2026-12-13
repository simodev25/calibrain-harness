"""McpGuard and Mt5McpClient.restart: behaviour that keeps the app from staying disconnected."""
import asyncio
import time

import pytest

from ctb.broker.mcp_guard import McpGuard


class StopLoop(Exception):
    pass


class Clock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t


def sleeper(clock, step, limit):
    box = {"n": 0}

    async def _sleep(_delay):
        box["n"] += 1
        clock.t += step
        if box["n"] > limit:
            raise StopLoop()
    return _sleep


class FakeClient:
    def __init__(self, *, connected=True, fail=False):
        self.connected = connected
        self.fail = fail
        self.calls = 0

    async def restart(self):
        self.calls += 1
        if self.fail:
            raise RuntimeError("bridge still bad")
        self.connected = True


def run_until_stop(guard):
    with pytest.raises(StopLoop):
        asyncio.run(guard.run())


def test_connected_client_is_never_restarted():
    c = FakeClient(connected=True)
    clk = Clock()
    run_until_stop(McpGuard(c, interval=10, min_down=20, clock=clk.now, sleep=sleeper(clk, 10, 5)))
    assert c.calls == 0


def test_disconnect_shorter_than_min_down_does_not_restart():
    c = FakeClient(connected=False)
    clk = Clock()
    # 5 ticks * 10 s = 50 s elapsed, but min_down=100 -> still waiting
    run_until_stop(McpGuard(c, interval=10, min_down=100, clock=clk.now, sleep=sleeper(clk, 10, 5)))
    assert c.calls == 0


def test_restarts_once_after_min_down_then_resets_on_recovery():
    c = FakeClient(connected=False)
    clk = Clock()
    events = []
    run_until_stop(McpGuard(c, interval=10, min_down=20, on_event=lambda k, d=None: events.append(k),
                            clock=clk.now, sleep=sleeper(clk, 10, 6)))
    assert c.calls == 1
    assert events == ["ok"]


def test_failed_restart_backs_off_before_retrying():
    c = FakeClient(connected=False, fail=True)
    clk = Clock()
    events = []
    # interval=step=10, min_down=20, base_backoff=30 -> tries at t=30 and t=60, not again by t=90
    run_until_stop(McpGuard(c, interval=10, min_down=20, base_backoff=30, max_backoff=300,
                            on_event=lambda k, d=None: events.append(k), clock=clk.now, sleep=sleeper(clk, 10, 9)))
    assert c.calls == 2
    assert events == ["fail", "fail"]


def test_run_exits_when_cancelled():
    c = FakeClient(connected=True)

    async def scenario():
        guard = McpGuard(c, interval=10, sleep=asyncio.sleep)
        task = asyncio.create_task(guard.run())
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    asyncio.run(scenario())


def test_client_restart_calls_stop_then_start():
    from ctb.broker.mt5_mcp import Mt5McpClient
    order = []

    async def scenario():
        c = Mt5McpClient("/bin/true", ["/bin/true"], allow_trading=False)

        async def fake_stop():
            order.append("stop")

        async def fake_start():
            order.append("start")

        c.stop = fake_stop      # type: ignore[assignment]
        c.start = fake_start    # type: ignore[assignment]
        await c.restart()
    asyncio.run(scenario())
    assert order == ["stop", "start"]


def test_reconnect_events_emit_and_start_executor():
    from ctb.broker.mcp_guard import reconnect_events
    seen, started = [], []
    handler = reconnect_events(emit=lambda lvl, kind, msg: seen.append((lvl, kind, msg)),
                               ensure_executor=lambda: started.append(True))
    handler("ok", None)
    handler("fail", ValueError("boom"))
    assert seen[0][:2] == ("info", "mt5_reconnect")
    assert seen[1][:2] == ("warn", "mt5_reconnect_failed")
    assert "boom" in seen[1][2]
    assert started == [True]


def test_ensure_executor_after_reconnect_schedules_only_once():
    import asyncio as _a
    import types
    from ctb.engine import Engine

    async def scenario():
        e = object.__new__(Engine)
        e.executor = None
        e._executor_spawned = False
        e.store = types.SimpleNamespace(context={})
        calls = []

        async def fake_after():
            calls.append(1)
        e._after_reconnect = fake_after  # type: ignore[assignment]
        e._ensure_executor_after_reconnect()
        await _a.sleep(0)
        e._ensure_executor_after_reconnect()   # must not schedule a second time
        await _a.sleep(0)
        assert calls == [1]
        e.executor = object()                  # an executor already exists -> nothing to do
        e._ensure_executor_after_reconnect()
        await _a.sleep(0)
        assert calls == [1]
    _a.run(scenario())


def test_after_reconnect_warms_up_then_starts_executor():
    import asyncio as _a
    import types
    from ctb.engine import Engine

    async def scenario():
        e = object.__new__(Engine)
        e.executor = None
        e._executor_spawned = False
        e.store = types.SimpleNamespace(context={})          # boot failure left it empty
        order = []

        async def warmup():
            order.append("warmup")
            e.store.context = {"broker_account": {"mode": "demo"}}
        e.feed = types.SimpleNamespace(warmup=warmup)
        e._emit_event = lambda *a, **k: order.append(("emit",) + a)

        async def fake_start():
            order.append("start")
        e._start_executor = fake_start  # type: ignore[assignment]
        await e._after_reconnect()
        assert order == ["warmup", "start"]
    _a.run(scenario())


def test_after_reconnect_does_not_start_when_not_demo():
    import asyncio as _a
    import types
    from ctb.engine import Engine

    async def scenario():
        e = object.__new__(Engine)
        e.executor = None
        e._executor_spawned = False
        e.store = types.SimpleNamespace(context={})
        started = []

        async def warmup():
            e.store.context = {"broker_account": {"mode": "blocked"}}
        e.feed = types.SimpleNamespace(warmup=warmup)
        e._emit_event = lambda *a, **k: None

        async def fake_start():
            started.append(1)
        e._start_executor = fake_start  # type: ignore[assignment]
        await e._after_reconnect()
        assert started == []
    _a.run(scenario())


def test_on_event_failure_does_not_kill_the_loop():
    # If the event callback raises (e.g. DB locked), the guard must keep running, not die.
    c = FakeClient(connected=False)
    clk = Clock()

    def boom(kind, detail=None):
        raise RuntimeError("db locked")

    run_until_stop(McpGuard(c, interval=10, min_down=20, clock=clk.now, on_event=boom,
                            sleep=sleeper(clk, 10, 6)))
    assert c.calls == 1


def test_client_marks_down_after_repeated_failed_calls():
    # A dead terminal makes tool calls fail (not time out). The client must notice, or the guard
    # never fires. One failure is tolerated; a second consecutive one marks the bridge down.
    from ctb.broker.mt5_mcp import Mt5McpClient
    c = Mt5McpClient("/bin/true", ["/bin/true"], allow_trading=False)
    c.connected = True
    c._note_failure(RuntimeError("MT5 terminal/account is disconnected"))
    assert c.connected is True
    c._note_failure(RuntimeError("MT5 terminal/account is disconnected"))
    assert c.connected is False
    assert "disconnected" in (c.error or "")
    c._note_success()
    assert c._fail_streak == 0


def test_client_probe_reports_and_marks_down_when_call_fails():
    from ctb.broker.mt5_mcp import Mt5McpClient
    c = Mt5McpClient("/bin/true", ["/bin/true"], allow_trading=False)
    c.connected = True

    async def boom(*a, **k):
        raise RuntimeError("MT5 terminal/account is disconnected")
    c.call = boom  # type: ignore[assignment]
    ok = asyncio.run(c.probe(timeout=1))
    assert ok is False
    assert c.connected is False


def test_guard_probes_and_recovers_when_call_silently_fails():
    class ProbeClient:
        def __init__(self):
            self.connected = True
            self.dead = True
            self.probes = 0
            self.restarts = 0

        async def probe(self):
            self.probes += 1
            if self.dead:
                self.connected = False
                return False
            return True

        async def restart(self):
            self.restarts += 1
            self.dead = False
            self.connected = True

    c = ProbeClient()
    clk = Clock()
    run_until_stop(McpGuard(c, interval=10, min_down=20, clock=clk.now, sleep=sleeper(clk, 10, 8)))
    assert c.probes >= 1
    assert c.restarts == 1


def test_benign_tool_errors_do_not_mark_the_bridge_down():
    # Ordinary domain errors (unknown symbol, no quote, below min lot) must never take the
    # connection down; only transport/liveness failures do.
    from ctb.broker.mt5_mcp import Mt5McpClient, Mt5ToolError
    c = Mt5McpClient("/bin/true", ["/bin/true"], allow_trading=False)
    c.connected = True
    for _ in range(3):
        c._on_call_error(Mt5ToolError("Unknown exact broker symbol: ZZZ"))
    assert c.connected is True
    assert c._fail_streak == 0


def test_transport_errors_mark_down_only_after_two():
    from ctb.broker.mt5_mcp import Mt5McpClient, Mt5TransportError
    c = Mt5McpClient("/bin/true", ["/bin/true"], allow_trading=False)
    c.connected = True
    c._on_call_error(Mt5TransportError("pipe closed"))
    assert c.connected is True
    c._on_call_error(Mt5TransportError("pipe closed"))
    assert c.connected is False


def test_probe_skips_while_a_call_is_in_flight():
    # A probe must not queue behind a real call (it would time out and kill a busy-but-healthy
    # bridge, e.g. during an order write).
    from ctb.broker.mt5_mcp import Mt5McpClient
    c = Mt5McpClient("/bin/true", ["/bin/true"], allow_trading=False)
    c.connected = True
    called = []

    async def fake(*a, **k):
        called.append(1)
        return {}
    c.call = fake  # type: ignore[assignment]
    c._inflight = 1
    assert asyncio.run(c.probe(timeout=1)) is True
    assert called == []


def test_mark_down_clears_the_failure_streak():
    from ctb.broker.mt5_mcp import Mt5McpClient, Mt5TransportError
    c = Mt5McpClient("/bin/true", ["/bin/true"], allow_trading=False)
    c.connected = True
    c._on_call_error(Mt5TransportError("x"))
    c.mark_down("boom")
    assert c._fail_streak == 0


def test_flapping_bridge_spaces_out_attempts():
    # A bridge that returns from restart() but is immediately dead again must not be restarted
    # on a fixed short cadence: the backoff only resets once health is confirmed.
    class Flap:
        def __init__(self):
            self.connected = True
            self.started = 0
            self.dead = True

        async def probe(self):
            if self.dead:
                self.connected = False
                return False
            return True

        async def restart(self):
            self.started += 1

    c = Flap()
    clk = Clock()
    run_until_stop(McpGuard(c, interval=10, min_down=20, base_backoff=30, max_backoff=300,
                            clock=clk.now, sleep=sleeper(clk, 10, 20)))
    assert c.started == 3   # attempts at t=30, t=60, t=120 -- not every tick
