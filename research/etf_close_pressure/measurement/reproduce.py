"""Ex-post AUM measurement only. Python standard library. Default: offline audit."""
import argparse
import csv
import io
from datetime import date, datetime
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path
from statistics import median, quantiles
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
FILE = HERE / 'issuer_backfile.csv'
OUTPUT_HASH = '25928aa145af2e6f197bda1148971a28b6a3dee60b16a88c50a979eb3e38a419'
SOURCE_HASH = {
    'SDS': '06c608b84e2f0ca2fa9fd8d61905fa79033a5c643ccef6e9a301ffc99f997004',
    'SH': 'b0b3de50389b5dadcd1e0e5b2e6fde724deb21303068656fae703fe4273ff1c9',
    'SPXU': 'f863d4ed6d5a09163f3af45a9983daef16db922a8c5b53e3c6c7b8719fb5742f',
    'SSO': '876eb74c262493e82be7938a2ac9f2d875b7d4080a9e8ef925985dc215b4221c',
    'UPRO': '0ed8b32c3ba1a44d4f618ec037ea260923a41e2b56bf689aa54d606ef870093c',
}
WEIGHT = {'SDS': 6, 'SH': 2, 'SPXU': 12, 'SSO': 2, 'UPRO': 6}  # L × (L − 1)


def rebuild():
    rows = []
    for ticker, original_hash in SOURCE_HASH.items():
        url = f'https://accounts.profunds.com/etfdata/ByFund/{ticker}-historical_nav.csv'
        with urlopen(url, timeout=30) as response:
            data = response.read()
        digest = sha256(data).hexdigest()
        print(ticker, digest, 'frozen source' if digest == original_hash else 'live source has changed')
        for r in csv.DictReader(io.StringIO(data.decode('utf-8-sig'))):
            day = datetime.strptime(r['Date'], '%m/%d/%Y').date()
            if not 2019 <= day.year <= 2025:
                continue
            a, nav, thousands = map(D, (r['Assets Under Management'], r['NAV'], r['Shares Outstanding (000)']))
            assert ticker == r['Ticker'] and min(a, nav, thousands) > 0
            assert abs(a - 1000 * thousands * nav) <= 5 * nav  # shares rounded to 0.01 thousand
            rows.append((day.isoformat(), ticker, r['Assets Under Management']))
    body = ('day,ticker,assets_usd\n' + ''.join(','.join(row) + '\n' for row in sorted(rows))).encode()
    if sha256(body).hexdigest() != OUTPUT_HASH:
        raise ValueError('Historical extract changed; frozen file has not been replaced')
    FILE.write_bytes(body)


def diagnostic():
    # Keep study gates and issuer valuation dates distinct. No prices or trade ledger needed.
    assert sha256(FILE.read_bytes()).hexdigest() == OUTPUT_HASH
    by_day = {}
    with FILE.open() as f:
        for r in csv.DictReader(f):
            a = by_day.setdefault(r['day'], {})
            assert r['ticker'] not in a
            a[r['ticker']] = D(r['assets_usd'])
    assert len(by_day) == 1760 and all(a.keys() == WEIGHT.keys() for a in by_day.values())
    funds = HERE.parent / 'funds/fund_assets.csv'
    assert sha256(funds.read_bytes()).hexdigest() == '33175b4cda580be0e9b203f9997d5e7e81eb1a952b0ad8255db00257df141c39'
    with funds.open() as f:
        reports = list(csv.DictReader(f))
    with (HERE.parent / 'quotes/sessions.csv').open() as f:
        sessions = list(csv.DictReader(f))
    error = []
    for row in sessions:
        t, prev = row['date'], row['prior_session_date']
        k_sec = D(0)
        for ticker, w in WEIGHT.items():
            latest = max((r for r in reports if r['ticker'] == ticker and r['public_date'] <= t),
                         key=lambda r: (r['asof'], r['public_date']))
            assert 0 < (date.fromisoformat(t) - date.fromisoformat(latest['asof'])).days <= 180
            k_sec += w * D(latest['assets_usd'])
        k_prior = sum(w * by_day[prev][ticker] for ticker, w in WEIGHT.items())
        error.append(100 * (k_sec / k_prior - 1))
    ae = list(map(abs, error))
    print(f'{len(error)} full sessions; signed median {median(error):.1f}%; '
          f'median absolute {median(ae):.1f}%; p90 absolute {quantiles(ae, n=10, method="inclusive")[8]:.1f}%')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true', help='redownload all five CSVs and verify the frozen slice')
    if parser.parse_args().fetch:
        rebuild()
    diagnostic()
