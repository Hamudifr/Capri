#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE CROSS-SECTIONAL EQUITY SIGNAL ENGINE
========================================================
This engine covers cross-sectional equity signal construction — the
core of quantitative equity investing: generating signals that
rank stocks by expected return, validating them, and combining
them into portfolios.

  1. SIGNAL CONSTRUCTION — build diverse equity signals from
     price, volume, fundamental, and sentiment data. Each signal
     produces a ranking across the stock universe.

  2. SIGNAL VALIDATION — test each signal for predictive power
     using information coefficient (IC), hit rate, and
     monotonicity. Identify which signals carry alpha.

  3. SIGNAL COMBINATION — combine multiple signals into a
     composite signal using equal weighting, IC weighting,
     and regression-based combination.

  4. CROSS-SECTIONAL RANKING & PORTFOLIO CONSTRUCTION — use
     the composite signal to rank stocks and construct
     long-short, top-bottom, and factor-tilted portfolios.

  5. SIGNAL DECAY & ROBUSTNESS — test signal decay over
     time, robustness across market regimes, and the
     stability of signal performance.

  6. ALPHA DECOMPOSITION — decompose returns into signal
     contribution, market exposure, and residual alpha.

  7. SIGNAL OVERLAP & EFFICIENCY — measure how much unique
     information each signal provides, remove redundant
     signals, and optimize the signal set.

  8. CROSS-SECTIONAL SIGNAL DASHBOARD — signal construction,
     validation, combination, portfolio construction, decay,
     alpha decomposition, efficiency.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. SIGNAL CONSTRUCTION
# ============================================================================

def build_equity_signals(price_matrix: np.ndarray,
                         volume_matrix: np.ndarray,
                         fundamentals: np.ndarray = None,
                         sentiment: np.ndarray = None) -> dict:
    """Build diverse cross-sectional equity signals.

    price_matrix: (n_stocks, n_periods) price data
    volume_matrix: (n_stocks, n_periods) volume data
    fundamentals: (n_stocks,) fundamental data (e.g., P/E, ROE)
    sentiment: (n_stocks,) sentiment scores"""
    price_matrix = np.asarray(price_matrix, dtype=float)
    volume_matrix = np.asarray(volume_matrix, dtype=float)
    n_stocks, n_periods = price_matrix.shape

    signals = {}

    # Momentum signal: past return over lookback
    for lb in [5, 20, 60]:
        if n_periods > lb:
            momentum = price_matrix[:, -1] / price_matrix[:, -1 - lb] - 1
            signals[f"momentum_{lb}d"] = momentum

    # Reversal signal: short-term reversal (negative of 5-day return)
    if n_periods > 5:
        reversal = -(price_matrix[:, -1] / price_matrix[:, -6] - 1)
        signals["reversal_5d"] = reversal

    # Volatility signal: low-vol anomaly
    vol = np.zeros(n_stocks)
    for i in range(n_stocks):
        rets = np.diff(np.log(price_matrix[i]))
        vol[i] = np.std(rets) * math.sqrt(252)
    signals["low_vol"] = -vol

    # Volume signal: abnormal volume
    avg_vol = np.mean(volume_matrix, axis=1)
    recent_vol = volume_matrix[:, -1]
    abnormal_vol = recent_vol / (avg_vol + 1e-9)
    signals["abnormal_volume"] = -abnormal_vol  # negative: high vol is bad

    # Volume-price divergence
    price_change = price_matrix[:, -1] / price_matrix[:, -2] - 1
    volume_change = volume_matrix[:, -1] / (volume_matrix[:, -2] + 1e-9) - 1
    signals["vol_price_div"] = -price_change * np.sign(volume_change)

    # RSI-based signal
    for i in range(n_stocks):
        delta = np.diff(price_matrix[i])
        gain = np.mean(np.maximum(delta[-14:], 0)) if len(delta) >= 14 else np.mean(np.maximum(delta, 0))
        loss = np.mean(np.maximum(-delta[-14:], 0)) if len(delta) >= 14 else np.mean(np.maximum(-delta, 0))
        rsi = 100 - 100 / (1 + gain / (loss + 1e-9))
        signals.setdefault("rsi", []).append(rsi)
    signals["rsi"] = np.array(signals["rsi"])
    # RSI signal: oversold (low RSI) is bullish
    signals["rsi"] = -(signals["rsi"] - 50)

    # Fundamental signals
    if fundamentals is not None:
        fundamentals = np.asarray(fundamentals, dtype=float)
        if fundamentals.shape[0] == n_stocks:
            signals["fundamental_value"] = fundamentals

    # Sentiment signal
    if sentiment is not None:
        sentiment = np.asarray(sentiment, dtype=float)
        if sentiment.shape[0] == n_stocks:
            signals["sentiment"] = sentiment

    # Liquidity signal: Amihud illiquidity
    illiquidity = np.zeros(n_stocks)
    for i in range(n_stocks):
        rets = np.diff(np.log(price_matrix[i]))
        prices = price_matrix[i, 1:]
        illiquidity[i] = np.mean(np.abs(rets) / (prices + 1e-9))
    signals["liquidity"] = -illiquidity  # prefer liquid

    # Beta signal: low-beta anomaly
    market_ret = np.mean(price_matrix, axis=0)
    beta = np.zeros(n_stocks)
    for i in range(n_stocks):
        rets = np.diff(np.log(price_matrix[i]))
        mkt = np.diff(np.log(market_ret))
        if np.std(mkt) > 0:
            beta[i] = np.cov(rets, mkt)[0, 1] / (np.var(mkt) + 1e-9)
    signals["low_beta"] = -beta

    return signals


