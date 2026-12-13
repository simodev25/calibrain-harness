"""Backtest de la logique RECONSTRUITE de My AI Gold sur le vrai or (GOLD.pro H1).

Reproduit fidèlement la reconstruction fournie (app/MyAIGold_Reconstructed.mq5) :
  score = tanh(1.1*trend + 0.55*momentum + 0.35*biais)  -> seuil +/-0.35
  SL = 400*0.1 = $40   TP = 250*0.1 = $25   trailing declenche a +$16, distance $16
  lot = solde/300*0.01 (arrondi bas au pas)   session 15:00->11:00 UTC, max 2 positions
Entrées évaluées sur la dernière barre CLOSE (causal). Ce n'est PAS l'EA original.
"""
import json
import math
from collections import Counter
from pathlib import Path
import statistics

SRC = Path("research/ea_analysis/gold_H1.json")
CONTRACT = 100          # 100 oz par lot (XAUUSD)
UNIT = 0.1              # TKProfit/RST en unités de 0,1 prix
SL_PTS, TP_PTS = 400, 250
TRAIL_FROM, TRAIL_DIST, TRAIL_STEP = 160, 160, 5
THRESHOLD = 0.35
CAPITAL = 10000.0


def ema(vals, period):
    k = 2 / (period + 1)
    out, e = [], None
    for v in vals:
        e = v if e is None else v * k + e * (1 - k)
        out.append(e)
    return out


def rsi(vals, period=45):
    out, gains, losses = [None] * len(vals), 0.0, 0.0
    for i in range(1, len(vals)):
        ch = vals[i] - vals[i - 1]
        g, l = max(ch, 0.0), max(-ch, 0.0)
        if i <= period:
            gains += g; losses += l
            if i == period:
                ag, al = gains / period, losses / period
                out[i] = 100 - 100 / (1 + (ag / al if al else 999))
        else:
            ag = (ag * (period - 1) + g) / period
            al = (al * (period - 1) + l) / period
            out[i] = 100 - 100 / (1 + (ag / al if al else 999))
    return out


def atr(bars, period=14):
    trs, out = [], [None] * len(bars)
    for i, b in enumerate(bars):
        if i == 0:
            trs.append(b["h"] - b["l"])
        else:
            pc = bars[i - 1]["c"]
            trs.append(max(b["h"] - b["l"], abs(b["h"] - pc), abs(b["l"] - pc)))
        if i >= period:
            out[i] = sum(trs[i - period + 1:i + 1]) / period
    return out


def in_session(hour):
    return hour >= 15 or hour < 11


