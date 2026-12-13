"""Local EUR/USD M15 price-direction model. Timestamps are UTC close times in ms."""
from math import cos, exp, hypot, isfinite, log, sin, sqrt, tau
from statistics import fmean, pstdev


QUARTER = 900_000
HOUR = 4 * QUARTER
DAY = 24 * HOUR
VERSION = 'eurusd-direction-1h-v1'
NAMES = ('return_15m_bp', 'return_1h_bp', 'return_4h_bp', 'rms_4h_bp', 'utc_sin', 'utc_cos')
PENALTY = .05


def _closes(book, first, last):
    p = tuple(book.get(t) for t in range(first, last + 1, QUARTER))
    if any(v is None or not isfinite(v) or v <= 0 for v in p):
        return None
    return p


def features(book, t):
    """Uses just 17 consecutive closed M15 prices; even the next bar is inaccessible."""
    if t % QUARTER:
        return None
    p = _closes(book, t - 16 * QUARTER, t)
    if p is None:
        return None
    past = [10000 * log(b / a) for a, b in zip(p, p[1:])]
    phase = tau * (t % DAY) / DAY
    return (past[-1], sum(past[-4:]), sum(past), hypot(*past)/4, sin(phase), cos(phase))


def label(book, t):
    p = _closes(book, t, t + HOUR)
    return None if p is None else int(p[-1] > p[0])


def samples(book, start, end):
    free = start
    for t in sorted(book):
        if t < free or t + HOUR >= end or t % HOUR != ((t // DAY) % 4) * QUARTER:
            continue
        x = features(book, t)
        y = label(book, t)
        if x is not None and y is not None:
            yield t, x, y
            free = t + HOUR


def _sigmoid(z):
    q = exp(-abs(z))
    return 1/(1+q) if z >= 0 else q/(1+q)


def fit(rows):
    """Minimize mean logistic loss + L2/2 on standardized slopes, no test observations."""
    examples = [(x, y) for _, x, y in rows]
    if {y for _, y in examples} != {0, 1} or any(
        len(x) != len(NAMES) or not all(map(isfinite, x)) for x, _ in examples
    ):
        raise ValueError('Need finite training vectors and both outcomes')
    columns = list(zip(*(x for x, _ in examples)))
    center = [fmean(c) for c in columns]
    scale = [pstdev(c) or 1.0 for c in columns]
    design = [(tuple((v-m)/s for v,m,s in zip(x, center, scale)), y) for x,y in examples]
    n = len(design)
    base = fmean(y for _,y in design)
    bias, weights = log(base/(1-base)), [0.0]*len(NAMES)
    # Upper bound on the Hessian eigenvalues incl. intercept (trace bound).
    step = 1/(.25*(1+len(weights)) + PENALTY)
    for iteration in range(1, 1501):
        g0, grad = 0., [0.]*len(weights)
        for x,y in design:
            residual = _sigmoid(bias + sum(a*b for a,b in zip(weights,x))) - y
            g0 += residual
            for j, value in enumerate(x):
                grad[j] += value * residual
        g0 /= n
        grad = [v/n + PENALTY*w for v,w in zip(grad,weights)]
        if max(map(abs, [g0, *grad])) < 1e-7:
            break
        weights = [w-step*g for w,g in zip(weights,grad)]
        bias -= step*g0
    else:
        raise ArithmeticError('Regularized fit did not converge')
    return dict(version=VERSION, symbol='EURUSD.pro', horizon_min=60, timeframe_min=15, price_basis='Last',
                features=list(NAMES), target='close_at_60min > close_now', center=center, scale=scale,
                weights=weights, intercept=bias, l2=PENALTY, training_count=n, iterations=iteration)


def probability(model, x):
    if model['version'] != VERSION or model['features'] != list(NAMES):
        raise ValueError('Unexpected direction model schema')
    arrays = (x, model['weights'], model['center'], model['scale'])
    if any(len(a) != len(NAMES) or not all(map(isfinite, a)) for a in arrays) or (
        not isfinite(model['intercept']) or min(model['scale']) <= 0
    ):
        raise ValueError('Invalid features or model coefficients')
    return _sigmoid(model['intercept'] + sum(w*(v-m)/s for v,w,m,s in zip(*arrays)))