# ============================================================================
# 2. SIGNAL VALIDATION
# ============================================================================

def validate_signal(signal: np.ndarray,
                    forward_returns: np.ndarray,
                    n_groups: int = 5) -> dict:
    """Validate a signal for predictive power.

    signal: (n_stocks,) signal values
    forward_returns: (n_stocks,) forward returns
    n_groups: number of buckets for portfolio sorting"""
    signal = np.asarray(signal, dtype=float)
    forward_returns = np.asarray(forward_returns, dtype=float)

    n = len(signal)
    valid = ~(np.isnan(signal) | np.isnan(forward_returns))
    signal = signal[valid]
    forward_returns = forward_returns[valid]

    if len(signal) < 5:
        return {"ic": 0, "hit_rate": 0, "monotonic": False, "n_valid": 0}

    # Information Coefficient (rank correlation)
    ic = np.corrcoef(
        np.argsort(np.argsort(signal)),
        np.argsort(np.argsort(forward_returns))
    )[0, 1] if np.std(signal) > 0 else 0

    # IC t-statistic
    if np.std(signal) > 0:
        t_stat = ic * math.sqrt((len(signal) - 2) / (1 - ic ** 2)) if abs(ic) < 0.99 else 0
    else:
        t_stat = 0

    # Rank into groups and compute spread
    ranks = np.argsort(np.argsort(signal))
    group_size = n // n_groups
    group_returns = []
    for g in range(n_groups):
        start = g * group_size
        end = start + group_size if g < n_groups - 1 else n
        if start < n:
            group_returns.append(np.mean(forward_returns[start:end]))

    # long-short spread (top vs bottom group)
    ls_spread = group_returns[-1] - group_returns[0] if len(group_returns) >= 2 else 0

    # Hit rate: fraction where signal direction matches return direction
    signal_dir = np.sign(signal - np.median(signal))
    return_dir = np.sign(forward_returns - np.median(forward_returns))
    hit_rate = np.mean(signal_dir == return_dir)

    # Monotonicity: is the spread monotonic across groups?
    is_monotonic = True
    for i in range(1, len(group_returns)):
        if group_returns[i] < group_returns[i - 1]:
            is_monotonic = False
            break

    # Quantile spread (first vs last)
    quantile_spread = forward_returns[ranks >= n - group_size].mean() - forward_returns[ranks < group_size].mean()

    return {
        "ic": float(ic),
        "ic_tstat": float(t_stat),
        "hit_rate": float(hit_rate),
        "ls_spread": float(ls_spread),
        "quantile_spread": float(quantile_spread),
        "monotonic": is_monotonic,
        "group_returns": group_returns,
        "n_valid": len(signal),
    }


# ============================================================================
# 3. SIGNAL COMBINATION
# ============================================================================

