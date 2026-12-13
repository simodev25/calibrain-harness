import math
import random

import pytest

from ctb.cross_asset.quant import Rule, features, rows_for
from ctb.cross_asset.research import Journal, Protocol
from ctb.cross_asset.data import Instrument
from ctb.cross_asset.validation import EvidenceCheck, HoldoutVault, bind_holdout, embargo_window, registered

from test_quant import bars


def test_vault_will_not_reveal_holdout_or_allow_reuse(tmp_path):
    vault = HoldoutVault(tmp_path / "vault.sqlite3")
    key = vault.seal("demo", "run-1", 490000, 900000, [{"signature": "a", "artifact": {}}], now=480000)
    with pytest.raises(ValueError, match="still sealed"):
        vault.evaluate(key, lambda *_: pytest.fail("holdout opened early"), now=899999)
    with pytest.raises(ValueError, match="overlap"):
        vault.seal("demo", "run-2", 860000, 920000, [{"signature": "b", "artifact": {}}], now=800000)
    report = vault.evaluate(key, lambda *_: [EvidenceCheck("a", 0, None, None, 1, 0)], now=900000)
    assert report[0]["state"] == "INSUFFICIENT_EVIDENCE"
    assert vault.evaluate(key, lambda *_: pytest.fail("holdout was scored twice"), now=920000) == report


def test_heldout_skill_is_computed_from_frozen_training_only():
    from ctb.cross_asset.validation import freeze_models, score_models

    r = random.Random(48)
    aa = [r.gauss(0, .003) for _ in range(6000)]
    bb = [0, 0] + [v + r.gauss(0, .0002) for v in aa[:-2]]
    cc = [r.gauss(0, .003) for _ in aa]
    panel = features({"aa": bars(aa), "bb": bars(bb), "cc": bars(cc)}, 5)
    rule = Rule(("aa",), "bb", 5, 1, 1)
    rows = rows_for(panel, rule, controls=("cc",))
    frozen = freeze_models(rows, end=800000, step=300)
    report = score_models(rule.signature, frozen, rows, begin=810000, end=1800006, step=300, seed=48)
    assert report.n > 500 and report.skill > .75 and math.isfinite(report.p) and report.p < .01
    assert report.improvement_ci95[0] > 0


def test_new_research_cannot_reopen_a_reserved_market_interval(tmp_path):
    path = tmp_path / "xa.sqlite3"
    journal = Journal(path)
    embargo_window(path, "demo", 500000, 900000)
    journal.start("ok", Protocol("demo", 5, 0, 500000, ("aa", "bb")))
    with pytest.raises(PermissionError, match="holdout"):
        journal.start("leak", Protocol("demo", 15, 450000, 700000, ("aa", "bb")))


def test_prospective_decision_excludes_bars_ingested_after_its_own_clock():
    from dataclasses import replace

    aa = bars([.001, -.003] * 25)
    bb = bars([.001, -.003] * 25)
    aa[20] = replace(aa[20], ingested=aa[20].end + 46)
    panel = features({"aa": aa, "bb": bb}, 5)
    scored = rows_for(panel, Rule(("aa",), "bb", 5, 1, 1), decision_delay=45, observed=True)
    assert aa[19].end + 45 in {r.decision for r in scored}
    assert aa[20].end + 45 not in {r.decision for r in scored}


def test_registry_is_versioned_and_never_activates_a_validated_result(tmp_path):
    p = tmp_path / "vault.sqlite3"
    vault = HoldoutVault(p)
    rule = Rule(("aa",), "bb", 5, 1, 1)
    key = vault.seal("demo", "run-1", 490000, 900000,
                     [{"signature": rule.signature, "rule": rule.document(), "artifact": {}}], now=480000)
    assert registered(p, "demo", now=899999) == []
    vault.evaluate(key, lambda *_: [EvidenceCheck(rule.signature, 700, .12, [.001, .002], .01, 30)], now=900000)
    entry, = registered(p, "demo", now=900001)
    assert entry["state"] == "VALIDATED" and entry["version"] == 1 and not entry["active"]
    assert entry["rule"]["target"] == "bb"
    assert registered(p, "another", now=900001) == []
    expired, = registered(p, "demo", now=900000 + 91 * 86400)
    assert expired["state"] == "EXPIRED"


def test_registry_fails_closed_when_report_verdict_disagrees_with_frozen_family(tmp_path):
    import json
    import sqlite3
    from ctb.backtest.history import canonical

    p = tmp_path / "vault.sqlite3"
    vault = HoldoutVault(p)
    rule = Rule(("aa",), "bb", 5, 1, 1)
    key = vault.seal("demo", "run-1", 490000, 900000,
                     [{"signature": rule.signature, "rule": rule.document(), "artifact": {}}], now=480000)
    vault.evaluate(key, lambda *_: [EvidenceCheck(rule.signature, 700, .12, [-.001, .002], .01, 30)], now=900000)
    with sqlite3.connect(p) as db:
        payload = json.loads(db.execute("SELECT report FROM holdout_seals WHERE id=?", (key,)).fetchone()[0])
        payload[0]["state"] = "VALIDATED"
        db.execute("UPDATE holdout_seals SET report=? WHERE id=?", (canonical(payload), key))
    with pytest.raises(ValueError, match="verdict"):
        registered(p, "demo", now=900001, include_artifacts=True)


