"""Bridge connect policy: attach to a running terminal only; never own the terminal lifecycle.

Launching the terminal from a bridge ties it to that process, so the terminal dies whenever the
bridge restarts. A separate keeper owns the terminal; the bridge just attaches."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mt5_mcp_server as srv  # noqa: E402

PATH = r"C:\Program Files\MetaTrader 5\terminal64.exe"


class FakeMt5:
    def __init__(self, attach_ok):
        self.attach_ok = attach_ok
        self.calls = []

    def initialize(self, *args, **kwargs):
        if args:
            self.calls.append("launch")
            raise AssertionError("the bridge must never launch the terminal")
        self.calls.append("attach")
        return self.attach_ok


def test_attaches_to_running_terminal():
    m = FakeMt5(attach_ok=True)
    assert srv.connect(m, PATH) is True
    assert m.calls == ["attach"]


def test_reports_failure_when_no_terminal_is_running_and_never_launches():
    m = FakeMt5(attach_ok=False)
    assert srv.connect(m, PATH) is False
    assert m.calls == ["attach"]
