"""Comptabilité hors ligne des seules archives locales du 12 décembre 2026 ; JSON sur stdout."""
from contextlib import closing
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sqlite3

root = Path(__file__).resolve().parents[4]
archives, bills = [], {}
for prefix in ("xasset-audit-evidence", "xasset-evidence"):
    for path in sorted((root/"data"/prefix/"2026-12-12").glob("*.xasset.sqlite3")):
        wal = Path(str(path)+"-wal")
        if path.is_symlink() or (wal.exists() and wal.stat().st_size):
            raise RuntimeError("Archive non autonome")
        def digest():
            return hashlib.sha256(path.read_bytes()).hexdigest()
        record = dict(path=str(path.relative_to(root)), bytes=path.stat().st_size, sha256=digest(),
                      wal_bytes=wal.stat().st_size if wal.exists() else None)
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
            columns = [r[1] for r in db.execute("PRAGMA table_info(research_proposals)")]
            record.update(columns=columns, proposals=[])
            if columns:
                for run, model, state, cost in db.execute(
                        "SELECT run,model,state,cost_usd FROM research_proposals ORDER BY run"):
                    item = dict(run=run, model=model, state=state, usd=cost)
                    if run in bills and bills[run] != item:
                        raise RuntimeError("Coûts contradictoires pour une même campagne")
                    bills[run] = item
                    record["proposals"].append(item)
        if digest()!=record["sha256"]:
            raise RuntimeError("Archive modifiée pendant la lecture")
        archives.append(record)
known = [Decimal(str(x["usd"])) for x in bills.values() if x["usd"] is not None]
print(json.dumps(dict(archives=archives, main_bytes=sum(a["bytes"] for a in archives),
                      unique_proposals=len(bills), known_costs=len(known),
                      known_usd=str(sum(known))), indent=2, allow_nan=False))
