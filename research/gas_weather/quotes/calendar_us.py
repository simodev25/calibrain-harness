"""Freeze the X22 pilot US calendar dates (all calendar days, weekends included).

Two windows: 2020-12-01 .. 2021-02-28 and 2022-12-01 .. 2023-02-28.
Weekend / closed days stay in the list on purpose: the capture records them as `no_history`,
never substituting another day.
"""
import csv
from datetime import date, timedelta
from pathlib import Path

WINDOWS = [('2020-12-01', '2021-02-28'), ('2022-12-01', '2023-02-28')]


def days():
    for start, end in WINDOWS:
        d, stop = date.fromisoformat(start), date.fromisoformat(end)
        while d <= stop:
            yield str(d)
            d += timedelta(days=1)


def main():
    out = Path(__file__).with_name('dates.csv')
    with out.open('x', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['date'])
        for d in days():
            w.writerow([d])


if __name__ == '__main__':
    main()
