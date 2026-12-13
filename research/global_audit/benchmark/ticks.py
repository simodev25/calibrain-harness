"""Pin and reduce public monthly ticks to lossless-for-this-protocol H1 snapshots."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import io
import json
import subprocess
import time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from acquire import ROOT, PAIRS, sha, pin

DATASET = 'expected-value/dukascopy-ticks'
REV = '2c91278a85c3479b0c3453eb8f3f3402f3b2ecf3'
AMENDMENT = '585682623c76f1bf410f02ab2336c0f420a78f4936914e4fa3819f042be9ee96'
SOURCE = ROOT/'tick_manifest.csv'
SNAP = ROOT/'quotes'
MONTHS = pd.date_range('2020-04-01','2026-01-01', inclusive='left', freq='MS')


def frozen():
    pin()
    if sha((ROOT/'SOURCE_AMENDMENT_2026-12-06.md').read_bytes()) != AMENDMENT:
        raise ValueError('Amendment hash mismatch')


def fetch(url):
    for attempt in range(4):
        try:
            # Restart with an empty buffer, so a partial response cannot contaminate a retry.
            return subprocess.check_output(['curl','-fsSL','--connect-timeout','20','--max-time','180',url])
        except subprocess.CalledProcessError:
            if attempt == 3:
                raise
            time.sleep(5*(attempt+1))


def sources():
    for pair in PAIRS:
        folder = pair[:3].lower()+'_'+pair[3:].lower()
        url = f'https://huggingface.co/api/datasets/{DATASET}/tree/{REV}/{folder}'
        paths = {x['path']:x for x in json.loads(fetch(url))}
        for start in MONTHS:
            month = start.strftime('%Y_%m')
            path = f'{folder}/{month}.parquet'
            obj = paths[path]
            yield dict(pair=pair,month=month,url=f'https://huggingface.co/datasets/{DATASET}/resolve/{REV}/{path}',
                       sha256=obj['lfs']['oid'], bytes=obj['size'], local=f'quotes/{pair}/{month}.csv.gz')


def reduce(row):
    path = ROOT/row['local']
    sidecar = path.with_suffix('.meta.json')
    if path.exists() and sidecar.exists():
        cached = json.loads(sidecar.read_text())
        if cached['sha256']==row['sha256'] and sha(path.read_bytes())==cached['snapshot_sha256']:
            return cached
        raise ValueError(f'Changed cache: {path}')
    raw = fetch(row['url'])
    if len(raw)!=row['bytes'] or sha(raw)!=row['sha256']:
        raise ValueError(row['url'])
    tb = pq.read_table(io.BytesIO(raw), columns=['timestamp','bid','ask'],use_threads=False)
    del raw
    x = tb.to_pandas().reset_index()
    times = pd.DatetimeIndex(x.timestamp).tz_localize('UTC') if x.timestamp.dt.tz is None else pd.DatetimeIndex(x.timestamp).tz_convert('UTC')
    t = times.as_unit('us').asi8
    m = pd.Timestamp(row['month'].replace('_','-')+'-01',tz='UTC')
    lo, hi = (a.value//1000 for a in (m,m+pd.offsets.MonthBegin(1)))
    valid_t = (t>=lo)&(t<hi)
    valid_q = (x.ask>=x.bid)&(x.bid>0)&np.isfinite(x.bid)&np.isfinite(x.ask)
    good = np.asarray(valid_t & valid_q)
    ts = t[good]; ask=x.ask.to_numpy()[good]; bid=x.bid.to_numpy()[good]
    reversals = np.count_nonzero(np.diff(ts)<0)
    if reversals:
        order = np.argsort(ts,kind='stable'); ts,ask,bid=(z[order] for z in (ts,ask,bid))
    if not len(ts):
        raise ValueError(f'Empty month {path}')
    hour = ts//3_600_000_000
    ix = np.r_[0,1+np.flatnonzero(np.diff(hour))]; last=np.r_[ix[1:]-1,len(ts)-1]
    # Preserve quote values at source precision (17 significant figures).
    out = pd.DataFrame(dict(hour_epoch=hour[ix],first_us=ts[ix],last_us=ts[last],n_ticks=last-ix+1,
                            oB=bid[ix],cB=bid[last],lB=np.minimum.reduceat(bid,ix),hB=np.maximum.reduceat(bid,ix),
                            oA=ask[ix],cA=ask[last],lA=np.minimum.reduceat(ask,ix),hA=np.maximum.reduceat(ask,ix)))
    blob = gzip.compress(out.to_csv(index=False,float_format='%.17g',lineterminator='\n').encode(),mtime=0)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(blob)
    result = dict(**row, rows=len(t), invalid_quote=int((~valid_q).sum()), out_of_month=int((~valid_t).sum()),
                  reversals=int(reversals), valid_ticks=len(ts), hours=len(out),snapshot_sha256=sha(blob))
    sidecar.write_text(json.dumps(result, indent=2)+'\n')
    return result


def verify_snapshots():
    frozen()
    rows = pd.read_csv(SOURCE).to_dict('records')
    expected = [(p,m.strftime('%Y_%m')) for p in PAIRS for m in MONTHS]
    if [(r['pair'],r['month']) for r in rows]!=expected:
        raise ValueError('Manifest coverage is incomplete')
    for r in rows:
        if sha((ROOT/r['local']).read_bytes())!=r['snapshot_sha256']:
            raise ValueError(r['local'])
    return rows


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--fetch',action='store_true')
    ap.add_argument('--workers',type=int,default=4); args=ap.parse_args(); frozen()
    if args.fetch:
        with ThreadPoolExecutor(args.workers) as pool:
            result = list(pool.map(reduce,list(sources())))
        frame = pd.DataFrame(result).to_csv(index=False,lineterminator='\n')
        if SOURCE.exists() and SOURCE.read_text()!=frame:
            raise ValueError('Manifest differs from previously pinned copy')
        SOURCE.write_text(frame)
    rows = verify_snapshots(); print(f'{len(rows)} months, {sum(r["valid_ticks"] for r in rows):,} actual quotes')
