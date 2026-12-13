"""Render numeric appendix from locked results to stdout. All portfolios use equal fixed nominal."""
from pathlib import Path
import json
P=Path(__file__).resolve().parent
s=json.loads((P/'scores.json').read_bytes());names={'etf':'Pression ETF','mom':'Momentum','liq':'Momentum / volume','cash':'Abstention'}
def f(x,n=3):return '—' if x is None else f'{x:.{n}f}'.replace('-', '−').replace('.',',')
print('# X21 — tableaux sur la grille de séances communes\n')
for period in ('dev','test'):
    q=s[period];print(f"## {'Développement 2020–22' if period=='dev' else 'Test 2023–25'}\n\n{q['planned']} séances, {q['variables']} avec variables, {q['common']} avec variables et les deux scénarios cotés.\n")
    print('| Politique | Trades | Achats / ventes | Milieu pb/trade | Bid/ask pb/trade | Net pb/trade | Net pb/séance | Stress pb/séance | Net USD¹ | PF net | DD USD¹ |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for k,v in q['policies'].items():
        print('|',' | '.join([names[k],str(v['n']),f"{v['longs']} / {v['shorts']}",*[f(v[m]['bp_trade']) for m in ('mid','sides','base')],f(v['base']['bp_day']),f(v['stress']['bp_day']),f(v['base']['sum_bp'],2),f(v['pf'],2),f(v['max_dd_fixed_bp'],2)]),'|')
    print('\n¹ Cumul à 10 000 USD de nominal constant par entrée ; 1 pb par trade = 1 USD. DD entre clôtures de séances, pas intraday. Les P&L ne sont pas des sommes versées par le compte démo.\n')
t=s['test']; print('## Contrastes terminaux après coûts de base\n\n| X21 moins… | Écart moyen (pb) | IC descriptif 95 % (pb) | Unité |\n|---|---:|---:|---|')
for k,ci in t.get('delta_ci',{}).items():
    print(f"| {names.get(k,'Jours appariés')} | {f(ci['mean'])} | [{f(ci['ci95'][0])} ; {f(ci['ci95'][1])}] | {'par paire de dates' if k=='matched' else 'par séance'} |")
print('\n## Stabilité annuelle, en USD au même nominal\n\n| Politique | 2023 | 2024 | 2025 |\n|---|---:|---:|---:|')
for k,v in t['policies'].items():print('|',names[k],'|',' | '.join(f(v['by_year'].get(y),2) for y in ('2023','2024','2025')),'|')
print('\n## Jours où une seule règle intervient\n\n| Témoin | X21 seulement : cotés / inconnus ; somme connue USD | Témoin seulement : cotés / inconnus ; somme connue USD | Écart signé nécessaire sur les différences inconnues pour annuler l’écart connu (pb/jour différentiel) |\n|---|---:|---:|---:|')
for k,x in t.get('switch_days',{}).items():
    line=[f"{x[a]['known']} / {x[a]['unknown']} ; {f(x[a]['sum_bp'],2)}" for a in ('etf_only','control_only')]
    print('|',names[k],'|',' | '.join(line),'|',f(x['break_even_signed_bp_per_missing_difference']),'|')