def combine_signals(signals: dict,
                    forward_returns: np.ndarray,
                    method: str = "ic_weight") -> dict:
    """Combine multiple signals into a composite signal.

    signals: dict of signal_name -> signal values
    forward_returns: (n_stocks,) forward returns for IC computation
    method: 'equal', 'ic_weight', or 'regression'"""
    signal_names = list(signals.keys())
    n_stocks = len(next(iter(signals.values())))

    # compute IC for each signal
    ic_scores = {}
    for name in signal_names:
        sig = signals[name]
        valid = ~(np.isnan(sig) | np.isnan(forward_returns))
        if np.sum(valid) > 5:
            ic = np.corrcoef(
                np.argsort(np.argsort(sig[valid])),
                np.argsort(np.argsort(forward_returns[valid]))
            )[0, 1] if np.std(sig[valid]) > 0 else 0
            ic_scores[name] = ic
        else:
            ic_scores[name] = 0

    if method == "equal":
        weights = np.ones(len(signal_names)) / len(signal_names)
    elif method == "ic_weight":
        raw = np.array([ic_scores[name] for name in signal_names])
        if np.sum(np.abs(raw)) > 0:
            weights = np.abs(raw) / np.sum(np.abs(raw))
        else:
            weights = np.ones(len(signal_names)) / len(signal_names)
    else:  # regression
        # regress forward returns on signals
        try:
            X = np.column_stack([signals[name] for name in signal_names])
            # normalize signals
            X_norm = (X - np.mean(X, axis=0)) / (np.std(X, axis=0, ddof=1) + 1e-9)
            y = (forward_returns - np.mean(forward_returns)) / (np.std(forward_returns, ddof=1) + 1e-9)
            valid = ~np.isnan(X_norm).any(axis=1) & ~np.isnan(y)
            X_v = X_norm[valid]
            y_v = y[valid]
            beta = np.linalg.lstsq(X_v, y_v, rcond=None)[0]
            weights = np.abs(beta)
            if np.sum(weights) > 0:
                weights = weights / np.sum(weights)
            else:
                weights = np.ones(len(signal_names)) / len(signal_names)
        except np.linalg.LinAlgError:
            weights = np.ones(len(signal_names)) / len(signal_names)

    # combine signals using weights
    combined = np.zeros(n_stocks)
    for i, name in enumerate(signal_names):
        sig = signals[name]
        # normalize signal to [-1, 1]
        if np.std(sig) > 0:
            sig_norm = (sig - np.mean(sig)) / np.std(sig, ddof=1)
        else:
            sig_norm = np.zeros_like(sig)
        combined += weights[i] * sig_norm

    return {
        "combined_signal": combined,
        "weights": dict(zip(signal_names, weights)),
        "ic_scores": ic_scores,
        "method": method,
    }


# ============================================================================
# 4. CROSS-SECTIONAL RANKING & PORTFOLIO CONSTRUCTION
# ============================================================================

def construct_portfolio(signal: np.ndarray,
                        forward_returns: np.ndarray,
                        portfolio_type: str = "long_short",
                        n_quantiles: int = 5) -> dict:
    """Construct portfolios from a cross-sectional signal.

    signal: (n_stocks,) signal values
    forward_returns: (n_stocks,) forward returns
    portfolio_type: 'long_short', 'top_bottom', 'long_only', 'factor_tilt'
    n_quantiles: number of quantile buckets"""
    signal = np.asarray(signal, dtype=float)
    forward_returns = np.asarray(forward_returns, dtype=float)

    valid = ~(np.isnan(signal) | np.isnan(forward_returns))
    signal = signal[valid]
    forward_returns = forward_returns[valid]

    n = len(signal)
    ranks = np.argsort(np.argsort(signal))

    # assign to quantiles
    quantile = np.zeros(n, dtype=int)
    group_size = n // n_quantiles
    for q in range(n_quantiles):
        start = q * group_size
        end = start + group_size if q < n_quantiles - 1 else n
        quantile[start:end] = q

    # portfolio returns by type
    if portfolio_type == "long_short":
        long_ret = np.mean(forward_returns[quantile == n_quantiles - 1])
        short_ret = np.mean(forward_returns[quantile == 0])
        port_ret = long_ret - short_ret
        port_rets = forward_returns[quantile == n_quantiles - 1] - forward_returns[quantile == 0]
    elif portfolio_type == "top_bottom":
        top_ret = np.mean(forward_returns[quantile >= n_quantiles - 1])
        port_ret = top_ret
        port_rets = forward_returns[quantile >= n_quantiles - 1]
    elif portfolio_type == "long_only":
        port_ret = np.mean(forward_returns[quantile == n_quantiles - 1])
        port_rets = forward_returns[quantile == n_quantiles - 1]
    else:  # factor_tilt: weight by signal z-score
        z = (signal - np.mean(signal)) / (np.std(signal, ddof=1) + 1e-9)
        weights = np.maximum(z, 0)
        if np.sum(weights) > 0:
            weights = weights / np.sum(weights)
        port_ret = np.sum(weights * forward_returns)
        port_rets = weights * forward_returns

    # portfolio statistics
    port_sharpe = port_rets.mean() / port_rets.std(ddof=1) * math.sqrt(252) if port_rets.std(ddof=1) > 0 else 0

    # quantile returns
    quantile_returns = {}
    for q in range(n_quantiles):
        q_ret = forward_returns[quantile == q]
        quantile_returns[f"Q{q + 1}"] = {
            "return": np.mean(q_ret),
            "vol": np.std(q_ret, ddof=1),
            "n": len(q_ret),
        }

    return {
        "portfolio_return": float(port_ret),
        "portfolio_sharpe": float(port_sharpe),
        "portfolio_vol": float(port_rets.std(ddof=1) * math.sqrt(252)),
        "quantile_returns": quantile_returns,
        "spread": float(np.mean(forward_returns[quantile == n_quantiles - 1]) - np.mean(forward_returns[quantile == 0])),
    }


