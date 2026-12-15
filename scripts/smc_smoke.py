"""Read-only post-deploy smoke test of the dashboard API.

Extracts the `/api/...` literals of the built front, keeps those on an explicit
read-only allowlist and GETs them on a loopback server. Exits 1 on any failure.

    .venv/bin/python scripts/smc_smoke.py [--base http://127.0.0.1:8800] [--symbol GOLD]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlsplit

CHUNKS = Path(__file__).resolve().parent.parent / "web-next" / "out" / "_next" / "static" / "chunks"
LITERAL = re.compile(r"""["'`](/api/[^"'`\s]*)["'`]""")
LOOPBACK = {"127.0.0.1", "localhost", "::1"}
# GET endpoints known to be pure reads; anything else found in the bundle is reported as skipped.
READ_ONLY = frozenset((
    "/api/config", "/api/monitor", "/api/news", "/api/overview", "/api/perf",
    "/api/strategy", "/api/supervisor", "/api/trades", "/api/universe",
))
SMC_RECORD = "/api/smc/{symbol}"


def extract_paths(sources: list[str]) -> list[str]:
    """Distinct `/api/...` literals; template literals are normalised to `{}` placeholders."""
    out = set()
    for text in sources:
        for m in LITERAL.finditer(text):
            out.add(re.sub(r"\$\{[^}]*\}", "{}", m.group(1)))
    return sorted(out)


def plan(paths: list[str]) -> tuple[list[str], list[str]]:
    """(paths to GET, skipped paths). Only allowlisted parameter-free paths are fetched."""
    get = [p for p in paths if p in READ_ONLY]
    return get, [p for p in paths if p not in READ_ONLY]


def _get(url: str, timeout: float) -> tuple[int, bytes]:
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(1 << 20)
    except urllib.error.HTTPError as e:
        with e:
            return e.code, e.read(4096)


def _smc_ok(status: int, data: bytes, symbol: str) -> bool:
    try:
        body = json.loads(data)
    except ValueError:
        return False
    if status == 404:
        return body == {"error": "No analysis"}
    if status != 200 or not isinstance(body, dict):
        return False
    result = body.get("result")
    return (body.get("symbol") == symbol and body.get("tf") in ("15", "60", "240")
            and body.get("narration") in ("pending", "done", "partial", "fallback")
            and "plan" in body and "updatedAt" in body and isinstance(result, dict)
            and result.get("symbol") == symbol and bool(result.get("id"))
            and isinstance(result.get("zones"), list) and isinstance(result.get("marketStatus"), dict))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8800")
    ap.add_argument("--symbol", default="GOLD.pro")
    ap.add_argument("--timeout", type=float, default=10)
    a = ap.parse_args(argv)
    base = urlsplit(a.base)
    if base.hostname not in LOOPBACK or base.scheme not in ("http", "https") or base.path not in ("", "/") or base.query or base.fragment:
        print(f"refusing non-loopback base {a.base}", file=sys.stderr)
        return 2
    files = sorted(CHUNKS.glob("*.js"))
    if not files:
        print(f"no chunks under {CHUNKS}; run npm run build", file=sys.stderr)
        return 2
    paths = extract_paths([f.read_text(errors="replace") for f in files])
    get, skipped = plan(paths)
    smc = SMC_RECORD.format(symbol=quote(a.symbol, safe=""))
    targets = [*get, smc]
    failed = 0
    for path in targets:
        try:
            status, data = _get(a.base.rstrip("/") + path, a.timeout)
        except OSError as e:
            status, failed = f"error {e}", failed + 1
        else:
            valid = _smc_ok(status, data, a.symbol) if path == smc else 200 <= status < 300
            if not valid:
                failed += 1
                status = f"{status} invalid response"
        print(f"{status}  GET {path}")
    print(f"{len(targets)} checked, {failed} failed, {len(skipped)} skipped: {', '.join(skipped)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
