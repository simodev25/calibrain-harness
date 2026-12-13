"""One independent, symmetric M15 straddle. Prices and internal cash are cents."""
from dataclasses import dataclass


@dataclass(slots=True)
class Position:
    side: int
    entry: int
    stop: int
    target: int
    opened: int
    ounces: int
    trailing: bool = False
    gap: bool = False


@dataclass(slots=True, frozen=True)
class Trade:
    opened: int
    closed: int
    side: int
    entry: int
    exit: int
    ounces: int
    reason: str
    gap: bool

    @property
    def pnl(self):
        return self.side * (self.exit-self.entry) * self.ounces / 100


class Engine:
    def __init__(self, offset, *, low_first=True, spread_floor=20, spread_mult=1., slip=5,
                 sl=210, tp=1400, trail=210, step=10, compound=False):
        if min(offset, sl, tp, trail, step) <= 0 or min(spread_floor, slip) < 0 or spread_mult < 1:
            raise ValueError('Invalid strategy or cost configuration')
        self.offset, self.low_first = offset, low_first
        self.spread_floor, self.spread_mult, self.slip = spread_floor, spread_mult, slip
        self.sl, self.tp, self.trail, self.step = sl, tp, trail, step
        self.compound = compound
        self.pending = self.position = None
        self.expires = self.last = self.last_bid = self.last_ask = None
        self.cash = self.peak = 1_000_000  # $10k in cents
        self.dd = 0.
        self.pairs = self.margin_skips = self.gaps = self.rollovers = self.ambiguous_pairs = 0
        self.trades = []

    def _mark(self, eq):
        self.peak = max(self.peak, eq)
        self.dd = max(self.dd, (self.peak-eq) / self.peak)

    def _exit(self, t, price, reason):
        p = self.position
        self.cash += p.side * (price-p.entry) * p.ounces
        self.trades.append(Trade(p.opened, t, p.side, p.entry, price, p.ounces, reason, p.gap))
        self.position = None
        self._mark(self.cash)

    def _quote(self, t, bid, spr, jump, gap):
        ask = bid + spr
        if self.pending:
            buy, sell = self.pending
            if ask >= buy and bid <= sell:
                # There is no identified first fill; omit and count, never prefer buy.
                self.pending = None
                self.ambiguous_pairs += 1
                return
            if ask >= buy:
                side, trigger, touch = 1, buy, ask
            elif bid <= sell:
                side, trigger, touch = -1, sell, bid
            else:
                return
            self.pending = None  # explicit OCO; do not re-arm this minute
            entry = (touch if jump else trigger) + side*self.slip
            ounces = min(1500, self.cash * 12 // 1_000_000) if self.compound else 1
            # 1 centi-lot = 1 ounce, 5% margin, only one open position.
            if ounces < 1 or entry*ounces > 20*self.cash:
                self.margin_skips += 1
                return
            self.position = Position(side, entry, trigger-side*self.sl, trigger+side*self.tp, t, ounces, gap=gap)
            self._mark(self.cash-(spr+self.slip)*ounces)
            # At the instant of triggering, a spread larger than the bracket can hit SL.
            opposite = (touch if jump else trigger) - side*spr
            if side*(opposite-self.position.stop) <= 0:
                self._exit(t, opposite-side*self.slip, 'stop')
                return
        p = self.position
        if p is None:
            return
        side = p.side
        q = bid if side==1 else ask
        if side*(q-p.stop) <= 0:
            self._exit(t, (q if jump else p.stop)-side*self.slip, 'trailing' if p.trailing else 'stop')
        elif side*(q-p.target) >= 0:
            self._exit(t, p.target, 'target')  # limit, no improvement modeled
        else:
            self._mark(self.cash + side*(q-p.entry)*p.ounces)
            if side*(q-p.entry) >= self.trail:
                new_stop = q-side*self.trail
                if side*(new_stop-p.stop) >= self.step:
                    p.stop, p.trailing = new_stop, True

    def minute(self, t, op, hi, lo, close, spread):
        """On a continuous within-minute segment, stops fill at crossing + slippage.

        At the opening quote of each minute there can instead be a price jump.
        Trail only at visited nodes. Times of OHLC events have minute resolution.
        """
        if self.last is not None and t <= self.last:
            raise ValueError('Nonchronological replay')
        gap = self.last is not None and t-self.last > 60
        new_day = self.last is not None and t//86400 != self.last//86400
        if gap:
            self.gaps += 1
            if self.position:
                self.position.gap = True
        if self.position and new_day:
            self.rollovers += 1
        spr = max(self.spread_floor, int(spread*self.spread_mult + .5))
        cutoff = t % 86400 >= 22*3600
        if self.pending and (t >= self.expires or cutoff or new_day):
            self.pending = None
        # Brackets already on the book get the first available opening price.
        occupied_open = self.position is not None
        if self.position or self.pending:
            self._quote(t, op, spr, True, gap)
        if self.position and (cutoff or new_day):
            side = self.position.side
            self._exit(t, (op if side==1 else op+spr)-side*self.slip, 'session')
        if not occupied_open and not self.position and not cutoff and not t % 900:
            self.pending = (op+spr+self.offset, op-self.offset)
            self.expires = t+900
            self.pairs += 1
        self.last, self.last_bid, self.last_ask = t, close, close+spr
        if self.pending and hi+spr < self.pending[0] and lo > self.pending[1]:
            return
        if self.position or self.pending:
            for price in ((lo, hi, close) if self.low_first else (hi, lo, close)):
                self._quote(t, price, spr, False, False)
                if not self.position and not self.pending:
                    break

    def finish(self):
        self.pending = None
        if self.position:
            side = self.position.side
            self._exit(self.last, (self.last_bid if side==1 else self.last_ask)-side*self.slip, 'end')
