#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE PAIRS TRADING & STATISTICAL ARBITRAGE ENGINE
===============================================================
This engine covers pairs trading and statistical arbitrage —
market-neutral strategies that exploit temporary mispricings
between related assets. It builds and validates cointegration
testing, spread modeling, pairs trading signals, and
statistical arbitrage portfolios.

  1. COINTEGRATION TESTING — test whether pairs of assets are
     cointegrated using the Engle-Granger and Johansen
     approaches. Identify pairs that form a stable spread.

  2. SPREAD MODELING — model the spread between cointegrated
     assets. Estimate the spread's mean, variance, and
     stationary dynamics. Identify the equilibrium relationship.

  3. PAIRS TRADING SIGNALS — generate pairs trading signals
     from the spread. Compute z-scores, entry/exit thresholds,
     and position sizing for mean-reversion of the spread.

  4. STATISTICAL ARBITRAGE PORTFOLIO — construct a
     market-neutral statistical arbitrage portfolio from multiple
     cointegrated pairs. Combine signals and manage the
     aggregate portfolio.

  5. HEDGE RATIO OPTIMIZATION — optimize the hedge ratio for
     pairs trading. Test equal-weight vs OLS-based vs
     minimum-variance hedge ratios.

  6. SPREAD DECAY & ROBUSTNESS — analyze spread decay over
     time and test pairs strategy robustness across different
     lookback windows and entry thresholds.

  7. MULTI-PAIR SIGNAL COMBINATION — combine signals from
     multiple pairs into a single portfolio. Compute the
     aggregate z-score, diversification, and risk-adjusted
     returns.

  8. PAIRS TRADING & STATISTICAL ARBITRAGE DASHBOARD —
     cointegration, spread modeling, trading signals, stat arb
     portfolio, hedge ratio, spread decay, multi-pair signals.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. COINTEGRATION TESTING
# ============================================================================

def engle_granger_cointegration(price1: np.ndarray,
                              price2: np.ndarray,
                              lag: int = 1) -> dict:
    """Engle-Granger cointegration test.

    Test whether two price series are cointegrated by running
    an OLS regression and testing the residuals for stationarity.

    price1: (n_periods,) first price series
    price2: (n_periods,) second price series
    lag: lag order for ADF test"""
    price1 = np.asarray(price1, dtype=float)
    price2 = np.asarray(price2, dtype=float)
    n = len(price1)

    # OLS regression: price1 = alpha + beta * price2 + residual
    X = np.column_stack([np.ones(n), price2])
    beta, _, _, _ = np.linalg.lstsq(X, price1, rcond=None)
    alpha, beta_coef = beta[0], beta[1]

    # residuals
    residuals = price1 - alpha - beta_coef * price2

    # ADF test on residuals (simplified)
    # Regress delta(residual) on lagged residual
    delta_r = np.diff(residuals)
    r_lag = residuals[:-1]

    # simple ADF: delta_r = rho * r_lag + error
    if len(delta_r) > 1 and np.std(r_lag) > 0:
        rho = np.dot(r_lag, delta_r) / np.dot(r_lag, r_lag)
    else:
        rho = 0

    # t-statistic for rho
    resid_ssr = np.sum((delta_r - rho * r_lag) ** 2)
    if len(delta_r) - 2 > 0:
        sigma = math.sqrt(resid_ssr / (len(delta_r) - 2))
        t_stat = rho / (sigma / math.sqrt(np.sum(r_lag ** 2)))
    else:
        t_stat = 0

    # critical value (approximate, 5% level, 2-tailed)
    # For ADF test, critical value at 5% is approximately -2.86
    # (MacKinnon approximate response surface for Engle-Granger)
    critical_value = -3.37 if n < 50 else -2.86

    is_cointegrated = bool(t_stat < critical_value)

    # spread
    spread = residuals
    spread_mean = np.mean(spread)
    spread_std = np.std(spread, ddof=1)

    # R-squared of regression
    ssr = np.sum(spread ** 2)
    sst = np.sum((price1 - np.mean(price1)) ** 2)
    r_squared = 1 - ssr / sst if sst > 0 else 0

    return {
        "alpha": float(alpha),
        "beta": float(beta_coef),
        "residuals": spread,
        "spread_mean": float(spread_mean),
        "spread_std": float(spread_std),
        "adf_t_stat": float(t_stat),
        "critical_value": critical_value,
        "is_cointegrated": is_cointegrated,
        "r_squared": float(r_squared),
        "hedge_ratio": float(beta_coef),
    }


