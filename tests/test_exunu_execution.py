import re

from ctb.smc.journal import SmcJournal


def test_duplicate_and_uncertain_reservations_survive_restart(tmp_path):
    from ctb.smc.execution import ExunuIntent

    path = tmp_path / "smc.db"
    intent = ExunuIntent("mt5:demo", "EURUSD", 1_800_000_000_000, "BUY", 1.10, 1.09, 1.12)
    journal = SmcJournal(path)
    assert journal.reserve_exunu(intent)
    assert not journal.reserve_exunu(intent)
    assert journal.update_exunu(intent.request_id, "uncertain", reason="lost acknowledgement")
    journal.close()

    journal = SmcJournal(path)
    try:
        assert not journal.reserve_exunu(intent)
        row, = journal.exunu_unresolved("mt5:demo")
        assert row["status"] == "uncertain" and row["intent"] == intent
        assert re.fullmatch(r"cb:EXUNU SMC:[0-9a-f]{16}", intent.comment)
        assert journal.exunu_unresolved("mt5:other") == []
    finally:
        journal.close()
