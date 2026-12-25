"""Filtre JEV pour les entrées d'un Forward : candidats du rapport testeur et règle figée.

Règle de validation (figée avant toute lecture des résultats, spec du 24/12/2026) :
JEV valide un ordre rempli si la probabilité « target_first » dépasse strictement
« stop_first » dans le bracket du côté de l'ordre. Les ordres non remplis sont
hors champ (aucun P&L). Aucun ordre réel n'est jamais passé ici.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import html as html_module
import math
import re
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

CAP_HOUR_MINUTE = (22, 45)  # 16:45 NY (EST) = 22:45 heure du rapport, constant sur novembre


@dataclass(frozen=True)
class Candidate:
    placed_cet: str
    decided_cet: str
    kind: str
    side: str
    entry: float
    sl: float
    tp: float
    filled: bool
    horizon_min: int


def _cells(row_html: str) -> list[str]:
    raw = re.findall(r'<td[^>]*>(.*?)</td>', row_html, re.S)
    return [html_module.unescape(re.sub(r'<[^>]+>', ' ', c)).strip() for c in raw]


def _horizon_min(decided_cet: str) -> int:
    decided = datetime.strptime(decided_cet, '%Y.%m.%d %H:%M:%S')
    cap = decided.replace(hour=CAP_HOUR_MINUTE[0], minute=CAP_HOUR_MINUTE[1], second=0)
    if cap <= decided:
        return 0
    return math.ceil((cap - decided).total_seconds() / 60)


def parse_orders(html_text: str) -> list[Candidate]:
    """Extraire les ordres stop d'entrée (candidats) de la table des ordres du rapport."""
    candidates: list[Candidate] = []
    for row_html in re.findall(r'<tr[^>]*>(.*?)</tr>', html_text, re.S):
        cells = _cells(row_html)
        if len(cells) != 11 or not re.match(r'^2026\.\d\d\.\d\d \d\d:\d\d:\d\d$', cells[0]):
            continue
        kind = cells[3]
        if 'stop' not in kind:
            continue  # sorties market, lignes balance, etc.
        filled = cells[9] == 'filled'
        candidates.append(Candidate(
            placed_cet=cells[0], decided_cet=cells[8] if filled else cells[0], kind=kind,
            side='long' if 'buy' in kind else 'short',
            entry=float(cells[5]), sl=float(cells[6]), tp=float(cells[7]),
            filled=filled, horizon_min=_horizon_min(cells[8] if filled else cells[0])))
    return candidates


def sl_tp_bp(last_price: float, sl: float, tp: float) -> tuple[float, float]:
    """Distances des barrières en % du prix courant de l'état (bp positifs, 2 décimales).

    La grammaire des questions attend des distances positives : le texte du
    scénario gère lui-même le sens (« below » pour un long, « above » pour un short).
    """
    sl_bp = round(abs(sl - last_price) / last_price * 10_000, 2)
    tp_bp = round(abs(tp - last_price) / last_price * 10_000, 2)
    return sl_bp, tp_bp


def validates(parsed: dict, side: str) -> bool:
    """Règle figée : P(target_first) > P(stop_first) sur le bracket du côté de l'ordre.

    Schéma réel de ctb.kairos.parse (probe.json du 24/12) : parsed[qid] =
    {'choice': …, 'probs': {'target_first': …, 'stop_first': …, 'neither': …}, 'confidence': …}.
    """
    bracket = parsed.get(f'{side}_bracket') or {}
    probs = bracket.get('probs') or {}
    target, stop = probs.get('target_first'), probs.get('stop_first')
    if not isinstance(target, (int, float)) or not isinstance(stop, (int, float)):
        return False
    return target > stop


def register_jev_116():
    """Enregistrer typesafe/jev-1.16 dans le registre du harnais, au runtime.

    Le jeu exact du registre est spécifié par tests/test_openrouter.py (1.14/1.13,
    contrat du harnais inchangé) ; le modèle demandé par le propriétaire (1.16)
    est ajouté ici pour la durée du filtre, sans élargir le contrat.
    """
    import ctb.models as cm
    existing = cm.MODELS.get('typesafe/jev-1.16')
    if existing is not None:
        return existing
    spec = cm.ModelSpec(
        provider='openrouter', label='Jev 1.16', vendor='TypeSafe via OpenRouter',
        key_env='OPENROUTER_API_KEY', base_url_env=None, default_base_url=cm.OPENROUTER_BASE_URL,
        model_env=None, default_model='typesafe/jev-1.16',
        max_questions=None, max_payload_bytes=32 * 1024 * 1024,
        retry_statuses=frozenset({429, 529, 502, 503, 504}), supports_news_return=False,
        key_url='https://openrouter.ai/settings/keys',
        key_hint='Use an OpenRouter API key. Requests are billed to your OpenRouter account.')
    cm.MODELS['typesafe/jev-1.16'] = spec
    return spec


def _num(text):
    return float(str(text).replace('\u202f', '').replace('\xa0', '').replace(' ', ''))


