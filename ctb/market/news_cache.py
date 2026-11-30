"""Private World-Intel cache. Publication, receipt, and source freshness are distinct clocks."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime
import hashlib
import html
import json
import re
import sqlite3
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

FRESH = 900
SCHEMA = """
CREATE TABLE IF NOT EXISTS articles(id TEXT PRIMARY KEY, published REAL, first_seen REAL, title TEXT);
CREATE INDEX IF NOT EXISTS article_time ON articles(published);
CREATE TABLE IF NOT EXISTS sightings(category TEXT, id TEXT REFERENCES articles ON DELETE CASCADE,
 source TEXT, link TEXT, summary TEXT, until_ts REAL, PRIMARY KEY(category,id));
CREATE TABLE IF NOT EXISTS health(category TEXT PRIMARY KEY, state TEXT, attempted REAL, success REAL, details TEXT);
"""


def stamp(value):
    if not isinstance(value, str):
        return None
    try:
        t = datetime.fromisoformat(value.replace('Z','+00:00'))
        return t.timestamp() if t.utcoffset() is not None else None
    except (ValueError, OverflowError, OSError):
        return None


def _text(x, limit):
    return ' '.join(re.sub('<[^>]*>', ' ', html.unescape(x[:limit*8])).split())[:limit] if isinstance(x,str) else ''


def article(row, now):
    if not isinstance(row,dict):
        return None
    source, title = _text(row.get('feed_name'),80), _text(row.get('title'),400)
    pub = stamp(row.get('published'))
    if not source or not title or pub is None or not now-7*86400 <= pub <= now:
        return None
    url = row.get('link')
    if not isinstance(url,str) or len(url)>2500 or re.search(r'[\s\\\x00-\x1f]',url):
        return None
    try:
        u = urlsplit(url)
        if u.scheme not in ('http','https') or not u.hostname or u.username is not None or u.password is not None:
            return None
        query = [(k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if not k.lower().startswith('utm_')]
        link = urlunsplit((u.scheme,u.netloc.lower(),u.path,urlencode(query),''))
    except ValueError:
        return None
    ident = hashlib.sha256(f'{pub}|{title.casefold()}'.encode()).hexdigest()[:32]
    return ident, pub, title, source, link, _text(row.get('summary'),600)


def classify(payload, now):
    p = payload if isinstance(payload,dict) else {}
    failed, stale = p.get('feeds_failed'), p.get('feeds_stale')
    ok, total = p.get('feeds_ok'), p.get('feeds_attempted')
    at = stamp(p.get('timestamp'))
    if p.get('_stale') or (at is not None and now-at>FRESH) or (ok==0 and isinstance(stale,list) and stale):
        return 'stale', [], {'stale':stale if isinstance(stale,list) else []}, None
    if (not isinstance(failed,list) or not isinstance(stale,list) or
            not all(isinstance(s,str) and s.strip() for s in failed+stale)):
        return 'unavailable', [], {'reason':p.get('reason') if p.get('reason') in ('timeout','missing_tool','not_installed','connection_error') else 'invalid_response'}, None
    details = {'failed':failed[:80], 'stale':stale[:80], 'feeds_ok':ok, 'feeds_attempted':total,
               'fresh_until':at+FRESH if at is not None else None}
    if (p.get('error') or type(ok) is not int or type(total) is not int or not 0<ok<=total or at is None or at>now
            or total-ok!=len(set(stale+failed)) or not isinstance(p.get('items'),list)):
        return 'unavailable', [], details, None
    state = 'partial' if failed or stale or p.get('degraded') else 'healthy'
    bad = {name.casefold() for name in failed+stale}
    items = [a for row in p['items'][:60] if (a:=article(row,now)) and a[3].casefold() not in bad]
    return state, items, details, at


class NewsCache:
    def __init__(self,path):
        self.path = path

    def update(self, batches, now):
        with closing(sqlite3.connect(self.path,timeout=2)) as db, db:
            db.execute('PRAGMA foreign_keys=ON')
            db.executescript(SCHEMA)
            # Batches describe the entire current subscription, including failed categories.
            for (old,) in db.execute('SELECT category FROM health').fetchall():
                if old not in batches:
                    db.execute('DELETE FROM sightings WHERE category=?',(old,))
                    db.execute('DELETE FROM health WHERE category=?',(old,))
            for cat,payload in batches.items():
                state, items, details, at = classify(payload,now)
                db.execute('DELETE FROM sightings WHERE category=?',(cat,))
                db.execute('INSERT INTO health VALUES(?,?,?,?,?) ON CONFLICT(category) DO UPDATE SET '
                           'state=excluded.state,attempted=excluded.attempted,success=coalesce(excluded.success,success),details=excluded.details',
                           (cat,state,now,at if state=='healthy' else None,json.dumps(details)))
                for ident,pub,title,source,link,summary in items:
                    # RSS mirrors can round or shift publication by seconds. Persist the first
                    # version identity; a substantive new title, or later edition, stays distinct.
                    previous=db.execute('SELECT id FROM articles WHERE published BETWEEN ? AND ? '
                        'AND title=? COLLATE NOCASE ORDER BY first_seen,id LIMIT 1',(pub-120,pub+120,title)).fetchone()
                    if previous: ident=previous[0]
                    db.execute('INSERT OR IGNORE INTO articles VALUES(?,?,?,?)',(ident,pub,now,title))
                    db.execute('INSERT OR IGNORE INTO sightings VALUES(?,?,?,?,?,?)',(cat,ident,source,link,summary,at+FRESH))
            db.execute('DELETE FROM articles WHERE published<?',(now-7*86400,))
            db.execute('DELETE FROM articles WHERE id IN (SELECT id FROM articles ORDER BY published DESC,id LIMIT -1 OFFSET 10000)')

    def snapshot(self,now):
        with closing(sqlite3.connect(self.path,timeout=2)) as db:
            health = {}
            for c,st,at,s,d in db.execute('SELECT * FROM health'):
                details=json.loads(d)
                if st in ('healthy','partial') and not at<=now<=details.get('fresh_until',at+FRESH): st='stale'
                health[c]={**details,'state':st,'last_attempt':at,'last_success':s}
            items = {}
            for id,pub,seen,title,c,source,link,summary,until in db.execute(
                    'SELECT a.*,s.category,s.source,s.link,s.summary,s.until_ts FROM sightings s JOIN articles a USING(id) '
                    'WHERE a.first_seen<=? AND s.until_ts>=? ORDER BY published DESC,id,category',(now,now)):
                row = items.setdefault(id,dict(id=id,source=source,link=link,title=title,summary=summary,
                    published_ts=pub,first_seen_ts=seen,fresh_until=until,categories=[],origins=[],provider='world_intel'))
                row['categories'].append(c)
                row['origins'].append(dict(category=c,source=source,link=link,summary=summary,fresh_until=until))
            return list(items.values()), health
