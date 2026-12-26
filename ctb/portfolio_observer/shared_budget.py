"""Registry-driven demo risk allocations (SBG3). No signals, orders, or executable pauses."""
from dataclasses import dataclass
from fractions import Fraction
import math
import re

from .ledger import LOGIN, SERVER, Registry
from .policy import REFERENCE_BUDGET, THRESHOLD, WINDOW

CAP_UNITS, TTL_MS, MAX_ROBOTS = 4_000_000, 90_000, 9  # millionths of a percentage point — 4.00 % (principal 24/12)
WIRE_CURRENCY = 'EUR'
JOURNAL_SEAL, JOURNAL_SLOTS = 202612240301, 64
_STAMP = re.compile(r'[1-9][0-9]{12}')


@dataclass(frozen=True)
class BudgetScope:
    login: int
    server: str
    currency: str
    max_robots: int = MAX_ROBOTS
    cap_units: int | None = None  # None = shared global CAP_UNITS (OANDA default)

    @property
    def resolved_cap_units(self) -> int:
        return CAP_UNITS if self.cap_units is None else self.cap_units


OANDA_SCOPE = BudgetScope(LOGIN, SERVER, WIRE_CURRENCY)


@dataclass(frozen=True)
class SharedBudget:
    issued_ms: int
    broker_ms: int
    mode: str
    targets: dict[tuple[int, str], int]
    cap_units: int = CAP_UNITS


def _count(n: int, limit: int = MAX_ROBOTS) -> int:
    if type(n) is not int or not 1 <= n <= limit:
        raise ValueError(f'nombre de robots hors 1 à {limit}')
    return n


def neutral_units(n: int, limit: int = MAX_ROBOTS, cap_units: int = CAP_UNITS) -> int:
    return cap_units // _count(n, limit)


def _spread(n: int, limit: int = MAX_ROBOTS, cap_units: int = CAP_UNITS) -> int:
    """Enveloppe totale de réallocation : cap × min(0,10×n, 0,30) — le 0,30 limite
    le glissement cumulé; identique au step du policy (cap×min(0,10, 0,30/n)) × n.
    L'ancienne forme min(200_000×n, 600_000) était le cas particulier cap=2 M."""
    return int(cap_units * min(0.10 * _count(n, limit), 0.30))


def unit_bounds(n: int, limit: int = MAX_ROBOTS, cap_units: int = CAP_UNITS) -> tuple[int, int]:
    s = _spread(n, limit, cap_units)
    return (cap_units - s) // n, (cap_units + s) // n


def members(registry: Registry, *, scope: BudgetScope = OANDA_SCOPE) -> dict[tuple[int, str], str]:
    """One (magic, symbol) per robot, in registry order."""
    if (registry.login, registry.server) != (scope.login, scope.server):
        raise ValueError('registre démo attendu requis')
    owners = dict(registry.owners)
    names = [r.name for r in registry.robots]
    _count(len(owners), scope.max_robots)
    per_name = {}
    for (magic, symbol), name in owners.items():
        per_name.setdefault(name, set()).add(symbol)
    if sorted(per_name) != sorted(names) or any(len(symbols) != 1 for symbols in per_name.values()):
        raise ValueError('un symbole par robot requis pour le budget partagé')
    for magic, symbol in owners:
        if type(magic) is not int or not 10**9 <= magic < 10**10:
            raise ValueError('magic à 10 chiffres requis')
    order = {name: i for i, name in enumerate(names)}
    return dict(sorted(owners.items(), key=lambda item: order[item[1]]))