def test_report_without_scored_snapshot_cannot_feed_shadow(tmp_path):
    from ctb.cross_asset.validation import _algorithm_hash

    path = tmp_path / "vault.sqlite3"
    vault = HoldoutVault(path)
    rule = Rule(("aa",), "bb", 5, 1, 1)
    key = vault.seal("demo", "run-1", 490000, 900000,
                     [{"signature": rule.signature, "rule": rule.document(), "artifact": {}, "binding": {},
                       "protocol": {}, "algorithm_sha256": _algorithm_hash()}], now=480000)
    vault.evaluate(key, lambda *_: [EvidenceCheck(rule.signature, 700, .12, [.001, .002], .01, 30)], now=900000)
    row, = registered(path, "demo", now=900001, include_artifacts=True)
    assert "shadow_artifact" not in row


def test_seal_cannot_open_another_journal_with_the_same_canonical_id(tmp_path):
    p = Protocol("demo", 5, 0, 100000, ("aa", "bb"))
    store = Journal(tmp_path / "correct.sqlite3").store
    impostor = Journal(tmp_path / "incorrect.sqlite3").store
    for market_store, ticker in ((store, "GOLD.pro"), (impostor, "SILVER.pro")):
        market_store.ingest("demo", Instrument("aa", "metals", "USD", ticker, "CFD"), 5, [])
        market_store.ingest("demo", Instrument("bb", "metals", "USD", "COPPER", "CFD"), 5, [])
    contract = bind_holdout(store.path, p)
    assert bind_holdout(store.path, p, expected=contract) == contract
    with pytest.raises(ValueError, match="different evidence journal"):
        bind_holdout(impostor.path, p, expected=contract)


def test_holdout_bars_are_not_public_even_if_collected(tmp_path):
    journal = Journal(tmp_path / "xa.sqlite3")
    store = journal.store
    store.ingest("demo", Instrument("aa", "metals", "USD", "GOLD.pro", "CFD"), 5, bars([.01] * 4))
    embargo_window(store.path, "demo", 600, 1200)
    assert [b.end for b in store.bars("demo", "aa", 5, 0, 1400, public=True)] == [300]
    assert [b.end for b in store.bars("demo", "aa", 5, 0, 1400)] == [300, 600, 900, 1200]


def test_full_synthetic_handoff_uses_bound_prospective_data_and_no_active_state(tmp_path):
    from dataclasses import replace
    import time

    from ctb.cross_asset.research import Agent
    from ctb.cross_asset.sessions import SessionCalendar
    from ctb.cross_asset.validation import seal_campaign, validate_campaign

    now = int(time.time()) // 300 * 300
    size = 2400
    develop = now - (size + 10) * 300
    prospect = now + 3600
    r = random.Random(37)
    journal = Journal(tmp_path / "synthetic.xasset.sqlite3")
    instruments = tuple(Instrument(s, "forex", "USD", s.upper(), "CFD") for s in ("aa", "bb", "cc"))

    def batch(left):
        x = [r.gauss(0, .003) for _ in range(size)]
        y = [0, 0] + [v + r.gauss(0, .0003) for v in x[:-2]]
        z = [r.gauss(0, .003) for _ in x]
        panel = {}
        for inst, returns in zip(instruments, (x, y, z)):
            panel[inst.instrument_id] = [replace(b, start=left + b.start, end=left + b.end,
                                                available=left + b.available, ingested=left + b.ingested)
                                         for b in bars(returns)]
            journal.store.ingest("demo", inst, 5, panel[inst.instrument_id])
        return panel

    batch(develop)
    p = Protocol("demo", 5, develop, develop + size*300, ("aa", "bb", "cc"), budget=2,
                 control_policy={"aa":[["cc","independent simulated control"]],"bb":[["cc","independent simulated control"]]})
    raw = {s: journal.store.bars(p.market, s, p.minutes, p.start, p.stop - 1) for s in p.symbols}
    run = journal.start("synthetic", p)
    agent = Agent(journal)
    for _ in range(4):
        agent.advance(run, raw)
    assert any(e["decision"] == "CANDIDATE" for e in journal.experiments(run))
    vault = HoldoutVault(tmp_path / "vault.sqlite3")
    end = prospect + size * 300
    with pytest.raises(ValueError, match="session calendar"):
        seal_campaign(vault, journal.path, run, prospect, end)
    calendar = SessionCalendar.parse({"version":1,"basis":"UTC","provenance":"synthetic continuous session",
                                     "instruments":{s:[[prospect,end]] for s in p.symbols}})
    seal = seal_campaign(vault, journal.path, run, prospect, end, calendar=calendar)
    with pytest.raises(ValueError, match="still sealed"):
        validate_campaign(vault, journal.path, seal, now=prospect)
    batch(prospect)
    wrong = Journal(tmp_path / "wrong.xasset.sqlite3")
    with pytest.raises(ValueError, match="different evidence journal"):
        validate_campaign(vault, wrong.path, seal, now=end)
    proof = validate_campaign(vault, journal.path, seal, now=end)
    assert any(e["state"] == "VALIDATED" and e["coverage"]["calendar_sha256"] == calendar.digest for e in proof)
    assert not any(e["active"] for e in proof)
    from ctb.cross_asset.shadow import validated_specs
    assert len(validated_specs(vault.path, journal.path, "demo", 5, end)) == sum(
        e["state"] == "VALIDATED" for e in proof)
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from ctb.cross_asset.release import build_publication, read_publication, sign_publication

    signer = Ed25519PrivateKey.generate()
    body = build_publication(vault.path, journal.path, "demo", now=end, expires=end+3600)
    exported = sign_publication(body, signer)
    specs = read_publication(exported, signer.public_key(), journal.store, "demo", now=end+1)
    assert len(specs) == sum(e["state"] == "VALIDATED" for e in proof)
    assert all(s.expires == end+3600 and s.evidence_id == seal for s in specs)
