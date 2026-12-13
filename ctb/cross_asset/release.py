"""One-way, Ed25519-signed validator publication. The runtime needs no vault write access."""
from __future__ import annotations

import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import time

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import load_ssh_private_key, load_ssh_public_key

from ..backtest.history import canonical
from .quant import Rule
from .research import Protocol
from .shadow import ShadowSpec
from .validation import MARKET_POLICY_QUALIFIED, _algorithm_hash, bind_holdout, registered

DOMAIN = b"calibrain/xasset/shadow-publication/v1\0"
MAX_BYTES = 256_000
MAX_LIFETIME = 7*86400
SCHEMA = """
CREATE TABLE IF NOT EXISTS shadow_publication_watermark (
    market TEXT PRIMARY KEY, issued INTEGER NOT NULL, digest TEXT NOT NULL
)
"""


def sign_publication(body: dict, key: Ed25519PrivateKey) -> dict:
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("An Ed25519 validator key is required")
    return {"body":body,"signature":base64.b64encode(key.sign(DOMAIN+canonical(body))).decode("ascii")}


def read_publication(envelope: dict, key: Ed25519PublicKey, store, market: str, *, now: int) -> list[ShadowSpec]:
    if not isinstance(key, Ed25519PublicKey) or not isinstance(envelope,dict) or set(envelope)!={"body","signature"}:
        raise ValueError("Invalid shadow publication signature envelope")
    body = envelope["body"]
    if not isinstance(body,dict) or len(payload:=canonical(body)) > MAX_BYTES:
        raise ValueError("Invalid shadow publication payload")
    try:
        key.verify(base64.b64decode(envelope["signature"],validate=True), DOMAIN+payload)
    except (InvalidSignature, ValueError, TypeError) as exc:
        raise ValueError("Invalid shadow publication signature") from exc
    begin,end = body.get("issued_at"),body.get("expires_at")
    if (type(body.get("schema")) is not int or body["schema"]!=1 or body.get("market")!=market or
            type(begin) is not int or type(end) is not int or not 0 <= begin <= now < end <= begin+MAX_LIFETIME):
        raise ValueError("Wrong market, unsupported or expired shadow publication")
    rows = body.get("rules")
    if not isinstance(rows,list) or len(rows)>64:
        raise ValueError("Invalid shadow publication rules")
    if rows and market.startswith("mt5:") and not MARKET_POLICY_QUALIFIED:
        raise ValueError("Prospective policy is not qualified for market shadow releases")
    specs=[]
    seen=set()
    for row in rows:
        protocol=Protocol(**row["protocol"])
        if protocol.market != market or row["algorithm_sha256"] != _algorithm_hash():
            raise ValueError("Unmatched model version or market in shadow publication")
        rule=Rule.parse(row["rule"],set(protocol.symbols))
        if rule.signature in seen or rule.signature!=row["id"]:
            raise ValueError("Invalid or duplicated shadow publication rule")
        seen.add(rule.signature)
        bind_holdout(store.path, protocol, expected=row["binding"], reservation=(row["seal"],row["start"],row["stop"]))
        if row["expires"]>now:
            specs.append(ShadowSpec(row["seal"],row["version"],min(row["expires"],end),rule,
                                    tuple(row["controls"]),row["artifact"]))
    digest=sha256(payload).hexdigest()
    with store.connect() as db:
        db.execute(SCHEMA)
        db.execute("BEGIN IMMEDIATE")
        old=db.execute("SELECT issued,digest FROM shadow_publication_watermark WHERE market=?",(market,)).fetchone()
        if old and (begin<old[0] or begin==old[0] and digest!=old[1]):
            raise ValueError("Shadow publication rollback refused")
        db.execute("INSERT INTO shadow_publication_watermark VALUES (?,?,?) ON CONFLICT(market) DO UPDATE SET "
                   "issued=excluded.issued,digest=excluded.digest",(market,begin,digest))
    return specs


def _read(path: Path, limit: int) -> bytes:
    with path.open("rb") as handle:
        raw=handle.read(limit+1)
    if len(raw)>limit:
        raise ValueError("Shadow publication input exceeds byte budget")
    return raw


def load_publication(path: Path, public_key: Path, store, market: str, now: int) -> list[ShadowSpec]:
    return read_publication(json.loads(_read(path,MAX_BYTES+4096)),load_ssh_public_key(_read(public_key,8192)),
                            store,market,now=now)


