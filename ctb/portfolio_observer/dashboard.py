"""Normalize native MQL5 exports and project the read-only dashboard wire."""
import json
import math
from pathlib import Path
import re
import tempfile

from ..broker.mt5_clock import BrokerClock
from .ledger import Contract, Entry, MAX_FX_AGE_MS, Quote, Registry, Snapshot, initial_risk, positive
from .policy import REFERENCE_BUDGET, WINDOW
from .snapshot_file import decode_snapshot

MAX_NATIVE_BYTES = 4 * 1024 * 1024
TTL_MS = 120_000
# MQL string conversion of datetime is formatted; retain the exact ID for the chart handshake.
RUN_ID = re.compile(r'[0-9]{1,20}-[0-9]{1,20}-(?:[0-9]{1,20}|[0-9]{4}\.[0-9]{2}\.[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2})-[0-9]{1,20}')


def _utc(clock, value):
    if type(value) is not int or value <= 0:
        raise ValueError('horodatage serveur invalide')
    return round(clock.to_utc(value/1000)*1000)


def _quote(symbol, row, clock):
    return Quote(symbol, row['base'], row['quote'], row['bid'], row['ask'], _utc(clock, row['time_msc']))


def _fresh(quote, now):
    return bool(quote and 0 <= now-quote.utc_ms <= MAX_FX_AGE_MS and positive(quote.bid) and
                positive(quote.ask) and quote.bid <= quote.ask)


def _risk(row, kind, contracts, market, registry, currency, stamp):
    symbol, price, stop = row['symbol'], row.get('price_open'), row.get('sl')
    terms = contracts.get(symbol)
    if terms is None or not positive(price) or not positive(stop):
        return None, None
    side = row['type']
    if kind == 'positions':
        mark = market.get(symbol)
        if not _fresh(mark, stamp):
            return None, None
        if side == 0 and stop < mark.bid:
            price = max(price, mark.bid)
        elif side == 1 and stop > mark.ask:
            price = min(price, mark.ask)
        else:
            return None, None
        volume, basis = row['volume'], 'larger_of_fill_or_mark_downside_to_stop'
    else:
        side = {2: 0, 3: 1, 4: 0, 5: 1}.get(side)
        volume, basis = row['volume_current'], 'pending_requested_entry_to_stop'
    contract = Contract(**terms)
    q = next((market[s] for s in registry.conversion_symbols if s in market and
              _fresh(market[s], stamp) and {market[s].base, market[s].quote} == {contract.profit_currency, currency}), None)
    value = initial_risk(Entry(symbol, side, volume, price, stop, stamp, currency), contract, q)
    return value, basis if value is not None else None


def decode_native_packet(text: str, registry: Registry, now_ms: int) -> tuple[Snapshot, str]:
    if len(text.encode('utf-8')) > MAX_NATIVE_BYTES:
        raise ValueError('export MT5 trop volumineux')
    envelope = json.loads(text)
    if not isinstance(envelope, dict) or type(envelope.get('version')) is not int or envelope['version'] != 1:
        raise ValueError('version export MT5 inconnue')
    run_id = envelope.get('run_id')
    if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
        raise ValueError('source du panneau MT5 non identifiée')
    account = envelope.get('account')
    if (not isinstance(account, dict) or type(account.get('login')) is not int or
            account != {'login': registry.login, 'server': registry.server, 'mode': 'demo'}):
        raise PermissionError('compte démo de la vigie non confirmé')
    status = envelope.get('history_status')
    if status != 'not_attested':
        raise ValueError('lecture MT5 indisponible')
    stamp = envelope.get('captured_utc_ms')
    if type(stamp) is not int or not 0 <= now_ms-stamp <= TTL_MS:
        raise ValueError('export MT5 périmé ou daté dans le futur')
    clock = BrokerClock(registry.timezone, registry.server)
    server_cutoff = _utc(clock, envelope['server_now_ms'])
    if server_cutoff > stamp + 1000:
        raise ValueError('horloge serveur incohérente avec l’export')
    raw = envelope['snapshot']
    if not isinstance(raw, dict) or raw.get('history_coverage') is not None:
        raise ValueError('la collecte native ne peut pas attester la complétude')
    quotes = raw.pop('quotes', {})
    if not isinstance(quotes, dict):
        raise ValueError('cotations de marché invalides')
    market = {s: _quote(s, q, clock) for s, q in quotes.items()}
    raw['account'], raw['utc_ms'] = account, stamp
    for row in raw['deals']:
        row['time_msc'] = _utc(clock, row['time_msc'])
        if row['time_msc'] >= server_cutoff:
            raise ValueError('deal hors borne d’historique MT5')
    for q in raw['conversions'].values():
        q['utc_ms'] = _utc(clock, q['utc_ms'])
    for kind in ('positions', 'pending'):
        for row in raw[kind]:
            # Never trust a producer-supplied valuation; derive it in the account currency.
            row['risk_amount'], row['risk_basis'] = _risk(row, kind, raw['contracts'], market, registry, raw['currency'], stamp)
    return decode_snapshot(json.dumps(raw, allow_nan=False), registry, trusted_demo_export=True, now_ms=now_ms), run_id


def decode_native_export(text: str, registry: Registry, now_ms: int) -> Snapshot:
    return decode_native_packet(text, registry, now_ms)[0]


def _cell(value):
    return ''.join(c if c.isprintable() else ' ' for c in str(value)).strip()[:180]


