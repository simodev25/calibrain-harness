from dataclasses import replace

from ctb.smc.inputs import Candle
from ctb.smc.liquidity import Swing, liquidity, swings, sweeps
from ctb.smc.plan import StageInput, dealing_range, ote, stage
from ctb.smc.structure import breaks
from ctb.smc.zones import _atr, zones

K = 2
STEP = 900
T0 = 1_800_000_000
PIP = 0.1

# number of candles of the synthetic SELL scenario that produce each stage
SELL_STEPS = {
    "awaiting_sweep": 19,
    "awaiting_shift": 21,
    "awaiting_zone": 24,
    "awaiting_retrace": 27,
    "ready": 28,
}

# (open, close, high, low); a None high/low is derived from open/close +- 0.2
_RAW = [
    (99.0, 100.0), (100, 101), (101, 102), (102, 103), (103, 104),
    (104, 105, 105.2, None),                      # 5: swing high (BSL 105.2)
    (105, 97), (97, 90), (90, 83), (83, 76),
    (76, 70, None, 69.8),                         # 10: swing low (deep SSL 69.8)
    (70, 76), (76, 90), (90, 103),
    (103, 103.2, None, 102.8), (103.2, 103.5, None, 103.2),
    (103.5, 101.5, None, 101.0),                  # 16: swing low 101.0
    (101.5, 103.0), (103.0, 104.0),
    (104.3, 104.0, 105.6, 103.9),                 # 19: bearish sweep of 105.2, extreme 105.6 (no OB)
    (104.0, 103.5, 104.2, 103.4),
    (103.5, 102.8, 104.0, 100.6),                 # overlapping wicks: no FVG
    (102.8, 100.5, 103.5, 100.3),                 # 22: closes under 101.0 -> BOS bear
    (100.5, 100.0, 100.6, 99.8),
    (100.0, 97.0, 100.4, 96.8),                   # 24: middle of bear FVG
    (97.0, 96.5, 96.7, 96.4),                     # 25: completes FVG [96.7, 99.8]
    (96.5, 95.5, 96.6, 95.4),                     # 26: stays below the zone
    (95.5, 96.5, 96.9, 95.4),                     # 27: touches the zone
]


def _candles(raw=None) -> list[Candle]:
    out = []
    for i, r in enumerate(_RAW if raw is None else raw):
        o, c = r[0], r[1]
        h = r[2] if len(r) > 2 and r[2] is not None else max(o, c) + 0.2
        lo = r[3] if len(r) > 3 and r[3] is not None else min(o, c) - 0.2
        out.append(Candle(T0 + i * STEP, o, h, lo, c))
    return out


def sell_scenario(upto: str) -> StageInput:
    """StageInput for the synthetic SELL scenario, advanced to the step `upto`.

    `upto` is a key of SELL_STEPS (awaiting_sweep, awaiting_shift,
    awaiting_zone, awaiting_retrace, ready); the first SELL_STEPS[upto]
    candles are fed through the real swings/liquidity/sweeps/breaks/zones
    pipeline (swing k=2, htf_bias "bearish", pip 0.1, decimals 2).
    """
    c = _candles()[: SELL_STEPS[upto]]
    price = c[-1].close
    sw = swings(c, K)
    liq = liquidity({"15": c}, "15", price, c[-1].time)
    brk = breaks(c, K)
    return StageInput(
        htf_bias="bearish",
        chart=c,
        liquidity=liq,
        sweeps=sweeps(c, [s for s in sw if s.kind == "high"]),
        breaks=brk,
        zones=zones(c, brk, "15m", price),
        rng=dealing_range(sw, "15m"),
        price=price,
        pip=PIP,
        decimals=2,
        swing_k=K,
    )


def test_range_and_ote_match_exunu_sample():
    sw = [
        Swing("high", 3832.07, 1796909400, 3),
        Swing("low", 3641.37, 1796961600, 9),
    ]
    rng = dealing_range(sw, "4H")
    assert rng["high"] == 3832.07 and rng["low"] == 3641.37
    assert rng["equilibrium"] == 3736.72
    assert rng["from"] == 1796909400
    assert rng["highFrom"] == 1796909400 and rng["lowFrom"] == 1796961600
    assert rng["timeframe"] == "4H"
    assert ote(rng, "SELL", 2) == {"low": 3759.22, "high": 3792.03}
    assert ote(rng, "BUY", 2) == {"low": 3681.41, "high": 3714.22}


def test_range_needs_both_swings():
    assert dealing_range([Swing("high", 1.0, 1, 1)], "15m") is None
    assert dealing_range([], "15m") is None


def test_stage_progression():
    seen = []
    for name in SELL_STEPS:
        out = stage(sell_scenario(name))
        seen.append(out.stage)
        assert out.direction == "SELL"
        assert out.draw["primary"] is True
    assert seen == list(SELL_STEPS)


