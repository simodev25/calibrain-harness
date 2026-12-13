# /// script
# requires-python = ">=3.11,<3.12"
# dependencies = ["numpy==2.4.6", "pandas==2.3.3", "pyarrow==22.0.0", "exchange-calendars==4.11.3", "tzdata==2026.6", "huggingface-hub==1.27.0"]
# ///
"""Rebuild the X21 SPY session inputs from two pinned, public ETF minute files."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

import exchange_calendars as xc
from huggingface_hub import hf_hub_download
import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
NY = "America/New_York"
SEED, END = "2019-11-29", "2025-12-31"  # half-day immediately before December


def fetch(source):
    path = Path(hf_hub_download(source["repo_id"], source["filename"],
                                repo_type="dataset", revision=source["revision"]))
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if path.stat().st_size != source["bytes"] or digest != source["sha256"]:
        raise ValueError(f"Wrong source bytes: {source['filename']}")
    return path


def load_minutes(path):
    bars = pd.read_parquet(path).set_index("ts").sort_index()
    assert str(bars.index.tz) == "UTC"
    bars = bars.tz_convert(NY).loc[SEED:END]
    assert bars.index.is_unique and (bars.index == bars.index.floor("min")).all()
    return bars


def validated_minutes(files, schedule):
    raw = load_minutes(files["raw_prices"])
    assert set(raw.symbol) == {"SPY"}
    sip = load_minutes(files["sip_bars"]).query('session == "rth"')
    grids = [pd.date_range(o, c, inclusive="left", freq="min").tz_convert(NY)
             for o, c in zip(schedule.open, schedule.close)]
    grid = grids[0].append(grids[1:])
    assert not len(sip.index.difference(grid)), "SIP session tags disagree with XNYS"
    # Every expected regular minute gets a slot even when no market data exist.
    frame = raw.drop(columns="symbol").reindex(grid).join(
        sip[["close", "volume", "trade_count"]].rename(columns={"close": "adj_close", "volume": "sip_volume"})
    )
    joined = frame.dropna()
    assert (joined[['low', 'open', 'high', 'close']] > 0).all().all()
    assert (joined[['open', 'close']].ge(joined.low, axis=0) &
            joined[['open', 'close']].le(joined.high, axis=0)).all().all()
    assert (joined[["volume", "sip_volume", "trade_count"]] > 0).all().all()
    assert (joined.sip_volume == np.floor(joined.sip_volume)).all()

    # QA only. These daily adjustment factors (and today's close) never enter features.
    daily = pd.read_parquet(files["daily_audit_only"], filters=[("ticker", "=", "SPY")]).set_index("date")
    daily = daily.loc[SEED:END]
    assert daily.index.as_unit('ns').equals(schedule.index) and (daily.close == daily.raw_close).all()
    factor = (daily.adj_close / daily.raw_close).reindex(joined.index.tz_localize(None).normalize()).to_numpy()
    error_bp = 10000 * abs(joined.adj_close / (factor * joined.close) - 1)
    assert error_bp.max() < 3, "Minute label or unadjusted price basis not corroborated"
    # Check actual US clock changes, not just time-zone names on metadata.
    anchors = {"2020-03-06": 14, "2020-03-09": 13, "2020-10-30": 13, "2020-11-02": 14}
    for day, utc_open_hour in anchors.items():
        obs = joined.loc[day]
        assert obs.index[0].strftime('%H:%M') == '09:30' and obs.index[-1].strftime('%H:%M') == '15:59'
        assert obs.index[0].tz_convert('UTC').hour == utc_open_hour
    audit = dict(audit_includes_seed_session=SEED, expected_minutes=len(grid),
                 raw_price_minutes=int(frame.close.notna().sum()), sip_volume_minutes=int(frame.sip_volume.notna().sum()),
                 matched_minutes=len(joined), exact_share_volume_matches=int((joined.volume == joined.sip_volume).sum()),
                 max_raw_vs_sip_deadjusted_close_error_bp=round(float(error_bp.max()), 6),
                 p99_raw_vs_sip_deadjusted_close_error_bp=round(float(error_bp.quantile(.99)), 6))
    return frame, audit


def output_rows(frame):
    rows, gaps = [], {}
    prev_date = prev_close = None
    for d, g in frame.groupby(frame.index.date, sort=True):
        day = d.isoformat()
        full = len(g) == 390
        assert full or len(g) == 210
        valid = g.close.notna() & g.sip_volume.notna() & g.sip_volume.gt(0)
        if not valid.all():
            gaps[day] = list(g.index[~valid].strftime('%H:%M'))
        before = g.iloc[:375]  # 09:30–15:44 on full sessions only
        window = g.iloc[375:]  # 15:45–15:59; never shift the window on half days
        quality = []
        price = ret = rv = dollars = shares = None
        if full:
            assert before.index[-1].strftime('%H:%M') == '15:44' and window.index[0].strftime('%H:%M') == '15:45'
            if valid.iloc[374]:
                price = before.close.iloc[-1]
                if pd.notna(prev_close):
                    ret = price / prev_close - 1
            if valid.iloc[:375].all() and pd.notna(before.open.iloc[0]):
                # 75 disjoint five-minute returns, including the first 09:30 open → 09:34 close.
                levels = np.r_[before.open.iloc[0], before.close.iloc[4::5].to_numpy()]
                rv = math.sqrt(math.fsum(np.log(levels[1:] / levels[:-1]) ** 2))
            else:
                quality.append("pre1545_gap")
            if valid.iloc[375:].all():
                shares = int(window.sip_volume.sum())
                dollars = math.fsum(window.close * window.sip_volume)
            else:
                quality.append("close_window_gap")
        else:
            quality.append("early_close")
        if day != SEED:
            if pd.isna(prev_close):
                quality.append("prev_close_missing")
            rows.append(dict(date=day, prev_close=fmt(prev_close, 6), price_1545=fmt(price, 6),
                             ret_1545=fmt(ret, 12), rv=fmt(rv, 12), close_dollar_volume=fmt(dollars, 2),
                             close_shares=shares, close_minutes=int(valid.iloc[375:].sum()),
                             rth_minutes=int(valid.sum()), scheduled_minutes=len(g), prev_date=prev_date,
                             quality=";".join(quality) or "ok"))
        # Use only the exact last scheduled bar, even when the market closed at 13:00.
        # Missing terminal bar means a missing previous close on the NEXT exchange session.
        prev_date, prev_close = day, (g.close.iloc[-1] if valid.iloc[-1] else None)
    return rows, gaps


def fmt(value, places):
    return None if pd.isna(value) else f"{value:.{places}f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='byte-compare against the checked-in outputs')
    args = parser.parse_args()
    files = {k: fetch(v) for k, v in json.loads((HERE / 'sources.json').read_text()).items()}
    schedule = xc.get_calendar('XNYS', start=SEED, end=END).schedule
    frame, audit = validated_minutes(files, schedule)
    rows, gaps = output_rows(frame)
    buf = io.StringIO(newline='')
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    data = buf.getvalue().encode()
    audit.update(first_date=rows[0]['date'], last_date=rows[-1]['date'], rows=len(rows),
                 full_sessions=sum(r['scheduled_minutes'] == 390 for r in rows),
                 complete_close_windows=sum(r['close_minutes'] == 15 for r in rows),
                 complete_rv=sum(r['rv'] is not None for r in rows), missing_minutes_et=gaps,
                 spy_csv_sha256=hashlib.sha256(data).hexdigest())
    for filename, content in [('spy.csv', data), ('validation.json', (json.dumps(audit, indent=2) + '\n').encode())]:
        target = HERE / filename
        if args.verify:
            if target.read_bytes() != content:
                raise ValueError(f'Regenerated {filename} differs')
        else:
            target.write_bytes(content)
    print(f"{audit['rows']} sessions, {audit['complete_close_windows']} closing windows, SHA-256 {audit['spy_csv_sha256']}")


if __name__ == '__main__':
    main()
