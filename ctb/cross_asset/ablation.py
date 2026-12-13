"""Offline paired six-arm scorer for an identical prospective return-bin contract."""
from __future__ import annotations

from collections import defaultdict
import base64
from hashlib import sha256
from hmac import compare_digest
import json
import math
import random
import re
from statistics import fmean

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, load_ssh_public_key

from ..backtest.history import canonical
from ..evaluation.metrics import _brier, _logloss, _rps, calibration
from ..models import MODELS

ARMS = "ABCDEF"
CONTRACT = "ternary-close-log-return-v1"
MAX_EVENTS = 10_000
DOMAIN = b"calibrain/xasset/ablation-attestation/v1\0"


def _probabilities(x):
    if (not isinstance(x, (list, tuple)) or len(x) != 3 or
            any(type(v) not in (int, float) or not 0 <= v <= 1 for v in x) or abs(sum(x)-1) > 1e-8):
        raise ValueError("Expected three probabilities in DOWN/FLAT/UP order")
    return x


def _ci(pairs, seed):
    # Keep all assets and overlapping windows in a UTC-day block.
    groups = defaultdict(list)
    for decision, value in pairs:
        groups[decision // 86400].append(value)
    if len(groups) < 20:
        return None
    blocks = [(sum(values), len(values)) for values in groups.values()]
    rng = random.Random(seed)
    result = []
    for _ in range(999):
        drawn = rng.choices(blocks, k=len(blocks))
        result.append(sum(x for x, _ in drawn) / sum(n for _, n in drawn))
    result.sort()
    return [result[24], result[974]]


def evaluate_ablation(protocol, outcomes, predictions, *, now: int, seed: int = 42):
    """Score only common, matured observations. Never transform point forecasts into probability vectors."""
    schedule = protocol["schedule"]
    models, cutoff = protocol["arms"], protocol["frozen_at"]
    baseline = _probabilities(protocol["baseline"])
    band = protocol["neutral_band"]
    if (type(protocol["schema"]) is not int or protocol["schema"] != 1
            or type(band) not in (int, float) or not 0 < band <= .05
            or set(models) != set(ARMS) or not all(isinstance(m, str) and 1 <= len(m) <= 128 for m in models.values())
            or models["A"] != models["B"] or models["C"] != models["D"]
            or models["A"] == models["C"] or type(cutoff) is not int or not 0 <= cutoff <= now
            or not 1 <= len(schedule) <= MAX_EVENTS or len(outcomes) > MAX_EVENTS or len(predictions) > 6 * MAX_EVENTS):
        raise ValueError("Invalid closed ablation protocol")
    expected, windows = {}, set()
    for row in schedule:
        name, decision, entry, exit_ = row["id"], row["decision"], row["entry"], row["exit"]
        if (not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", name) or name in expected
                or not isinstance(row["symbol"], str) or not re.fullmatch(r"[a-zA-Z0-9_.#-]{1,80}", row["symbol"])
                or not all(type(v) is int for v in (decision, entry, exit_)) or not cutoff < decision < entry < exit_):
            raise ValueError("Invalid or duplicate scheduled event")
        window = (row["symbol"], entry, exit_)
        if window in windows:
            raise ValueError("Ablation schedule contains a duplicate target window")
        windows.add(window)
        expected[name] = row
    truth, received, seen = {}, {}, set()
    for item in outcomes:
        key, stamp, ret = item["id"], item["available"], item["log_return"]
        if key not in expected or key in seen or type(stamp) is not int or stamp < expected[key]["exit"] or (
            type(ret) not in (float, int) or not math.isfinite(ret)
        ):
            raise ValueError("Invalid or duplicate ablation outcome")
        seen.add(key)
        if stamp <= now:
            truth[key] = 0 if ret < -band else 2 if ret > band else 1
    for item in predictions:
        key, arm = item["event"], item["arm"]
        row = expected.get(key)
        if row is None or arm not in ARMS or arm not in models or models[arm] != item["model"] or (key, arm) in received:
            raise ValueError("Forecast is not a unique member of the sealed cohort")
        info, published, calibration_end = item["information_at"], item["published"], item["calibration_end"]
        if not (all(type(v) is int for v in (info, published, calibration_end))
                and 0 <= calibration_end <= cutoff and 0 <= info <= row["decision"] <= published < row["entry"]):
            raise ValueError("Ablation forecast is late or uses future information")
        received[key, arm] = _probabilities(item["probs"])
    joined = sorted((key for key in truth if all((key, arm) in received for arm in ARMS)),
                    key=lambda key: (expected[key]["decision"], key))
    result = {"status": "EVALUATED_SUPPLIED_COHORT" if joined else "NO_MATCHED_SIX_ARM_COHORT",
              "contract": CONTRACT, "protocol_sha256": sha256(canonical(protocol)).hexdigest(),
              "scheduled_events": len(schedule), "eligible_events": len(truth), "matched_events": len(joined),
              "elapsed_target_windows": sum(row["exit"] <= now for row in schedule),
              "elapsed_without_available_outcome": sum(row["exit"] <= now and key not in truth
                                                        for key, row in expected.items()),
              "coverage_by_arm": {arm: sum((key, arm) in received for key in truth) for arm in ARMS},
              "arms": {}, "paired": {}}
    if not joined:
        return result
    outcomes = [truth[key] for key in joined]
    base = fmean(_brier(baseline, k) for k in outcomes)
    losses = {}
    for arm in ARMS:
        p = [received[key, arm] for key in joined]
        losses[arm] = [_brier(row, k) for row, k in zip(p, outcomes)]
        loss = fmean(losses[arm])
        result["arms"][arm] = {"model": models[arm], "brier": loss, "brier_skill": 1 - loss/base if base else None,
                               "rps": fmean(_rps(row, k) for row, k in zip(p, outcomes)),
                               "log_loss": fmean(_logloss(row, k) for row, k in zip(p, outcomes)),
                               "calibration": {label: calibration([row[i] for row in p], [k == i for k in outcomes])
                                               for i, label in enumerate(("DOWN", "FLAT", "UP"))}}
    for a, b in ("BA", "DC", "FA", "FC", "FE"):
        delta = [x-y for x, y in zip(losses[a], losses[b])]
        crosses_day = any(expected[k]["entry"] // 86400 != (expected[k]["exit"] - 1) // 86400 for k in joined)
        result["paired"][f"{a}-{b}"] = {
            "delta_brier": fmean(delta),
            "ci95_day_blocks": None if crosses_day else _ci(zip((expected[k]["entry"] for k in joined), delta), seed),
            "interval_blocker": "TARGET_SPANS_BLOCK_BOUNDARY" if crosses_day else None,
        }
    return result


def readiness(*, shadow_scored: int) -> dict:
    reasons = ["NO_PROSPECTIVE_SIX_ARM_COHORT", "SHADOW_RETURNS_ARE_CONTINUOUS_NOT_CALIBRATED_CLASSES"]
    if not any(model.supports_news_return for model in MODELS.values()):
        reasons.append("NO_SEPARATE_KAIROS_ARM_IN_SUPPORTED_CATALOGUE")
    if not shadow_scored:
        reasons.append("NO_MATURED_REAL_SHADOW_FORECAST")
    return {"status": "BLOCKED", "contract": CONTRACT, "shadow_scored": shadow_scored, "blockers": reasons}


def inspect_cohort(protocol, outcomes, predictions, *, expected_protocol_sha256: str, now: int):
    """An external hash binds a protocol, not the provenance of responses or timestamps."""
    if (not isinstance(expected_protocol_sha256,str) or not re.fullmatch(r"[0-9a-f]{64}",expected_protocol_sha256)
            or not compare_digest(sha256(canonical(protocol)).hexdigest(),expected_protocol_sha256)):
        raise ValueError("Supplied events do not match the independently sealed protocol")
    scored = evaluate_ablation(protocol, outcomes, predictions, now=now)
    return {**scored,"provenance_gate":"EXTERNAL_PROTOCOL_HASH_MATCHED", "authorizes_activation":False,
            "forecast_provenance":"NOT_ATTESTED_BY_PROTOCOL_HASH",
            "prediction_sha256":sha256(canonical(predictions)).hexdigest(),
            "outcome_sha256":sha256(canonical(outcomes)).hexdigest()}


def attest_item(protocol_sha256: str, kind: str, producer: str, row: dict, key: Ed25519PrivateKey,
                *, issued_at: int) -> dict:
    body={"schema":1,"protocol_sha256":protocol_sha256,"kind":kind,"producer":producer,
          "issued_at":issued_at,"record":row}
    return {"body":body,"signature":base64.b64encode(key.sign(DOMAIN+canonical(body))).decode("ascii")}


def inspect_attested_cohort(protocol, outcomes, forecasts, *, expected_protocol_sha256: str, arm_keys: dict,
                            outcome_key: Ed25519PublicKey, now: int):
    """Authenticate producer statements; attested time is not a trusted third-party timestamp."""
    if (set(arm_keys)!=set(ARMS) or any(not isinstance(key,Ed25519PublicKey) for key in (*arm_keys.values(),outcome_key))
            or len(outcomes)>MAX_EVENTS or len(forecasts)>6*MAX_EVENTS):
        raise ValueError("Missing producer key or invalid cohort size")
    if len({key.public_bytes(Encoding.Raw,PublicFormat.Raw) for key in (*arm_keys.values(),outcome_key)})!=7:
        raise ValueError("Outcome authority and forecast producers require distinct keys")
    digest=sha256(canonical(protocol)).hexdigest()
    if not isinstance(expected_protocol_sha256,str) or not compare_digest(digest,expected_protocol_sha256):
        raise ValueError("Supplied events do not match the independently sealed protocol")

    def verify(envelope,kind):
        body=envelope["body"]
        if (set(envelope)!={"body","signature"} or type(body["schema"]) is not int or body["schema"]!=1
                or body["protocol_sha256"]!=digest or body["kind"]!=kind):
            raise ValueError("Invalid ablation producer statement")
        producer=body["producer"]
        row=body["record"]
        if kind=="outcome":
            if producer!="OUTCOME":
                raise ValueError("Untrusted outcome producer")
            key, timestamp=outcome_key,row["available"]
        else:
            if producer not in arm_keys or producer!=row["arm"]:
                raise ValueError("Untrusted forecast producer")
            key, timestamp=arm_keys[producer], row["published"]
        try:
            key.verify(base64.b64decode(envelope["signature"],validate=True),DOMAIN+canonical(body))
        except (InvalidSignature,TypeError,ValueError) as exc:
            raise ValueError("Invalid ablation producer signature") from exc
        if type(body["issued_at"]) is not int or body["issued_at"]!=timestamp or body["issued_at"]>now:
            raise ValueError("Invalid attested publication timestamp")
        return row

    y=[verify(e,"outcome") for e in outcomes]
    p=[verify(e,"forecast") for e in forecasts]
    if {r["arm"] for r in p}!=set(ARMS):
        raise ValueError("Attested cohort missing forecast arm")
    scored=inspect_cohort(protocol,y,p,expected_protocol_sha256=digest,now=now)
    return {**scored,"forecast_provenance":"SIGNED_BY_PINNED_PRODUCERS",
            "forecast_envelope_sha256":sha256(canonical(forecasts)).hexdigest(),
            "outcome_envelope_sha256":sha256(canonical(outcomes)).hexdigest(),
            "producer_key_sha256":{role:sha256(k.public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()
                                   for role,k in {**arm_keys,"OUTCOME":outcome_key}.items()},
            "time_provenance":"PRODUCER_ATTESTED_NOT_INDEPENDENTLY_TIMESTAMPED"}


def main(argv=None):
    import argparse
    from pathlib import Path
    import time

    parser = argparse.ArgumentParser(description=__doc__)
    input_ = parser.add_mutually_exclusive_group(required=True)
    input_.add_argument("--file", type=Path, help="Local prospective dataset: protocol, outcomes, predictions")
    input_.add_argument("--readiness", action="store_true", help="Explain why live model promotion is not ready")
    parser.add_argument("--now", type=int, default=int(time.time()))
    parser.add_argument("--expected-protocol-sha256", help="Externally sealed protocol digest, not derived after results")
    parser.add_argument("--attestation-keys", type=Path, help="Pinned OpenSSH Ed25519 public keys JSON: A–F and OUTCOME")
    args = parser.parse_args(argv)
    try:
        if args.readiness:
            if args.attestation_keys:
                raise ValueError("Attestations require a cohort file")
            report = readiness(shadow_scored=0)
        else:
            if args.file.stat().st_size > 32*1024*1024:
                raise ValueError("Dataset exceeds the input budget")
            data = json.loads(args.file.read_bytes())
            columns = data["protocol"], data["outcomes"], data["predictions"]
            if args.attestation_keys:
                if not args.expected_protocol_sha256 or args.attestation_keys.stat().st_size>32*1024:
                    raise ValueError("Bounded pinned keys and an independently sealed digest are required")
                keys={name:load_ssh_public_key(value.encode("ascii"))
                      for name,value in json.loads(args.attestation_keys.read_bytes()).items()}
                outcome=keys.pop("OUTCOME")
                report=inspect_attested_cohort(*columns,expected_protocol_sha256=args.expected_protocol_sha256,
                                               arm_keys=keys,outcome_key=outcome,now=args.now)
            else:
                report = (inspect_cohort(*columns,expected_protocol_sha256=args.expected_protocol_sha256,now=args.now)
                      if args.expected_protocol_sha256 else {
                          **evaluate_ablation(*columns,now=args.now),"provenance_gate":"NO_EXTERNAL_PROTOCOL_HASH",
                          "authorizes_activation":False})
    except (OSError, KeyError, TypeError, RecursionError, ValueError):
        parser.exit(2, "XASSET ablation: invalid local cohort or input file\n")
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
