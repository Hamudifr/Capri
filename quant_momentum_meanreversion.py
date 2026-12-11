#!/usr/bin/env python3
"""
CAPRI MOMENTUM & MEAN-REVERSION ENGINE
======================================
This engine covers momentum and mean-reversion trading strategies —
the quantitative methods for exploiting trend continuation and
price reversion in asset markets. It builds and validates
time-series momentum, cross-sectional momentum, mean-reversion
signals, momentum crash risk, reversal strategies, and signal
combination.

  1. TIME-SERIES MOMENTUM — build time-series momentum strategies.
     Compute trend signals, momentum returns, and persistence.

  2. CROSS-SECTIONAL MOMENTUM — build cross-sectional momentum.
     Rank assets by past returns, form long-short portfolios,
     and evaluate momentum returns.

  3. MEAN-REVERSION SIGNALS — build mean-reversion strategies.
     Compute z-score signals, Bollinger-band logic, and evaluate
     reversion returns.

  4. MOMENTUM CRASH RISK — analyze momentum crash risk. Model
     crash periods, downside semi-deviation, and crash-adjusted
     momentum returns.

  5. REVERSAL STRATEGIES — build short-term reversal strategies.
     Compute reversal signals, evaluate reversal returns, and
     analyze reversal robustness.

  6. MOMENTUM DECAY — analyze momentum decay across horizons.
     Evaluate momentum signal strength at multiple lookbacks.

  7. SIGNAL COMBINATION — combine momentum and reversion signals.
     Blend time-series momentum, cross-sectional momentum, and
     mean-reversion into a composite strategy.

  8. MOMENTUM & MEAN-REVERSION DASHBOARD — time-series
     momentum, cross-sectional momentum, mean-reversion, crash
     risk, reversal, momentum decay, signal combination.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. TIME-SERIES MOMENTUM
# ============================================================================

def time_series_momentum(prices: np.ndarray,
                         lookback: int = 12) -> dict:
    """Build time-series momentum (TSMOM) strategies.

    prices: (n_periods, n_assets) asset prices
    lookback: momentum lookback period"""
    prices = np.asarray(prices, dtype=float)
    n_periods, n_assets = prices.shape

    # returns
    returns = np.zeros_like(prices)
    returns[1:] = np.diff(prices, axis=0) / prices[:-1]

    # TSMOM signal: sign of past lookback return
    signals = np.zeros_like(prices)
    for t in range(lookback, n_periods):
        past_ret = prices[t, :] / prices[t - lookback, :] - 1
        signals[t, :] = np.sign(past_ret)

    # strategy returns: position * next-period return
    strat_returns = np.zeros(n_periods)
    for t in range(lookback, n_periods - 1):
        pos = signals[t, :]
        strat_returns[t + 1] = np.mean(pos * returns[t + 1, :])

    # long-only TSMOM
    long_only = np.zeros(n_periods)
    for t in range(lookback, n_periods - 1):
        pos = np.where(signals[t, :] > 0, 1.0, 0.0)
        if np.sum(pos) > 0:
            long_only[t + 1] = np.mean(pos * returns[t + 1, :])

    sharpe = strat_returns[lookback:].mean() / strat_returns[lookback:].std(ddof=1) * math.sqrt(252) if strat_returns[lookback:].std(ddof=1) > 0 else 0
    long_sharpe = long_only[lookback:].mean() / long_only[lookback:].std(ddof=1) * math.sqrt(252) if long_only[lookback:].std(ddof=1) > 0 else 0

    # momentum persistence (autocorrelation of the trend series)
    trend = np.array([np.mean(prices[t, :] / prices[t - lookback, :] - 1)
                      for t in range(lookback, n_periods)])
    if len(trend) > 1 and np.std(trend[:-1]) > 0:
        trend_autocorr = float(np.corrcoef(trend[:-1], trend[1:])[0, 1])
    else:
        trend_autocorr = 0.0

    return {
        "signals": signals,
        "strat_returns": strat_returns,
        "long_only_returns": long_only,
        "sharpe": float(sharpe),
        "long_sharpe": float(long_sharpe),
        "total_return": float(np.prod(1 + strat_returns[lookback:]) - 1),
        "trend_autocorr": trend_autocorr,
        "win_rate": float(np.mean(strat_returns[lookback:] > 0) * 100),
    }


# ============================================================================
# 2. CROSS-SECTIONAL MOMENTUM
# ============================================================================

def cross_sectional_momentum(prices: np.ndarray,
                             lookback: int = 12,
                             n_groups: int = 5) -> dict:
    """Build cross-sectional momentum (CSMOM) strategies.

    prices: (n_periods, n_assets) asset prices
    lookback: momentum lookback period
    n_groups: number of ranking groups"""
    prices = np.asarray(prices, dtype=float)
    n_periods, n_assets = prices.shape

    returns = np.zeros_like(prices)
    returns[1:] = np.diff(prices, axis=0) / prices[:-1]

    # momentum rank by past lookback return
    momentum_rank = np.zeros((n_periods, n_assets))
    for t in range(lookback, n_periods):
        past_ret = prices[t, :] / prices[t - lookback, :] - 1
        momentum_rank[t, :] = np.argsort(np.argsort(past_ret))

    # long-short: top group minus bottom group
    ls_returns = np.zeros(n_periods)
    for t in range(lookback, n_periods - 1):
        top = momentum_rank[t, :] >= n_groups - 1
        bottom = momentum_rank[t, :] == 0
        top_ret = np.mean(returns[t + 1, :][top]) if np.any(top) else 0
        bottom_ret = np.mean(returns[t + 1, :][bottom]) if np.any(bottom) else 0
        ls_returns[t] = top_ret - bottom_ret

    # group returns
    group_rets = {f"Q{i+1}": np.zeros(n_periods) for i in range(n_groups)}
    for t in range(lookback, n_periods - 1):
        for g in range(n_groups):
            idx = momentum_rank[t, :] == g
            if np.any(idx):
                group_rets[f"Q{g+1}"][t] = np.mean(returns[t + 1, :][idx])

    sharpe = ls_returns[lookback:].mean() / ls_returns[lookback:].std(ddof=1) * math.sqrt(252) if ls_returns[lookback:].std(ddof=1) > 0 else 0

    # monotonicity: correlation between group rank and mean return
    group_means = [np.mean(group_rets[f"Q{i+1}"][lookback:]) for i in range(n_groups)]
    ranks = np.arange(1, n_groups + 1)
    monotonicity = float(np.corrcoef(ranks, group_means)[0, 1]) if np.std(group_means) > 0 else 0.0

    return {
        "ls_returns": ls_returns,
        "group_returns": group_rets,
        "sharpe": float(sharpe),
        "total_return": float(np.prod(1 + ls_returns[lookback:]) - 1),
        "monotonicity": monotonicity,
        "group_mean_returns": [float(r) for r in group_means],
    }


# ============================================================================
# 3. MEAN-REVERSION SIGNALS
# ============================================================================

def mean_reversion_signals(prices: np.ndarray,
                           window: int = 20,
                           entry_z: float = 2.0) -> dict:
    """Build mean-reversion strategies using z-score signals.

    prices: (n_periods, n_assets) asset prices
    window: rolling window for moving average and std
    entry_z: z-score threshold to enter a position"""
    prices = np.asarray(prices, dtype=float)
    n_periods, n_assets = prices.shape

    # rolling mean and std
    ma = np.zeros_like(prices)
    std = np.zeros_like(prices)
    for t in range(window, n_periods):
        ma[t, :] = np.mean(prices[t - window:t, :], axis=0)
        std[t, :] = np.std(prices[t - window:t, :], axis=0, ddof=1)

    # z-score
    z = np.zeros_like(prices)
    z[window:] = (prices[window:] - ma[window:]) / (std[window:] + 1e-10)

    # positions: short when z > entry_z, long when z < -entry_z
    # exit when z crosses back through zero
    positions = np.zeros_like(prices)
    for t in range(window, n_periods):
        for a in range(n_assets):
            if positions[t - 1, a] == 0:
                if z[t, a] > entry_z:
                    positions[t, a] = -1
                elif z[t, a] < -entry_z:
                    positions[t, a] = 1
            else:
                if positions[t - 1, a] < 0 and z[t, a] < 0:
                    positions[t, a] = 0
                elif positions[t - 1, a] > 0 and z[t, a] > 0:
                    positions[t, a] = 0
                else:
                    positions[t, a] = positions[t - 1, a]

    # returns
    asset_returns = np.zeros_like(prices)
    asset_returns[1:] = np.diff(prices, axis=0) / prices[:-1]

    # position at time t earns the return from t to t+1
    strat_returns = np.zeros(n_periods)
    for t in range(window, n_periods - 1):
        strat_returns[t] = np.mean(positions[t, :] * asset_returns[t + 1, :])

    seg = strat_returns[window:]
    std_r = np.std(seg, ddof=1) if len(seg) > 1 and np.std(seg, ddof=1) > 0 else 1.0
    sharpe = float(seg.mean() / std_r * math.sqrt(252))
    total_ret = float(np.prod(1 + seg) - 1)

    # trade count: position changes
    n_trades = int(np.sum(np.abs(np.diff(positions, axis=0)) > 0))

    return {
        "z_scores": z,
        "positions": positions,
        "strat_returns": strat_returns,
        "sharpe": sharpe,
        "total_return": total_ret,
        "win_rate": float(np.mean(seg > 0) * 100),
        "n_trades": n_trades,
    }


# ============================================================================
# 4. MOMENTUM CRASH RISK
# ============================================================================

def momentum_crash_risk(momentum_returns: np.ndarray,
                        market_returns: np.ndarray) -> dict:
    """Analyze momentum crash risk.

    momentum_returns: (n_periods,) momentum strategy returns
    market_returns: (n_periods,) market returns"""
    momentum_returns = np.asarray(momentum_returns, dtype=float)
    market_returns = np.asarray(market_returns, dtype=float)

    # crash periods: large negative momentum returns
    crash_threshold = -0.05
    crash_periods = momentum_returns < crash_threshold

    n_crashes = int(np.sum(crash_periods))
    crash_returns = momentum_returns[crash_periods]
    avg_crash = float(np.mean(crash_returns)) if n_crashes > 0 else 0.0
    max_crash = float(np.min(momentum_returns))

    # downside semi-deviation
    downside = momentum_returns[momentum_returns < 0]
    semi_dev = float(np.std(downside, ddof=1) * math.sqrt(252)) if len(downside) > 1 else 0.0

    # skewness (negative indicates crash risk)
    if np.std(momentum_returns) > 0:
        skewness = float(np.mean(((momentum_returns - np.mean(momentum_returns)) / np.std(momentum_returns)) ** 3))
    else:
        skewness = 0.0

    # crash-adjusted Sharpe (using semi-deviation)
    crash_sharpe = float(momentum_returns[1:].mean() / (semi_dev + 1e-10) * math.sqrt(252)) if semi_dev > 0 else 0.0

    # correlation of momentum with market
    corr = float(np.corrcoef(momentum_returns[1:], market_returns[1:])[0, 1]) if np.std(momentum_returns[1:]) > 0 and np.std(market_returns[1:]) > 0 else 0.0

    return {
        "n_crashes": n_crashes,
        "avg_crash": avg_crash,
        "max_crash": max_crash,
        "semi_dev": semi_dev,
        "skewness": skewness,
        "crash_sharpe": crash_sharpe,
        "momentum_market_corr": corr,
    }


# ============================================================================
# 5. REVERSAL STRATEGIES
# ============================================================================

def reversal_strategy(prices: np.ndarray,
                      lookback: int = 1,
                      n_groups: int = 5) -> dict:
    """Build short-term reversal strategies.

    prices: (n_periods, n_assets) asset prices
    lookback: reversal lookback (shorter = more reversal)
    n_groups: number of ranking groups"""
    prices = np.asarray(prices, dtype=float)
    n_periods, n_assets = prices.shape

    returns = np.zeros_like(prices)
    returns[1:] = np.diff(prices, axis=0) / prices[:-1]

    # reversal rank: rank by past return (buy losers, sell winners)
    reversal_rank = np.zeros((n_periods, n_assets))
    for t in range(lookback, n_periods):
        past_ret = prices[t, :] / prices[t - lookback, :] - 1
        reversal_rank[t, :] = np.argsort(np.argsort(past_ret))

    # long-short: bottom (losers) minus top (winners)
    ls_returns = np.zeros(n_periods)
    for t in range(lookback, n_periods - 1):
        bottom = reversal_rank[t, :] == 0
        top = reversal_rank[t, :] >= n_groups - 1
        bottom_ret = np.mean(returns[t + 1, :][bottom]) if np.any(bottom) else 0
        top_ret = np.mean(returns[t + 1, :][top]) if np.any(top) else 0
        ls_returns[t] = bottom_ret - top_ret

    sharpe = ls_returns[lookback:].mean() / ls_returns[lookback:].std(ddof=1) * math.sqrt(252) if ls_returns[lookback:].std(ddof=1) > 0 else 0

    # group returns
    group_rets = {}
    for g in range(n_groups):
        mask = reversal_rank[lookback:, :] == g
        group_rets[f"Q{g+1}"] = float(np.mean(returns[lookback:, :][mask]))

    return {
        "ls_returns": ls_returns,
        "sharpe": float(sharpe),
        "total_return": float(np.prod(1 + ls_returns[lookback:]) - 1),
        "group_returns": group_rets,
        "win_rate": float(np.mean(ls_returns[lookback:] > 0) * 100),
    }


# ============================================================================
# 6. MOMENTUM DECAY
# ============================================================================

def momentum_decay(prices: np.ndarray,
                   horizons: list = None) -> dict:
    """Analyze momentum decay across lookback horizons.

    prices: (n_periods, n_assets) asset prices
    horizons: list of lookback horizons to evaluate"""
    prices = np.asarray(prices, dtype=float)
    n_periods, n_assets = prices.shape

    if horizons is None:
        horizons = [1, 3, 6, 12, 24]

    results = {}
    for h in horizons:
        if h >= n_periods:
            continue
        # momentum signal at horizon h
        momentum = np.zeros((n_periods, n_assets))
        for t in range(h, n_periods):
            momentum[t, :] = prices[t, :] / prices[t - h, :] - 1

        # forward returns (next h periods)
        forward = np.zeros((n_periods, n_assets))
        for t in range(h, n_periods - h):
            forward[t, :] = prices[t + h, :] / prices[t, :] - 1

        # information coefficient (IC): corr(momentum, forward return)
        ic_series = np.zeros(n_periods)
        for t in range(h, n_periods - h):
            if np.std(momentum[t, :]) > 0 and np.std(forward[t, :]) > 0:
                ic_series[t] = np.corrcoef(momentum[t, :], forward[t, :])[0, 1]

        ic_vals = ic_series[ic_series != 0]
        avg_ic = float(np.mean(ic_vals)) if len(ic_vals) > 0 else 0.0
        ic_ir = float(np.mean(ic_vals) / np.std(ic_vals, ddof=1)) if len(ic_vals) > 1 and np.std(ic_vals, ddof=1) > 0 else 0.0

        # long-short return
        ls_ret = np.zeros(n_periods)
        for t in range(h, n_periods - h):
            top = momentum[t, :] >= np.quantile(momentum[t, :], 0.8)
            bottom = momentum[t, :] <= np.quantile(momentum[t, :], 0.2)
            top_ret = np.mean(forward[t, :][top]) if np.any(top) else 0
            bottom_ret = np.mean(forward[t, :][bottom]) if np.any(bottom) else 0
            ls_ret[t] = top_ret - bottom_ret

        seg = ls_ret[h:]
        sharpe = float(seg.mean() / seg.std(ddof=1) * math.sqrt(252)) if seg.std(ddof=1) > 0 else 0.0

        results[f"mom_{h}"] = {
            "horizon": h,
            "avg_ic": avg_ic,
            "ic_ir": ic_ir,
            "sharpe": sharpe,
            "total_return": float(np.prod(1 + seg) - 1),
            "win_rate": float(np.mean(seg > 0) * 100),
        }

    best = max(results.items(), key=lambda x: x[1]["sharpe"])[0] if results else None

    return {
        "results": results,
        "best_horizon": best,
        "n_horizons": len(results),
    }


# ============================================================================
# 7. SIGNAL COMBINATION
# ============================================================================

def signal_combination(tsmom_returns: np.ndarray,
                       csmom_returns: np.ndarray,
                       mr_returns: np.ndarray) -> dict:
    """Combine momentum and mean-reversion signals.

    tsmom_returns: (n_periods,) time-series momentum returns
    csmom_returns: (n_periods,) cross-sectional momentum returns
    mr_returns: (n_periods,) mean-reversion returns"""
    tsmom_returns = np.asarray(tsmom_returns, dtype=float)
    csmom_returns = np.asarray(csmom_returns, dtype=float)
    mr_returns = np.asarray(mr_returns, dtype=float)

    # equal-weight combination
    eq_returns = (tsmom_returns + csmom_returns + mr_returns) / 3

    # inverse-volatility weighted combination
    vols = np.array([np.std(tsmom_returns[1:], ddof=1),
                     np.std(csmom_returns[1:], ddof=1),
                     np.std(mr_returns[1:], ddof=1)])
    vols = np.where(vols > 0, vols, 1.0)
    weights = (1.0 / vols) / np.sum(1.0 / vols)
    vol_returns = weights[0] * tsmom_returns + weights[1] * csmom_returns + weights[2] * mr_returns

    # pairwise correlations
    def safe_corr(a, b):
        if np.std(a[1:]) > 0 and np.std(b[1:]) > 0:
            return float(np.corrcoef(a[1:], b[1:])[0, 1])
        return 0.0

    corr_ts_cs = safe_corr(tsmom_returns, csmom_returns)
    corr_ts_mr = safe_corr(tsmom_returns, mr_returns)
    corr_cs_mr = safe_corr(csmom_returns, mr_returns)

    def perf(rets):
        sharpe = float(rets[1:].mean() / rets[1:].std(ddof=1) * math.sqrt(252)) if rets[1:].std(ddof=1) > 0 else 0.0
        return {
            "sharpe": sharpe,
            "total_return": float(np.prod(1 + rets) - 1),
            "volatility": float(rets[1:].std(ddof=1) * math.sqrt(252)),
        }

    return {
        "tsmom": perf(tsmom_returns),
        "csmom": perf(csmom_returns),
        "mean_reversion": perf(mr_returns),
        "equal_weight": perf(eq_returns),
        "inv_vol_weight": perf(vol_returns),
        "corr_ts_cs": corr_ts_cs,
        "corr_ts_mr": corr_ts_mr,
        "corr_cs_mr": corr_cs_mr,
        "weights": weights.tolist(),
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI MOMENTUM & MEAN-REVERSION — self-test")
    print("=" * 78)

    n_periods = 250
    n_assets = 10

    print(f"\n[1] TIME-SERIES MOMENTUM")
    np.random.seed(2026)
    # generate prices with momentum and mean-reversion components
    prices = np.zeros((n_periods, n_assets))
    prices[0] = np.random.uniform(50, 100, n_assets)
    log_prices = np.zeros((n_periods, n_assets))
    log_prices[0] = np.log(prices[0])
    for t in range(1, n_periods):
        momentum_term = 0.04 * (log_prices[t - 1] - log_prices[max(0, t - 12)]) / 12
        mr_term = -0.03 * (log_prices[t - 1] - np.mean(log_prices[max(0, t - 20):t], axis=0))
        noise = np.random.normal(0, 0.01, n_assets)
        log_prices[t] = log_prices[t - 1] + momentum_term + mr_term + noise
    prices = np.exp(log_prices)

    tsmom = time_series_momentum(prices, lookback=12)
    print(f"  Lookback: 12 periods  Assets: {n_assets}")
    print(f"  TSMOM Sharpe: {tsmom['sharpe']:.2f}  Long-only Sharpe: {tsmom['long_sharpe']:.2f}")
    print(f"  TSMOM total return: {tsmom['total_return']*100:.2f}%  Win rate: {tsmom['win_rate']:.1f}%")
    print(f"  Trend autocorrelation: {tsmom['trend_autocorr']:.3f}")

    print(f"\n[2] CROSS-SECTIONAL MOMENTUM")
    csmom = cross_sectional_momentum(prices, lookback=12, n_groups=5)
    print(f"  CSMOM Sharpe: {csmom['sharpe']:.2f}  Total return: {csmom['total_return']*100:.2f}%")
    print(f"  Monotonicity: {csmom['monotonicity']:.3f}")
    print(f"  Group mean returns: {[round(r*100, 3) for r in csmom['group_mean_returns']]}")

    print(f"\n[3] MEAN-REVERSION SIGNALS")
    mr = mean_reversion_signals(prices, window=20, entry_z=2.0)
    print(f"  Window: 20  Entry z: 2.0")
    print(f"  Mean-reversion Sharpe: {mr['sharpe']:.2f}  Total return: {mr['total_return']*100:.2f}%")
    print(f"  Win rate: {mr['win_rate']:.1f}%  Trades: {mr['n_trades']}")

    print(f"\n[4] MOMENTUM CRASH RISK")
    market_rets = np.mean(np.diff(prices, axis=0) / prices[:-1], axis=1)
    market_rets = np.concatenate([[0], market_rets])
    crash = momentum_crash_risk(tsmom["strat_returns"], market_rets)
    print(f"  Momentum crashes (< -5%): {crash['n_crashes']}")
    print(f"  Avg crash return: {crash['avg_crash']*100:.2f}%  Max crash: {crash['max_crash']*100:.2f}%")
    print(f"  Semi-deviation: {crash['semi_dev']*100:.2f}%  Skewness: {crash['skewness']:.3f}")
    print(f"  Crash-adjusted Sharpe: {crash['crash_sharpe']:.2f}  Momentum-market corr: {crash['momentum_market_corr']:.3f}")

    print(f"\n[5] REVERSAL STRATEGIES")
    rev = reversal_strategy(prices, lookback=1, n_groups=5)
    print(f"  Reversal lookback: 1  Sharpe: {rev['sharpe']:.2f}  Total return: {rev['total_return']*100:.2f}%")
    print(f"  Win rate: {rev['win_rate']:.1f}%  Group returns: {dict((k, round(v*100, 3)) for k, v in rev['group_returns'].items())}")

    print(f"\n[6] MOMENTUM DECAY")
    decay = momentum_decay(prices, horizons=[1, 3, 6, 12, 24])
    print(f"  {'Factor':10s} {'IC':>7s} {'ICIR':>7s} {'Sharpe':>7s} {'Ret%':>7s} {'Win%':>7s}")
    for name, r in decay["results"].items():
        print(f"  {name:10s} {r['avg_ic']:7.3f} {r['ic_ir']:7.3f} {r['sharpe']:7.2f} "
              f"{r['total_return']*100:7.2f} {r['win_rate']:7.1f}")
    print(f"  Best horizon: {decay['best_horizon']}  Horizons: {decay['n_horizons']}")

    print(f"\n[7] SIGNAL COMBINATION")
    min_len = min(len(tsmom["strat_returns"]), len(csmom["ls_returns"]), len(mr["strat_returns"]))
    combo = signal_combination(
        tsmom["strat_returns"][:min_len],
        csmom["ls_returns"][:min_len],
        mr["strat_returns"][:min_len],
    )
    print(f"  {'Strategy':18s} {'Sharpe':>7s} {'Ret%':>7s} {'Vol%':>7s}")
    for name in ["tsmom", "csmom", "mean_reversion", "equal_weight", "inv_vol_weight"]:
        s = combo[name]
        print(f"  {name:18s} {s['sharpe']:7.2f} {s['total_return']*100:7.2f} {s['volatility']*100:7.2f}")
    print(f"  Correlations: TSMOM-CSMOM={combo['corr_ts_cs']:.3f}  "
          f"TSMOM-MR={combo['corr_ts_mr']:.3f}  CSMOM-MR={combo['corr_cs_mr']:.3f}")
    print(f"  Inv-vol weights: {dict(zip(['TSMOM', 'CSMOM', 'MR'], [round(w, 3) for w in combo['weights']]))}")

    print(f"\n[8] MOMENTUM & MEAN-REVERSION DASHBOARD")
    print(f"  TSMOM: Sharpe={tsmom['sharpe']:.2f}  return={tsmom['total_return']*100:.2f}%  "
          f"autocorr={tsmom['trend_autocorr']:.3f}")
    print(f"  CSMOM: Sharpe={csmom['sharpe']:.2f}  return={csmom['total_return']*100:.2f}%  "
          f"monotonicity={csmom['monotonicity']:.3f}")
    print(f"  Mean-rev: Sharpe={mr['sharpe']:.2f}  return={mr['total_return']*100:.2f}%  "
          f"win={mr['win_rate']:.1f}%")
    print(f"  Crash risk: {crash['n_crashes']} crashes  avg={crash['avg_crash']*100:.2f}%  "
          f"skew={crash['skewness']:.3f}")
    print(f"  Reversal: Sharpe={rev['sharpe']:.2f}  return={rev['total_return']*100:.2f}%")
    print(f"  Decay: {decay['n_horizons']} horizons  best={decay['best_horizon']}")
    print(f"  Combination: eq_weight Sharpe={combo['equal_weight']['sharpe']:.2f}  "
          f"inv_vol Sharpe={combo['inv_vol_weight']['sharpe']:.2f}")
    print(f"  -> Momentum and mean-reversion strategies exploit trend")
    print(f"    continuation and price reversion. Time-series momentum")
    print(f"    trades the trend of individual assets. Cross-sectional")
    print(f"    momentum ranks assets by past returns. Mean-reversion")
    print(f"    uses z-scores to trade deviations from the mean. Crash")
    print(f"    risk models momentum downside. Reversal trades short-")
    print(f"    term price moves. Momentum decay evaluates signal")
    print(f"    strength across horizons. Signal combination blends all.")

    print("\n" + "=" * 78)
    print("  MOMENTUM & MEAN-REVERSION: time-series momentum,")
    print("  cross-sectional momentum, mean-reversion, crash risk,")
    print("  reversal, momentum decay, signal combination.")
    print("  Trading trends, exploiting reversion.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
