"""Finite, demo-only risk allocations. No signals, orders, or executable pauses."""
from dataclasses import dataclass
from decimal import Decimal, ROUND_FLOOR
import math
import re

from .ledger import LOGIN, SERVER, Registry
from .policy import REFERENCE_BUDGET, THRESHOLD, WINDOW  # la fenetre de mesure suit la politique vivante
# SBG2 : format wire gele au cap 2 M (le garde SBG3 n'y touche plus) ; la report contract reste la politique vivante.

CAP_UNITS, TTL_MS = 2_000_000, 90_000  # millionths of a percentage point
JOURNAL_SEAL, JOURNAL_SLOTS = 202612230203, 64
MEMBERS = {(2026122010, 'GOLD.pro'): 'GoldForward', (2026122007, 'EURUSD.pro'): 'EURUSDForward',
           (2026122108, 'GBPUSD.pro'): 'GBPUSDForward'}
_NEUTRAL = CAP_UNITS // len(MEMBERS)


@dataclass(frozen=True)
class ExecutionBudget:
    issued_ms: int
    broker_ms: int
    mode: str
    targets: dict[tuple[int, str], int]


def build_budget(registry: Registry, report: dict, issued_ms: int, *, broker_ms: int) -> ExecutionBudget:
    if (registry.login, registry.server, registry.owners) != (LOGIN, SERVER, MEMBERS):
        raise ValueError('registre des trois Forward démo requis')
    if (report.get('observation_only') is not True or report.get('currency') != 'EUR' or
            report.get('as_of_utc_ms') != issued_ms or any(type(t) is not int or not 10**12 <= t < 10**13
                                                        for t in (issued_ms, broker_ms))):
        raise ValueError('relevé démo EUR ou horodatage invalide')
    targets = dict.fromkeys(MEMBERS, _NEUTRAL)
    if report['history']['status'] != 'covered':
        return ExecutionBudget(issued_ms, broker_ms, 'neutral', targets)

    for key, name in MEMBERS.items():
        row = report['recommendations'][name]
        score = row['score_R']
        if score is None:
            continue
        if (type(score) not in (int, float) or not math.isfinite(score) or
                row['review_measured_count'] != WINDOW):
            raise ValueError('score non mesuré sur la fenêtre exigée')
        expected = row['budgets']['2.00']['target_pct']
        if type(expected) not in (int, float) or not math.isfinite(expected):
            raise ValueError('allocation non finie')
        units = int((Decimal(str(expected))*1_000_000).to_integral_value(rounding=ROUND_FLOOR))
        if not 466_666 <= units <= 866_666:
            raise ValueError('allocation hors de la plage de cette politique')
        targets[key] = units
    if sum(targets.values()) > CAP_UNITS:
        raise ValueError('allocation supérieure au budget global')
    return ExecutionBudget(issued_ms, broker_ms, 'neutral' if set(targets.values()) == {_NEUTRAL} else 'scored', targets)


def encode_budget(budget: ExecutionBudget) -> str:
    head = f'SBG2\t{LOGIN}\t{SERVER}\tEUR\t{budget.issued_ms}\t{CAP_UNITS}\t{budget.mode}\t{budget.broker_ms}'
    rows = (f'{magic}\t{symbol}\t{budget.targets[magic, symbol]}' for magic, symbol in MEMBERS)
    return '\n'.join((head, *rows, 'END'))+'\n'


class BudgetReader:
    """Independent wire verifier for Python tools and qualification fixtures."""
    def __init__(self):
        self.snapshot = None

    def accept(self, wire: str, now_ms: int, magic: int, symbol: str, *, broker_now_ms: int) -> int:
        if not isinstance(wire, str) or not wire.endswith('\n') or len(wire) > 1024:
            raise ValueError('allocation tronquée ou trop grande')
        lines = wire.splitlines()
        if len(lines) != 5 or lines[-1] != 'END':
            raise ValueError('allocation complète requise')
        head = lines[0].split('\t')
        if (len(head) != 8 or head[:4] != ['SBG2', str(LOGIN), SERVER, 'EUR'] or
                not re.fullmatch(r'[1-9][0-9]{12}', head[4]) or not re.fullmatch(r'[1-9][0-9]{12}', head[7]) or
                head[5] != str(CAP_UNITS) or head[6] not in ('neutral', 'scored')):
            raise ValueError('allocation démo EUR incompatible')
        stamp, broker_ms = int(head[4]), int(head[7])
        if not (0 <= now_ms-stamp <= TTL_MS and 0 <= broker_now_ms-broker_ms <= TTL_MS):
            raise ValueError('allocation datée du futur ou périmée')
        targets = {}
        for line in lines[1:-1]:
            fields = line.split('\t')
            if len(fields) != 3 or not re.fullmatch(r'[0-9]{10}', fields[0]) or not re.fullmatch(r'[0-9]{6}', fields[2]):
                raise ValueError('ligne allocation invalide')
            key, units = (int(fields[0]), fields[1]), int(fields[2])
            if key not in MEMBERS or key in targets or not 466_666 <= units <= 866_666:
                raise ValueError('robot, doublon ou cible invalide')
            targets[key] = units
        if targets.keys() != MEMBERS.keys() or (magic, symbol) not in targets or sum(targets.values()) > CAP_UNITS:
            raise ValueError('registre ou plafond invalide')
        if head[6] == 'neutral' and set(targets.values()) != {_NEUTRAL}:
            raise ValueError('allocation neutre non uniforme')
        budget = ExecutionBudget(stamp, broker_ms, head[6], targets)
        if self.snapshot and (stamp < self.snapshot.issued_ms or
                (stamp == self.snapshot.issued_ms and budget != self.snapshot)):
            raise ValueError('allocation modifiée ou régressive à la même séquence')
        self.snapshot = budget
        return targets[magic, symbol]