# ============================================================================
# 5. SIGNAL DECAY & ROBUSTESS
# ============================================================================

def signal_decay_robustness(signal: np.ndarray,
                            returns_matrix: np.ndarray,
                            lookbacks: list = None) -> dict:
    """Test signal decay and robustness across time periods.

    signal: (n_stocks,) current signal values
    returns_matrix: (n_stocks, n_periods) historical returns
    lookbacks: list of lookback periods to test"""
    signal = np.asarray(signal, dtype=float)
    returns_matrix = np.asarray(returns_matrix, dtype=float)

    if lookbacks is None:
        lookbacks = [5, 10, 20, 40, 60]

    # compute IC at different forward horizons
    decay_results = {}
    for h in lookbacks:
        if returns_matrix.shape[1] <= h:
            continue
        # forward returns at horizon h
        forward = returns_matrix[:, -h:] if h > 1 else returns_matrix[:, -1:]
        forward_ret = np.mean(forward, axis=1)

        # rank IC
        valid = ~(np.isnan(signal) | np.isnan(forward_ret))
        if np.sum(valid) < 5:
            decay_results[f"{h}d"] = {"ic": 0, "t_stat": 0}
            continue

        ic = np.corrcoef(
            np.argsort(np.argsort(signal[valid])),
            np.argsort(np.argsort(forward_ret[valid]))
        )[0, 1] if np.std(signal[valid]) > 0 else 0

        t_stat = ic * math.sqrt((np.sum(valid) - 2) / (1 - ic ** 2)) if abs(ic) < 0.99 else 0
        decay_results[f"{h}d"] = {"ic": float(ic), "t_stat": float(t_stat)}

    # robustness: split into sub-periods
    n_periods = returns_matrix.shape[1]
    n_splits = 3
    split_size = n_periods // n_splits
    robustness = {}
    for s in range(n_splits):
        start = s * split_size
        end = start + split_size if s < n_splits - 1 else n_periods
        # compute IC for this sub-period
        # use the last period of the sub-period as the signal time
        # and forward returns from the next period
        if end < n_periods:
            sig = signal
            fwd = returns_matrix[:, end:min(end + 20, n_periods)].mean(axis=1)
            valid = ~(np.isnan(sig) | np.isnan(fwd))
            if np.sum(valid) > 5 and np.std(sig[valid]) > 0:
                ic = np.corrcoef(
                    np.argsort(np.argsort(sig[valid])),
                    np.argsort(np.argsort(fwd[valid]))
                )[0, 1]
            else:
                ic = 0
            robustness[f"period_{s}"] = {"ic": float(ic), "start": start, "end": end}

    return {
        "decay": decay_results,
        "robustness": robustness,
        "decay_rate": (decay_results.get("5d", {}).get("ic", 0) - decay_results.get("60d", {}).get("ic", 0)) / 55 if "5d" in decay_results and "60d" in decay_results else 0,
    }


# ============================================================================
# 6. ALPHA DECOMPOSITION
# ============================================================================

