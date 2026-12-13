"""Freeze independent entries and per-close causal shocks; never opens any quotes."""
from datetime import datetime, timezone
import gzip
import json
from math import hypot, isclose, log, sqrt
from statistics import mean

from common import DAY, END, HERE, PROTOCOL, Q, START, SYMBOL, pin, read, save, sha
from reference import returns


def create():
    pin()
    path = HERE / 'bars.json.gz'
    source = read(HERE / 'native-bars.json')
    assert source['protocol'] == PROTOCOL and source['bars_sha256'] == sha(path)
    obj = json.loads(gzip.decompress(path.read_bytes()))
    assert (obj['basis'], obj['symbol']) == ('Last', SYMBOL)
    book = dict(obj['closes'])
    assert len(book) == len(obj['closes'])
    rows, skipped = [], []
    for d in range(START, END, DAY):
        if datetime.fromtimestamp(d/1000, timezone.utc).weekday() >= 5:
            continue
        t = d + 56*Q
        rr = returns(book, t, 16)
        if rr is None or book[t] == book[t-4*Q]:
            skipped.append(dict(t=t, reason='missing_bars' if rr is None else 'flat_hour'))
            continue
        s = 1 if book[t] > book[t-4*Q] else -1
        sl = round(max(10, min(300, 40_000 * sqrt(mean(v*v for v in rr)))), 1)
        entry = t+500
        end = entry+16*Q
        shocks = {}
        for at in range(t+Q,end,Q):
            changes = returns(book, at, 17)
            if changes is not None:
                sigma = sqrt(mean(v*v for v in changes[:-1]))
                if sigma:
                    shocks[str(at)] = -s * changes[-1] / sigma
        rows.append(dict(symbol=SYMBOL, t=t, entry=entry, end=end, side='long' if s==1 else 'short',
                         sl=sl, tp=1.5*sl, slip=2, stop_slip=5, time_slip=2, fee=0, shock=shocks))

    # Reconstruct from separately indexed causal UTC bar slices; no shock may affect entry.
    by_t = {r['t']:r for r in rows}
    expected = set()
    for week in range(16):
        for wd in range(5):
            t = START+(7*week+wd)*DAY+14*3_600_000
            h = [book.get(t-i*Q) for i in range(17)]
            if None in h or h[0]==h[4]:continue
            expected.add(t)
            r = by_t[t]
            s = 1 if h[0]>h[4] else -1
            assert r['side']==('long' if s==1 else 'short')
            assert r['sl']==round(min(300,max(10,10_000*hypot(*(log(b/a) for a,b in zip(h[1:],h))))),1)
            assert r['tp']==1.5*r['sl'] and (r['entry'],r['end'])==(t+500,t+500+14_400_000)
            for at in range(t+Q,t+17*Q,Q):
                k = str(at)
                h = [book.get(at-i*Q) for i in range(18)]
                sigma = None if None in h else hypot(*(log(b/a) for a,b in zip(h[2:],h[1:])))/4
                if not sigma:
                    assert k not in r['shock']
                else:
                    assert isclose(r['shock'][k],-s*log(h[0]/h[1])/sigma,abs_tol=1e-12)
    assert expected == set(by_t) and len(rows)+len(skipped)==80
    save(HERE / 'panel.json', dict(protocol=PROTOCOL, bars_sha256=sha(path), rows=rows, skipped=skipped))
    save(HERE / 'panel-lock.json', dict(protocol=PROTOCOL, panel_sha256=sha(HERE / 'panel.json'),
                                       rows=len(rows), no_entry=skipped))
    print('Frozen:',len(rows),'entries;',len(skipped),'skipped;',sha(HERE / 'panel.json'))


if __name__ == '__main__':create()
