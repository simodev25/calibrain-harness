"""Early B sell confirmation from *completed* M15 bars (E169–E175)."""
from bisect import bisect_left


class SellConfirmation:
    def __init__(self, rows):
        self.starts, self.lows, self.closes = [], [], []
        for t, _, _, low, close, _, volume in rows.values():
            if not volume:
                continue
            start = t - t % 900
            if not self.starts or self.starts[-1] != start:
                self.starts.append(start)
                self.lows.append(low)
                self.closes.append(close)
            else:
                self.lows[-1] = min(self.lows[-1], low)
                self.closes[-1] = close

    def broken_after(self, now, anchor_hour, pivot):
        """The last close breaks a higher trough formed after the anchor H1.

        Two bars on either side confirm the trough *before* the breaking
        bar. An earlier close below it spends the signal. In particular a
        wick below the trough and the unfinished decision bar do not count.
        """
        i = bisect_left(self.starts, now - now % 900) - 1
        first = max(2, bisect_left(self.starts, anchor_hour + 3600))
        for j in range(first, i - 2):
            low = self.lows[j]
            if (pivot < low and self.closes[i] < low and
                    low < min(self.lows[j-2], self.lows[j-1], self.lows[j+1], self.lows[j+2]) and
                    min(self.closes[j+1:i]) >= low):
                return True
        return False