def alpha_decomposition(portfolio_returns: np.ndarray,
                        market_returns: np.ndarray,
                        signal_returns: np.ndarray) -> dict:
    """Decompose portfolio returns into signal alpha, market
    exposure, and residual.

    portfolio_returns: (n_periods,) portfolio return series
    market_returns: (n_periods,) market return series
    signal_returns: (n_periods,) signal-based return series"""
    portfolio_returns = np.asarray(portfolio_returns, dtype=float)
    market_returns = np.asarray(market_returns, dtype=float)
    signal_returns = np.asarray(signal_returns, dtype=float)

    n = len(portfolio_returns)

    # market exposure (beta)
    if np.std(market_returns) > 0:
        beta = np.cov(portfolio_returns, market_returns)[0, 1] / np.var(market_returns)
    else:
        beta = 0

    # market component
    market_component = beta * market_returns

    # signal alpha
    if np.std(signal_returns) > 0:
        alpha_signal = np.corrcoef(portfolio_returns, signal_returns)[0, 1] * (
            np.std(portfolio_returns) / np.std(signal_returns)
        )
    else:
        alpha_signal = 0

    signal_component = alpha_signal * signal_returns

    # residual
    residual = portfolio_returns - market_component - signal_component

    # decomposition percentages
    total_var = np.var(portfolio_returns)
    market_pct = np.var(market_component) / total_var if total_var > 0 else 0
    signal_pct = np.var(signal_component) / total_var if total_var > 0 else 0
    residual_pct = np.var(residual) / total_var if total_var > 0 else 0

    # alpha (annualized)
    alpha_annual = (np.mean(portfolio_returns) - beta * np.mean(market_returns)) * 252

    # information ratio
    ir = alpha_annual / (np.std(residual, ddof=1) * math.sqrt(252)) if np.std(residual, ddof=1) > 0 else 0

    return {
        "beta": float(beta),
        "alpha_signal": float(alpha_signal),
        "alpha_annual": float(alpha_annual),
        "information_ratio": float(ir),
        "market_pct": float(market_pct),
        "signal_pct": float(signal_pct),
        "residual_pct": float(residual_pct),
        "total_return": float(np.sum(portfolio_returns)),
        "market_return": float(np.sum(market_component)),
        "signal_return": float(np.sum(signal_component)),
        "residual_return": float(np.sum(residual)),
    }


# ============================================================================
# 7. SIGNAL OVERLAP & EFFICIENCY
# ============================================================================

