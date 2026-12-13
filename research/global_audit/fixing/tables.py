"""Render the numerical annex from summary.json, without re-reading market data."""
import json
from calendar_fx import HERE,SYMBOLS

def num(n,p=3):return f'{n:+,.{p}f}'.replace(',',' ').replace('.',',')
def ci(x):return '['+' ; '.join(num(y) for y in x)+']'
NAMES={'fix':'Achat fixing 16:05–17:05','plac':'Achat placebo 14:35–15:35','opp':'Vente 16:05–17:05','pre':'Avant fixing, vente 15:30–16:00','post':'Après fixing, achat 16:00–16:30','both':'Deux jambes fixing','ppre':'Avant placebo, vente 14:30–15:00','ppost':'Après placebo, achat 15:00–15:30','pboth':'Deux jambes placebo'}
STATS={'fix_net':'Achat fixing net','fix_stress':'Achat fixing stress','fix_fee':'Achat fixing stress et commission','fix_minus_plac':'Fixing − placebo (net de base)','fix_minus_opp':'Fixing − short (net de base)','diag_minus_plac':'Deux jambes − deux jambes placebo (net)','plac_net':'Placebo net','opp_net':'Short même heure net'}
STATS.update(fix_mid='Achat fixing au milieu',fix_quote='Achat fixing bid/ask seul');STATS.update({a+'_net':NAMES[a]+' net' for a in ('pre','post','both','ppre','ppost','pboth')})

def main():
    js=json.loads((HERE/'summary.json').read_text());out=['# Annexe chiffrée — fixing, placebo, sens opposé','',
        'Moyennes en pb par journée **appariée observable** de la famille correspondante. Un jour X4 = un aller-retour ; le total à deux jambes = deux allers-retours. Base = bid/ask + 2 pb de glissement par exécution, délai 1 s. Stress = +1 pb par exécution et délai porté à 2 s. Stress+frais = encore 1 pb de commission par aller-retour. Milieu et coté sans glissement au délai de base. Nominal fixe : 100 000 GBP ou EUR ; P&L en USD. Le témoin à plat vaut exactement zéro dans chaque scénario. Les lignes ne sont pas des stratégies à cumuler.','']
    for s in SYMBOLS:
        for label in ('test','dev'):
            r=js[s][label];out.extend([f'## {s} — '+('test 2023–2025' if label=='test' else 'développement 2021–2022'),'',f"Jours ouvrés prévus : {r['eligible']} ; semaines calendaires : {r['weeks_planned']}. Jours exclus des comparaisons, motifs combinés une fois par jour : X4 `{r['missing']['x4']}`, deux jambes `{r['missing']['diag']}`.",'',
                '| Bras (heure de Londres) | Jours / semaines observés | Milieu | Coté | Net | Stress | Stress+frais | Net cumulé USD | Net moyen USD/semaine observée | Stress cumulé USD |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
            for a in ('fix','plac','opp','pre','post','both','ppre','ppost','pboth'):
                v=r['arms'][a]
                if v['n']:out.append('| '+NAMES[a]+f" | {v['n']} / {v['w']} | "+' | '.join(num(v[k]) for k in ('mid','quote','net','stress','stress_fee'))+' | '+' | '.join(num(v[k],2) for k in ('usd_total','usd_week','usd_stress_total'))+' |')
            out.extend(['','| Statistique sur dates appariées (pb/jour) | Moyenne | IC bilatéral 95 % | Borne inf. unilatérale 95 % | Borne sup. unilatérale 95 % | p unilatérale vs zéro |','|---|---:|---:|---:|---:|---:|'])
            for name,x in r['stats'].items():
                if x:out.append(f"| {STATS[name]} | {num(x['mean'])} | {ci(x['ci'])} | {num(x['lo95'])} | {num(x['hi95'])} | {x['p']:.5f} |")
            out.extend(['','| Coût de rupture (pb **par exécution**) | Plafond total au-delà du spread | Marge restante au-delà de la base |','|---|---:|---:|'])
            for name in NAMES:
                v=r['arms'][name]
                if v['n']:out.append(f"| {NAMES[name]} | {num(v['break_total'])} | {num(v['break_add'])} |")
            out.extend(['','Une marge négative signifie que même un coût additionnel nul ne sauve pas le scénario de référence. Le plafond total exclut le spread, déjà payé. Pour deux jambes, le même coût marginal s’applique aux quatre exécutions.','',
                '| Sous-groupe descriptif du seul achat X4 | Observés / prévus | Milieu | Net | Stress |','|---|---:|---:|---:|---:|'])
            for k,x in r['month_year'].items():
                if x['n']:out.append(f"| {k} | {x['n']} / {x['eligible']} | {num(x['mid'])} | {num(x['net'])} | {num(x['stress'])} |")
            out.append('')
    (HERE/'TABLEAUX.md').write_text('\n'.join(out)+'\n')

if __name__=='__main__':main()