def summarize(candidates: list[Candidate], answer_rows: list[dict], deals_rows: list[tuple]) -> dict:
    """Croiser candidats × verdicts archivés × deals du rejeu ; totaux recalculés des archives.

    Un trade rempli sans réponse archivée est « unanswered » : exclu du total filtré
    et signalé par complete=False — jamais compté comme un refus.
    """
    ins = [r for r in deals_rows if r[3] == 'in']
    outs = [r for r in deals_rows if r[3] == 'out']
    fills = {}
    for opened, closed in zip(ins, outs):
        fills[opened[0]] = sum(_num(closed[i]) for i in (6, 7, 8))
    verdicts = {row['candidate']['decided_cet']: bool(row['verdict']) for row in answer_rows}
    taken, refuses, unanswered, unfiltered = [], [], [], 0.0
    for cand in candidates:
        if not cand.filled or cand.decided_cet not in fills:
            continue
        profit = fills[cand.decided_cet]
        unfiltered += profit
        if cand.decided_cet not in verdicts:
            unanswered.append(cand.decided_cet)
        elif verdicts[cand.decided_cet]:
            taken.append((cand.decided_cet, profit))
        else:
            refuses.append((cand.decided_cet, profit))
    return {'n_candidates': len(candidates), 'n_unfilled': sum(1 for c in candidates if not c.filled),
            'n_filled': len(fills), 'taken': taken, 'refuses': refuses, 'unanswered': unanswered,
            'complete': not unanswered,
            'unfiltered_net': round(unfiltered, 2), 'filtered_net': round(sum(p for _, p in taken), 2)}


# ---------------------------------------------------------------- état FX compact ---
# Le build_state standard (ctb.features) décrit un perp USDT-margined : funding, taker
# flow, liquidations — sans objet pour le FX spot et un instrument mal étiqueté.
# État compact documenté à la place, à partir de barres M1 exportées du lab.
PIP = 0.0001


@dataclass(frozen=True)
class Bar:
    start: datetime
    open: float
    high: float
    low: float
    close: float
    tick_volume: int
    spread_points: int | None


def load_bars(lines) -> list[Bar]:
    bars: list[Bar] = []
    for line in lines:
        if not line or line.startswith('time,'):
            continue
        t, o, h, low, c, vol, spread = line.split(',')
        bars.append(Bar(datetime.strptime(t, '%Y.%m.%d %H:%M:%S'), float(o), float(h), float(low),
                        float(c), int(vol), int(spread) if spread.strip() else None))
    return bars


def _aggregate(bars: list[Bar], minutes: int, as_of_cet: datetime, limit: int) -> list[dict]:
    """M1 → blocs de `minutes` ; le dernier bloc peut être partiel (coupé à as_of)."""
    buckets: dict[datetime, list[Bar]] = {}
    for b in bars:
        if b.start + timedelta(minutes=1) > as_of_cet:
            continue  # M1 encore en formation : exclu
        key = b.start.replace(minute=b.start.minute // minutes * minutes, second=0, microsecond=0)
        buckets.setdefault(key, []).append(b)
    blocks = []
    for key in sorted(buckets):
        group = buckets[key]
        blocks.append({'t': key.strftime('%Y.%m.%d %H:%M'), 'o': group[0].open, 'h': max(b.high for b in group),
                       'l': min(b.low for b in group), 'c': group[-1].close,
                       'partial': key + timedelta(minutes=minutes) > as_of_cet})
    return blocks[-limit:]


def _session(hour: int) -> str:
    if hour >= 23 or hour < 7:
        return 'asia'
    return 'london' if hour < 15 else 'new_york'


def build_fx_state(bars: list[Bar], as_of_cet: datetime, trade_plan: dict | None = None) -> dict | None:
    """État FX compact envoyé à JEV avec la question de barrières.

    Assemblé par ce script : seule la règle du garde (P(target)>P(stop)) est figée
    par le propriétaire, pas le contenu de l'état. AUCUNE fréquence empruntée :
    les fréquences d'autres études couvrent des issues postérieures (fuite dans un
    rejeu) et contrediraient le texte ANCHOR de la question — leur absence est
    l'état honnête. Un spread de 0 est un artefact du testeur : inconnu, pas une
    mesure. Série périmée (> 30 min depuis la dernière barre clôturée) : refusée.
    """
    closed = [b for b in bars if b.start + timedelta(minutes=1) <= as_of_cet]
    if not closed:
        return None
    last = closed[-1]
    if as_of_cet - (last.start + timedelta(minutes=1)) > timedelta(minutes=30):
        return None  # série périmée : aucun état silencieusement obsolète
    m15 = _aggregate(closed, 15, as_of_cet, 16)
    atr = [b['h'] - b['l'] for b in m15]  # les blocs partiels comptent : ce sont des mesures de fourchette
    state = {
        'instrument': 'EURUSD.pro (spot FX, OANDATMS-MT5 demo feed)',
        'as_of_utc': (as_of_cet - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ'),  # CET = UTC+1 en novembre
        'decision_timeframe': 'M15',
        'last_price': last.close,
        'spread_pips': round(last.spread_points / 10, 1) if last.spread_points else None,
        'session': _session(as_of_cet.hour),
        'recent': {'m15': m15, 'm60': _aggregate(closed, 60, as_of_cet, 8)},
        'volatility': {'atr15_pips': round(sum(atr) / len(atr) / PIP, 1)} if atr else None,
        'anchor_note': 'no historical base rates supplied: none available for these exact barriers and horizon',
        'notes': 'Compact state for a barrier question on a real order; no order flow, funding or liquidation data (spot FX).',
    }
    if trade_plan is not None:
        state['trade_plan'] = trade_plan
    return state
