"""Contemporaneous August 2019 consolidated schedule to seed the first 2020 sessions."""
import html
import json
import re
from datetime import datetime
from hashlib import sha256
from zoneinfo import ZoneInfo

from discover import ROOT, SERIES, fetch

ACC = '0001752724-19-152350'
DOC = 'PS_Geared_NPORTEX_83119_48.htm'
URL = f'https://www.sec.gov/Archives/edgar/data/1174610/{ACC.replace("-", "")}/{DOC}'
IDX = 'https://www.sec.gov/Archives/edgar/daily-index/2019/QTR4/master.20191028.idx'
SUB = 'CIK0001174610-submissions-003.json'
FILE = ROOT/'seed_evidence.json'
NAMES = {'UPRO': 'UltraPro S&P500', 'SSO': 'Ultra S&P500', 'SH': 'Short S&P500',
         'SDS': 'UltraShort S&P500', 'SPXU': 'UltraPro Short S&P500'}


def text(b):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', b)).split())


def collect(cache):
    def cached(name, url, limit):
        path = cache/name
        if not path.exists():
            path.write_bytes(fetch(url, limit=limit))
        return path.read_bytes()

    raw = cached('201908.htm', URL, 25_000_000)
    idx = cached('2019-10-28.idx', IDX, 8_000_000)
    sub = json.loads(cached(SUB, 'https://data.sec.gov/submissions/'+SUB, 5_000_000))
    i = sub['accessionNumber'].index(ACC)
    fields = ['accessionNumber', 'form', 'filingDate', 'reportDate', 'acceptanceDateTime', 'primaryDocument']
    row = next(s for s in idx.splitlines() if s.endswith((ACC+'.txt').encode()))
    evidence = dict(document_url=URL, document_sha256=sha256(raw).hexdigest(), submission={k:sub[k][i] for k in fields},
                    index_url=IDX, index_sha256=sha256(idx).hexdigest(), index_header=idx.splitlines()[:2][0].decode(),
                    index_date=idx.splitlines()[1].decode(), index_row=row.decode(), funds={})
    # Latin-1 is reversible for byte offsets; each retained HTML fragment is ASCII.
    s = raw.decode('latin1')
    for ticker, name in NAMES.items():
        marker = '>'+html.escape(name)+'</font>'
        starts = [m.start() for m in re.finditer(re.escape(marker), s)
                  if 'Schedule of Portfolio Investments' in s[m.end():m.end()+270]]
        if len(starts) != 1:
            raise ValueError((ticker, starts))
        start = s.rindex('<p ', 0, starts[0]); stop = s.index('<table ', start)
        next_section = s.index('>Schedule of Portfolio Investments<', stop)
        table = [(m.group(), m.start()+stop) for m in re.finditer(r'<tr\b[^>]*>.*?</tr>', s[stop:next_section], re.S)
                 if re.fullmatch(r'Net Assets - 100\.0% [\d,]+', text(m.group()))]
        if len(table) != 1:
            raise ValueError((ticker, len(table)))
        row_html, offset = table[0]
        evidence['funds'][ticker] = dict(header_offset=start, header=s[start:stop], row_offset=offset, row=row_html)
    return evidence


def rows(e):
    sub = e['submission']; day = '2019-10-28'
    assert (sub['accessionNumber'], sub['primaryDocument'], sub['form'], sub['filingDate'], sub['reportDate']) == (
        ACC, DOC, 'NPORT-EX', day, '2019-08-31')
    assert 'Daily Index of EDGAR Dissemination Feed' in e['index_header'] and 'Oct 28, 2019' in e['index_date']
    assert e['index_row'] == f'1174610|PROSHARES TRUST|NPORT-EX|20191028|edgar/data/1174610/{ACC}.txt'
    accepted = datetime.fromisoformat(sub['acceptanceDateTime']).astimezone(ZoneInfo('America/New_York'))
    for sid, (ticker, klass, leverage) in SERIES.items():
        item = e['funds'][ticker]
        assert text(item['header']) == NAMES[ticker]+' ® Schedule of Portfolio Investments August 31, 2019 (Unaudited)'
        net = re.fullmatch(r'Net Assets - 100\.0% ([\d,]+)', text(item['row'])).group(1).replace(',', '')
        yield dict(ticker=ticker, asof=sub['reportDate'], public_date='2019-10-31', assets_usd=net,
                   source_ref=URL, filing_date=day, accepted_ny=accepted.isoformat(), dissemination_date=day,
                   leverage=leverage, series_id=sid, class_id=klass, series_name='ProShares '+NAMES[ticker],
                   accession=ACC, daily_index_url=IDX, form=sub['form'])
