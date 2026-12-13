from hashlib import sha256

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from ctb.backtest.history import canonical
from ctb.cross_asset.ablation import inspect_attested_cohort, attest_item

from test_ablation import fixture


def _inputs():
    protocol, outcomes, forecasts = fixture()
    digest=sha256(canonical(protocol)).hexdigest()
    signers={arm:Ed25519PrivateKey.generate() for arm in "ABCDEF"}
    reporter=Ed25519PrivateKey.generate()
    signed_p=[attest_item(digest,"forecast",str(row["arm"]),row,signers[row["arm"]],issued_at=row["published"]) for row in forecasts]
    signed_y=[attest_item(digest,"outcome","OUTCOME",row,reporter,issued_at=row["available"]) for row in outcomes]
    keys={arm:k.public_key() for arm,k in signers.items()}
    now=max(row["available"] for row in outcomes)
    return protocol,digest,signed_y,signed_p,keys,reporter.public_key(),now


def test_attested_cohort_refuses_absent_arm_and_altered_or_late_evidence():
    protocol,digest,signed_y,signed_p,keys,reporter,now=_inputs()
    kw={"expected_protocol_sha256":digest,"arm_keys":keys,"outcome_key":reporter,"now":now}
    result=inspect_attested_cohort(protocol,signed_y,signed_p,**kw)
    assert result["forecast_provenance"]=="SIGNED_BY_PINNED_PRODUCERS"
    assert len(set(result["producer_key_sha256"].values()))==7
    assert result["forecast_envelope_sha256"]==sha256(canonical(signed_p)).hexdigest()
    assert not result["authorizes_activation"]
    with pytest.raises(ValueError,match="missing forecast arm"):
        inspect_attested_cohort(protocol,signed_y,[e for e in signed_p if e["body"]["producer"]!="D"],**kw)
    edited={**signed_p[0],"body":{**signed_p[0]["body"],"issued_at":now}}
    with pytest.raises(ValueError,match="signature"):
        inspect_attested_cohort(protocol,signed_y,[edited,*signed_p[1:]],**kw)
    replacement=Ed25519PrivateKey.generate()
    keys["A"]=replacement.public_key()
    later=[attest_item(digest,"forecast","A",e["body"]["record"],replacement,issued_at=now)
           if e["body"]["producer"]=="A" else e for e in signed_p]
    with pytest.raises(ValueError,match="publication timestamp"):
        inspect_attested_cohort(protocol,signed_y,later,**kw)
