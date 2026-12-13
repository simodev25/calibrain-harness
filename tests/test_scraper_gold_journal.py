"""The Scraper intent journal: route-scoped refs and honest statuses."""
from ctb.db import DB
from ctb.scraper_gold_journal import GoldJournal


def _journal(tmp_path):
    return GoldJournal(DB(tmp_path / "j.db"))


def test_a_returned_ticket_marks_the_intent_placed_never_filled(tmp_path):
    # A ticket from place_pending is a broker order, not a fill: the broker owns fills.
    j = _journal(tmp_path)
    j.remember("scraper-btc:BTCUSD", 1, "cb:x")
    j.ticket("scraper-btc:BTCUSD", 1, 501)
    row = j.db.one("SELECT ticket, status FROM scraper_intents WHERE scope=? AND ref=?", ("scraper-btc:BTCUSD", 1))
    assert row["ticket"] == 501
    assert row["status"] == "placed"


def test_scopes_never_see_each_others_refs(tmp_path):
    j = _journal(tmp_path)
    j.remember("scraper-gold:GOLD.pro", 1, "cb:g")
    j.remember("scraper-eth:ETHUSD", 1, "cb:e")
    assert j.comments("scraper-gold:GOLD.pro") == {1: "cb:g"}
    assert j.comments("scraper-eth:ETHUSD") == {1: "cb:e"}
    j.forget("scraper-eth:ETHUSD", 1)
    assert j.comments("scraper-eth:ETHUSD") == {}
    assert j.comments("scraper-gold:GOLD.pro") == {1: "cb:g"}
