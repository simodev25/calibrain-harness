import os

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from ctb.cross_asset.release import publish_file, load_publication, sign_publication
from ctb.cross_asset.research import Journal


def test_restart_preserves_release_watermark(tmp_path):
    sign = Ed25519PrivateKey.generate()
    public = tmp_path/"verify.pub"
    public.write_bytes(sign.public_key().public_bytes(Encoding.OpenSSH,PublicFormat.OpenSSH))
    publication = tmp_path/"publication.json"
    journal = tmp_path/"market.sqlite3"
    body = {"schema":1,"market":"demo","issued_at":101,"expires_at":190,"rules":[]}
    publish_file(publication,sign_publication(body,sign))
    assert load_publication(publication,public,Journal(journal).store,"demo",now=130)==[]
    publish_file(publication,sign_publication({**body,"issued_at":100},sign))
    with pytest.raises(ValueError, match="rollback"):
        load_publication(publication,public,Journal(journal).store,"demo",now=135)


def test_expired_or_revoked_release_cannot_issue(tmp_path):
    signer = Ed25519PrivateKey.generate()
    public = tmp_path/"verify.pub"
    public.write_bytes(signer.public_key().public_bytes(Encoding.OpenSSH,PublicFormat.OpenSSH))
    artifact = tmp_path/"release.json"
    data = {"schema":1,"market":"demo","issued_at":30,"expires_at":40,"rules":[]}
    publish_file(artifact,sign_publication(data,signer))
    with pytest.raises(ValueError,match="expired"):
        load_publication(artifact,public,Journal(tmp_path/"market.sqlite3").store,"demo",now=40)


@pytest.mark.skipif(os.name!="posix",reason="POSIX mode is a local hygiene check, not OS isolation proof")
def test_publication_file_is_read_only_and_does_not_expose_private_key(tmp_path):
    signer=Ed25519PrivateKey.generate()
    release=tmp_path/"release.json"
    attestation=sign_publication({"schema":1,"market":"demo","issued_at":1,"expires_at":5,"rules":[]},signer)
    publish_file(release,attestation)
    assert release.stat().st_mode & 0o777 == 0o444
    assert b"PRIVATE KEY" not in release.read_bytes()


def test_explicit_revocation_does_not_depend_on_a_readable_vault(tmp_path):
    import json
    import time
    from cryptography.hazmat.primitives.serialization import NoEncryption,PrivateFormat
    from ctb.cross_asset.release import main

    signer=Ed25519PrivateKey.generate()
    private=tmp_path/"validator.key"
    private.write_bytes(signer.private_bytes(Encoding.PEM,PrivateFormat.OpenSSH,NoEncryption()))
    if os.name=="posix":
        private.chmod(0o600)
    output=tmp_path/"revoked.json"
    assert main(["--key",str(private),"--market","demo","--revoke-all","--out",str(output)])==0
    assert json.loads(output.read_bytes())["body"]["rules"]==[]
    pub=tmp_path/"validator.pub"
    pub.write_bytes(signer.public_key().public_bytes(Encoding.OpenSSH,PublicFormat.OpenSSH))
    assert load_publication(output,pub,Journal(tmp_path/"market.sqlite3").store,"demo",now=int(time.time())) == []


def test_publication_does_not_replace_an_unrelated_or_different_market_file(tmp_path):
    signer=Ed25519PrivateKey.generate()
    release=tmp_path/"release.json"
    data={"schema":1,"market":"demo","issued_at":101,"expires_at":190,"rules":[]}
    release.write_text('{"unrelated_information":42}')
    with pytest.raises(ValueError,match="unrelated"):
        publish_file(release,sign_publication(data,signer))
    assert release.read_text()=='{"unrelated_information":42}'
    other=tmp_path/"other.json"
    publish_file(other,sign_publication({**data,"market":"other"},signer))
    original=other.read_bytes()
    with pytest.raises(ValueError,match="market"):
        publish_file(other,sign_publication(data,signer))
    assert other.read_bytes()==original