def publish_file(path: Path, signed: dict) -> None:
    """Atomically replace a validator-owned publication, never open an existing release for writes."""
    data=canonical(signed)+b"\n"
    if len(data)>MAX_BYTES+4096 or path.is_symlink() or path.suffix!=".json":
        raise ValueError("Invalid publication destination or size")
    if path.exists():
        try:
            old=json.loads(_read(path,MAX_BYTES+4096))
            body=old["body"]
            if (set(old)!={"body","signature"} or body["schema"]!=1 or not isinstance(body["rules"],list)
                    or type(body["issued_at"]) is not int or type(body["expires_at"]) is not int
                    or len(base64.b64decode(old["signature"],validate=True))!=64):
                raise ValueError
        except (TypeError,KeyError,ValueError,RecursionError) as exc:
            raise ValueError("Refusing to replace unrelated file") from exc
        if body["market"]!=signed["body"]["market"]:
            raise ValueError("Refusing to replace publication for a different market")
    fd, name = tempfile.mkstemp(dir=path.parent,prefix=".xasset-release-",suffix=".tmp")
    tmp=Path(name)
    try:
        with os.fdopen(fd,"wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if os.name=="posix":
            tmp.chmod(0o444)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def build_publication(vault: Path, research_db: Path, market: str, *, now: int, expires: int) -> dict:
    if not 0 < expires-now <= MAX_LIFETIME:
        raise ValueError("Publication TTL must be positive and at most seven days")
    result=[]
    for row in registered(vault,market,now=now,include_artifacts=True)[:64]:
        frozen=row.get("shadow_artifact")
        if not frozen:
            continue
        p=Protocol(**frozen["protocol"])
        seal=row["evidence"]["evidence_id"]
        bind_holdout(research_db,p,expected=frozen["binding"],reservation=(seal,frozen["start"],frozen["stop"]))
        result.append({**frozen, "id":row["id"],"rule":row["rule"],"seal":seal,"version":row["version"],
                       "controls":row["controls"],"expires":row["expires"],"algorithm_sha256":_algorithm_hash()})
    return {"schema":1,"market":market,"issued_at":now,"expires_at":expires,"rules":result}


def main(argv=None):
    import argparse

    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--vault",type=Path)
    cli.add_argument("--research-db",type=Path)
    cli.add_argument("--key",type=Path,required=True,help="Validator-owned unencrypted OpenSSH Ed25519 key file")
    cli.add_argument("--market",required=True)
    cli.add_argument("--hours",type=int,default=24)
    cli.add_argument("--out",type=Path,help="Atomically replace a publication owned by the validator")
    cli.add_argument("--revoke-all",action="store_true",help="Publish a signed empty release without reading the vault")
    args=cli.parse_args(argv)
    try:
        if args.key.is_symlink() or os.name=="posix" and args.key.stat().st_mode & 0o077:
            raise ValueError("Validator key file must not be accessible to other users")
        key=load_ssh_private_key(_read(args.key,8192),password=None)
        now=int(time.time())
        if args.revoke_all:
            if not args.out or not 1<=args.hours<=MAX_LIFETIME//3600:
                raise ValueError("Revocation needs an atomic output and a bounded TTL")
            body={"schema":1,"market":args.market,"issued_at":now,"expires_at":now+args.hours*3600,"rules":[]}
        else:
            if not args.vault or not args.research_db:
                raise ValueError("Vault and research DB are required for a non-revocation publication")
            body=build_publication(args.vault,args.research_db,args.market,now=now,expires=now+args.hours*3600)
        signed=sign_publication(body,key)
        if args.out:
            live_paths=(p for p in (args.vault,args.key,args.research_db) if p is not None)
            if args.out.suffix!=".json" or any(args.out.resolve()==p.resolve() or
                    (args.out.exists() and p.exists() and args.out.samefile(p)) for p in live_paths):
                raise ValueError("Publication cannot overwrite a key, journal or vault")
            if args.out.exists():
                previous=json.loads(_read(args.out,MAX_BYTES+4096))
                if type(previous["body"]["issued_at"]) is not int or previous["body"]["issued_at"]>=now:
                    raise ValueError("Publication clock must advance strictly")
            publish_file(args.out,signed)
        else:
            print(canonical(signed).decode())
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error):
        cli.exit(1,"Cannot publish XASSET evidence: check validator files, permissions and TTL.\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