def signal_overlap_analysis(signals: dict) -> dict:
    """Measure overlap and unique information among signals.

    signals: dict of signal_name -> signal values"""
    signal_names = list(signals.keys())
    n_signals = len(signal_names)

    # correlation matrix
    corr_matrix = np.zeros((n_signals, n_signals))
    for i in range(n_signals):
        for j in range(n_signals):
            sig_i = signals[signal_names[i]]
            sig_j = signals[signal_names[j]]
            valid = ~(np.isnan(sig_i) | np.isnan(sig_j))
            if np.sum(valid) > 2 and np.std(sig_i[valid]) > 0 and np.std(sig_j[valid]) > 0:
                corr_matrix[i, j] = np.corrcoef(sig_i[valid], sig_j[valid])[0, 1]
            else:
                corr_matrix[i, j] = 0

    # average pairwise correlation
    iu = np.triu_indices(n_signals, k=1)
    avg_corr = np.mean(corr_matrix[iu]) if len(iu[0]) > 0 else 0

    # unique information: 1 - average correlation with other signals
    unique_info = {}
    for i, name in enumerate(signal_names):
        avg_corr_with_others = np.mean(np.abs(corr_matrix[i, np.arange(n_signals) != i]))
        unique_info[name] = 1 - avg_corr_with_others

    # most redundant signal (highest avg correlation with others)
    redundancy = {}
    for i, name in enumerate(signal_names):
        avg_corr_others = np.mean(np.abs(corr_matrix[i, np.arange(n_signals) != i]))
        redundancy[name] = float(avg_corr_others)

    most_redundant = max(redundancy, key=redundancy.get)
    most_unique = max(unique_info, key=unique_info.get)

    # effective number of independent signals
    # Using average correlation: ENB ≈ n / (1 + (n-1) * avg_corr)
    enb = n_signals / (1 + (n_signals - 1) * abs(avg_corr)) if abs(avg_corr) < 1 else 1

    return {
        "corr_matrix": corr_matrix,
        "signal_names": signal_names,
        "avg_pairwise_corr": float(avg_corr),
        "unique_info": unique_info,
        "redundancy": redundancy,
        "most_redundant": most_redundant,
        "most_unique": most_unique,
        "effective_n": float(enb),
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI CROSS-SECTIONAL EQUITY SIGNAL — self-test")
    print("=" * 78)

    n_stocks = 50
    n_periods = 252

    print(f"\n[1] SIGNAL CONSTRUCTION")
    np.random.seed(2026)
    prices = np.zeros((n_stocks, n_periods))
    volumes = np.zeros((n_stocks, n_periods))
    for i in range(n_stocks):
        prices[i, 0] = 50 + i
        for t in range(1, n_periods):
            prices[i, t] = prices[i, t - 1] * (1 + np.random.normal(0.0005 + i * 0.00002, 0.015 + i * 0.0005))
        volumes[i] = np.random.lognormal(10, 0.5, n_periods)

    fundamentals = np.random.normal(0, 1, n_stocks)
    sentiment = np.random.normal(0, 1, n_stocks)

    signals = build_equity_signals(prices, volumes, fundamentals, sentiment)
    print(f"  Signals built: {len(signals)}")
    print(f"  {list(signals.keys())}")

    print(f"\n[2] SIGNAL VALIDATION")
    # compute forward returns (next 20-day return)
    forward_ret = prices[:, -1] / prices[:, -21] - 1 if n_periods > 21 else prices[:, -1] / prices[:, -2] - 1

    print(f"  {'Signal':20s} {'IC':>7s} {'T-stat':>7s} {'HitRate':>8s} {'LS_Spread':>10s} {'Mono':>5s}")
    validation_results = {}
    for name, sig in signals.items():
        vr = validate_signal(sig, forward_ret)
        validation_results[name] = vr
        print(f"  {name:20s} {vr['ic']:7.3f} {vr['ic_tstat']:7.2f} "
              f"{vr['hit_rate']*100:7.1f}% {vr['ls_spread']*100:9.2f}% "
              f"{'Y' if vr['monotonic'] else 'N':>5s}")

    print(f"\n[3] SIGNAL COMBINATION")
    # combine top signals
    top_signals = {k: v for k, v in signals.items() if abs(validation_results[k]['ic']) > 0.05}
    if not top_signals:
        top_signals = signals

    combined_equal = combine_signals(top_signals, forward_ret, method="equal")
    combined_ic = combine_signals(top_signals, forward_ret, method="ic_weight")
    combined_reg = combine_signals(top_signals, forward_ret, method="regression")

    # validate combined
    cv_equal = validate_signal(combined_equal['combined_signal'], forward_ret)
    cv_ic = validate_signal(combined_ic['combined_signal'], forward_ret)
    cv_reg = validate_signal(combined_reg['combined_signal'], forward_ret)

    print(f"  Combined signals: {list(top_signals.keys())}")
    print(f"  Equal weight: IC={cv_equal['ic']:.3f}  T={cv_equal['ic_tstat']:.2f}  "
          f"Spread={cv_equal['ls_spread']*100:.2f}%")
    print(f"  IC weight:    IC={cv_ic['ic']:.3f}  T={cv_ic['ic_tstat']:.2f}  "
          f"Spread={cv_ic['ls_spread']*100:.2f}%")
    print(f"  Regression:   IC={cv_reg['ic']:.3f}  T={cv_reg['ic_tstat']:.2f}  "
          f"Spread={cv_reg['ls_spread']*100:.2f}%")

    best_combined = max([("equal", cv_equal), ("ic_weight", cv_ic), ("regression", cv_reg)],
                        key=lambda x: x[1]['ic'])[0]
    best_signal = combined_equal if best_combined == "equal" else (combined_ic if best_combined == "ic_weight" else combined_reg)

    print(f"\n[4] PORTFOLIO CONSTRUCTION")
    for ptype in ["long_short", "top_bottom", "long_only"]:
        port = construct_portfolio(best_signal['combined_signal'], forward_ret, portfolio_type=ptype)
        print(f"  {ptype:15s}: return={port['portfolio_return']*100:.2f}%  "
              f"Sharpe={port['portfolio_sharpe']:.2f}  "
              f"Spread={port['spread']*100:.2f}%")

    # quantile returns
    q_port = construct_portfolio(best_signal['combined_signal'], forward_ret, portfolio_type="long_short")
    print(f"  Quantile returns:")
    for q, r in q_port['quantile_returns'].items():
        print(f"    {q}: return={r['return']*100:.3f}%  vol={r['vol']*100:.3f}%  n={r['n']}")

    print(f"\n[5] SIGNAL DECAY & ROBUSTNESS")
    # returns matrix for decay analysis
    decay = signal_decay_robustness(best_signal['combined_signal'], prices)
    print(f"  Signal decay over horizons:")
    for h, r in decay['decay'].items():
        print(f"    {h}: IC={r['ic']:.3f}  T={r['t_stat']:.2f}")
    print(f"  Decay rate: {decay['decay_rate']:.5f} per period")
    print(f"  Robustness across sub-periods:")
    for p, r in decay['robustness'].items():
        print(f"    {p}: IC={r['ic']:.3f}")

    print(f"\n[6] ALPHA DECOMPOSITION")
    market_ret = np.mean(prices[:, 1:] / prices[:, :-1] - 1, axis=0)
    sig_ret = np.random.normal(0.0005, 0.01, n_periods - 1)
    port_ret = market_ret * 1.1 + sig_ret * 0.3 + np.random.normal(0, 0.005, n_periods - 1)

    ad = alpha_decomposition(port_ret, market_ret, sig_ret)
    print(f"  Beta: {ad['beta']:.2f}  Alpha signal: {ad['alpha_signal']:.3f}")
    print(f"  Alpha (annual): {ad['alpha_annual']*100:.2f}%  "
          f"IR: {ad['information_ratio']:.2f}")
    print(f"  Decomposition: market={ad['market_pct']*100:.1f}%  "
          f"signal={ad['signal_pct']*100:.1f}%  "
          f"residual={ad['residual_pct']*100:.1f}%")

    print(f"\n[7] SIGNAL OVERLAP & EFFICIENCY")
    overlap = signal_overlap_analysis(signals)
    print(f"  Avg pairwise correlation: {overlap['avg_pairwise_corr']:.3f}")
    print(f"  Effective N (signals): {overlap['effective_n']:.2f}")
    print(f"  Most redundant: {overlap['most_redundant']}  "
          f"Most unique: {overlap['most_unique']}")
    print(f"  Unique info per signal:")
    for name, ui in sorted(overlap['unique_info'].items(), key=lambda x: -x[1]):
        print(f"    {name:20s} {ui:.3f}")

    print(f"\n[8] CROSS-SECTIONAL SIGNAL DASHBOARD")
    valid_signals = {k: v for k, v in validation_results.items() if abs(v['ic']) > 0.05}
    print(f"  Signals with IC > 0.05: {len(valid_signals)}/{len(signals)}")
    if valid_signals:
        best_sig = max(valid_signals.items(), key=lambda x: abs(x[1]['ic']))
        print(f"  Best single: {best_sig[0]} (IC={best_sig[1]['ic']:.3f})")
    print(f"  Combined (best method: {best_combined}): IC={cv_equal['ic']:.3f}")
    print(f"  Decay: 5d IC={decay['decay'].get('5d', {}).get('ic', 0):.3f}  "
          f"60d IC={decay['decay'].get('60d', {}).get('ic', 0):.3f}")
    print(f"  Alpha: {ad['alpha_annual']*100:.2f}%  IR: {ad['information_ratio']:.2f}")
    print(f"  Efficiency: ENB={overlap['effective_n']:.2f}  "
          f"avg_corr={overlap['avg_pairwise_corr']:.3f}")
    print(f"  -> Cross-sectional signals rank stocks by expected")
    print(f"    return. IC measures predictive power. Combining")
    print(f"    signals improves robustness. Portfolios are built")
    print(f"    from signal rankings. Decay shows how fast signals")
    print(f"    lose power. Alpha decomposition separates signal")
    print(f"    from market. Overlap analysis removes redundancy.")

    print("\n" + "=" * 78)
    print("  CROSS-SECTIONAL EQUITY SIGNAL: signal construction,")
    print("  validation, combination, portfolio construction,")
    print("  decay & robustness, alpha decomposition, overlap.")
    print("  Finding alpha across the stock universe.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
