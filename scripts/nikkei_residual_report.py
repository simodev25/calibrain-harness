"""Read an existing prospective Tokyo journal; no MT5 API or data collection."""

import argparse
import json
from datetime import datetime
from pathlib import Path

if __package__:
    from .nikkei_residual_watch import TOKYO, server_ms
else:
    from nikkei_residual_watch import TOKYO, server_ms


def summarize(packet):
    if packet.get('no_orders') is not True or packet.get('lab_only') is not True:
        raise ValueError('not a read-only laboratory observation')
    observed = datetime.fromisoformat(packet['observed_jst'])
    if observed.utcoffset() is None:
        raise ValueError('observation must include a timezone')
    observed = observed.astimezone(TOKYO)
    if observed.date().isoformat() != packet['day']:
        raise ValueError('Tokyo date differs from the packet')
    status = packet['status']
    if status != 'missed_decision_deadline' and not (
            observed.replace(hour=9, minute=30, second=1, microsecond=0) <= observed <
            observed.replace(hour=9, minute=30, second=5, microsecond=0)):
        raise ValueError('decision outside the prospective deadline')
    result = dict(day=packet['day'], observed_jst=observed.isoformat(), status=status,
                  base_side=packet.get('base_side'), bounds=[])
    if 'last_status' in packet:
        result['last_status'] = packet['last_status']
    controls = packet.get('controls')
    if controls is None:
        if status in {'keep','reject_residual','missing_control_quote','unsynced_control_quotes'}:
            raise ValueError('decision is missing its control quote records')
        return result
    eur, gbp = (controls[s] for s in ('EURUSD.pro','GBPUSD.pro'))
    if len(eur)!=2 or len(gbp)!=2:
        raise ValueError('expected two controls for each pair')
    for minute, a, b in zip((15,30),eur,gbp,strict=True):
        anchor = observed.replace(hour=9,minute=minute,second=0,microsecond=0)
        stamp = server_ms(anchor)
        ea,ga = (stamp-q['ms'] if q is not None else None for q in (a,b))
        gap = abs(ea-ga) if ea is not None and ga is not None else None
        if any(v is not None and not 0<v<=5000 for v in (ea,ga)):
            outcome='invalid_timestamp'
        elif gap is None:
            outcome='missing'
        else:
            outcome='aligned' if gap<=2000 else 'unsynced'
        result['bounds'].append(dict(anchor_jst=f'09:{minute}',eur_age_ms=ea,gbp_age_ms=ga,gap_ms=gap,status=outcome))
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('packet',type=Path)
    p.add_argument('--json',action='store_true')
    args=p.parse_args(argv)
    if not args.packet.exists():
        report=dict(status='pending_record',packet=str(args.packet))
    else:
        report=summarize(json.loads(args.packet.read_text(encoding='utf-8')))
    if args.json:
        print(json.dumps(report,ensure_ascii=False,indent=2))
        return
    if report['status']=='pending_record':
        print('Aucun relevé disponible. Ne pas en déduire une absence de cotation ou un rejet.')
        return
    print(f"Tokyo {report['day']} — {report['status']} — observé à {report['observed_jst']}")
    if not report['bounds']:
        print("Aucune comparaison EUR/GBP enregistrée pour cette décision.")
    for r in report['bounds']:
        age=lambda key: 'indisponible' if r[key] is None else f"{r[key]/1000:.3f} s"
        print(f"{r['anchor_jst']} : EUR/USD {age('eur_age_ms')} ; GBP/USD {age('gbp_age_ms')} ; "
              f"écart {age('gap_ms')} — {r['status']}")


if __name__=='__main__':
    main()
