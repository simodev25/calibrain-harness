"""Freeze only regular 09:30–16:00 America/New_York sessions and their predecessors."""
import csv
from pathlib import Path

import exchange_calendars as xc


def main():
    if xc.__version__ != '4.13.4':
        raise RuntimeError('Use exchange-calendars==4.13.4')
    exchange = xc.get_calendar('XNYS', start='2019-12-27', end='2025-12-31')
    out = Path(__file__).with_name('sessions.csv')
    with out.open('x', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['date', 'prior_session_date', 'prior_session_full'])
        prior = None
        for label, row in exchange.schedule.iterrows():
            opened, closed = [row[k].tz_convert('America/New_York') for k in ['open', 'close']]
            day = str(label.date())
            full = (opened.strftime('%H:%M'), closed.strftime('%H:%M')) == ('09:30', '16:00')
            if day >= '2020-01-01' and full:
                w.writerow([day, *prior])
            prior = (day, int(full))


if __name__ == '__main__':
    main()
