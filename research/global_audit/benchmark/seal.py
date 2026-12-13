"""Seal the deliverable (relative paths from this folder). By default verify, never rewrite."""
import argparse
import hashlib
import os
from pathlib import Path
from acquire import ROOT


def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--create', action='store_true'); args=ap.parse_args()
    target=ROOT/'ARTIFACTS.sha256'
    if not args.create:
        rows=target.read_text().splitlines()
        for row in rows:
            digest, filename=row.split('  ',1)
            with (ROOT/filename).open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=digest:
                    raise ValueError(filename)
        print(f'{len(rows)} artifacts verified'); return
    paths=sorted(p for p in ROOT.rglob('*') if p.is_file() and p!=target and '__pycache__' not in p.parts)
    paths.append(ROOT.parents[2]/'BENCHMARK_RESULTS.md')
    with target.open('x') as out:
        for p in paths:
            with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
            out.write(f'{digest}  {os.path.relpath(p,ROOT)}\n')


if __name__=='__main__':
    main()