def build_budget(registry: Registry, report: dict, issued_ms: int, *, broker_ms: int,
                 scope: BudgetScope = OANDA_SCOPE) -> SharedBudget:
    owners = members(registry, scope=scope)
    n = len(owners)
    cap = scope.resolved_cap_units
    reference = f'{cap / 1_000_000:.2f}'
    if (report.get('observation_only') is not True or report.get('currency') != scope.currency or
            report.get('as_of_utc_ms') != issued_ms or any(type(t) is not int or not 10**12 <= t < 10**13
                                                        for t in (issued_ms, broker_ms))):
        raise ValueError('devise du relevé démo ou horodatage invalide')
    neutral = neutral_units(n, scope.max_robots, cap)
    targets = dict.fromkeys(owners, neutral)
    if report['history']['status'] != 'covered':
        return SharedBudget(issued_ms, broker_ms, 'neutral', targets, cap)
    scores = {}
    for key, name in owners.items():
        row = report['recommendations'][name]
        score = row['score_R']
        if score is not None and (type(score) not in (int, float) or not math.isfinite(score) or
                                  row['review_measured_count'] != WINDOW):
            raise ValueError('score non mesuré sur la fenêtre exigée')
        scores[key] = score
    losers = {k for k, v in scores.items() if v is not None and v < -THRESHOLD}
    winners = {k for k, v in scores.items() if v is not None and v > THRESHOLD}
    s = _spread(n, scope.max_robots, cap)
    gain = min(Fraction(1), Fraction(len(losers), len(winners))) if winners else Fraction(0)
    for key in owners:
        exact = (Fraction(cap - s, n) if key in losers else
                 Fraction(cap, n) + Fraction(s, n) * gain if key in winners else Fraction(cap, n))
        units = math.floor(exact)
        expected = report['recommendations'][owners[key]]['budgets'][reference]['target_pct']
        if type(expected) not in (int, float) or not math.isfinite(expected) or abs(units - expected*1_000_000) > 1:
            raise ValueError('allocation différente de la politique')
        targets[key] = units
    low, high = unit_bounds(n, scope.max_robots, cap)
    if any(not low <= u <= high for u in targets.values()) or sum(targets.values()) > cap:
        raise ValueError('allocation hors bornes ou supérieure au budget global')
    return SharedBudget(issued_ms, broker_ms, 'neutral' if set(targets.values()) == {neutral} else 'scored', targets, cap)


def encode_budget(budget: SharedBudget, *, scope: BudgetScope = OANDA_SCOPE) -> str:
    head = (f'SBG3\t{scope.login}\t{scope.server}\t{scope.currency}\t{budget.issued_ms}\t{budget.cap_units}\t{budget.mode}\t{budget.broker_ms}'
            f'\t{len(budget.targets)}')
    rows = (f'{magic}\t{symbol}\t{units}' for (magic, symbol), units in budget.targets.items())
    return '\n'.join((head, *rows, 'END'))+'\n'


class BudgetReader:
    """Independent wire verifier for Python tools and qualification fixtures."""
    def __init__(self, expected: dict[tuple[int, str], str], *, scope: BudgetScope = OANDA_SCOPE):
        self.scope = scope
        self.members = list(expected)
        _count(len(self.members), scope.max_robots)
        self.snapshot = None

    def accept(self, wire: str, now_ms: int, magic: int, symbol: str, *, broker_now_ms: int) -> int:
        cap = self.scope.resolved_cap_units
        if not isinstance(wire, str) or not wire.endswith('\n') or len(wire) > 1024:
            raise ValueError('allocation tronquée ou trop grande')
        lines = wire.splitlines()
        head = lines[0].split('\t') if lines else []
        if (len(head) != 9 or head[:4] != ['SBG3', str(self.scope.login), self.scope.server, self.scope.currency]
                or not _STAMP.fullmatch(head[4]) or
                not _STAMP.fullmatch(head[7]) or head[5] != str(cap) or head[6] not in ('neutral', 'scored') or
                not re.fullmatch(r'[1-9][0-9]?', head[8])):
            raise ValueError('allocation incompatible avec le compte démo attendu')
        n = int(head[8])
        if lines[-1] != 'END' or len(lines) != n+2 or n != len(self.members):
            raise ValueError('allocation complète requise')
        stamp, broker_ms = int(head[4]), int(head[7])
        if not (0 <= now_ms-stamp <= TTL_MS and 0 <= broker_now_ms-broker_ms <= TTL_MS):
            raise ValueError('allocation datée du futur ou périmée')
        low, high = unit_bounds(n, self.scope.max_robots, cap)
        targets = {}
        for line in lines[1:-1]:
            fields = line.split('\t')
            if (len(fields) != 3 or not re.fullmatch(r'[1-9][0-9]{9}', fields[0]) or
                    not re.fullmatch(r'[1-9][0-9]{0,6}', fields[2])):
                raise ValueError('ligne allocation invalide')
            key, units = (int(fields[0]), fields[1]), int(fields[2])
            if key in targets or not low <= units <= high:
                raise ValueError('doublon ou cible hors bornes')
            targets[key] = units
        if list(targets) != self.members or sum(targets.values()) > cap:
            raise ValueError('registre, ordre ou plafond invalide')
        if (magic, symbol) not in targets:
            raise ValueError('robot absent du registre')
        if head[6] == 'neutral' and set(targets.values()) != {neutral_units(n, self.scope.max_robots, cap)}:
            raise ValueError('allocation neutre non uniforme')
        budget = SharedBudget(stamp, broker_ms, head[6], targets)
        if self.snapshot and (stamp < self.snapshot.issued_ms or
                              (stamp == self.snapshot.issued_ms and budget != self.snapshot)):
            raise ValueError('allocation modifiée ou régressive à la même séquence')
        self.snapshot = budget
        return targets[magic, symbol]
