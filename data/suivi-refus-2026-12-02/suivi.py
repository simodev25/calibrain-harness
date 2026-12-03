"""One fixed, read-only shadow study; `python3 suivi.py` rebuilds its reports."""
import csv
import io
import json
import math
import sqlite3
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
P = json.loads((HERE / 'protocole.json').read_text())
TZ = ZoneInfo(P['timezone'])
START, END, FOLLOW = [datetime.fromisoformat(P[k]).timestamp() for k in ('start', 'end', 'follow_until')]


def stamp(t):
    return datetime.fromtimestamp(t, TZ).isoformat(timespec='seconds')


def finite(x):
    return type(x) in (float, int) and math.isfinite(x)


def write(name, text):
    from tempfile import NamedTemporaryFile
    with NamedTemporaryFile('w', dir=HERE, delete=False, encoding='utf-8', newline='') as f:
        f.write(text)
    Path(f.name).replace(HERE / name)


def report(now):
    cutoff = min(now, FOLLOW)
    db = sqlite3.connect(Path(P['db']).as_uri() + '?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    counts = Counter()
    samples = []
    witness = None
    # Reserve non-overlapping windows before seeing any outcome, separately for
    # all refusals and for the actionable subset (no safety/event veto).
    free = {'all': {}, 'actionable': {}}
    try:
        db.execute('BEGIN')
        for r in db.execute('''SELECT id,symbol,ts,horizon_min,action,decision_json,label_json,labeled_at
            FROM decisions WHERE market_id=? AND model_provider=? AND model_id=? AND decision_tf=?
            AND probe IS NULL AND error_kind IS NULL AND ((ts>=? AND ts<?) OR id=?) ORDER BY ts,id''',
            (P['market_id'], P['model_provider'], P['model_id'], P['decision_tf'], START, min(END,cutoff), P['witness'])):
            d = json.loads(r['decision_json'] or '{}'); g = d.get('gate_kinds'); special = r['id'] == P['witness']
            if not g or d.get('analysis_only') or r['symbol'] not in P['symbols']: continue
            if not special and stamp(r['ts'])[:10] not in P['days']: continue
            if not special: counts['decisions'] += 1
            side = d.get('model_side')
            if r['action'] != 'flat' or side not in ('long','short') or d.get('side_source') != 'model': continue
            ev = d.get('ev_'+side+'_r'); h = r['horizon_min']
            if not finite(ev) or ev < P['min_ev'] or not finite(h) or h <= 0: continue
            due = (((int(r['ts']*1000)+59999)//60000) + h)*60
            actionable = not g['hard'] and not g['filters']
            row = dict(id=r['id'], heure=stamp(r['ts']), symbole=r['symbol'], sens=side, ev_nette_r=ev,
                       fin_fenetre=stamp(due), sans_blocage_marche=actionable,
                       motif=d['reason'], independant=False, independant_sans_blocage=False)
            if not special:
                for cohort, field in [('all','independant'), ('actionable','independant_sans_blocage')]:
                    if cohort == 'actionable' and not actionable: continue
                    if r['ts'] >= free[cohort].get(r['symbol'], 0):
                        free[cohort][r['symbol']] = due; row[field] = True
            recorded = r['labeled_at']; y = json.loads(r['label_json'] or '{}') if finite(recorded) and recorded <= cutoff else {}
            ret = y.get(side+'_r'); status = ('en cours' if due > cutoff else 'inexploitable' if y.get('unlabelable') else
                'évalué' if finite(ret) else 'échu sans résultat')
            base = {s:d.get('ev_'+s+'_base_r') for s in ('long','short')}; ref_side = None; ref = None
            if all(finite(v) for v in base.values()):
                best = max(base, key=base.get); ref_side = best if base[best] >= P['min_ev'] else 'flat'
                if status == 'évalué': ref = 0. if ref_side == 'flat' else y.get(ref_side+'_r')
            row.update(état=status, résultat_net_r=ret if status == 'évalué' else None, sens_référence=ref_side,
                       résultat_référence_r=ref if finite(ref) else None,
                       écart_vs_référence_r=round(ret-ref,4) if status == 'évalué' and finite(ref) else None)
            if special: witness = row
            else: samples.append(row)
    finally:
        db.close()
    head = (f"# Suivi simulé des entrées refusées — instance 8800\n\nPoint au {stamp(cutoff)}. "
            f"Sélection du {stamp(START)} au {stamp(END)} exclus, sur les séances {', '.join(P['days'])} (Paris). "
            f"{len(P['symbols'])} instruments fixés au départ, Jev M{P['decision_tf']}.\n\n"
            f"{counts['decisions']} décisions automatiques observées ; {len(samples)} refus avec une EV calibrée enregistrée ≥ +0,15 R après coûts. "
            "Un résultat absent ne vaut ni gain ni perte. Le témoin antérieur et les fenêtres qui se chevauchent ne comptent pas dans le bilan.\n\n")
    def summary(field, name):
        chosen = [r for r in samples if r[field]]; values = [r['résultat_net_r'] for r in chosen if r['état'] == 'évalué']; paired = [r['écart_vs_référence_r'] for r in chosen if r['écart_vs_référence_r'] is not None]; states = Counter(r['état'] for r in chosen)
        return (f"- **{name} :** {len(chosen)} fenêtres ; {len(values)} évaluées, {states['en cours']} en cours, {states['échu sans résultat']} échues sans résultat et {states['inexploitable']} inexploitables. "
                + (f"Gain moyen net simulé (vs rester flat) : {sum(values)/len(values):+.3f} R. " if values else '')
                + (f"Écart moyen vs référence historique : {sum(paired)/len(paired):+.3f} R ({len(paired)} paires)." if paired else '') + '\n')
    text = head + summary('independant','Tous refus, sans chevauchement par instrument') + summary('independant_sans_blocage','Sans veto de sécurité ni filtre de marché')
    text += '\nRéférence : sur les mêmes fenêtres, le meilleur sens historique si son EV nette atteint +0,15 R ; sinon rester flat (0 R). Les résultats sont hypothétiques et intègrent les coûts archivés.\n'
    if witness:
        text += f"\nTémoin hors bilan : {witness['symbole']} {witness['sens']} du {witness['heure']}, EV {witness['ev_nette_r']:+.4f} R ; {witness['état']}" + (f", {witness['résultat_net_r']:+.4f} R" if witness['état']=='évalué' else '') + f" ; fin prévue {witness['fin_fenetre']}.\n"
    fields = ['id','heure','symbole','sens','ev_nette_r','motif','fin_fenetre','sans_blocage_marche','independant','independant_sans_blocage','état','résultat_net_r','sens_référence','résultat_référence_r','écart_vs_référence_r']
    buf = io.StringIO(); dest = csv.DictWriter(buf, fieldnames=fields);dest.writeheader();dest.writerows(samples)
    write('signaux.csv',buf.getvalue());write('bilan.md',text)


if __name__ == '__main__':
    while True:
        moment = time.time(); report(moment)
        if '--watch' not in sys.argv or moment >= FOLLOW: break
        time.sleep(min(900, FOLLOW - moment))
