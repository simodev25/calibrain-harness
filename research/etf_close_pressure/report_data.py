"""Print diagnostics for the French findings document from frozen ledgers; no write access."""
import csv,json
from collections import Counter
from pathlib import Path
from statistics import median

HERE=Path(__file__).resolve().parent
if __name__=='__main__':
    s=json.loads((HERE/'scores.json').read_bytes());t=s['test']
    with (HERE/'daily.csv').open() as f: data=[x for x in csv.DictReader(f) if x['phase']=='test']
    variables=[x for x in data if not x['signal_missing']];priced=[x for x in variables if x['quote_ok']=='True']
    selected=[x for x in priced if x['etf']=='True'];unknown=[x for x in variables if x['etf']=='True' and x['quote_ok']!='True']
    def sums(r,k):return sum(float(x[k]) for x in r)
    # The slope of the P&L w.r.t. slippage in bp per side is observed from the two
    # base quotes/readouts; if even the side-only P&L is negative, say so explicitly.
    cost_slope=(sums(selected,'sides')-sums(selected,'base'))/.5
    print(json.dumps({'common_pct':100*len(priced)/len(variables) if variables else None,
        'full_calendar_pct':100*len(priced)/len(data),'unknown_signal_count':len(unknown),'all_signals':len(selected)+len(unknown),
        'median_quoted_spread_on_trades_bp':median(float(x['en_spread_bp']) for x in selected) if selected else None,
        'slip_break_even_bp_per_side':sums(selected,'sides')/cost_slope if cost_slope else None,
        'median_K_billions':median(float(x['K']) for x in variables)/1e9 if variables else None,
        'median_abs_theoretical_demand_millions_trades':median(abs(float(x['D'])) for x in selected)/1e6 if selected else None,
        'unknown_selected_weekday':dict(Counter(__import__('datetime').date.fromisoformat(x['date']).strftime('%A') for x in unknown)),
        'stats':{k:t.get(k) for k in ('no_price_signals','missing_entry_exit','overlap','switch_days','matched_signed_relative_differences','break_even_bp_per_unknown_trade','delta_ci')}},indent=2))