# ============================================================================
# 2. SPREAD MODELING
# ============================================================================

def spread_modeling(price1: np.ndarray,
                   price2: np.ndarray,
                   hedge_ratio: float = None) -> dict:
    """Model the spread between two assets.

    price1: (n_periods,) first price series
    price2: (n_periods,) second price series
    hedge_ratio: hedge ratio (OLS beta if None)"""
    price1 = np.asarray(price1, dtype=float)
    price2 = np.asarray(price2, dtype=float)
    n = len(price1)

    # compute hedge ratio via OLS if not provided
    if hedge_ratio is None:
        X = np.column_stack([np.ones(n), price2])
        beta, _, _, _ = np.linalg.lstsq(X, price1, rcond=None)
        hedge_ratio = beta[1]
        alpha = beta[0]
    else:
        X = np.column_stack([np.ones(n), price2])
        beta, _, _, _ = np.linalg.lstsq(X, price1, rcond=None)
        alpha = beta[0]

    # spread
    spread = price1 - alpha - hedge_ratio * price2

    # spread statistics
    spread_mean = np.mean(spread)
    spread_std = np.std(spread, ddof=1)

    # spread z-scores
    z_scores = (spread - spread_mean) / spread_std if spread_std > 0 else np.zeros(n)

    # spread dynamics (change in spread)
    spread_changes = np.diff(spread)

    # half-life of mean reversion
    # AR(1) regression: spread_t = c + phi * spread_{t-1}
    if len(spread) > 2:
        X = np.column_stack([np.ones(len(spread) - 1), spread[:-1]])
        y = spread[1:]
        coef, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
        phi = coef[1]
        if abs(phi) < 1:
            half_life = -math.log(2) / math.log(abs(phi)) if phi > 0 else 0
        else:
            half_life = 0
    else:
        phi = 0
        half_life = 0

    # spread autocorrelation
    if len(spread) > 1:
        autocorr = np.corrcoef(spread[:-1], spread[1:])[0, 1] if np.std(spread[:-1]) > 0 and np.std(spread[1:]) > 0 else 0
    else:
        autocorr = 0

    return {
        "spread": spread,
        "z_scores": z_scores,
        "spread_mean": float(spread_mean),
        "spread_std": float(spread_std),
        "spread_changes": spread_changes,
        "half_life": float(half_life),
        "ar1_coefficient": float(phi),
        "autocorrelation": float(autocorr),
        "alpha": float(alpha),
        "hedge_ratio": float(hedge_ratio),
    }


# ============================================================================
# 3. PAIRS TRADING SIGNALS
# ============================================================================

