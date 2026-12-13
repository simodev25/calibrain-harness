"""Keeper: launch a terminal only when none exists; probe only when one does; never stack one."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mt5_keeper as k  # noqa: E402


def test_classify_up_only_with_marker_and_zero_exit():
    assert k.classify(0, f"...\n{k.UP_MARK}\n") == "up"
    assert k.classify(1, k.UP_MARK) == "down"
    assert k.classify(0, "DOWN") == "down"
    assert k.classify(1, "error") == "down"


def test_launches_when_no_terminal_process_exists():
    launched, log = [], []
    status = k.run_once(present=lambda: False, probe=lambda: (0, k.UP_MARK),
                        launch=lambda: launched.append(1), log=log.append)
    assert status == "launched"
    assert launched == [1]
    assert len(log) == 1


def test_does_not_launch_and_does_not_probe_when_absent():
    # When absent we launch; we must not probe first (a probe could itself launch a terminal).
    probed = []
    status = k.run_once(present=lambda: False, probe=lambda: (probed.append(1) or (0, k.UP_MARK)),
                        launch=lambda: None, log=lambda *_: None)
    assert status == "launched"
    assert probed == []


def test_reports_up_when_present_and_serving():
    launched = []
    status = k.run_once(present=lambda: True, probe=lambda: (0, k.UP_MARK),
                        launch=lambda: launched.append(1), log=lambda *_: None)
    assert status == "up"
    assert launched == []


def test_present_but_silent_is_logged_and_not_relaunched():
    launched, log = [], []
    status = k.run_once(present=lambda: True, probe=lambda: (1, "IPC timeout"),
                        launch=lambda: launched.append(1), log=log.append)
    assert status == "present"
    assert launched == []
    assert len(log) == 1
