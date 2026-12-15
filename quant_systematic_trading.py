#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE SYSTEMATIC TRADING & RULE-BASED STRATEGY ENGINE
=================================================================
This engine covers systematic trading — the design, testing, and
optimization of rule-based trading strategies. It focuses on
methodological rigor: parameter optimization, walk-forward
validation, overfitting detection, and strategy robustness.

  1. RULE-BASED STRATEGY DESIGN — design parameterized trading
     rules (moving average crossovers, RSI thresholds, breakout
     systems, etc.) and test them systematically.

  2. PARAMETER OPTIMIZATION — find optimal parameters for a
     strategy using grid search and objective function
     evaluation. Distinguish in-sample from out-of-sample.

  3. WALK-FORWARD TESTING — validate strategies using walk-
     forward analysis: optimize on training windows, test on
     unseen holdout windows, and track performance degradation.

  4. OVERFITTING DETECTION — detect and measure overfitting.
     Compare in-sample vs out-of-sample performance, compute
     the overfitting ratio, and assess strategy robustness.

  5. STRATEGY ROBUSTNESS — test strategy robustness across
     different parameter neighborhoods, market conditions, and
     random seeds. Identify fragile vs robust strategies.

  6. MULTIPLE TESTING CORRECTION — apply statistical corrections
     for multiple hypothesis testing (Bonferroni, FDR) when
     testing many strategy parameters. Control false discovery.

  7. STRATEGY ENSEMBLES — combine multiple systematic strategies
     into ensembles to reduce overfitting and improve stability.

  8. SYSTEMATIC TRADING DASHBOARD — rule design, parameter
     optimization, walk-forward, overfitting detection,
     robustness, multiple testing, strategy ensembles.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. RULE-BASED STRATEGY DESIGN
# ============================================================================

def moving_average_crossover(prices: np.ndarray,
                             fast_window: int = 10,
                             slow_window: int = 30) -> dict:
    """Moving average crossover strategy.

    Buy when fast MA crosses above slow MA, sell when fast
    MA crosses below slow MA.

    prices: (n_periods,) price path
    fast_window: fast moving average window
    slow_window: slow moving average window"""
    prices = np.asarray(prices, dtype=float)
    n = len(prices)

    fast_ma = np.convolve(prices, np.ones(fast_window) / fast_window, mode='valid')
    slow_ma = np.convolve(prices, np.ones(slow_window) / slow_window, mode='valid')

    # align
    offset = slow_window - fast_window
    fast_aligned = np.full(n - slow_window + 1, np.nan)
    slow_aligned = np.full(n - slow_window + 1, np.nan)
    fast_aligned = fast_ma[offset:] if offset > 0 else fast_ma
    slow_aligned = slow_ma

    # generate signals
    position = np.zeros(len(fast_aligned))
    for t in range(1, len(fast_aligned)):
        if fast_aligned[t] > slow_aligned[t] and fast_aligned[t - 1] <= slow_aligned[t - 1]:
            position[t] = 1  # buy signal
        elif fast_aligned[t] < slow_aligned[t] and fast_aligned[t - 1] >= slow_aligned[t - 1]:
            position[t] = -1  # sell signal
        else:
            position[t] = position[t - 1]

    # compute returns
    price_aligned = prices[slow_window - 1:]
    strategy_returns = np.zeros(len(fast_aligned))
    for t in range(1, len(fast_aligned)):
        if position[t] == 1:
            strategy_returns[t] = price_aligned[t] / price_aligned[t - 1] - 1
        elif position[t] == -1:
            strategy_returns[t] = -(price_aligned[t] / price_aligned[t - 1] - 1)

    return {
        "fast_ma": fast_aligned,
        "slow_ma": slow_aligned,
        "position": position,
        "returns": strategy_returns,
        "n_buy_signals": int(np.sum(position == 1)),
        "n_sell_signals": int(np.sum(position == -1)),
        "equity": np.cumprod(1 + strategy_returns),
    }