def pairs_trading_signals(spread: np.ndarray,
                         entry_z: float = 2.0,
                         exit_z: float = 0.0,
                         stop_z: float = 3.0) -> dict:
    """Generate pairs trading signals from the spread.

    spread: (n_periods,) spread series
    entry_z: z-score threshold for entry
    exit_z: z-score threshold for exit
    stop_z: z-score threshold for stop-loss"""
    spread = np.asarray(spread, dtype=float)
    n = len(spread)

    mean = np.mean(spread)
    std = np.std(spread, ddof=1)

    if std > 0:
        z_scores = (spread - mean) / std
    else:
        z_scores = np.zeros(n)

    position = np.zeros(n)  # 1 = long spread, -1 = short spread, 0 = flat
    signals = []

    for t in range(1, n):
        z = z_scores[t]

        if position[t - 1] == 0:
            # enter when z exceeds threshold
            if z > entry_z:
                position[t] = -1  # short spread (sell overvalued, buy undervalued)
                signals.append({"time": t, "action": "enter_short", "z": z})
            elif z < -entry_z:
                position[t] = 1  # long spread (buy undervalued, sell overvalued)
                signals.append({"time": t, "action": "enter_long", "z": z})
        elif position[t - 1] == 1:
            # long spread
            if z < exit_z or z > stop_z:
                position[t] = 0
                signals.append({"time": t, "action": "exit_long", "z": z})
            else:
                position[t] = 1
        else:  # position[t - 1] == -1
            # short spread
            if z > exit_z or z < -stop_z:
                position[t] = 0
                signals.append({"time": t, "action": "exit_short", "z": z})
            else:
                position[t] = -1

    # compute returns
    strategy_returns = np.zeros(n)
    for t in range(1, n):
        if position[t] == 1:
            strategy_returns[t] = -(spread[t] / spread[t - 1] - 1)  # long spread = profit when spread narrows
        elif position[t] == -1:
            strategy_returns[t] = spread[t] / spread[t - 1] - 1  # short spread = profit when spread widens

    equity = np.cumprod(1 + strategy_returns)

    sharpe = strategy_returns[1:].mean() / strategy_returns[1:].std(ddof=1) * math.sqrt(252) if np.std(strategy_returns[1:]) > 0 else 0
    max_dd = (equity - np.maximum.accumulate(equity)).min() if len(equity) > 0 else 0

    n_trades = len([s for s in signals if "enter" in s["action"]])
    win_rate = 0
    if n_trades > 0:
        # crude win rate: count profitable entries
        win_count = 0
        for s in signals:
            if "enter" in s["action"]:
                t = s["time"]
                # check if next exit is profitable
                for s2 in signals:
                    if s2["time"] > t and "exit" in s2["action"]:
                        entry_z = s["z"]
                        exit_z_val = s2["z"]
                        if ("enter_long" in s["action"] and exit_z_val < entry_z) or \
                           ("enter_short" in s["action"] and exit_z_val > entry_z):
                            win_count += 1
                        break
        win_rate = win_count / n_trades

    return {
        "z_scores": z_scores,
        "position": position,
        "signals": signals,
        "strategy_returns": strategy_returns,
        "equity": equity,
        "sharpe": float(sharpe),
        "max_drawdown": float(max_dd),
        "n_trades": n_trades,
        "win_rate": float(win_rate),
        "total_return": float(equity[-1] - 1) if len(equity) > 0 else 0,
    }


# ============================================================================
# 4. STATISTICAL ARBITRAGE PORTFOLIO
# ============================================================================

def stat_arb_portfolio(price_data: dict,
                      entry_z: float = 2.0,
                      exit_z: float = 0.0) -> dict:
    """Construct a multi-pair statistical arbitrage portfolio.

    price_data: dict of {'pair_name': (price1, price2)}
    entry_z: z-score entry threshold
    exit_z: z-score exit threshold"""
    pair_names = list(price_data.keys())
    n_pairs = len(pair_names)

    # collect spreads and signals for all pairs
    spreads = {}
    signals = {}
    z_scores = {}
    returns = {}

    for name in pair_names:
        price1, price2 = price_data[name]

        # test cointegration
        eg = engle_granger_cointegration(price1, price2)
        if not eg["is_cointegrated"]:
            continue

        # model spread
        sm = spread_modeling(price1, price2, eg["hedge_ratio"])
        spreads[name] = sm["spread"]
        z_scores[name] = sm["z_scores"]

        # generate signals
        sig = pairs_trading_signals(sm["spread"], entry_z=entry_z, exit_z=exit_z)
        signals[name] = sig
        returns[name] = sig["strategy_returns"]

    # align all returns to common length
    if not returns:
        return {"n_pairs": 0, "equity": np.array([]), "total_return": 0, "sharpe": 0}

    min_len = min(len(r) for r in returns.values())
    aligned_returns = {k: v[:min_len] for k, v in returns.items()}

    # combine with equal weight
    total_returns = np.zeros(min_len)
    for ret in aligned_returns.values():
        total_returns += ret / n_pairs

    equity = np.cumprod(1 + total_returns)

    sharpe = total_returns[1:].mean() / total_returns[1:].std(ddof=1) * math.sqrt(252) if np.std(total_returns[1:]) > 0 else 0
    max_dd = (equity - np.maximum.accumulate(equity)).min() if len(equity) > 0 else 0

    # correlation between pair returns
    if len(aligned_returns) > 1:
        ret_matrix = np.column_stack(list(aligned_returns.values()))
        corr = np.corrcoef(ret_matrix, rowvar=False)
        avg_corr = np.mean(corr[np.triu_indices(len(corr), 1)])
    else:
        avg_corr = 0

    return {
        "n_pairs": len(aligned_returns),
        "pair_names": list(aligned_returns.keys()),
        "equity": equity,
        "total_return": float(equity[-1] - 1) if len(equity) > 0 else 0,
        "sharpe": float(sharpe),
        "max_drawdown": float(max_dd),
        "avg_pair_corr": float(avg_corr),
        "aligned_returns": aligned_returns,
    }


