"""Daily portfolio inference and risk; no independent trade bootstrap."""
import numpy as np

B, BLOCK, SEED = 5000, 10, 6122026


def block_indices(n, horizon):
    # Reinitializing intentionally pairs the draws across every rule of a period.
    rng = np.random.default_rng(SEED)
    starts = rng.integers(0, n, size=(B, (horizon+BLOCK-1)//BLOCK), dtype=np.int32)
    return ((starts[:, :, None]+np.arange(BLOCK, dtype=np.int32)) % n).reshape(B, -1)[:, :horizon]


def boot(ret, ci_indices, mc_indices):
    x = np.asarray(ret)
    observed = x.mean()
    drawn = x[ci_indices].mean(axis=1)
    lo, hi = np.quantile(drawn, [.025, .975])
    p = (1+np.count_nonzero(drawn-observed >= observed))/(1+B)
    nav = np.cumprod(1+x[mc_indices], axis=1)
    peaks = np.maximum(1, np.maximum.accumulate(nav, axis=1))
    mdd = (1-nav/peaks).max(axis=1)
    ruin = int((nav.min(axis=1) <= .8).sum())
    terminal = np.quantile(nav[:, -1], [.05, .5, .95])
    return dict(mean_ci_low_bp=lo*1e4, mean_ci_high_bp=hi*1e4, p_one=p,
                ruin_count=ruin, ruin_prob=ruin/B, dd_mc_p50=np.median(mdd),
                dd_mc_p95=np.quantile(mdd,.95), terminal_p05=terminal[0],
                terminal_p50=terminal[1], terminal_p95=terminal[2])


def holm(p):
    p = np.asarray(p)
    if len(p) != 12:
        raise ValueError('Pre-registered family size changed')
    order = np.argsort(p)
    out = np.empty_like(p)
    out[order] = np.minimum(1, np.maximum.accumulate(p[order]*(len(p)-np.arange(len(p)))))
    return out


def pf(x):
    x = np.asarray(x)
    den = -x[x < 0].sum()
    return x[x > 0].sum()/den if den else np.nan


def stats(r, tr, years):
    x = r.to_numpy()
    nav = np.r_[1., np.cumprod(1+x)]
    dd = (1-nav/np.maximum.accumulate(nav)).max()
    cagr = nav[-1]**(1/years)-1
    sd, down = x.std(ddof=1), np.sqrt(np.mean(np.minimum(x, 0)**2))
    month = (1+r).groupby([r.index.year, r.index.month]).prod()-1
    half = (1+r).groupby([r.index.year, r.index.month > 6]).prod()-1
    return dict(days=len(x), active_days=tr.entry.dt.normalize().nunique(), n=len(tr),
                slots=len(x)*6, exp_trade_bp=tr.net.mean()*1e4, exp_day_bp=x.mean()*1e4,
                pf_trade=pf(tr.pnl_usd), pf_day=pf(x), sharpe=np.sqrt(252)*x.mean()/sd if sd else np.nan,
                sortino=np.sqrt(252)*x.mean()/down if down else np.nan, max_dd=dd,
                total=nav[-1]-1, cagr=cagr, calmar=cagr/dd if dd else np.nan,
                pos_month=int((month>0).sum()), months=len(month), pos_half=int((half>0).sum()),
                halves=len(half), worst_day=x.min(), best_day=x.max(), late=int(tr.late.sum()),
                roll_units=int(tr['roll'].sum()), mean_cost_bp=(tr.gross-tr.net).mean()*1e4)
