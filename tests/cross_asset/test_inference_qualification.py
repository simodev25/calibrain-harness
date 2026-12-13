import random

from ctb.cross_asset.quant import Sample
from ctb.cross_asset.validation import EvidenceCheck, _verdict, score_models


def test_single_regime_or_outlier_cannot_promote():
    n = 320
    rng = random.Random(317021)
    rows = []
    for block in range(n):
        for i in range(8):
            t = (block * 64 + 1 + i * 7) * 60
            # Positive average per half, but the advantage reverses in Q2 and Q4.
            y = (.00125 if block // 80 in (0, 2) else .00043) + rng.gauss(0, .00022)
            rows.append(Sample(t, t+60, t+120, 0., 0., (0.,), True, y))
    f = {"last_training_label": -300, "common": (0., [], [], []), "full": (.001, [], [], [])}
    evidence = score_models("synthetic", f, rows, begin=0, end=n*64*60, step=60, seed=42)
    assert evidence.skill is not None and evidence.skill > .1
    assert _verdict(evidence, evidence.p, evidence.p) == "REJECTED"


def test_missing_inputs_do_not_inflate_skill():
    coverage = {"target_decisions": 1000, "eligible_triggers": 900, "missing_or_late_inputs": 100,
                "fitting_paths": 899, "missing_target_paths": 1}
    evidence = EvidenceCheck("synthetic", 899, .25, [.005, .010], .001, 50, coverage=coverage)
    assert _verdict(evidence, .001, .001) == "INSUFFICIENT_EVIDENCE"


def test_unsupported_quarter_is_insufficient_instead_of_negative_evidence():
    stable = {f"q{i}":{"blocks":10,"positive_blocks":10,"improvement_above_minimum":.001} for i in range(1,5)}
    stable["q2"]={"blocks":0,"positive_blocks":0,"improvement_above_minimum":0.}
    candidate=EvidenceCheck("fixture",400,.15,[.01,.02],.001,40,stability=stable)
    assert _verdict(candidate,.001,.001)=="INSUFFICIENT_EVIDENCE"


def test_unqualified_policy_cannot_seal_a_new_market_holdout(tmp_path):
    import pytest
    from ctb.cross_asset.validation import HoldoutVault

    vault=HoldoutVault(tmp_path/"audit.sqlite3")
    with pytest.raises(ValueError,match="not qualified"):
        vault.seal("mt5:0123456789abcdefabcd","market-a",200,300,[{"signature":"fixture"}],now=100)
    assert vault.seal("synthetic","fixture-a",200,300,[{"signature":"fixture"}],now=100)