# ============================================================================
# 5. HEDGE RATIO OPTIMIZATION
# ============================================================================

def hedge_ratio_optimization(price1: np.ndarray,
                            price2: np.ndarray) -> dict:
    """Optimize the hedge ratio for pairs trading.

    Compare equal-weight, OLS, and minimum-variance hedge ratios.

    price1: (n_periods,) first price series
    price2: (n_periods,) second price series"""
    price1 = np.asarray(price1, dtype=float)
    price2 = np.asarray(price2, dtype=float)
    n = len(price1)

    # 1. Equal-weight hedge ratio
    h_ew = 1.0

    # 2. OLS hedge ratio
    X = np.column_stack([np.ones(n), price2])
    beta, _, _, _ = np.linalg.lstsq(X, price1, rcond=None)
    h_ols = beta[1]
    alpha_ols = beta[0]

    # 3. Minimum-variance hedge ratio
    # h_mv = sigma_12 / sigma_22
    r1 = np.diff(price1) / price1[:-1]
    r2 = np.diff(price2) / price2[:-1]
    if len(r1) > 1:
        var2 = np.var(r2, ddof=1)
        cov12 = np.cov(r1, r2, ddof=1)[0, 1]
        h_mv = cov12 / var2 if var2 > 0 else h_ols
    else:
        h_mv = h_ols

    # Evaluate each hedge ratio
    results = {}
    for name, h in [("EqualWeight", h_ew), ("OLS", h_ols), ("MinVariance", h_mv)]:
        # compute spread with this hedge ratio
        alpha = np.mean(price1) - h * np.mean(price2)  # approximate alpha
        spread = price1 - alpha - h * price2

        # spread variance (lower is better for pairs trading)
        spread_var = np.var(spread, ddof=1)

        # spread mean reversion (half-life)
        if len(spread) > 2:
            X_ar = np.column_stack([np.ones(len(spread) - 1), spread[:-1]])
            y_ar = spread[1:]
            coef, _, _, _ = np.linalg.lstsq(X_ar, y_ar, rcond=None)
            phi = coef[1]
            if abs(phi) < 1:
                half_life = -math.log(2) / math.log(abs(phi))
            else:
                half_life = 0
        else:
            half_life = 0

        # strategy performance with this hedge ratio
        sig = pairs_trading_signals(spread, entry_z=2.0, exit_z=0.0)

        results[name] = {
            "hedge_ratio": float(h),
            "spread_variance": float(spread_var),
            "half_life": float(half_life),
            "sharpe": sig["sharpe"],
            "total_return": sig["total_return"],
            "n_trades": sig["n_trades"],
            "win_rate": sig["win_rate"],
        }

    best = max(results.values(), key=lambda x: x["sharpe"])
    best_name = [k for k, v in results.items() if v == best][0]

    return {
        "results": results,
        "best_hedge_ratio": best,
        "best_method": best_name,
        "equal_weight": h_ew,
        "ols": h_ols,
        "min_variance": h_mv,
    }


# ============================================================================
# 6. SPREAD DECAY & ROBUSTNESS
# ============================================================================

def spread_decay_robustness(price1: np.ndarray,
                           price2: np.ndarray) -> dict:
    """Test pairs strategy robustness across lookback windows
    and entry thresholds.

    price1: (n_periods,) first price series
    price2: (n_periods,) second price series"""
    price1 = np.asarray(price1, dtype=float)
    price2 = np.asarray(price2, dtype=float)
    n = len(price1)

    # test across lookback windows
    lookback_results = []
    for lb in [30, 60, 90, 120]:
        if n <= lb:
            continue
        sub1 = price1[:lb]
        sub2 = price2[:lb]

        eg = engle_granger_cointegration(sub1, sub2)
        if not eg["is_cointegrated"]:
            continue

        sm = spread_modeling(sub1, sub2, eg["hedge_ratio"])
        sig = pairs_trading_signals(sm["spread"])

        lookback_results.append({
            "lookback": lb,
            "sharpe": sig["sharpe"],
            "total_return": sig["total_return"],
            "n_trades": sig["n_trades"],
        })

    # test across entry thresholds
    threshold_results = []
    for et in [1.5, 2.0, 2.5, 3.0]:
        eg = engle_granger_cointegration(price1, price2)
        if not eg["is_cointegrated"]:
            continue

        sm = spread_modeling(price1, price2, eg["hedge_ratio"])
        sig = pairs_trading_signals(sm["spread"], entry_z=et)

        threshold_results.append({
            "entry_z": et,
            "sharpe": sig["sharpe"],
            "total_return": sig["total_return"],
            "n_trades": sig["n_trades"],
            "win_rate": sig["win_rate"],
        })

    # spread decay analysis: compute spread half-life
    eg = engle_granger_cointegration(price1, price2)
    if eg["is_cointegrated"]:
        sm = spread_modeling(price1, price2, eg["hedge_ratio"])
        half_life = sm["half_life"]
    else:
        half_life = 0

    return {
        "lookback_results": lookback_results,
        "threshold_results": threshold_results,
        "spread_half_life": float(half_life),
        "n_lookbacks": len(lookback_results),
        "n_thresholds": len(threshold_results),
    }