def rsi_strategy(prices: np.ndarray,
                 period: int = 14,
                 oversold: float = 30.0,
                 overbought: float = 70.0) -> dict:
    """RSI mean-reversion strategy.

    Buy when RSI drops below oversold, sell when RSI rises
    above overbought.

    prices: (n_periods,) price path
    period: RSI calculation period
    oversold: buy threshold
    overbought: sell threshold"""
    prices = np.asarray(prices, dtype=float)
    n = len(prices)
    delta = np.diff(prices)

    # compute RSI
    gain = np.maximum(delta, 0)
    loss = np.maximum(-delta, 0)

    rsi = np.zeros(n)
    rsi[period] = 100 - 100 / (1 + np.sum(gain[:period]) / (np.sum(loss[:period]) + 1e-9))

    for t in range(period + 1, n):
        avg_gain = (np.sum(gain[t - period:t]) / period) if t >= period else 0
        avg_loss = (np.sum(loss[t - period:t]) / period) if t >= period else 0
        if avg_loss > 0:
            rs = avg_gain / avg_loss
            rsi[t] = 100 - 100 / (1 + rs)
        else:
            rsi[t] = 100

    # generate signals
    position = np.zeros(n)
    for t in range(1, n):
        if rsi[t] < oversold and rsi[t - 1] >= oversold:
            position[t] = 1  # buy
        elif rsi[t] > overbought and rsi[t - 1] <= overbought:
            position[t] = -1  # sell
        else:
            position[t] = position[t - 1]

    # compute returns
    returns = np.zeros(n)
    for t in range(1, n):
        if position[t] == 1:
            returns[t] = prices[t] / prices[t - 1] - 1
        elif position[t] == -1:
            returns[t] = -(prices[t] / prices[t - 1] - 1)

    return {
        "rsi": rsi,
        "position": position,
        "returns": returns,
        "n_buy_signals": int(np.sum((position == 1) & (position != np.roll(position, 1)))),
        "n_sell_signals": int(np.sum((position == -1) & (position != np.roll(position, 1)))),
        "equity": np.cumprod(1 + returns),
    }


def breakout_strategy(prices: np.ndarray,
                      lookback: int = 20) -> dict:
    """Donchian channel breakout strategy.

    Buy when price breaks above the N-day high, sell when
    price breaks below the N-day low.

    prices: (n_periods,) price path
    lookback: lookback period for high/low"""
    prices = np.asarray(prices, dtype=float)
    n = len(prices)

    high = np.full(n, np.nan)
    low = np.full(n, np.nan)
    for t in range(lookback, n):
        high[t] = np.max(prices[t - lookback:t])
        low[t] = np.min(prices[t - lookback:t])

    position = np.zeros(n)
    for t in range(lookback + 1, n):
        if prices[t] > high[t - 1]:
            position[t] = 1
        elif prices[t] < low[t - 1]:
            position[t] = -1
        else:
            position[t] = position[t - 1]

    returns = np.zeros(n)
    for t in range(1, n):
        if position[t] == 1:
            returns[t] = prices[t] / prices[t - 1] - 1
        elif position[t] == -1:
            returns[t] = -(prices[t] / prices[t - 1] - 1)

    return {
        "high": high,
        "low": low,
        "position": position,
        "returns": returns,
        "n_buy_signals": int(np.sum((position == 1) & (position != np.roll(position, 1)))),
        "n_sell_signals": int(np.sum((position == -1) & (position != np.roll(position, 1)))),
        "equity": np.cumprod(1 + returns),
    }


# ============================================================================
# 2. PARAMETER OPTIMIZATION
# ============================================================================

