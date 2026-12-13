"""Generate French Markdown evidence tables from the versioned full-precision CSV exports."""
import pandas as pd
from run import OUT
from market import RULES

LABEL={'long':'Acheteur fixe','momentum':'Impulsion','inverse':'Impulsion inversée','cost_gate':'Impulsion + coûts',
       'session':'Coûts + 08 h','relative_fade':'Retour relatif','cash':'Cash'}


def fmt(x,d=2):
    if pd.isna(x): return '—'
    if x!=0 and round(x,d)==0: d+=1
    return f'{x:.{d}f}'.replace('.',',').replace('-','−')


def table(headers, rows):
    def line(r): return '| '+' | '.join(map(str,r))+' |'
    return '\n'.join([line(headers),line(['---']*len(headers))]+[line(r) for r in rows])


def make():
    met=pd.read_csv(OUT/'metrics.csv').set_index(['period','scenario','tf','rule'])
    inf=pd.read_csv(OUT/'bootstrap.csv').set_index(['period','tf','rule'])
    keys=[(tf,r) for tf in (1,4) for r in RULES]; output=[]
    for k, title in [('wf','Walk-forward 2021–2023'),('final','Test final 2024–2025')]:
        rows=[]
        for tf,r in keys:
            m=met.loc[k,'base',tf,r]; i=inf.loc[k,tf,r]
            rows.append([f'H{tf} · {LABEL[r]}',int(m.n),fmt(m.exp_trade_bp),fmt(m.exp_day_bp),fmt(m.pf_trade),
                         fmt(m.pf_day),fmt(m.sharpe),fmt(m.sortino),fmt(100*m.max_dd),fmt(m.calmar),
                         f'{int(m.pos_half)}/{int(m.halves)}',fmt(m.total*100)])
        rows.append(['Cash',0,'—','0,00','—','—','—','—','0,00','—',f'0/{int(m.halves)}','0,00'])
        output.append('### '+title+' · net, coûts de base\n\n'+table(
            ['Portefeuille','A/R','pb/A-R','pb/j','PF A/R','PF j','Sharpe','Sortino','DD %','Calmar','Sem. +','Cumul %'],rows))
    rows=[]
    for tf,r in keys:
        i=inf.loc['final',tf,r]; m=met.loc['final','base',tf,r]
        cells=[fmt(met.loc['final',e,tf,r].exp_day_bp) for e in ['mid','base','stress','delay']]
        rows.append([f'H{tf} · {LABEL[r]}',fmt(100*m.n/m.slots,1)+' %',*cells,
                     f'[{fmt(i.mean_ci_low_bp)} ; {fmt(i.mean_ci_high_bp)}]',fmt(i.p_holm,3),
                     f'{int(m.pos_month)}/{int(m.months)}',fmt(100*i.dd_mc_p95),fmt(100*i.ruin_prob)])
    output.append('### Sensibilité et incertitude · test final\n\n'+table(
        ['Portefeuille','Exéc./créneaux','Mid pb/j','Base pb/j','Stress pb/j','Retard pb/j','IC 95 % base pb/j',
         'p Holm','Mois +','DD MC p95 %','Ruine MC %'],rows))
    return '\n\n'.join(output)+'\n'


if __name__=='__main__':
    (OUT/'tables_fr.md').write_text(make())
