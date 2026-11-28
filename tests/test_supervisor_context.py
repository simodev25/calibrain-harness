import json

from ctb.supervisor.context import build_dossier
from test_supervisor_contract import snapshot


def test_model_payload_minimizes_and_time_bounds_context():
    p = snapshot()
    kwargs = {
        "bars": [{"at": 1070, "close": 109, "secret": "bar-secret"}, {"at": 1101, "close": 999}],
        "events": [{"at": 1060, "kind": "execution_warning", "code": "quote_stale", "message": "event-secret"},
                   {"at": 1065, "kind": "manual_position", "code": "closed"}, {"at": 1102, "kind": "execution_warning"}],
        "headlines": [{"at": 1001, "title": "Known release", "source": "fixture"}, {"at": 999, "title": "Earlier"},
                      {"at": 1101, "title": "Future"}],
        "calendar": None,
    }
    base = {"trade_id":8, "market_id":"mt5:fixture", "at":999, "bracket_ev_r": .3, "side":"long",
            "raw":"raw-secret", "reason_code":"entry_signal"}
    d = build_dossier(p, now=1100, decision=base, **kwargs)
    encoded = json.dumps(d.model_payload())
    assert "Known release" in encoded and '"close": 109' in encoded and '"bracket_ev_r": 0.3' in encoded
    assert all(x not in encoded for x in ("987654321", "mt5:fixture", "Earlier", "Future", "secret", "manual_position"))
    assert "calendar" in d.missing
    foreign = build_dossier(p, now=1100, decision={**base, "market_id":"mt5:foreign"}, **kwargs)
    assert "bracket_ev_r" not in json.dumps(foreign.model_payload())
    assert "entry_decision" in foreign.missing
