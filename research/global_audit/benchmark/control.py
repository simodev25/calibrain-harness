"""Independent BI5-vs-tick comparison; provenance of the reused MT5 panel; no trading score."""
import lzma
import numpy as np
import pandas as pd
from acquire import RAW, ROOT, RECORD, sha
from market import load
from run import write


def main():
    books, _ = load()
    rows, checks = [], []
    for f in sorted(RAW.rglob('*.bi5')):
        rel = f.relative_to(RAW); p,y,m,filename=rel.parts
        start = pd.Timestamp(int(y), int(m)+1, 1, tz='UTC')
        blob = f.read_bytes()
        ary = np.asarray(list(RECORD.iter_unpack(lzma.decompress(blob))))
        rows.append(dict(file=str(rel),url='http://datafeed.dukascopy.com/datafeed/'+str(rel),
                         sha256=sha(blob),bytes=len(blob),records=len(ary)))
        if start < pd.Timestamp('2020-04-01',tz='UTC'):
            continue
        active = ary[ary[:,5]>0]
        bars = books[p].reindex(start + pd.to_timedelta(active[:,0],unit='s'))
        side = filename[0]
        for col, ix in [('o',1),('c',2)]:
            dx = np.abs(bars[col+side].to_numpy()-active[:,ix]/1e5)*1e4
            ok = np.isfinite(dx)
            checks.append(dict(pair=p,year=int(y),month=int(m)+1,side=side,field=col,
                               direct_active=len(active),both=ok.sum(),match_point=(dx[ok]<.100001).sum(),
                               exact=(dx[ok]<1e-6).sum(),mean_abs_pips=dx[ok].mean(),
                               p99_abs_pips=np.quantile(dx[ok],.99),max_abs_pips=dx[ok].max()))
    write(pd.DataFrame(rows),'direct_archive_manifest.csv')
    write(pd.DataFrame(checks),'direct_vs_mirror.csv')
    # Optional local provenance check. Frozen hashes below allow public-only reproduction.
    source=ROOT.parents[2]/'data/analyses/2026-12-06-forex-flytrader-recompense'
    for name, digest in {'panel.json':'b9c59cad727bbd9f2e76811def2f0e178ba3a7392c93f8dd932409572e8c4def',
                         'bars.json.gz':'265057e93020f4e8cd5ad3fd5801cd4b372283b0dee91b3f240e07b196a00d89',
                         'quotes.jsonl.gz':'a48dec5f2aaca59fce57e9465511e0ff81cd5e5fe1363534ca8b96ad3c645378'}.items():
        f=source/name
        if f.is_file() and sha(f.read_bytes())!=digest:
            print('Local context archive changed (not used in benchmark):',f)
    print(f'{len(rows)} direct files; {len(checks)} overlapping field/month comparisons')


if __name__=='__main__':
    main()
