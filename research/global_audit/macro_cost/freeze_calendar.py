"""Official BLS archived links + observed Eastern times; retrospective calendar, no prices."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
import json
import re
import subprocess
import sys
from urllib.parse import urlencode

from shared import HERE, PIN, UTC, anchor, digest, load, pin, save, sha, write

START,END=date(2025,1,1),date(2026,11,30)
OFFSETS=(-7,7,-14,14,-21,21,-28,28)
COUNTRIES=('US','CA','EU','DE','FR','IT','ES')
HOLIDAYS=set('''2025-01-01 2025-01-09 2025-01-20 2025-02-17 2025-04-18 2025-05-26 2025-06-19
2025-07-04 2025-09-01 2025-10-13 2025-11-11 2025-11-27 2025-11-28 2025-12-25
2026-01-01 2026-01-19 2026-02-16 2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07
2026-10-12 2026-11-11 2026-11-26 2026-11-27'''.split())


def official():
    text=(HERE/'bls-index-extract.md').read_text()
    data={}
    for period,path,stamp in re.findall(r'\[([A-Z][a-z]+ 20\d\d) Employment Situation\]\((/news.release/archives/empsit_(\d{8}).htm)\)',text):
        d=datetime.strptime(stamp,'%m%d%Y').date()
        if START<=d<=END:data[d]=dict(period=period,archive='https://www.bls.gov'+path,
              schedule=f'https://www.bls.gov/schedule/{d.year}/home.htm',eastern=anchor(d).isoformat(),utc=anchor(d).astimezone(UTC).isoformat())
    assert len(data)==22 and 'Not published because' in text
    return dict(sorted(data.items()))


def calendar_day(d):
    target=anchor(d).astimezone(UTC)
    url='https://economic-calendar.tradingview.com/events?'+urlencode({'from':str(d)+'T00:00:00.000Z',
        'to':str(d)+'T23:59:59.000Z','countries':','.join(COUNTRIES)})
    proc=subprocess.run(['curl','--fail','--silent','--show-error','--location','--retry','2','--max-time','20',
                         '-H','Origin: https://www.tradingview.com',url],capture_output=True)
    try:
        obj=json.loads(proc.stdout);assert not proc.returncode and obj['status']=='ok'
        day=[]
        for r in obj['result']:
            stamp=datetime.fromisoformat(r['date'].replace('Z','+00:00'))
            if stamp.date()==d and r['country'] in COUNTRIES:day.append((stamp,r))
        near=[{k:r.get(k) for k in ('id','date','country','title','source','importance')} for stamp,r in day
              if abs((stamp-target).total_seconds())<=15*60]
        return str(d),dict(url=url,body_sha256=digest(proc.stdout),day_count=len(day),usable=bool(day),near=near)
    except (AssertionError,KeyError,ValueError,TypeError) as e:
        return str(d),dict(url=url,usable=False,day_count=0,near=[],error=f'{proc.returncode} {type(e).__name__}')


def agriculture(r):
    return ('agriculture' in (r['source'] or '').lower() or 'USDA' in r['title'] or
            (r['source']=='Agricul Dept' and r['title']=='United States-ExportSales-Soybn Oil Exp Sls Nxt Yr Net *'))


def main():
    pin()
    if len(sys.argv)>1:
        # Optional: extract exact relevant lines from the official BLS archive rendered as Markdown.
        # Time itself is separately cross-checked against the BLS annual schedules in PROTOCOL.md.
        from pathlib import Path
        lines=Path(sys.argv[1]).read_text().splitlines()
        chosen=[s for s in lines if ('Employment Situation]' in s and re.search(r'_[01][0-9][0-3][0-9]202[56]\.htm',s)) or
                'October 2025 Employment Situation – Not published' in s]
        write('bls-index-extract.md', ('Source: https://www.bls.gov/bls/news-release/empsit.htm\n\n'+'\n'.join(chosen)+'\n').encode())
    official_days=official()
    dates=set(official_days)
    dates.update(d+timedelta(days=n) for d in official_days for n in OFFSETS if START<=d+timedelta(days=n)<=END)
    if not (HERE/'secondary-calendar.json').exists():
        with ThreadPoolExecutor(max_workers=4) as pool:obs=dict(pool.map(calendar_day,sorted(dates)))
        save('secondary-calendar.json',obs)
    obs=load('secondary-calendar.json');assert set(obs)==set(map(str,dates))
    taken=set();events=[]
    for d,data in official_days.items():
        daily=obs[str(d)]
        target=anchor(d).astimezone(UTC)
        corroborated=any(x['country']=='US' and x['title']=='Non Farm Payrolls' and
                         datetime.fromisoformat(x['date'].replace('Z','+00:00'))==target for x in daily['near'])
        tested=[];selected=None
        if corroborated:
            for n in OFFSETS:
                c=d+timedelta(days=n);cs=str(c)
                if not START<=c<=END:reason='outside_period'
                elif c in official_days:reason='employment_release'
                elif cs in HOLIDAYS:reason='holiday'
                elif c in taken:reason='already_matched'
                elif not obs[cs]['usable']:reason='calendar_unknown'
                elif any(not agriculture(r) for r in obs[cs]['near']):reason='concurrent_event'
                else:reason=None
                tested.append([cs,reason]);
                if not reason:
                    selected=c;taken.add(c);break
        events.append(dict(**data,event=str(d),holiday=str(d) in HOLIDAYS,corroborated=corroborated,
                           control=str(selected) if selected else None,control_utc=anchor(selected).astimezone(UTC).isoformat() if selected else None,
                           tested=tested))
    save('calendar.json',dict(protocol_sha256=PIN,official_index_sha256=sha('bls-index-extract.md'),
                              secondary_sha256=sha('secondary-calendar.json'),events=events))
    print(len(events),'official releases;',sum(e['corroborated'] for e in events),'corroborated;',sum(bool(e['control']) for e in events),'placebos.')
    print('Calendar lock:',sha('calendar.json'))


if __name__=='__main__':main()
