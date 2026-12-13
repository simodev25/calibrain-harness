"""Audit opérationnel hors ligne. Depuis la racine : python3 -B research/global_audit/forensics.py.

Lecture seule, stdout uniquement ; aucun appel réseau, identifiant de compte ou texte libre de modèle.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import math
import mmap
from pathlib import Path
import re
import sqlite3
from statistics import mean


# Dernier événement considéré sur 8800 : label_progress #81558. Masquer tout label postérieur.
CUT = 1796567520.9603672
ROOT = Path(__file__).resolve().parents[2]


def db(path):
    c = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA query_only=ON')
    c.execute('BEGIN')
    return c


def dist(xs):
    xs = sorted(x for x in xs if isinstance(x, (int, float)) and math.isfinite(x))
    if not xs:
        return {'n': 0}

    def q(p):
        i = (len(xs)-1)*p
        a = math.floor(i)
        return xs[a]+(xs[math.ceil(i)]-xs[a])*(i-a)

    return dict(n=len(xs), minimum=round(xs[0], 4), p50=round(q(.5), 4),
                p95=round(q(.95), 4), maximum=round(xs[-1], 4), moyenne=round(mean(xs), 4),
                positifs=sum(x > 1e-8 for x in xs), negatifs=sum(x < -1e-8 for x in xs))


def results(rows, key):
    groups = defaultdict(list)
    for r in rows:
        groups[key(r)].append(r['realized_pnl'])
    return {k: [len(v), sum(x > 0 for x in v), round(sum(v), 2)] for k, v in groups.items()}


def sql(c, q):
    return [list(row) for row in c.execute(q, {'cut': CUT})]


def audit(c):
    out = {}
    out['roles'] = sql(c, '''SELECT coalesce(probe,'primary'),count(*),count(distinct symbol),
        count(CASE WHEN labeled_at<=:cut THEN 1 END),
        count(CASE WHEN labeled_at<=:cut THEN json_extract(label_json,'$.long_r') END)
        FROM decisions WHERE ts<=:cut GROUP BY 1''')
    out['events'] = sql(c, '''SELECT kind,level,count(*) FROM events WHERE ts<=:cut
        AND kind IN ('model_blocked','model_response','model_request','label_progress','signal_not_traded',
        'broker_clock_history','calendar_status','model_drift','started','trading_toggled') GROUP BY 1,2''')
    out['blocked'] = sql(c, '''SELECT substr(message,instr(message,'[')+1,instr(message,']')-instr(message,'[')-1),
        count(*),count(distinct symbol) FROM events WHERE ts<=:cut AND kind='model_blocked' GROUP BY 1''')
    out['unfilled_events'] = sql(c, '''SELECT substr(message,instr(message,': ')+2),count(*)
        FROM events WHERE ts<=:cut AND kind='signal_not_traded' GROUP BY 1''')
    out['latest_queue'] = sql(c, '''SELECT id,message FROM events WHERE ts<=:cut AND kind='label_progress' ORDER BY id DESC LIMIT 1''')
    out['legacy'] = sql(c, '''SELECT count(*),sum(action IN ('long','short')),count(error_kind) FROM decisions
        WHERE ts<=:cut AND probe IS NULL AND market_id IS NULL''')
    rows = list(c.execute('''SELECT id,ts,market_id,symbol,decision_tf,action,probe,horizon_min,latency_ms,attempts,decision_json,
        CASE WHEN labeled_at<=:cut THEN label_json END lab,
        json_extract(state_json,'$.market_data.quote_age_s') age
        FROM decisions WHERE ts<=:cut AND probe IS NULL AND market_id IS NOT NULL''', {'cut':CUT}))
    trades = [dict(r) for r in c.execute('''SELECT * FROM trades WHERE closed_ts<=:cut AND venue='mt5'
        AND status='closed' ''', {'cut':CUT})]
    by_d = {t['decision_id']: t for t in trades}
    non_fills = list(c.execute("SELECT id,ts,symbol,message FROM events WHERE kind='signal_not_traded' AND ts<=?",(CUT,)))
    matched_events=[];match_counts=Counter()
    out['case_linkage'] = [len(trades),len(by_d),len({t['broker_position_id'] for t in trades if t['broker_position_id']}),
                           len({t['symbol'] for t in trades}),sum(t['fees'] for t in trades)]
    metrics = defaultdict(list)
    counts = defaultdict(Counter)
    marks = defaultdict(list)
    prefixes = ('not validated','best EV','setup_quality','model drift','liquidity: broker spread','no market event',
                'economic calendar','already in a position','direction P(up)','return distribution','historical EV')
    for r in rows:
        j = json.loads(r['decision_json'] or '{}'); lab = json.loads(r['lab'] or '{}')
        t = by_d.get(r['id']); side = r['action']; signal = side in ('long','short')
        state = 'score' if isinstance(lab.get('long_r'), (float, int)) else 'inexploitable' if lab.get('unlabelable') else 'absent'
        if signal and not t:
            matches=[e for e in non_fills if e['symbol']==r['symbol'] and e['message'].startswith(side+' ')
                     and 0<=e['ts']-r['ts']<=30]
            match_counts[len(matches)]+=1
            if len(matches)==1:
                matched_events.append(matches[0]['id']);metrics['unfilled_event_lag_s'].append(matches[0]['ts']-r['ts'])
        cause = 'mature' if r['ts']+r['horizon_min']*60+90 < CUT else 'non_mature'
        counts['labels'][state]+=1
        counts['tf_'+r['decision_tf']][state]+=1
        counts['labels_action_'+('execute' if t else 'non_execute' if signal else 'flat')][state]+=1
        if state=='absent': counts['missing_maturity'][cause]+=1
        counts['action'][side]+=1
        counts['strict'][j.get('strict_action')]+=1
        counts['attempts'][r['attempts']]+=1
        g = j.get('gate_kinds') or {}
        all_gates = [s for a in g.values() for s in a]
        for group in ['market']+(['filled'] if t else []):
            counts['gates_'+group].update(p for p in prefixes if any(x.startswith(p) for x in all_gates))
            costs = (j.get('meta') or {}).get('costs') or {}
            for name,x in [('model_ms',r['latency_ms']),('decision_spread_bp',costs.get('spread_bp')),('age_quote_s',r['age'])]:
                metrics[group+'_'+name].append(x)
        if signal and state=='score':
            z=lab[side+'_r']; cohort='fill' if t else 'no_fill'; marks[cohort+'_label_r'].append(z)
            counts[cohort+'_outcome'][lab[side]['outcome']]+=1
            if t:
                marks['paired_account_R'].append(t['r_mult'])
                counts['paired_sign']['accord' if (t['realized_pnl']>0)==(z>0) else 'desaccord']+=1
                counts['paired_exit'][f"{lab[side]['outcome']}/{t['close_reason']}"]+=1
        if t:
            t['tf']=r['decision_tf']; t['strict']=j.get('strict_action'); s=1 if side=='long' else -1
            counts['side_match']['oui' if side==t['side']==j.get('model_side') else 'non']+=1
            counts['both_ev_negative']['oui' if max(j['ev_short_r'],j['ev_long_r'])<0 else 'non']+=1
            counts['valid'][str((j.get('meta',{}).get('validated') or {}).get('ok'))]+=1
            metrics['decision_print_to_intent_s'].append(t['opened_ts']-r['ts'])
            metrics['mid_to_fill_bp'].append(s*10000*(t['entry_price']/t['decision_price']-1))
            if t['close_reason']=='time_stop': metrics['time_stop_lag_s'].append(t['closed_ts']-t['deadline_ts'])
            for name in ('entry_latency_ms','entry_slip_bp','exit_slip_bp','book_spread_bp','r_mult','ev_r'):
                metrics[name].append(t[name])
            for k in ('stop','target'):
                metrics['prob_'+k].append(j['p_'+side+'_'+k])
    out['counts']=counts;out['quantiles']={k:dist(v) for k,v in {**metrics, **marks}.items()}
    out['unfilled_temporal_link']={'matches_per_decision':match_counts,'distinct_events':len(set(matched_events))}
    out['proba_sum']={k:round(sum(metrics['prob_'+k]),3) for k in ('stop','target')}
    out['trades_breakdown_n_gain_eur']={key:results(trades,lambda t,k=key:t[k]) for key in ('mode','strict','side','tf','close_reason')}
    out['trades_breakdown_n_gain_eur']['date_ouverture']=results(trades,lambda t:datetime.fromtimestamp(t['opened_ts'],timezone.utc).date().isoformat())
    out['trades_breakdown_n_gain_eur']['ev']=results(trades,lambda t:'<0' if t['ev_r']<0 else '>=.15' if t['ev_r']>=.15 else '[0,.15)')
    out['lag_seuils_time_stop']={s:sum(l>s for l in metrics['time_stop_lag_s']) for s in (60,300,3600,86400)}
    out['superviseur']=sql(c,'''SELECT status,json_extract(proposal_json,'$.action'),count(*) FROM supervisor_analyses
        WHERE finished_at<=:cut GROUP BY 1,2''')
    out['superviseur_invalid']=sql(c,'''SELECT reason,count(*) FROM supervisor_analyses WHERE finished_at<=:cut AND status='invalid' GROUP BY 1''')
    out['quote_observations']=sql(c,'''SELECT count(*),count(distinct trade_id) FROM supervisor_quotes WHERE observed_at<=:cut''')
    return out


def comparison(c, other):
    # IDs de lignes seuls non comparables entre branches ; identifiants persistants seulement en mémoire.
    def keys(conn, q):return {tuple(x) for x in conn.execute(q, {'cut':CUT})}
    q1 = 'SELECT market_id,broker_position_id FROM trades WHERE closed_ts<=:cut AND broker_position_id IS NOT NULL'
    q2 = 'SELECT id,ts,symbol,model_id FROM decisions WHERE ts<=:cut'
    return {'overlap_positions':len(keys(c,q1)&keys(other,q1)), 'overlap_decisions_exact':len(keys(c,q2)&keys(other,q2)),
            'other_decisions':sql(other,'''SELECT run_id,count(*),sum(probe IS NULL),datetime(max(ts),'unixepoch')
                 FROM decisions WHERE ts<=:cut GROUP BY 1'''), 'other_closures':sql(other,'''SELECT run_id,count(*) FROM trades WHERE closed_ts<=:cut GROUP BY 1''')}


def logs():
    result = {}; data=ROOT/'data'; early=sorted(data.glob('mt5*.log'))
    deploy=sorted([*data.glob('deploy*/runtime.log'), *data.glob('deploy*/release.log')]); early_calls=0
    for path in early+deploy:
        with path.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
            if path in early:early_calls+=len(re.findall(b'CallToolRequest',m))
            signatures={s:len(re.findall(p,m)) for s,p in {
                'index_error':rb'(?m)^IndexError: list index out of range',
                'terminal_auth':rb'(?m)^RuntimeError: Cannot attach to existing MT5 terminal: .+Authorization failed',
                'ambiguous_time':rb'(?m)^RuntimeError: Error executing tool candles: MT5 timestamp is ambiguous',
                'startup_error':rb'(?m)^RuntimeError: MT5 MCP startup failed'}.items()}
            if any(signatures.values()):result[str(path.relative_to(ROOT))]={k:v for k,v in signatures.items() if v}
    result['archive_coverage']=[len(early),len(deploy),early_calls]
    # Journaux terminaux clos uniquement. Ne renvoyer ni texte libre ni identifiants techniques.
    folder=Path.home()/'Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5/logs'
    if folder.is_dir():
        counts=Counter(); intervals=[];start=None
        for path in sorted(folder.glob('*.log')):
            if not '20261120'<=path.stem<='20261205':continue
            counts['files']+=1
            for line in path.read_text(encoding='utf-16').splitlines():
                counts['lines']+=bool(line.strip());x=line.split('\t')
                if len(x)<5 or x[3]!='Network':continue
                counts['network']+=1;m=x[4].lower()
                lost=re.search(r'connection to .+ lost',m);auth='authorized on ' in m
                if not (lost or auth):continue
                moment=datetime.strptime(path.stem+' '+x[2],'%Y%m%d %H:%M:%S.%f')
                if lost:counts['lost']+=1;start=moment
                if auth:
                    counts['authorized']+=1
                    if start is not None:intervals.append((moment-start).total_seconds());start=None
        result['terminal']=dict(counts=counts,intervals_s=dist(intervals),over_60s=sum(x>60 for x in intervals))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compare-db',type=Path,help='base 8801 facultative, mode=ro')
    parser.add_argument('--logs',action='store_true',help='compter aussi les signatures runtime et terminal (hors journée en cours pour le terminal)')
    args=parser.parse_args();conn=db(ROOT/'data/ctb.db')
    try:
        out=audit(conn)
        if args.logs:out['logs']=logs()
        if args.compare_db:
            other=db(args.compare_db)
            try:out['comparison']=comparison(conn,other)
            finally:other.close()
        print(json.dumps(out,ensure_ascii=False,indent=1))
    finally:conn.close()