def parameter_optimization(prices: np.ndarray,
                           strategy_fn,
                           param_grid: dict,
                           objective: str = "sharpe") -> dict:
    """Optimize strategy parameters using grid search.

    prices: (n_periods,) price path
    strategy_fn: function that takes (prices, **params) and returns dict with 'returns'
    param_grid: dict of parameter_name -> list of values
    objective: 'sharpe', 'return', or 'calmar'"""
    results = []

    # enumerate parameter combinations
    param_names = list(param_grid.keys())
    param_values = [param_grid[name] for name in param_names]

    from itertools import product
    for combo in product(*param_values):
        params = dict(zip(param_names, combo))

        try:
            result = strategy_fn(prices, **params)
            rets = result['returns']

            if len(rets) < 2:
                continue

            if objective == "sharpe":
                sharpe = rets.mean() / rets.std(ddof=1) * math.sqrt(252) if rets.std(ddof=1) > 0 else 0
                score = sharpe
            elif objective == "return":
                score = np.prod(1 + rets) - 1
            elif objective == "calmar":
                equity = np.cumprod(1 + rets)
                mdd = (equity - np.maximum.accumulate(equity)).min()
                calmar = (np.prod(1 + rets) - 1) / abs(mdd) if mdd < 0 else 0
                score = calmar
            else:
                score = 0

            results.append({
                "params": params,
                "score": score,
                "return": float(np.prod(1 + rets) - 1),
                "sharpe": float(rets.mean() / rets.std(ddof=1) * math.sqrt(252)) if rets.std(ddof=1) > 0 else 0,
            })
        except Exception:
            continue

    if not results:
        return {"results": [], "best_params": {}, "best_score": 0}

    best = max(results, key=lambda x: x["score"])

    return {
        "results": results,
        "best_params": best["params"],
        "best_score": best["score"],
        "n_combinations": len(results),
    }


# ============================================================================
# 3. WALK-FORWARD TESTING
# ============================================================================

def walk_forward_test(prices: np.ndarray,
                      strategy_fn,
                      param_grid: dict,
                      train_window: int = 120,
                      test_window: int = 40,
                      objective: str = "sharpe") -> dict:
    """Walk-forward optimization and testing.

    Optimize parameters on training windows, test on unseen
    holdout windows. Track performance degradation.

    prices: (n_periods,) price path
    strategy_fn: strategy function
    param_grid: parameter grid
    train_window: training window size
    test_window: test window size"""
    prices = np.asarray(prices, dtype=float)
    n = len(prices)

    folds = []
    start = 0

    while start + train_window + test_window <= n:
        train_data = prices[start:start + train_window]
        test_data = prices[start + train_window:start + train_window + test_window]

        # optimize on training data
        train_opt = parameter_optimization(train_data, strategy_fn, param_grid, objective)

        if not train_opt["results"]:
            start += train_window + test_window
            continue

        best_params = train_opt["best_params"]

        # test on holdout
        try:
            test_result = strategy_fn(test_data, **best_params)
            test_rets = test_result['returns']

            if len(test_rets) < 2:
                start += train_window + test_window
                continue

            test_sharpe = test_rets.mean() / test_rets.std(ddof=1) * math.sqrt(252) if test_rets.std(ddof=1) > 0 else 0
            test_return = float(np.prod(1 + test_rets) - 1)

            folds.append({
                "train_params": best_params,
                "train_score": train_opt["best_score"],
                "test_sharpe": test_sharpe,
                "test_return": test_return,
                "start": start,
                "end": start + train_window + test_window,
            })
        except Exception:
            pass

        start += train_window + test_window

    if not folds:
        return {"folds": [], "avg_test_sharpe": 0, "degradation": 0, "n_folds": 0,
                "avg_train_score": 0, "total_return": 0, "wf_equity": np.array([]), "wf_sharpe": 0}

    avg_train = np.mean([f["train_score"] for f in folds])
    avg_test_sharpe = np.mean([f["test_sharpe"] for f in folds])
    degradation = avg_train - avg_test_sharpe

    # walk-forward equity curve
    wf_equity = np.cumprod(1 + np.array([f["test_return"] for f in folds]))

    return {
        "folds": folds,
        "avg_train_score": float(avg_train),
        "avg_test_sharpe": float(avg_test_sharpe),
        "degradation": float(degradation),
        "n_folds": len(folds),
        "wf_equity": wf_equity,
        "total_return": float(wf_equity[-1] - 1) if len(wf_equity) > 0 else 0,
        "wf_sharpe": float(avg_test_sharpe),
    }


# ============================================================================
# 4. OVERFITTING DETECTION
# ============================================================================