def run():
    data = json.loads(SRC.read_text())
    bars = [dict(t=b[0], o=b[1], h=b[2], l=b[3], c=b[4], spread=b[6]) for b in data["bars"]]
    closes = [b["c"] for b in bars]
    e21, e55, r45, a14 = ema(closes, 21), ema(closes, 55), rsi(closes, 45), atr(bars, 14)

    balance = CAPITAL
    positions = []          # chaque: dict(side, entry, sl, tp, lot, open_t, peak)
    trades = []
    pending = None
    for i in range(60, len(bars)):
        b = bars[i]
        hour = (b["t"] // 3600) % 24

        # gestion des positions ouvertes (SL/TP/trailing) avec high/low de la barre
        still = []
        for p in positions:
            exit_price = None
            dir_ = 1 if p["side"] == "buy" else -1
            fav = (b["h"] - p["entry"]) if dir_ > 0 else (p["entry"] - b["l"])
            # trailing
            if p["peak"] is None or fav > p["peak"]:
                p["peak"] = max(p["peak"] or fav, fav)
            if p["peak"] is not None and p["peak"] * dir_ * dir_ >= TRAIL_FROM * UNIT:
                if p["peak"] >= TRAIL_FROM * UNIT:
                    desired = (p["entry"] + dir_ * 0) if False else None
            # trailing stop move: once +16 favourable, stop = best -16
            if p["peak"] >= TRAIL_FROM * UNIT:
                best_price = p["entry"] + dir_ * p["peak"]
                new_sl = best_price - dir_ * TRAIL_DIST * UNIT
                if dir_ > 0 and new_sl > p["sl"] + TRAIL_STEP * UNIT - 1e-9:
                    p["sl"] = new_sl
                if dir_ < 0 and new_sl < p["sl"] - TRAIL_STEP * UNIT + 1e-9:
                    p["sl"] = new_sl
            # barre : SL prioritaire (conservateur)
            hit_sl = (b["l"] <= p["sl"]) if dir_ > 0 else (b["h"] >= p["sl"])
            hit_tp = (b["h"] >= p["tp"]) if dir_ > 0 else (b["l"] <= p["tp"])
            if hit_sl:
                exit_price = p["sl"]
            elif hit_tp:
                exit_price = p["tp"]
            if exit_price is not None:
                gross = dir_ * (exit_price - p["entry"]) * CONTRACT * p["lot"]
                cost = b["spread"] * 0.01 * CONTRACT * p["lot"] / 2  # demi-spread aller
                pnl = gross - cost
                balance += pnl
                trades.append(dict(side=p["side"], pnl=pnl, hold_h=(b["t"] - p["open_t"]) / 3600,
                                   win=pnl > 0, entry=p["entry"], exit=exit_price, lot=p["lot"]))
            else:
                still.append(p)
        positions = still

        # signaux sur la dernière barre close (i-1)
        if pending is None and len(positions) < 2 and in_session(hour) and a14[i - 1]:
            atr_v = a14[i - 1]
            trend = (e21[i - 1] - e55[i - 1]) / atr_v
            momentum = (closes[i - 1] - closes[i - 7]) / atr_v
            bias = (r45[i - 1] - 50) / 25 if r45[i - 1] is not None else 0.0
            score = math.tanh(1.10 * trend + 0.55 * momentum + 0.35 * bias)
            side = None
            if score > THRESHOLD and r45[i - 1] < 70:
                side = "buy"
            elif score < -THRESHOLD and r45[i - 1] > 30:
                side = "sell"
            if side and balance > 0:
                lot = math.floor((balance / 300.0) * 0.01 / 0.01) * 0.01
                lot = max(lot, 0.01)
                entry = b["o"]
                dir_ = 1 if side == "buy" else -1
                positions.append(dict(side=side, entry=entry, open_t=b["t"], peak=None, lot=lot,
                                      sl=entry - dir_ * SL_PTS * UNIT, tp=entry + dir_ * TP_PTS * UNIT))

    wins = [t for t in trades if t["win"]]
    losses = [t for t in trades if not t["win"]]
    gp = sum(t["pnl"] for t in wins)
    gl = -sum(t["pnl"] for t in losses)
    eq, peak, maxdd = CAPITAL, CAPITAL, 0.0
    for t in trades:
        eq += t["pnl"]; peak = max(peak, eq); maxdd = min(maxdd, eq / peak - 1)
    return dict(
        bars=len(bars), period=f"{data['bars'][0][0]}..{data['bars'][-1][0]}",
        trades=len(trades), wins=len(wins), losses=len(losses),
        win_rate=round(len(wins) / len(trades), 3) if trades else None,
        net_return=round(eq / CAPITAL - 1, 4), final_balance=round(eq, 2),
        profit_factor=round(gp / gl, 3) if gl else None,
        avg_win=round(statistics.fmean([t["pnl"] for t in wins]), 2) if wins else None,
        avg_loss=round(statistics.fmean([t["pnl"] for t in losses]), 2) if losses else None,
        max_dd=round(maxdd, 4),
        avg_hold_h=round(statistics.fmean([t["hold_h"] for t in trades]), 1) if trades else None,
        sides=dict(Counter(t["side"] for t in trades)),
        lot_median=round(statistics.median([t["lot"] for t in trades]), 3) if trades else None,
    )


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
