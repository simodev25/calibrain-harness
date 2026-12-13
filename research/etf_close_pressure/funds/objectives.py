"""Locate and verify dated annual 497K leverage objectives for the fixed basket."""
import argparse
import html
import json
import re
import tempfile
from hashlib import sha256
from pathlib import Path

from discover import ROOT, SERIES, fetch, verify_csv_or_create
from seed import NAMES


def collect(cache):
    cache.mkdir(exist_ok=True, parents=True)
    descriptions = {name.upper(): ticker for ticker, name in NAMES.items()}
    found = []
    for chunk in (1, 2, 3):
        name = f'CIK0001174610-submissions-{chunk:03}.json'; path = cache/name
        if not path.exists():
            path.write_bytes(fetch('https://data.sec.gov/submissions/'+name))
        d = json.loads(path.read_text())
        for i, form in enumerate(d['form']):
            day, desc = d['filingDate'][i], d['primaryDocDescription'][i].upper().removeprefix('PROSHARES ')
            if desc == 'ULTRASHORT S&P50':  # EDGAR short description truncation
                desc += '0'
            if form == '497K' and '2019' <= day[:4] <= '2025' and day[5:7] == '09' and desc in descriptions:
                acc = d['accessionNumber'][i]; doc = d['primaryDocument'][i]
                found.append((day, descriptions[desc], f'https://www.sec.gov/Archives/edgar/data/1174610/{acc.replace("-", "")}/{doc}'))
    leverage = {ticker:l for ticker, _, l in SERIES.values()}; rows = []
    for day, ticker, url in sorted(found):
        path = cache/url.rsplit('/', 1)[1]
        if not path.exists():
            path.write_bytes(fetch(url, limit=2_000_000))
        raw = path.read_bytes()
        try:
            markup = raw.decode('utf-8')
        except UnicodeDecodeError:
            markup = raw.decode('cp1252')
        text = ' '.join(html.unescape(re.sub('<[^>]+>', ' ', markup)).split()).replace('−', '-')
        candidates = [m[0] for m in re.finditer(r'seeks daily investment results[^.]{0,420}\.', text, re.I)]
        def matches(s):
            compact = s.replace(' ', '').lower()
            return ('s&p500' in compact and f'({leverage[ticker]}x)' in compact and 'index' in compact)
        good = [s for s in candidates if matches(s)]
        if not good:
            raise ValueError((day, ticker, candidates[:2]))
        assert ticker in text and NAMES[ticker].upper() in text.upper()
        rows.append(dict(ticker=ticker, leverage=leverage[ticker], filing_date=day, objective_excerpt=good[0],
                         source_ref=url, source_sha256=sha256(raw).hexdigest()))
    assert len(rows) == 35 and len({(r['ticker'],r['filing_date'][:4]) for r in rows}) == 35
    return rows


if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--cache', type=Path); args=ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        rows = collect(args.cache or Path(tmp))
    verify_csv_or_create(ROOT/'objectives.csv', rows)
    print('Verified 35 annual summary prospectus objectives (2019–2025).')
