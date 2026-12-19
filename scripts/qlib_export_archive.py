"""Extract an existing sealed OANDA snapshot from the legacy archive, read-only."""
import argparse
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from ctb.backtest.journal import _dataset
from ctb.qlib_backtest.dataset import SOURCE, SYMBOL, load, write_snapshot


def _checkpointed_row(archive: Path, preview_id: str):
    wal = archive.with_name(archive.name + '-wal')

    def generation():
        stat = archive.stat()
        try:
            if wal.stat().st_size:
                raise ValueError('Archive has uncheckpointed WAL pages; use a separate sealed copy')
        except FileNotFoundError:
            pass
        return stat.st_ino, stat.st_size, stat.st_mtime_ns

    before = generation()
    with TemporaryDirectory(prefix='qlib-archive-') as temp:
        copy = Path(temp) / 'archive.sqlite3'
        shutil.copyfile(archive, copy)
        if generation() != before:
            raise ValueError('Archive changed during the read-only copy')
        with closing(sqlite3.connect(copy.as_uri() + '?mode=ro&immutable=1', uri=True)) as db:
            return db.execute('SELECT data FROM previews WHERE id=?', (preview_id,)).fetchone()


def export(archive: Path, preview_id: str, output: Path) -> None:
    archive = archive.resolve(strict=True)
    if not archive.name.endswith('.backtests.sqlite3') or output.resolve() == archive:
        raise ValueError('A backtest archive and a separate output path are required')
    if output.exists():
        raise ValueError('Refusing to overwrite an existing snapshot')
    row = _checkpointed_row(archive, preview_id)
    if not row:
        raise ValueError('Preview not found in backtest archive')
    data = _dataset(row[0])
    if (data.broker, data.request.symbol, data.request.timeframe) != (SOURCE, SYMBOL, '15'):
        raise ValueError('Preview must be an OANDA EURUSD.pro M15 snapshot')
    if data.sealed().digest != data.digest:
        raise ValueError('Archive digest does not reproduce')
    if not data.market_id or not data.market_id.startswith('mt5:'):
        raise ValueError('Archive is not bound to a verified MT5 market')
    bars = []
    for bar in data.bars['15']:
        if bar.start_ms % 1000 or bar.end_ms - bar.start_ms != 900_000:
            raise ValueError('Invalid archive candle clock')
        bars.append([bar.start_ms // 1000, bar.open, bar.high, bar.low, bar.close, bar.tick_volume])
    candidate = output.with_name(output.name + '.candidate.json')
    if candidate.exists():
        raise ValueError('An earlier candidate still exists')
    write_snapshot(candidate, bars, archive_digest=data.digest)
    snapshot = load(candidate)
    candidate.rename(output)
    print(f'{len(snapshot.bars)} bougies · {snapshot.start} → {snapshot.end} UTC · {snapshot.digest}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('preview_id')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    export(args.archive, args.preview_id, args.output)