def overfitting_detection(prices: np.ndarray,
                          strategy_fn,
                          param_grid: dict) -> dict:
    """Detect and measure overfitting.

    Compare in-sample vs out-of-sample performance across the
    full parameter grid.

    prices: (n_periods,) price path
    strategy_fn: strategy function
    param_grid: parameter grid"""
    prices = np.asarray(prices, dtype=float)
    n = len(prices)

    # split into in-sample and out-of-sample
    split = int(n * 0.6)
    train = prices[:split]
    test = prices[split:]

    # optimize on training (in-sample)
    train_opt = parameter_optimization(train, strategy_fn, param_grid, "sharpe")

    if not train_opt["results"]:
        return {"overfit_ratio": 0, "is_overfit": False, "details": {}}

    best_params = train_opt["best_params"]

    # evaluate on training (in-sample)
    train_result = strategy_fn(train, **best_params)
    train_rets = train_result['returns']
    train_sharpe = train_rets.mean() / train_rets.std(ddof=1) * math.sqrt(252) if train_rets.std(ddof=1) > 0 else 0

    # evaluate on test (out-of-sample)
    try:
        test_result = strategy_fn(test, **best_params)
        test_rets = test_result['returns']
        test_sharpe = test_rets.mean() / test_rets.std(ddof=1) * math.sqrt(252) if test_rets.std(ddof=1) > 0 else 0
        test_return = float(np.prod(1 + test_rets) - 1)
    except Exception:
        test_sharpe = 0
        test_return = 0

    # overfitting ratio
    if train_sharpe > 0:
        overfit_ratio = 1 - (test_sharpe / train_sharpe)
    else:
        overfit_ratio = 0

    # is overfitted?
    is_overfit = overfit_ratio > 0.5 or test_sharpe < 0

    # average performance across all parameter combos
    all_test_sharpes = []
    for r in train_opt["results"]:
        try:
            test_res = strategy_fn(test, **r["params"])
            test_rets = test_res['returns']
            if len(test_rets) >= 2 and test_rets.std(ddof=1) > 0:
                s = test_rets.mean() / test_rets.std(ddof=1) * math.sqrt(252)
                all_test_sharpes.append(s)
        except Exception:
            pass

    avg_test_all = np.mean(all_test_sharpes) if all_test_sharpes else 0

    return {
        "best_params": best_params,
        "train_sharpe": float(train_sharpe),
        "test_sharpe": float(test_sharpe),
        "test_return": float(test_return),
        "overfit_ratio": float(overfit_ratio),
        "is_overfit": bool(is_overfit),
        "avg_test_all_params": float(avg_test_all),
        "n_param_combos": len(train_opt["results"]),
    }


# ============================================================================
# 5. STRATEGY ROBUSTNESS
# ============================================================================

def strategy_robustness(prices: np.ndarray,
                        strategy_fn,
                        base_params: dict,
                        param_neighbors: int = 2) -> dict:
    """Test strategy robustness across parameter neighborhoods.

    prices: (n_periods,) price path
    strategy_fn: strategy function
    base_params: base parameter values
    param_neighbors: how many values around each base to test"""
    prices = np.asarray(prices, dtype=float)

    # generate parameter neighborhoods
    neighborhoods = []
    for name, value in base_params.items():
        if isinstance(value, (int, float)):
            values = [value - param_neighbors, value - 1, value, value + 1, value + param_neighbors]
            values = [v for v in values if v > 1]  # window must be > 1
            neighborhoods.append((name, values))

    # test each neighborhood
    robustness_results = {}
    for name, values in neighborhoods:
        param_sharpes = []
        for v in values:
            test_params = base_params.copy()
            test_params[name] = v
            try:
                result = strategy_fn(prices, **test_params)
                rets = result['returns']
                if len(rets) >= 2 and rets.std(ddof=1) > 0:
                    s = rets.mean() / rets.std(ddof=1) * math.sqrt(252)
                    param_sharpes.append((v, s))
            except Exception:
                pass

        if param_sharpes:
            best_v = max(param_sharpes, key=lambda x: x[1])
            worst_v = min(param_sharpes, key=lambda x: x[1])
            base_v = base_params[name]
            base_sharpe = [s for v, s in param_sharpes if v == base_v][0] if any(v == base_v for v, s in param_sharpes) else 0

            robustness_results[name] = {
                "values_tested": [v for v, s in param_sharpes],
                "sharpes": [s for v, s in param_sharpes],
                "base_sharpe": float(base_sharpe),
                "best_sharpe": float(best_v[1]),
                "worst_sharpe": float(worst_v[1]),
                "sharpe_range": float(best_v[1] - worst_v[1]),
                "robustness_score": 1 - (best_v[1] - worst_v[1]) / (abs(best_v[1]) + 1e-9) if best_v[1] != 0 else 0,
            }

    # overall robustness
    if robustness_results:
        avg_robustness = np.mean([r["robustness_score"] for r in robustness_results.values()])
        avg_sharpe_range = np.mean([r["sharpe_range"] for r in robustness_results.values()])
    else:
        avg_robustness = 0
        avg_sharpe_range = 0

    return {
        "robustness_results": robustness_results,
        "avg_robustness": float(avg_robustness),
        "avg_sharpe_range": float(avg_sharpe_range),
        "is_robust": bool(avg_robustness > 0.5),
    }