def test_stage_details_per_step():
    out = stage(sell_scenario("awaiting_sweep"))
    assert out.awaiting_sweep["price"] == 105.2 and out.shift["confirmed"] is False
    assert out.plan is None and out.zone is None

    out = stage(sell_scenario("awaiting_shift"))
    assert out.awaiting_sweep is None
    assert out.shift["confirmed"] is False and out.shift["kind"] is None
    assert out.shift["direction"] == "SELL"
    assert out.shift["sweepLevel"] == 105.2
    assert out.shift["raidExtreme"] == 105.6
    assert out.shift["sweepTime"] == out.shift["raidExtremeTime"] == T0 + 19 * STEP
    assert out.shift["confirmLevel"] == 101.0
    assert "Liquidity swept" in out.confluences

    out = stage(sell_scenario("awaiting_zone"))
    assert out.shift["confirmed"] is True and out.shift["kind"] in ("mss", "bos")
    assert out.zone is None and out.plan is None
    assert "Structure shift confirmed" in out.confluences

    out = stage(sell_scenario("ready"))
    assert out.zone["type"] == "fvg" and out.zone["bias"] == "bear"
    assert out.confluences[0] == "HTF bias aligned"


def test_plan_levels_sell():
    ctx = sell_scenario("awaiting_retrace")
    out = stage(ctx)
    zone, plan = out.zone, out.plan
    assert plan["entry"] == zone["bottom"] == 96.7
    buf = max(2 * PIP, 0.1 * _atr(ctx.chart))
    assert plan["sl"] == round(105.6 + buf, 2)
    assert plan["tp2"] == out.draw["price"] == 69.8
    risk = 105.6 + buf - 96.7
    assert plan["riskReward"] == round((96.7 - 69.8) / risk, 1)
    assert plan["tp2"] <= plan["tp1"] < plan["entry"]


def test_low_rr_rejected():
    ctx = sell_scenario("ready")
    shallow = {**ctx.liquidity[0], "price": 96.0, "side": "sell", "label": "SSL",
               "external": False, "state": "untapped"}
    ctx = replace(ctx, liquidity=[x for x in ctx.liquidity if x["side"] == "buy"] + [shallow])
    out = stage(ctx)
    assert out.plan is None
    assert out.stage == "awaiting_retrace"
    assert out.zone is not None


def test_sideways_is_no_direction():
    ctx = replace(sell_scenario("ready"), htf_bias="sideways")
    out = stage(ctx)
    assert out.stage == "no_direction"
    assert out.direction is None and out.draw is None and out.plan is None
    assert out.shift["confirmed"] is False
    assert out.confluences == []


def test_zone_from_shift_leg_is_eligible():
    ctx = sell_scenario("awaiting_zone")
    ob = {"type": "ob", "bias": "bear", "top": 105.6, "bottom": 103.9,
          "time": T0 + 19 * STEP, "timeframe": "15m", "primary": False}
    out = stage(replace(ctx, zones=[ob]))
    assert out.stage == "awaiting_retrace" and out.zone is ob
    older = {**ob, "time": T0 + 18 * STEP}
    assert stage(replace(ctx, zones=[older])).stage == "awaiting_zone"


def test_old_sweep_is_ignored():
    ctx = sell_scenario("awaiting_shift")
    assert stage(ctx).stage == "awaiting_shift"
    pad = [Candle(T0 + (100 + i) * STEP, 100.0, 100.2, 99.8, 100.0) for i in range(20)]
    old = replace(ctx, chart=ctx.chart + pad)
    out = stage(old)
    assert out.stage == "awaiting_sweep" and out.shift["confirmed"] is False


def test_sweep_of_level_already_closed_through_is_filtered():
    ctx = sell_scenario("awaiting_shift")
    assert stage(ctx).stage == "awaiting_shift"
    chart = list(ctx.chart)
    # swing high 105.2 (idx 5) is closed through at idx 17, before the sweep candle
    chart[17] = Candle(chart[17].time, 103.0, 105.5, 102.9, 105.4)
    out = stage(replace(ctx, chart=chart))
    assert out.stage == "awaiting_sweep"


def test_dealing_range_decimals_five():
    sw = [Swing("high", 1.0879, 10, 3), Swing("low", 1.07537, 20, 9)]
    rng = dealing_range(sw, "15m", 5)
    assert rng["equilibrium"] == 1.08163
    assert ote(rng, "SELL", 5) == {"low": 1.08311, "high": 1.08527}


def _tp1_ctx(extra):
    ctx = sell_scenario("ready")
    base = {**ctx.liquidity[0], "side": "sell", "label": "SSL", "external": False,
            "state": "untapped"}
    buy = [x for x in ctx.liquidity if x["side"] == "buy"]
    return replace(ctx, liquidity=buy + [{**base, "price": 69.8}] + [{**base, **e} for e in extra])


def test_tp1_is_level_between_entry_and_tp2():
    out = stage(_tp1_ctx([{"price": 96.6}, {"price": 60.0}]))
    assert out.plan["tp1"] == 96.6 and out.plan["tp2"] == 69.8