def _number(value, digits):
    if type(value) not in (int, float) or not math.isfinite(value):
        return '—'
    return f'{value:,.{digits}f}'.replace(',', '\u00a0').replace('.', ',')


ACTIONS = {'keep': ('Maintien suggéré', 'ok'), 'increase': ('Hausse suggérée', 'ok'),
           'reduce': ('Réduction suggérée', 'warning'), 'suggest_pause': ('Pause suggérée', 'danger'),
           'insufficient_data': ('Données insuffisantes', 'warning')}


def _observed_stop_risk(report, positions, pending):
    unknown = ('Inconnu', '—')
    equity, unattributed = report['equity'], report['unattributed']
    if not positive(equity) or unattributed['open_positions'] or unattributed['pending_orders']:
        return unknown
    risks = [item['risk_amount'] for item in (*positions, *pending)]
    if any(type(risk) not in (int, float) or not math.isfinite(risk) or risk < 0 for risk in risks):
        return unknown
    try:
        amount = math.fsum(risks)
        pct = amount/equity*100
    except OverflowError:
        return unknown
    if not math.isfinite(pct):
        return unknown
    symbol = '€' if report['currency'] == 'EUR' else report['currency']
    display = '<0,01' if 0 < amount < .005 else _number(amount, 2)
    share = '<0,01' if amount > 0 and pct < .005 else _number(pct, 2)
    return f'{display} {symbol}', f'{share} %'


def render_panel(report: dict, registry: Registry, now_ms: int, *, version: int = 1) -> str:
    if version not in (1, 2):
        raise ValueError('version de panneau inconnue')
    stamp = report.get('snapshot_utc_ms', report.get('as_of_utc_ms'))
    status = report.get('status')
    run_id = report.get('run_id', '')
    kpis, robots, alerts = [], [], []
    note = 'Simulation des parts seulement · aucun ordre'
    if (status != 'observed' or type(stamp) is not int or not 0 <= now_ms-stamp <= TTL_MS or
            not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id) or len(registry.robots)>128):
        stamp, status = now_ms, 'unavailable'
        run_id = '-'
        note = report.get('reason') or 'Analyse absente ou périmée'
    else:
        currency = report['currency']
        budget_key = f"{report.get('reference_budget_pct', REFERENCE_BUDGET):.2f}"
        reference = report.get('reference_budget_pct', REFERENCE_BUDGET)
        kpis.append(('kpi', 'BUDGET THÉORIQUE', _number(reference, 2)+' %', 'ok'))
        for kind, label in (('positions', 'RISQUE DES POSITIONS'), ('pending', 'RISQUE DES ORDRES')):
            risk = report['known_exposure'][kind]
            pct, amount = risk['complete_pct'], risk['amount']
            value = (_number(pct, 2)+' %' if pct is not None else
                     'Partiel · '+_number(amount, 2)+' '+currency if amount is not None and risk['count'] else 'Inconnu')
            kpis.append(('kpi', label, value, 'warning' if pct is None else 'danger' if pct > reference else 'ok'))
        for r in registry.robots:
            row = report['recommendations'][r.name]
            action, tone = ACTIONS[row['action']]
            if row['action'] == 'insufficient_data':
                count = row['observed_closed_count']
                action = f'{count} clôture{"s" if count > 1 else ""} · score en attente'
            positions = [item for item in report['positions_observed'] if item['robot_id'] == r.name]
            pending = [item for item in report['pending_observed'] if item['robot_id'] == r.name]
            pct = row['budgets'][budget_key]['target_pct']
            target = _number(pct, 3 if version == 2 else 2)+' %' + (' neutre' if row['action'] == 'insufficient_data' else '')
            net = _number(row['net_observed'], 2)+' '+currency if row['observed_closed_count'] else '—'
            fields = ('robot', r.name, len(positions), len(pending), net, target, f'{pct:.8f}', action, tone)
            robots.append(fields + _observed_stop_risk(report, positions, pending) if version == 2 else fields)
        events = {e['id'] if 'id' in e else (e['country'], e['title']): (e['country'], e['title'])
                  for item in report['calendar'].values() for e in item['active_events']}
        alerts.extend(('alert', f'{ccy} · {title}', 'warning') for ccy, title in events.values())
        if not all(item['status'] == 'healthy' for item in report['calendar'].values()):
            alerts.append(('alert', 'Calendrier incomplet ou indisponible', 'warning'))
        elif not alerts:
            alerts.append(('alert', 'Aucune annonce majeure dans la fenêtre surveillée', 'ok'))
        if len(alerts) > 128:
            alerts = alerts[:127] + [('alert', 'Autres événements non affichés', 'warning')]
        if report['history']['status'] != 'covered':
            note = f'Score : {WINDOW} clôtures valides par robot · historique à vérifier'
        elif any(row['action'] == 'insufficient_data' for row in report['recommendations'].values()):
            note = f'Score : {WINDOW} clôtures valides par robot avant la revue hebdomadaire'
    rows = [(f'PO_DASHBOARD_V{version}', registry.login, registry.server, stamp, status,
             len(kpis), len(robots), len(alerts), note, run_id), *kpis, *robots, *alerts, ('end',)]
    return ''.join('\t'.join(_cell(x) for x in row)+'\n' for row in rows)


def publish_panel(directory: Path, text: str) -> None:
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n', dir=directory,
                                     prefix='.panel-', delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(text)
            handle.close()
            temporary.replace(directory / 'panel.tsv')
        finally:
            temporary.unlink(missing_ok=True)
