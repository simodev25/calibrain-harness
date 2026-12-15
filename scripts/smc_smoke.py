"""Read-only post-deploy smoke test of the dashboard API.

Extracts the `/api/...` literals of the built front, keeps those on an explicit
read-only allowlist and GETs them on a loopback server. Exits 1 on any failure.

    .venv/bin/python scripts/smc_smoke.py [--base http://127.0.0.1:8800] [--symbol GOLD]
"""
from __future__ import annotations

import argparse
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


def _get(url: str, timeout: float) -> int:
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            r.read(1 << 20)
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8800")
    ap.add_argument("--symbol", default="GOLD")
    ap.add_argument("--timeout", type=float, default=10)
    a = ap.parse_args(argv)
    if urlsplit(a.base).hostname not in LOOPBACK:
        print(f"refusing non-loopback base {a.base}", file=sys.stderr)
        return 2
    files = sorted(CHUNKS.glob("*.js"))
    if not files:
        print(f"no chunks under {CHUNKS}; run npm run build", file=sys.stderr)
        return 2
    paths = extract_paths([f.read_text(errors="replace") for f in files])
    get, skipped = plan(paths)
    targets = [(p, (200,)) for p in get]
    if "/api/smc/{}" in paths:
        targets.append((SMC_RECORD.format(symbol=quote(a.symbol)), (200, 404)))
    failed = 0
    for path, ok in targets:
        try:
            status = _get(a.base.rstrip("/") + path, a.timeout)
        except OSError as e:
            status, failed = f"error {e}", failed + 1
        else:
            if not (200 <= status < 300 or status in ok):
                failed += 1
        print(f"{status}  GET {path}")
    print(f"{len(targets)} checked, {failed} failed, {len(skipped)} skipped: {', '.join(skipped)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
