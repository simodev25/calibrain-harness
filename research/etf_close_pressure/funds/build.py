"""Freeze original EDGAR asset prefixes + daily dissemination evidence; replay them offline."""
import argparse
import calendar
import csv
import gzip
import html
import json
import re
import tempfile
from datetime import date, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from zoneinfo import ZoneInfo

from discover import ROOT, SERIES, fetch, fetch_asset_prefix, write_csv
import seed

RAW = ROOT / 'edgar_prefixes.jsonl.gz'
CSV = ROOT / 'fund_assets.csv'
ARC = 'https://www.sec.gov/Archives/edgar/'


def source(acc):
    return f'{ARC}data/1174610/{acc.replace("-", "")}/{acc}.txt'


def index_url(d):
    return f'{ARC}daily-index/{d.year}/QTR{(d.month-1)//3+1}/master.{d:%Y%m%d}.idx'


def require(test, detail):
    if not test:
        raise ValueError(detail)


def acquire(discovery, cache):
    cache.mkdir(exist_ok=True, parents=True)
    indexes, records = {}, []
    for r in sorted(discovery, key=lambda r: (r['filing_date'], r['accession'])):
        if r['form'] != 'NPORT-P' or not ('2019-08-01' <= r['asof'] <= '2025-12-31'):
            continue
        acc = r['accession']; day = date.fromisoformat(r['filing_date'])
        # EDGAR's .txt endpoint can ignore Range. Request HTTP compression and only
        # retain the exact initial bytes through B.1.c, never the holdings / exhibits.
        later = r['asof'] >= '2024-05-01'
        url = source(acc); folder = url.rsplit('/', 1)[0]
        p = cache / (acc + ('.xml-prefix' if later else '.prefix')); idx = cache / f'{day}.idx'
        header_fields = {}
        if later:
            # Retrieve the same filing as its separate components; avoids large
            # complete-submission exhibits and an intermittently unavailable .txt.
            url = folder+'/primary_doc.xml'; header_url = f'{folder}/{acc}-index-headers.html'
            hp = cache/(acc+'.sgml-header')
            if not hp.exists():
                hdr = fetch(header_url, limit=100_000)
                hp.write_bytes(re.search(rb'<SEC-HEADER>.*?</SEC-HEADER>', hdr, re.S)[0])
            hdr = hp.read_bytes()
            header_fields = dict(header=hdr.decode(), header_url=header_url, header_sha256=sha256(hdr).hexdigest())
        if not p.exists():
            p.write_bytes(fetch_asset_prefix(url))
        if day not in indexes:
            if not idx.exists():
                idx.write_bytes(fetch(index_url(day), limit=8_000_000))
            data = idx.read_bytes()
            dayline = re.search(rb'(?m)^Last Data Received:[^\r\n]+', data)[0].decode()
            require(datetime.strptime(dayline.split(':', 1)[1].strip(), '%b %d, %Y').date() == day, dayline)
            require(b'Daily Index of EDGAR Dissemination Feed' in data[:512], day)
            indexes[day] = (data, sha256(data).hexdigest(), dayline)
        data, digest, dayline = indexes[day]
        lines = [line for line in data.splitlines() if line.endswith((acc+'.txt').encode())]
        require(len(lines) == 1, f'{acc}: missing or repeated on {index_url(day)}')
        prefix = p.read_bytes()
        records.append(dict(accession=acc, prefix=prefix.decode('utf8'), prefix_sha256=sha256(prefix).hexdigest(),
                            index_url=index_url(day), index_sha256=digest, index_day_line=dayline,
                            index_row=lines[0].decode('ascii'), source_ref=url, **header_fields))
    return records