def test_forex_uses_the_next_zone_if_the_closest_fails():
    from ctb.smc.entry_costs import EntryCosts

    ctx = sell_scenario("awaiting_retrace")
    better = stage(ctx).zone
    near = {**better, "bottom": 95.6, "top": 96.2}
    draw = {**stage(ctx).draw, "price": 77.5}
    assert stage(replace(ctx, zones=[near, better], liquidity=[draw])).plan is None
    out = stage(replace(ctx, zones=[near, better], liquidity=[draw], entry_costs=EntryCosts(.01, 0, .01)))
    assert out.zone is better and out.plan["entry"] == 96.7
    assert out.plan["riskReward"] == 2.09  # (96.70 − 77.50 − .01) / (105.86 − 96.70 + .01)


def test_forex_rejects_near_tp1_even_if_tp2_passes():
    from ctb.smc.entry_costs import EntryCosts

    ctx = _tp1_ctx([{"price": 96.6}])
    assert stage(ctx).plan["riskReward"] == 3.0
    out = stage(replace(ctx, entry_costs=EntryCosts(.02, 0, .01)))
    assert out.stage == "awaiting_retrace" and out.zone and out.plan is None


def test_forex_crossed_zone_does_not_hide_an_untouched_limit():
    from ctb.smc.entry_costs import EntryCosts

    ctx = sell_scenario("awaiting_retrace")
    crossed = stage(ctx).zone
    alternative = {**crossed, "bottom": 98.10, "top": 99.80}
    kwargs = {"zones": [crossed, alternative], "price": 96.85}
    assert stage(replace(ctx, **kwargs)).plan["entry"] == 96.7
    out = stage(replace(ctx, **kwargs, entry_costs=EntryCosts(.02, 0, .01, bid=96.84, ask=96.86)))
    assert out.stage == "awaiting_retrace" and out.plan["entry"] == 98.1


def test_forex_net_ratio_is_symmetric_and_preserves_exact_threshold():
    from decimal import Decimal
    from ctb.smc.entry_costs import tp1_net_rr

    for direction, sl, tp1 in [("BUY", 1.099, 1.1023), ("SELL", 1.101, 1.0977)]:
        assert tp1_net_rr(direction, 1.1, sl, tp1, .0001, 0) == Decimal(2)
        assert tp1_net_rr(direction, 1.1, sl, tp1, .0001, .1) < 2
        assert tp1_net_rr(direction, 1.1, sl, tp1, .0001, None) is None


def test_tp1_skips_tapped_level():
    out = stage(_tp1_ctx([{"price": 96.6, "state": "tapped"}]))
    assert out.plan["tp1"] == out.plan["tp2"] == 69.8


def test_tp1_equals_tp2_without_level_between():
    out = stage(_tp1_ctx([{"price": 60.0}]))
    assert out.plan["tp1"] == out.plan["tp2"] == 69.8


def _ctx(raw, n):
    c = _candles(raw)[:n]
    price = c[-1].close
    sw = swings(c, K)
    brk = breaks(c, K)
    return StageInput("bearish", c, liquidity({"15": c}, "15", price, c[-1].time),
                      sweeps(c, [s for s in sw if s.kind == "high"]), brk,
                      zones(c, brk, "15m", price), dealing_range(sw, "15m"), price, PIP, 2, K)


def test_fvg_defining_candle_does_not_count_as_a_retest():
    formed = stage(_ctx(_RAW, 26))
    assert formed.zone["type"] == "fvg" and formed.plan is not None
    assert formed.stage == "awaiting_retrace"
    assert stage(_ctx(_RAW, 28)).stage == "ready"


def test_confirmed_level_is_the_broken_price_not_a_later_swing():
    ctx = _ctx(_RAW, 28)
    extra = [Candle(ctx.chart[-1].time + i * STEP, 96.6, 96.9, 96.5, 96.7) for i in (1, 2, 3)]
    assert stage(replace(ctx, chart=ctx.chart + extra)).shift["confirmLevel"] == 101.0


def test_raid_extreme_is_highest_high_between_sweep_and_break():
    raw = list(_RAW)
    raw[20] = (104.0, 103.5, 106.0, 103.4)        # higher wick after the sweep, still closes below 105.2
    out = stage(_ctx(raw, SELL_STEPS["awaiting_zone"]))
    assert out.shift["confirmed"] and out.shift["sweepLevel"] == 105.2
    assert out.shift["sweepTime"] == T0 + 19 * STEP
    assert (out.shift["raidExtreme"], out.shift["raidExtremeTime"]) == (106.0, T0 + 20 * STEP)


def test_sell_sweep_on_bullish_break_candle_is_ignored():
    ctx = sell_scenario("awaiting_zone")
    fake = {"kind": "mss", "time": T0 + 19 * STEP, "price": 104.0, "bias": "bull",
            "fromTime": T0 + 18 * STEP, "label": "MSS"}
    out = stage(replace(ctx, breaks=sorted(ctx.breaks + [fake], key=lambda b: b["time"])))
    assert out.stage == "awaiting_sweep"