# ============================================================================
# 6. MULTIPLE TESTING CORRECTION
# ============================================================================

def multiple_testing_correction(results: list,
                               alpha: float = 0.05) -> dict:
    """Apply multiple testing corrections.

    results: list of dicts with 'score' and 'params'
    alpha: significance level"""
    if not results:
        return {"bonferroni": [], "fdr": [], "n_significant": 0}

    scores = np.array([r["score"] for r in results])
    n_tests = len(scores)

    # p-values from t-distribution approximation
    # For Sharpe ratios, use a normal approximation
    from statistics import NormalDist
    nd = NormalDist()

    # Convert Sharpe to p-value: p = 2 * (1 - Phi(|sharpe| / sqrt(N)))
    # Assume N = 252 for annualized
    N = 252
    p_values = np.array([2 * (1 - nd.cdf(abs(s) / math.sqrt(N))) for s in scores])

    # Bonferroni: reject if p < alpha / n
    bonferroni_threshold = alpha / n_tests
    bonferroni_significant = [i for i, p in enumerate(p_values) if p < bonferroni_threshold]

    # FDR (Benjamini-Hochberg)
    order = np.argsort(p_values)
    fdr_significant = []
    for rank, idx in enumerate(order):
        fdr_threshold = (rank + 1) / n_tests * alpha
        if p_values[idx] < fdr_threshold:
            fdr_significant.append(idx)
        else:
            break

    # sorted p-values
    sorted_p = np.sort(p_values)

    return {
        "bonferroni_threshold": float(bonferroni_threshold),
        "bonferroni_significant": [int(i) for i in bonferroni_significant],
        "fdr_significant": [int(i) for i in fdr_significant],
        "n_bonferroni": len(bonferroni_significant),
        "n_fdr": len(fdr_significant),
        "p_values": p_values.tolist(),
        "sorted_p_values": sorted_p.tolist(),
        "n_tests": n_tests,
    }


# ============================================================================
# 7. STRATEGY ENSEMBLES
# ============================================================================