def extract(rec, r):
    acc, text = r['accession'], rec['prefix']
    require(sha256(text.encode()).hexdigest() == rec['prefix_sha256'], acc)
    separate = 'header' in rec
    if separate:
        require(sha256(rec['header'].encode()).hexdigest() == rec['header_sha256'], acc)
        text = rec['header']+'\n'+text

    def get(pattern):
        m = re.search(pattern, text); require(m, (acc, pattern)); return html.unescape(m[1].strip())

    def tag(name):
        return get(f'<{name}>([^<\\r\\n]+)')

    series = r['series_id']; ticker, klass, leverage = SERIES[series]
    d = date.fromisoformat(r['filing_date']); asof = date.fromisoformat(r['asof'])
    accepted = datetime.strptime(tag('ACCEPTANCE-DATETIME'), '%Y%m%d%H%M%S').replace(tzinfo=ZoneInfo('America/New_York'))
    dayline = rec['index_day_line'].split(':', 1)[1].strip()
    require(datetime.strptime(dayline, '%b %d, %Y').date() == d, acc)
    cik, _, form, filed, path = rec['index_row'].split('|')
    require((int(cik), form, filed, path) == (1174610, 'NPORT-P', d.strftime('%Y%m%d'), f'edgar/data/1174610/{acc}.txt'), acc)
    require(rec['index_url'] == index_url(d) and accepted.date() <= d, acc)
    acc_header = tag('ACCESSION-NUMBER') if separate else get(r'ACCESSION NUMBER:\s*(\S+)')
    day_header = tag('FILING-DATE') if separate else get(r'FILED AS OF DATE:\s*(\d+)')
    require(acc_header == acc and tag('submissionType') == 'NPORT-P', acc)
    require(day_header == filed and tag('regCik').lstrip('0') == '1174610', acc)
    require(tag('SERIES-ID') == tag('seriesId') == series and tag('CLASS-CONTRACT-ID') == klass, acc)
    require(tag('CLASS-CONTRACT-TICKER-SYMBOL') == ticker and tag('repPdDate') == asof.isoformat(), acc)
    require(tag('repPdEnd')[5:] == '05-31' and asof.month in (2, 5, 8, 11), acc)
    net = Decimal(tag('netAssets')); require(net > 0 and abs(net-Decimal(r['dataset_net_assets'])) <= Decimal('0.01'), acc)
    require(abs(Decimal(tag('totAssets')) - Decimal(tag('totLiabs')) - net) <= Decimal('0.01'), acc)
    end = asof.replace(day=calendar.monthrange(asof.year, asof.month)[1])
    public = max(d, end + timedelta(days=60)) + timedelta(days=1)
    return dict(ticker=ticker, asof=asof.isoformat(), public_date=public.isoformat(), assets_usd=format(net, 'f'),
                source_ref=rec['source_ref'], filing_date=d.isoformat(), accepted_ny=accepted.isoformat(),
                dissemination_date=d.isoformat(), leverage=leverage, series_id=series, class_id=klass,
                series_name=tag('seriesName'), accession=acc, daily_index_url=rec['index_url'], form=form)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--download', action='store_true', help='re-download and check against frozen evidence')
    ap.add_argument('--cache', type=Path, help='optional private download cache for resumption')
    ap.add_argument('--init', action='store_true', help='initialize missing frozen evidence and CSV')
    args = ap.parse_args()
    with (ROOT/'accessions.csv').open() as f:
        discovery = list(csv.DictReader(f))
    if args.download:
        with tempfile.TemporaryDirectory() as tmp:
            records = acquire(discovery, args.cache or Path(tmp))
            extra = seed.collect(args.cache or Path(tmp))
            if seed.FILE.exists():
                require(json.loads(seed.FILE.read_text()) == extra, 'Seed evidence differs from frozen data')
            elif args.init:
                seed.FILE.write_text(json.dumps(extra, indent=2)+'\n')
        payload = ''.join(json.dumps(x, separators=(',', ':'))+'\n' for x in records).encode()
        if RAW.exists():
            require(gzip.decompress(RAW.read_bytes()) == payload, 'Downloaded evidence differs from frozen data')
        elif args.init:
            RAW.write_bytes(gzip.compress(payload, mtime=0))
    with gzip.open(RAW, 'rt', encoding='utf8') as f:
        records = [json.loads(line) for line in f]
    originals = {r['accession']: r for r in discovery if r['form'] == 'NPORT-P' and '2019-08-01' <= r['asof'] <= '2025-12-31'}
    require(set(originals) == {rec['accession'] for rec in records}, 'Missing or extra originals')
    rows = [extract(rec, originals[rec['accession']]) for rec in records]
    rows.extend(seed.rows(json.loads(seed.FILE.read_text())))
    rows.sort(key=lambda r: (r['asof'], r['ticker']))
    pairs = {(r['ticker'], r['asof'][:7]) for r in rows}
    expected = {(ticker, period) for ticker, _, _ in SERIES.values() for y in range(2019, 2026) for month in (2, 5, 8, 11)
                if (period := f'{y}-{month:02}') >= '2019-08'}
    require(len(rows) == len(pairs) and pairs == expected, ('Duplicate/missing fund-quarters', expected-pairs, pairs-expected))
    if args.init and not CSV.exists():
        write_csv(CSV, rows)
    with CSV.open() as f:
        require(list(csv.DictReader(f)) == [{k:str(v) for k,v in r.items()} for r in rows], 'CSV differs from originals')
    print(f'{len(rows)} verified original asset observations; {len(pairs)} unique ticker/fiscal quarters.')


if __name__ == '__main__':
    main()
