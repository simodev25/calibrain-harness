"""Discover accessions, not publication dates, from SEC's quarterly ZIPs. Python 3.11+, curl."""
import csv
import io
import os
import struct
import subprocess
import time
import zlib
from datetime import datetime
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARCHIVE = 'https://www.sec.gov/files/dera/data/form-n-port-data-sets/'
SERIES = {'S000024919': ('UPRO', 'C000074109', 3), 'S000006821': ('SSO', 'C000018459', 2),
          'S000006828': ('SH', 'C000018466', -1), 'S000006832': ('SDS', 'C000018470', -2),
          'S000024911': ('SPXU', 'C000074101', -3)}


def curl_args(limit):
    agent = os.environ.get('SEC_USER_AGENT', '')
    if '@' not in agent:
        raise ValueError('Set SEC_USER_AGENT to your project/organization and a real monitored contact email.')
    time.sleep(0.35)
    return ['curl', '--silent', '--show-error', '--fail', '--max-time', '60', '--user-agent', agent,
            '--max-filesize', str(limit)]


def fetch(url, *, byte_range=None, limit=10_000_000):
    args = curl_args(limit)
    if byte_range:
        args += ['--range', byte_range]
    else:
        args += ['--compressed']
    return subprocess.check_output([*args, url])  # Stop on any HTTP/access error.


def fetch_asset_prefix(url):
    # SEC Archives can ignore Range. Bound the decoded stream instead; macOS
    # curl can report the deliberately closed output pipe as either 23 or 56.
    marker = b'</netAssets>'
    with subprocess.Popen([*curl_args(12_000_000), '--compressed', url], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE) as p:
        chunk = p.stdout.read(16_384)
        p.stdout.close()
        error = p.stderr.read().decode(errors='replace'); rc = p.wait()
        intentional_close = rc == 23 or (rc == 56 and 'writing' in error.lower())
        if marker not in chunk or not (rc == 0 or intentional_close):
            raise ValueError(f'{url}: missing original prefix or HTTP failure ({rc}): {error}')
        return chunk[:chunk.index(marker)+len(marker)]


def quarterly(quarter):
    url = ARCHIVE + quarter + '_nport.zip'
    tail = fetch(url, byte_range='-8192', limit=8192)
    entries = {}
    i = tail.index(b'PK\x01\x02')
    while tail[i:i+4] == b'PK\x01\x02':
        f = struct.unpack_from('<4s6H3I5H2I', tail, i)
        name = tail[i+46:i+46+f[10]].decode()
        entries[name] = (f[-1], f[8], f[7])  # local offset, compressed length, CRC32
        i += 46 + sum(f[10:13])
    names = ['SUBMISSION.tsv', 'REGISTRANT.tsv', 'FUND_REPORTED_INFO.tsv']
    start = entries[names[0]][0]
    end = min(off for off, _, _ in entries.values() if off > entries[names[-1]][0])
    data = fetch(url, byte_range=f'{start}-{end-1}', limit=min(end-start, 8_000_000))
    assert len(data) == end-start
    hashes = []

    def table(name):
        off, size, crc = entries[name]
        i = off - start
        f = struct.unpack_from('<I5H3I2H', data, i)
        assert f[0] == 0x04034b50 and f[3] == 8
        pos = i + 30 + sum(f[-2:])
        raw = zlib.decompress(data[pos:pos+size], -15)
        assert zlib.crc32(raw) == crc
        hashes.append(dict(quarter=quarter, member=name, uncompressed_sha256=sha256(raw).hexdigest()))
        return csv.DictReader(io.StringIO(raw.decode('utf-8-sig')), delimiter='\t')

    sub = {r['ACCESSION_NUMBER']: r for r in table(names[0])}
    reg = {r['ACCESSION_NUMBER'] for r in table(names[1]) if int(r['CIK']) == 1174610}
    matches = []
    for r in table(names[2]):
        acc, sid = r['ACCESSION_NUMBER'], r['SERIES_ID']
        if sid not in SERIES:
            continue
        assert acc in reg
        s = sub[acc]
        date = lambda field: datetime.strptime(s[field], '%d-%b-%Y').date().isoformat()
        matches.append(dict(quarter=quarter, accession=acc, series_id=sid, form=s['SUB_TYPE'],
                            filing_date=date('FILING_DATE'), asof=date('REPORT_DATE'),
                            dataset_net_assets=r['NET_ASSETS']))
    return matches, hashes


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, rows[0].keys(), lineterminator='\n'); w.writeheader(); w.writerows(rows)


def verify_csv_or_create(path, rows):
    if path.exists():
        with path.open() as f:
            if list(csv.DictReader(f)) != [{k:str(v) for k,v in r.items()} for r in rows]:
                raise ValueError(f'Redownloading produced different contents for {path.name}; frozen file retained')
    else:
        write_csv(path, rows)


if __name__ == '__main__':
    rows, hashes = [], []
    for y in range(2019, 2027):
        for q in range(1, 5):
            tag = f'{y}q{q}'
            if '2019q4' <= tag <= '2026q1':
                m, h = quarterly(tag); rows.extend(m); hashes.extend(h)
                print(tag, [(r['asof'], SERIES[r['series_id']][0], r['form']) for r in m], flush=True)
    verify_csv_or_create(ROOT/'accessions.csv', sorted(rows, key=lambda r: r['accession']))
    verify_csv_or_create(ROOT/'dataset_hashes.csv', hashes)
