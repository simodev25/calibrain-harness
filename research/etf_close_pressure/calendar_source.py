"""Print study calendar; pinned exchange_calendars 4.11.2, no market returns."""
import csv,sys
import exchange_calendars as xc

if xc.__version__ != '4.11.2': raise ValueError('Calendar release must be 4.11.2')
c=xc.get_calendar('XNYS').schedule.loc['2019-11-01':'2025-12-31']
assert '2025-01-09' not in c.index and c.loc['2025-07-03','close'].tz_convert('America/New_York').hour == 13
w=csv.writer(sys.stdout,lineterminator='\n');w.writerow(['date','full'])
for i,closing in c['close'].items(): w.writerow([i.date(),int(closing.tz_convert('America/New_York').hour==16)])