def strategy_ensemble(price_data: dict,
                      strategy_fns: list,
                      param_sets: list,
                      weighting: str = "equal") -> dict:
    """Combine multiple systematic strategies into an ensemble.

    price_data: dict of strategy_name -> price array
    strategy_fns: list of strategy functions
    param_sets: list of parameter dicts (one per strategy)
    weighting: 'equal', 'sharpe', or 'inverse_vol'"""
    strategy_names = list(price_data.keys())
    n_strategies = len(strategy_names)

    # compute individual strategy returns
    individual_returns = {}
    individual_sharpes = {}

    for i, name in enumerate(strategy_names):
        prices = price_data[name]
        params = param_sets[i] if i < len(param_sets) else {}
        try:
            result = strategy_fns[i](prices, **params)
            rets = result['returns']
            if len(rets) >= 2:
                individual_returns[name] = rets
                individual_sharpes[name] = rets.mean() / rets.std(ddof=1) * math.sqrt(252) if rets.std(ddof=1) > 0 else 0
        except Exception:
            pass

    if not individual_returns:
        return {"ensemble_returns": np.array([]), "equity": np.array([]), "n_strategies": 0}

    # align return series to common length
    min_len = min(len(r) for r in individual_returns.values())
    aligned_returns = {}
    for name, rets in individual_returns.items():
        aligned_returns[name] = rets[:min_len]

    # compute weights
    if weighting == "equal":
        weights = np.ones(len(aligned_returns)) / len(aligned_returns)
    elif weighting == "sharpe":
        sharpes = np.array([individual_sharpes[name] for name in aligned_returns.keys()])
        sharpes = np.maximum(sharpes, 0)
        if np.sum(sharpes) > 0:
            weights = sharpes / np.sum(sharpes)
        else:
            weights = np.ones(len(aligned_returns)) / len(aligned_returns)
    elif weighting == "inverse_vol":
        vols = np.array([aligned_returns[name].std(ddof=1) for name in aligned_returns.keys()])
        inv_vols = 1 / (vols + 1e-9)
        weights = inv_vols / np.sum(inv_vols)
    else:
        weights = np.ones(len(aligned_returns)) / len(aligned_returns)

    strategy_names_aligned = list(aligned_returns.keys())

    # ensemble returns
    ensemble_rets = np.zeros(min_len)
    for i, name in enumerate(strategy_names_aligned):
        ensemble_rets += weights[i] * aligned_returns[name]

    equity = np.cumprod(1 + ensemble_rets)
    sharpe = ensemble_rets.mean() / ensemble_rets.std(ddof=1) * math.sqrt(252) if ensemble_rets.std(ddof=1) > 0 else 0

    # compare with best individual
    best_individual = max(individual_sharpes.items(), key=lambda x: x[1])

    return {
        "ensemble_returns": ensemble_rets,
        "equity": equity,
        "ensemble_sharpe": float(sharpe),
        "ensemble_return": float(equity[-1] - 1),
        "weights": dict(zip(strategy_names_aligned, weights)),
        "individual_sharpes": {k: float(v) for k, v in individual_sharpes.items()},
        "best_individual": best_individual[0],
        "best_individual_sharpe": float(best_individual[1]),
        "n_strategies": len(aligned_returns),
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI SYSTEMATIC TRADING & RULE-BASED STRATEGY — self-test")
    print("=" * 78)

    n_periods = 500

    print(f"\n[1] RULE-BASED STRATEGY DESIGN")
    np.random.seed(2026)
    prices = np.zeros(n_periods)
    prices[0] = 100.0
    for t in range(1, n_periods):
        prices[t] = prices[t - 1] * (1 + np.random.normal(0.0003, 0.012))

    # Moving average crossover
    ma = moving_average_crossover(prices, fast_window=10, slow_window=30)
    ma_rets = ma['returns']
    ma_sharpe = ma_rets.mean() / ma_rets.std(ddof=1) * math.sqrt(252) if ma_rets.std(ddof=1) > 0 else 0
    print(f"  MA Crossover (10/30): {ma['n_buy_signals']} buys  "
          f"{ma['n_sell_signals']} sells  Sharpe={ma_sharpe:.2f}")

    # RSI strategy
    rsi = rsi_strategy(prices, period=14, oversold=30, overbought=70)
    rsi_rets = rsi['returns']
    rsi_sharpe = rsi_rets.mean() / rsi_rets.std(ddof=1) * math.sqrt(252) if rsi_rets.std(ddof=1) > 0 else 0
    print(f"  RSI Strategy (14, 30/70): {rsi['n_buy_signals']} buys  "
          f"{rsi['n_sell_signals']} sells  Sharpe={rsi_sharpe:.2f}")

    # Breakout strategy
    bo = breakout_strategy(prices, lookback=20)
    bo_rets = bo['returns']
    bo_sharpe = bo_rets.mean() / bo_rets.std(ddof=1) * math.sqrt(252) if bo_rets.std(ddof=1) > 0 else 0
    print(f"  Breakout (20d): {bo['n_buy_signals']} buys  "
          f"{bo['n_sell_signals']} sells  Sharpe={bo_sharpe:.2f}")

    print(f"\n[2] PARAMETER OPTIMIZATION")
    # Optimize MA crossover parameters
    ma_grid = {"fast_window": [5, 10, 15, 20], "slow_window": [20, 30, 40, 50]}
    ma_opt = parameter_optimization(prices, moving_average_crossover, ma_grid, "sharpe")
    print(f"  MA Crossover parameter optimization:")
    print(f"  Combinations tested: {ma_opt['n_combinations']}")
    print(f"  Best params: fast={ma_opt['best_params']['fast_window']}  "
          f"slow={ma_opt['best_params']['slow_window']}  "
          f"Score (Sharpe)={ma_opt['best_score']:.2f}")

    # Optimize RSI parameters
    rsi_grid = {"period": [7, 14, 21], "oversold": [25, 30, 35], "overbought": [65, 70, 75]}
    rsi_opt = parameter_optimization(prices, rsi_strategy, rsi_grid, "sharpe")
    print(f"  RSI parameter optimization:")
    print(f"  Combinations tested: {rsi_opt['n_combinations']}")
    print(f"  Best params: period={rsi_opt['best_params']['period']}  "
          f"oversold={rsi_opt['best_params']['oversold']}  "
          f"overbought={rsi_opt['best_params']['overbought']}  "
          f"Score={rsi_opt['best_score']:.2f}")

    print(f"\n[3] WALK-FORWARD TESTING")
    wf_ma = walk_forward_test(prices, moving_average_crossover, ma_grid,
                              train_window=150, test_window=40)
    print(f"  MA Crossover walk-forward:")
    print(f"  Folds: {wf_ma['n_folds']}  "
          f"Avg train Sharpe: {wf_ma['avg_train_score']:.2f}  "
          f"Avg test Sharpe: {wf_ma['avg_test_sharpe']:.2f}")
    print(f"  Degradation: {wf_ma['degradation']:.2f}  "
          f"WF return: {wf_ma['total_return']*100:.2f}%")

    wf_rsi = walk_forward_test(prices, rsi_strategy, rsi_grid,
                               train_window=150, test_window=40)
    print(f"  RSI walk-forward:")
    print(f"  Folds: {wf_rsi['n_folds']}  "
          f"Avg train Sharpe: {wf_rsi['avg_train_score']:.2f}  "
          f"Avg test Sharpe: {wf_rsi['avg_test_sharpe']:.2f}")

    print(f"\n[4] OVERFITTING DETECTION")
    of_ma = overfitting_detection(prices, moving_average_crossover, ma_grid)
    print(f"  MA Crossover:")
    print(f"  Train Sharpe: {of_ma['train_sharpe']:.2f}  "
          f"Test Sharpe: {of_ma['test_sharpe']:.2f}  "
          f"Test return: {of_ma['test_return']*100:.2f}%")
    print(f"  Overfit ratio: {of_ma['overfit_ratio']*100:.1f}%  "
          f"Is overfit: {of_ma['is_overfit']}")
    print(f"  Avg test (all params): {of_ma['avg_test_all_params']:.2f}")

    of_rsi = overfitting_detection(prices, rsi_strategy, rsi_grid)
    print(f"  RSI Strategy:")
    print(f"  Train Sharpe: {of_rsi['train_sharpe']:.2f}  "
          f"Test Sharpe: {of_rsi['test_sharpe']:.2f}  "
          f"Overfit ratio: {of_rsi['overfit_ratio']*100:.1f}%  "
          f"Is overfit: {of_rsi['is_overfit']}")

    print(f"\n[5] STRATEGY ROBUSTNESS")
    rob_ma = strategy_robustness(prices, moving_average_crossover,
                                {"fast_window": 10, "slow_window": 30})
    print(f"  MA Crossover robustness:")
    for param, r in rob_ma['robustness_results'].items():
        print(f"    {param}: base={r['base_sharpe']:.2f}  "
              f"range={r['sharpe_range']:.2f}  "
              f"robustness={r['robustness_score']:.2f}")
    print(f"  Avg robustness: {rob_ma['avg_robustness']:.2f}  "
          f"Is robust: {rob_ma['is_robust']}")

    rob_rsi = strategy_robustness(prices, rsi_strategy,
                                  {"period": 14, "oversold": 30, "overbought": 70})
    print(f"  RSI robustness: avg={rob_rsi['avg_robustness']:.2f}  "
          f"Is robust: {rob_rsi['is_robust']}")

    print(f"\n[6] MULTIPLE TESTING CORRECTION")
    # Use MA optimization results
    mt = multiple_testing_correction(ma_opt['results'])
    print(f"  Tests: {mt['n_tests']}")
    print(f"  Bonferroni threshold: {mt['bonferroni_threshold']:.6f}  "
          f"Significant: {mt['n_bonferroni']}")
    print(f"  FDR significant: {mt['n_fdr']}")
    print(f"  Sorted p-values: {[f'{p:.4f}' for p in mt['sorted_p_values'][:5]]}")

    print(f"\n[7] STRATEGY ENSEMBLES")
    # Ensemble of MA, RSI, and Breakout
    ensemble_data = {
        "MA_Crossover": prices,
        "RSI": prices,
        "Breakout": prices,
    }
    ensemble_fns = [moving_average_crossover, rsi_strategy, breakout_strategy]
    ensemble_params = [{"fast_window": 10, "slow_window": 30},
                       {"period": 14, "oversold": 30, "overbought": 70},
                       {"lookback": 20}]

    ens = strategy_ensemble(ensemble_data, ensemble_fns, ensemble_params, "equal")
    print(f"  Ensemble (equal weight):")
    print(f"  Strategies: {ens['n_strategies']}  "
          f"Ensemble Sharpe: {ens['ensemble_sharpe']:.2f}  "
          f"Return: {ens['ensemble_return']*100:.2f}%")
    print(f"  Individual Sharpes: {dict((k, round(v, 2)) for k, v in ens['individual_sharpes'].items())}")
    print(f"  Best individual: {ens['best_individual']} (Sharpe={ens['best_individual_sharpe']:.2f})")

    # Sharpe-weighted ensemble
    ens_s = strategy_ensemble(ensemble_data, ensemble_fns, ensemble_params, "sharpe")
    print(f"  Ensemble (sharpe weight): Sharpe={ens_s['ensemble_sharpe']:.2f}  "
          f"Return={ens_s['ensemble_return']*100:.2f}%")

    print(f"\n[8] SYSTEMATIC TRADING DASHBOARD")
    print(f"  MA Crossover: Sharpe={ma_sharpe:.2f}  "
          f"Best params: {ma_opt['best_params']}")
    print(f"  RSI: Sharpe={rsi_sharpe:.2f}  "
          f"Best params: {rsi_opt['best_params']}")
    print(f"  Breakout: Sharpe={bo_sharpe:.2f}")
    print(f"  Walk-forward (MA): train={wf_ma['avg_train_score']:.2f}  "
          f"test={wf_ma['avg_test_sharpe']:.2f}  "
          f"degradation={wf_ma['degradation']:.2f}")
    print(f"  Overfitting (MA): ratio={of_ma['overfit_ratio']*100:.1f}%  "
          f"overfit={of_ma['is_overfit']}")
    print(f"  Robustness (MA): {rob_ma['avg_robustness']:.2f}  "
          f"robust={rob_ma['is_robust']}")
    print(f"  Multiple testing: {mt['n_tests']} tests  "
          f"Bonferroni sig={mt['n_bonferroni']}  FDR sig={mt['n_fdr']}")
    print(f"  Ensemble: Sharpe={ens['ensemble_sharpe']:.2f}  "
          f"vs best individual={ens['best_individual_sharpe']:.2f}")
    print(f"  -> Systematic trading uses rule-based strategies with")
    print(f"    disciplined methodology. Parameter optimization finds")
    print(f"    the best settings. Walk-forward testing validates on")
    print(f"    unseen data. Overfitting detection reveals if a strategy")
    print(f"    is too tuned. Robustness checks parameter neighborhoods.")
    print(f"    Multiple testing correction controls false discoveries.")
    print(f"    Ensembles combine strategies for stability.")

    print("\n" + "=" * 78)
    print("  SYSTEMATIC TRADING & RULE-BASED STRATEGY: strategy")
    print("  design, parameter optimization, walk-forward testing,")
    print("  overfitting detection, robustness, multiple testing,")
    print("  strategy ensembles. Disciplined systematic trading.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