# ============================================================================
# 7. MULTI-PAIR SIGNAL COMBINATION
# ============================================================================

def multi_pair_signal_combination(price_data: dict) -> dict:
    """Combine signals from multiple pairs.

    Compute the aggregate z-score across all pairs, the
    diversification benefit, and the combined portfolio.

    price_data: dict of {'pair_name': (price1, price2)}"""
    pair_names = list(price_data.keys())

    pair_z_scores = {}
    pair_sharpes = {}
    pair_returns = {}

    for name in pair_names:
        price1, price2 = price_data[name]

        eg = engle_granger_cointegration(price1, price2)
        if not eg["is_cointegrated"]:
            continue

        sm = spread_modeling(price1, price2, eg["hedge_ratio"])
        sig = pairs_trading_signals(sm["spread"])

        pair_z_scores[name] = sm["z_scores"]
        pair_sharpes[name] = sig["sharpe"]
        pair_returns[name] = sig["strategy_returns"]

    if not pair_z_scores:
        return {"n_pairs": 0, "aggregate_z": np.array([]), "combined_sharpe": 0}

    # align z-scores
    min_len = min(len(z) for z in pair_z_scores.values())
    aligned_z = {k: v[:min_len] for k, v in pair_z_scores.items()}

    # aggregate z-score (average across pairs)
    aggregate_z = np.mean(list(aligned_z.values()), axis=0)

    # align returns
    aligned_rets = {k: v[:min_len] for k, v in pair_returns.items()}

    # combined portfolio (equal weight)
    combined_returns = np.mean(list(aligned_rets.values()), axis=0)
    combined_equity = np.cumprod(1 + combined_returns)

    sharpe = combined_returns[1:].mean() / combined_returns[1:].std(ddof=1) * math.sqrt(252) if np.std(combined_returns[1:]) > 0 else 0

    # diversification: compare combined Sharpe to average individual Sharpe
    avg_individual_sharpe = np.mean(list(pair_sharpes.values()))
    diversification_ratio = sharpe / avg_individual_sharpe if avg_individual_sharpe > 0 else 0

    # cross-pair z-score correlation
    z_matrix = np.column_stack(list(aligned_z.values()))
    if len(aligned_z) > 1:
        z_corr = np.corrcoef(z_matrix, rowvar=False)
        avg_z_corr = float(np.mean(z_corr[np.triu_indices(len(z_corr), 1)]))
    else:
        avg_z_corr = 0.0

    return {
        "n_pairs": len(aligned_z),
        "pair_names": list(aligned_z.keys()),
        "aggregate_z": aggregate_z,
        "aggregate_z_mean": float(np.mean(aggregate_z)),
        "aggregate_z_std": float(np.std(aggregate_z, ddof=1)),
        "pair_sharpes": {k: float(v) for k, v in pair_sharpes.items()},
        "combined_sharpe": float(sharpe),
        "combined_return": float(combined_equity[-1] - 1) if len(combined_equity) > 0 else 0,
        "avg_individual_sharpe": float(avg_individual_sharpe),
        "diversification_ratio": float(diversification_ratio),
        "avg_z_corr": float(avg_z_corr),
        "combined_equity": combined_equity,
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI PAIRS TRADING & STATISTICAL ARBITRAGE — self-test")
    print("=" * 78)

    n_periods = 250

    print(f"\n[1] COINTEGRATION TESTING")
    np.random.seed(2026)
    # create cointegrated pair: price2 is a random walk, price1 = 2*price2 + noise
    price2 = np.zeros(n_periods)
    price2[0] = 50.0
    for t in range(1, n_periods):
        price2[t] = price2[t - 1] * (1 + np.random.normal(0.0003, 0.01))

    price1 = 2.0 * price2 + np.cumsum(np.random.normal(0, 0.3, n_periods))

    eg = engle_granger_cointegration(price1, price2)
    print(f"  Pair (P1, P2):")
    print(f"  Alpha: {eg['alpha']:.4f}  Beta (hedge ratio): {eg['beta']:.4f}")
    print(f"  ADF t-stat: {eg['adf_t_stat']:.3f}  Critical: {eg['critical_value']:.2f}")
    print(f"  Cointegrated: {eg['is_cointegrated']}  R²: {eg['r_squared']:.4f}")
    print(f"  Spread std: {eg['spread_std']:.4f}  Mean: {eg['spread_mean']:.4f}")

    # non-cointegrated pair for contrast
    price3 = np.cumsum(np.random.normal(0, 1, n_periods)) + 100
    price4 = np.cumsum(np.random.normal(0, 1, n_periods)) + 200
    eg2 = engle_granger_cointegration(price3, price4)
    print(f"  Non-cointegrated pair:")
    print(f"  ADF t-stat: {eg2['adf_t_stat']:.3f}  Cointegrated: {eg2['is_cointegrated']}")

    print(f"\n[2] SPREAD MODELING")
    sm = spread_modeling(price1, price2, eg["hedge_ratio"])
    print(f"  Spread mean: {sm['spread_mean']:.4f}  Std: {sm['spread_std']:.4f}")
    print(f"  Half-life: {sm['half_life']:.1f} periods")
    print(f"  AR(1) coefficient: {sm['ar1_coefficient']:.4f}")
    print(f"  Autocorrelation: {sm['autocorrelation']:.4f}")
    print(f"  Hedge ratio: {sm['hedge_ratio']:.4f}")

    print(f"\n[3] PAIRS TRADING SIGNALS")
    sig = pairs_trading_signals(sm["spread"], entry_z=2.0, exit_z=0.0)
    print(f"  Signals generated: {len(sig['signals'])}")
    print(f"  Trades: {sig['n_trades']}  Win rate: {sig['win_rate']*100:.1f}%")
    print(f"  Total return: {sig['total_return']*100:.2f}%  Sharpe: {sig['sharpe']:.2f}")
    print(f"  Max drawdown: {sig['max_drawdown']*100:.2f}%")
    print(f"  Entry signals:")
    for s in sig["signals"]:
        if "enter" in s["action"]:
            print(f"    t={s['time']:4d}  {s['action']:12s}  z={s['z']:+.2f}")

    print(f"\n[4] STATISTICAL ARBITRAGE PORTFOLIO")
    # create multiple pairs
    np.random.seed(2026)
    price_data = {}
    for i in range(4):
        base = np.zeros(n_periods)
        base[0] = 50 + i * 10
        for t in range(1, n_periods):
            base[t] = base[t - 1] * (1 + np.random.normal(0.0003, 0.008 + i * 0.002))
        partner = 2.0 * base + np.cumsum(np.random.normal(0, 0.2, n_periods))
        price_data[f"Pair_{i}"] = (partner, base)

    port = stat_arb_portfolio(price_data, entry_z=2.0, exit_z=0.0)
    print(f"  Pairs in portfolio: {port['n_pairs']}")
    print(f"  Pair names: {port['pair_names']}")
    print(f"  Total return: {port['total_return']*100:.2f}%  Sharpe: {port['sharpe']:.2f}")
    print(f"  Max drawdown: {port['max_drawdown']*100:.2f}%")
    print(f"  Avg pair correlation: {port['avg_pair_corr']:.3f}")

    print(f"\n[5] HEDGE RATIO OPTIMIZATION")
    hr = hedge_ratio_optimization(price1, price2)
    print(f"  Equal-weight hedge: {hr['equal_weight']:.4f}")
    print(f"  OLS hedge ratio: {hr['ols']:.4f}")
    print(f"  Min-variance hedge: {hr['min_variance']:.4f}")
    print(f"  {'Method':15s} {'HedgeRatio':>11s} {'SpreadVar':>10s} {'HalfLife':>8s} {'Sharpe':>7s} {'Ret%':>7s}")
    for name, r in hr["results"].items():
        print(f"  {name:15s} {r['hedge_ratio']:11.4f} {r['spread_variance']:10.4f} "
              f"{r['half_life']:8.1f} {r['sharpe']:7.2f} {r['total_return']*100:7.2f}")
    print(f"  Best method: {hr['best_method']}  Sharpe: {hr['best_hedge_ratio']['sharpe']:.2f}")

    print(f"\n[6] SPREAD DECAY & ROBUSTNESS")
    dr = spread_decay_robustness(price1, price2)
    print(f"  Spread half-life: {dr['spread_half_life']:.1f} periods")
    print(f"  Lookback window results:")
    for r in dr["lookback_results"]:
        print(f"    LB={r['lookback']:3d}: Sharpe={r['sharpe']:.2f}  "
              f"Return={r['total_return']*100:.2f}%  Trades={r['n_trades']}")
    print(f"  Entry threshold results:")
    for r in dr["threshold_results"]:
        print(f"    z={r['entry_z']:.1f}: Sharpe={r['sharpe']:.2f}  "
              f"Return={r['total_return']*100:.2f}%  Trades={r['n_trades']}  "
              f"Win={r['win_rate']*100:.0f}%")

    print(f"\n[7] MULTI-PAIR SIGNAL COMBINATION")
    mpc = multi_pair_signal_combination(price_data)
    print(f"  Pairs combined: {mpc['n_pairs']}")
    print(f"  Aggregate z: mean={mpc['aggregate_z_mean']:.3f}  "
          f"std={mpc['aggregate_z_std']:.3f}")
    print(f"  Individual Sharpes: {dict((k, round(v, 2)) for k, v in mpc['pair_sharpes'].items())}")
    print(f"  Combined Sharpe: {mpc['combined_sharpe']:.2f}  "
          f"vs avg individual: {mpc['avg_individual_sharpe']:.2f}")
    print(f"  Diversification ratio: {mpc['diversification_ratio']:.2f}")
    print(f"  Avg z-score correlation: {mpc['avg_z_corr']:.3f}")
    print(f"  Combined return: {mpc['combined_return']*100:.2f}%")

    print(f"\n[8] PAIRS TRADING & STATISTICAL ARBITRAGE DASHBOARD")
    print(f"  Cointegration: P1/P2 cointegrated={eg['is_cointegrated']}  "
          f"ADF t={eg['adf_t_stat']:.3f}")
    print(f"  Spread: half_life={sm['half_life']:.1f}  "
          f"autocorr={sm['autocorrelation']:.3f}")
    print(f"  Signals: trades={sig['n_trades']}  "
          f"win_rate={sig['win_rate']*100:.1f}%  Sharpe={sig['sharpe']:.2f}")
    print(f"  Stat arb portfolio: pairs={port['n_pairs']}  "
          f"Sharpe={port['sharpe']:.2f}  corr={port['avg_pair_corr']:.3f}")
    print(f"  Hedge ratio: best={hr['best_method']}  "
          f"ratio={hr['best_hedge_ratio']['hedge_ratio']:.4f}")
    print(f"  Robustness: half_life={dr['spread_half_life']:.1f}  "
          f"lookbacks={dr['n_lookbacks']}  thresholds={dr['n_thresholds']}")
    print(f"  Multi-pair: combined_Sharpe={mpc['combined_sharpe']:.2f}  "
          f"div_ratio={mpc['diversification_ratio']:.2f}")
    print(f"  -> Pairs trading exploits temporary mispricings")
    print(f"    between cointegrated assets. Cointegration testing")
    print(f"    identifies stable spreads. Spread modeling estimates")
    print(f"    mean reversion and half-life. Trading signals use")
    print(f"    z-scores for entry/exit. Statistical arbitrage")
    print(f"    portfolios combine multiple pairs. Hedge ratio")
    print(f"    optimization finds the best hedge. Spread decay and")
    print(f"    robustness tests validate the strategy. Multi-pair")
    print(f"    combination diversifies risk across pairs.")

    print("\n" + "=" * 78)
    print("  PAIRS TRADING & STATISTICAL ARBITRAGE: cointegration")
    print("  testing, spread modeling, trading signals, stat arb")
    print("  portfolio, hedge ratio optimization, spread decay,")
    print("  multi-pair combination. Market-neutral arbitrage.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
