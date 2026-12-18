#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE FACTOR INVESTING & MULTI-FACTOR ALPHA ENGINE
===============================================================
This engine covers factor investing — the systematic construction,
evaluation, and combination of investment factors that explain
cross-sectional returns. It builds and validates factor
construction, factor evaluation (IC, hit rate, monotonicity),
factor combination, and factor portfolio construction.

  1. FACTOR CONSTRUCTION — construct a suite of investment
     factors (value, momentum, quality, low-vol, size, etc.)
     from synthetic price and fundamental data.

  2. FACTOR EVALUATION — evaluate each factor's predictive
     power. Compute IC (information coefficient), hit rate,
     monotonicity, and factor correlation.

  3. FACTOR COMBINATION — combine factors into a composite
     signal. Test equal-weight, IC-weighted, and regression-
     weighted combinations.

  4. FACTOR PORTFOLIO CONSTRUCTION — construct portfolios from
     factor signals. Compute long-short and long-only factor
     portfolios, quantile spreads, and performance.

  5. FACTOR DECAY & ROBUSTNESS — analyze factor predictive
     power decay over time. Test factor robustness across
     different lookback windows and market conditions.

  6. FACTOR CORRELATION ANALYSIS — analyze the correlation
     structure of factors. Identify redundant factors and
     compute the effective number of independent factors.

  7. FACTOR RISK MODEL — build a factor risk model. Estimate
     factor exposures, factor returns, and the covariance
     matrix of factor returns.

  8. FACTOR INVESTING & MULTI-FACTOR ALPHA DASHBOARD — factor
     construction, evaluation, combination, portfolios, decay,
     correlation, risk model.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. FACTOR CONSTRUCTION
# ============================================================================

def construct_factors(prices: np.ndarray,
                      fundamentals: np.ndarray,
                      n_assets: int,
                      n_periods: int) -> dict:
    """Construct a suite of investment factors.

    prices: (n_periods, n_assets) price matrix
    fundamentals: (n_periods, n_assets) fundamental data (e.g., earnings, book value)
    n_assets: number of assets
    n_periods: number of time periods"""
    prices = np.asarray(prices, dtype=float)
    fundamentals = np.asarray(fundamentals, dtype=float)

    # compute returns
    returns = np.zeros((n_periods, n_assets))
    returns[1:] = prices[1:] / prices[:-1] - 1

    # 1. Momentum factor: past return over 12 months (use 12 periods)
    lookback = min(12, n_periods - 1)
    momentum = np.zeros((n_periods, n_assets))
    for t in range(lookback, n_periods):
        momentum[t] = prices[t] / prices[t - lookback] - 1
    # forward-fill initial values
    if lookback > 0:
        momentum[:lookback] = momentum[lookback]

    # 2. Value factor: book-to-price ratio
    value = np.zeros((n_periods, n_assets))
    for t in range(n_periods):
        value[t] = fundamentals[t] / prices[t]

    # 3. Quality factor: earnings stability (low variance of earnings growth)
    quality = np.zeros((n_periods, n_assets))
    window = min(12, n_periods)
    for t in range(window, n_periods):
        earnings_growth = np.diff(fundamentals[t - window:t + 1], axis=0)
        quality[t] = -np.std(earnings_growth, axis=0)  # negative = higher quality
    if window > 0:
        quality[:window] = quality[window]

    # 4. Low-volatility factor: negative of return volatility
    low_vol = np.zeros((n_periods, n_assets))
    window = min(20, n_periods - 1)
    for t in range(window, n_periods):
        low_vol[t] = -np.std(returns[t - window:t], axis=0)
    if window > 0:
        low_vol[:window] = low_vol[window]

    # 5. Size factor: negative of market cap (log)
    size = np.zeros((n_periods, n_assets))
    for t in range(n_periods):
        size[t] = -np.log(prices[t] * fundamentals[t])

    # 6. Reversal factor: short-term reversal (negative of 1-month return)
    reversal = np.zeros((n_periods, n_assets))
    lookback = min(1, n_periods - 1)
    if lookback > 0:
        for t in range(1, n_periods):
            reversal[t] = -returns[t]
        reversal[0] = 0

    # 7. Momentum-1M factor (short-term momentum)
    mom_1m = np.zeros((n_periods, n_assets))
    lookback = min(1, n_periods - 1)
    if lookback > 0:
        for t in range(1, n_periods):
            mom_1m[t] = prices[t] / prices[t - 1] - 1

    # 8. Volatility-adjusted momentum
    vamom = np.zeros((n_periods, n_assets))
    window = min(20, n_periods)
    for t in range(window, n_periods):
        vol = np.std(returns[t - window:t], axis=0)
        vamom[t] = momentum[t] / (vol + 1e-9)
    if window > 0:
        vamom[:window] = vamom[window]

    factors = {
        "Momentum": momentum,
        "Value": value,
        "Quality": quality,
        "LowVol": low_vol,
        "Size": size,
        "Reversal": reversal,
        "Mom1M": mom_1m,
        "VolAdjMom": vamom,
    }

    return {
        "factors": factors,
        "returns": returns,
        "fundamentals": fundamentals,
        "n_factors": len(factors),
    }


# ============================================================================
# 2. FACTOR EVALUATION
# ============================================================================

def factor_evaluation(factors: dict,
                      returns: np.ndarray,
                      n_assets: int) -> dict:
    """Evaluate each factor's predictive power.

    factors: dict of factor_name -> (n_periods, n_assets)
    returns: (n_periods, n_assets) asset returns
    n_assets: number of assets"""
    factor_names = list(factors.keys())
    n_periods = len(returns)

    results = {}

    for name in factor_names:
        factor = factors[name]

        # rank IC: correlation between factor and forward returns
        ic_series = []
        for t in range(1, n_periods):
            f_t = factor[t - 1]
            r_t = returns[t]

            # cross-sectional correlation
            if np.std(f_t) > 0 and np.std(r_t) > 0:
                ic = np.corrcoef(f_t, r_t)[0, 1]
            else:
                ic = 0
            ic_series.append(ic)

        ic_series = np.array(ic_series)
        avg_ic = np.mean(ic_series)
        ic_std = np.std(ic_series, ddof=1) if len(ic_series) > 1 else 0
        ic_t_stat = avg_ic / (ic_std / math.sqrt(len(ic_series))) if ic_std > 0 else 0
        ic_ir = avg_ic / ic_std if ic_std > 0 else 0

        # hit rate: fraction of periods where IC > 0
        hit_rate = np.mean(ic_series > 0)

        # monotonicity: Spearman correlation between factor and returns
        mono = 0
        # Use quintile-based monotonicity
        for t in range(1, min(100, n_periods)):
            f_t = factor[t - 1]
            r_t = returns[t]
            if len(np.unique(f_t)) > 2:
                # rank-based IC
                ranks_f = np.argsort(np.argsort(f_t))
                ranks_r = np.argsort(np.argsort(r_t))
                if np.std(ranks_f) > 0 and np.std(ranks_r) > 0:
                    mono += np.corrcoef(ranks_f, ranks_r)[0, 1]
        mono = mono / min(100, n_periods - 1) if n_periods > 1 else 0

        # factor return: long-short return using factor
        ls_returns = []
        for t in range(1, n_periods):
            f_t = factor[t - 1]
            r_t = returns[t]
            # long top quintile, short bottom quintile
            order = np.argsort(f_t)
            top = order[int(n_assets * 0.8):]
            bottom = order[:int(n_assets * 0.2)]
            ls_ret = np.mean(r_t[top]) - np.mean(r_t[bottom])
            ls_returns.append(ls_ret)

        ls_returns = np.array(ls_returns)
        ls_sharpe = ls_returns.mean() / ls_returns.std(ddof=1) * math.sqrt(252) if ls_returns.std(ddof=1) > 0 else 0

        results[name] = {
            "avg_ic": float(avg_ic),
            "ic_t_stat": float(ic_t_stat),
            "ic_ir": float(ic_ir),
            "hit_rate": float(hit_rate),
            "monotonicity": float(mono),
            "ls_sharpe": float(ls_sharpe),
            "ls_return": float(np.mean(ls_returns)),
            "ic_series": ic_series,
        }

    return {
        "factor_results": results,
        "n_factors": len(results),
    }


# ============================================================================
# 3. FACTOR COMBINATION
# ============================================================================

def factor_combination(factors: dict,
                       returns: np.ndarray,
                       n_assets: int) -> dict:
    """Combine factors into a composite signal.

    Test equal-weight, IC-weighted, and regression-weighted
    combinations.

    factors: dict of factor_name -> (n_periods, n_assets)
    returns: (n_periods, n_assets) asset returns
    n_assets: number of assets"""
    factor_names = list(factors.keys())
    n_periods = len(returns)
    n_factors = len(factor_names)

    # standardize each factor
    standardized = {}
    for name in factor_names:
        f = factors[name]
        standardized[name] = np.zeros_like(f)
        for t in range(n_periods):
            f_t = f[t]
            std = np.std(f_t)
            if std > 0:
                standardized[name][t] = (f_t - np.mean(f_t)) / std
            else:
                standardized[name][t] = 0

    # 1. Equal-weight combination
    eq_combined = np.zeros((n_periods, n_assets))
    for name in factor_names:
        eq_combined += standardized[name]
    eq_combined /= n_factors

    # 2. IC-weighted combination
    eval_result = factor_evaluation(factors, returns, n_assets)
    ic_weights = {}
    for name in factor_names:
        ic = eval_result["factor_results"][name]["avg_ic"]
        ic_weights[name] = max(0, ic)
    total_ic = sum(ic_weights.values())
    if total_ic > 0:
        ic_weights = {k: v / total_ic for k, v in ic_weights.items()}
    else:
        ic_weights = {k: 1.0 / n_factors for k in factor_names}

    ic_combined = np.zeros((n_periods, n_assets))
    for name in factor_names:
        ic_combined += ic_weights[name] * standardized[name]

    # 3. Regression-weighted combination
    reg_combined = np.zeros((n_periods, n_assets))
    for t in range(1, n_periods):
        # regress forward returns on factor values
        f_t = np.column_stack([standardized[name][t - 1] for name in factor_names])
        r_t = returns[t]

        # remove assets with zero variance
        valid = np.std(f_t, axis=0) > 0
        if np.sum(valid) == 0:
            continue

        f_valid = f_t[:, valid]
        # OLS weights
        try:
            beta, _, _, _ = np.linalg.lstsq(f_valid, r_t, rcond=None)
            weights_full = np.zeros(n_factors)
            valid_idx = np.where(valid)[0]
            weights_full[valid_idx] = beta
        except Exception:
            weights_full = np.ones(n_factors) / n_factors

        for j, name in enumerate(factor_names):
            reg_combined[t] += weights_full[j] * standardized[name][t - 1]

    # evaluate each combination
    combinations = {
        "EqualWeight": eq_combined,
        "ICWeighted": ic_combined,
        "Regression": reg_combined,
    }

    results = {}
    for name, comb in combinations.items():
        # IC of combined signal
        ic_series = []
        for t in range(1, n_periods):
            c_t = comb[t - 1]
            r_t = returns[t]
            if np.std(c_t) > 0 and np.std(r_t) > 0:
                ic = np.corrcoef(c_t, r_t)[0, 1]
            else:
                ic = 0
            ic_series.append(ic)
        ic_series = np.array(ic_series)

        avg_ic = np.mean(ic_series)
        ic_t = avg_ic / (np.std(ic_series, ddof=1) / math.sqrt(len(ic_series))) if np.std(ic_series, ddof=1) > 0 else 0

        # long-short returns
        ls_returns = []
        for t in range(1, n_periods):
            c_t = comb[t - 1]
            r_t = returns[t]
            order = np.argsort(c_t)
            top = order[int(n_assets * 0.8):]
            bottom = order[:int(n_assets * 0.2)]
            ls_ret = np.mean(r_t[top]) - np.mean(r_t[bottom])
            ls_returns.append(ls_ret)
        ls_returns = np.array(ls_returns)
        ls_sharpe = ls_returns.mean() / ls_returns.std(ddof=1) * math.sqrt(252) if ls_returns.std(ddof=1) > 0 else 0

        results[name] = {
            "avg_ic": float(avg_ic),
            "ic_t_stat": float(ic_t),
            "ls_sharpe": float(ls_sharpe),
            "ls_return": float(np.mean(ls_returns)),
            "combined_signal": comb,
        }

    results["ic_weights"] = ic_weights

    return {
        "combinations": results,
        "ic_weights": ic_weights,
    }


# ============================================================================
# 4. FACTOR PORTFOLIO CONSTRUCTION
# ============================================================================

def factor_portfolio_construction(combined_signal: np.ndarray,
                                  returns: np.ndarray,
                                  n_assets: int,
                                  n_quantiles: int = 5) -> dict:
    """Construct factor portfolios from the combined signal.

    combined_signal: (n_periods, n_assets) composite signal
    returns: (n_periods, n_assets) asset returns
    n_assets: number of assets
    n_quantiles: number of quantile portfolios"""
    combined_signal = np.asarray(combined_signal, dtype=float)
    returns = np.asarray(returns, dtype=float)
    n_periods = len(returns)

    # assign assets to quantiles
    quantile_returns = {f"Q{i+1}": [] for i in range(n_quantiles)}
    long_short_returns = []
    top_bottom_returns = []

    for t in range(1, n_periods):
        sig = combined_signal[t - 1]
        r_t = returns[t]

        # assign to quantiles
        order = np.argsort(sig)
        quantile_size = n_assets // n_quantiles

        for q in range(n_quantiles):
            start = q * quantile_size
            end = (q + 1) * quantile_size if q < n_quantiles - 1 else n_assets
            assets_in_q = order[start:end]
            if len(assets_in_q) > 0:
                quantile_returns[f"Q{q+1}"].append(np.mean(r_t[assets_in_q]))

        # long-short: Q5 - Q1
        q5 = np.mean(r_t[order[-quantile_size:]]) if quantile_size > 0 else 0
        q1 = np.mean(r_t[order[:quantile_size]]) if quantile_size > 0 else 0
        long_short_returns.append(q5 - q1)

        # top-bottom: top 20% - bottom 20%
        top_n = max(1, n_assets // 5)
        top_ret = np.mean(r_t[order[-top_n:]])
        bottom_ret = np.mean(r_t[order[:top_n]])
        top_bottom_returns.append(top_ret - bottom_ret)

    # compute performance
    ls_rets = np.array(long_short_returns)
    ls_sharpe = ls_rets.mean() / ls_rets.std(ddof=1) * math.sqrt(252) if ls_rets.std(ddof=1) > 0 else 0
    ls_annual = ls_rets.mean() * 252

    quantile_stats = {}
    for q in range(1, n_quantiles + 1):
        q_rets = np.array(quantile_returns[f"Q{q}"])
        quantile_stats[f"Q{q}"] = {
            "annual_return": float(q_rets.mean() * 252),
            "volatility": float(q_rets.std(ddof=1) * math.sqrt(252)),
            "sharpe": float(q_rets.mean() / q_rets.std(ddof=1) * math.sqrt(252)) if q_rets.std(ddof=1) > 0 else 0,
        }

    # monotonicity check
    annual_returns = [quantile_stats[f"Q{q}"]["annual_return"] for q in range(1, n_quantiles + 1)]
    mono = np.corrcoef(np.arange(n_quantiles), annual_returns)[0, 1] if np.std(annual_returns) > 0 else 0

    return {
        "quantile_returns": {f"Q{q}": np.array(quantile_returns[f"Q{q}"]) for q in range(1, n_quantiles + 1)},
        "quantile_stats": quantile_stats,
        "long_short_sharpe": float(ls_sharpe),
        "long_short_annual": float(ls_annual),
        "top_bottom_sharpe": float(np.mean(top_bottom_returns) / np.std(top_bottom_returns, ddof=1) * math.sqrt(252)) if np.std(top_bottom_returns, ddof=1) > 0 else 0,
        "monotonicity": float(mono),
        "n_quantiles": n_quantiles,
    }


# ============================================================================
# 5. FACTOR DECAY & ROBUSTNESS
# ============================================================================

def factor_decay_robustness(factors: dict,
                            returns: np.ndarray,
                            n_assets: int,
                            decay_windows: list = None) -> dict:
    """Analyze factor decay and robustness.

    factors: dict of factor_name -> (n_periods, n_assets)
    returns: (n_periods, n_assets) asset returns
    n_assets: number of assets
    decay_windows: list of lookback windows for decay analysis"""
    if decay_windows is None:
        decay_windows = [1, 5, 10, 20]

    factor_names = list(factors.keys())
    n_periods = len(returns)

    # decay analysis: IC at different forward horizons
    decay_results = {}
    for name in factor_names:
        factor = factors[name]
        decay = {}
        for lag in decay_windows:
            ic_series = []
            for t in range(lag, n_periods):
                f_t = factor[t - lag]
                r_t = returns[t]
                if np.std(f_t) > 0 and np.std(r_t) > 0:
                    ic = np.corrcoef(f_t, r_t)[0, 1]
                else:
                    ic = 0
                ic_series.append(ic)
            decay[f"lag_{lag}"] = float(np.mean(ic_series))
        decay_results[name] = decay

    # robustness: sub-period analysis
    robustness_results = {}
    half = n_periods // 2
    for name in factor_names:
        factor = factors[name]
        sub_ics = []
        for start in range(0, n_periods, 50):
            end = min(start + 50, n_periods)
            if end - start < 5:
                continue
            ic_series = []
            for t in range(max(1, start), end):
                f_t = factor[t - 1]
                r_t = returns[t]
                if np.std(f_t) > 0 and np.std(r_t) > 0:
                    ic = np.corrcoef(f_t, r_t)[0, 1]
                else:
                    ic = 0
                ic_series.append(ic)
            sub_ics.append(np.mean(ic_series))
        robustness_results[name] = {
            "sub_period_ics": sub_ics,
            "avg_sub_ic": float(np.mean(sub_ics)) if sub_ics else 0,
            "ic_std_across_periods": float(np.std(sub_ics, ddof=1)) if len(sub_ics) > 1 else 0,
        }

    return {
        "decay_results": decay_results,
        "robustness_results": robustness_results,
        "n_factors": len(factor_names),
    }


# ============================================================================
# 6. FACTOR CORRELATION ANALYSIS
# ============================================================================

def factor_correlation_analysis(factors: dict) -> dict:
    """Analyze factor correlation structure.

    factors: dict of factor_name -> (n_periods, n_assets)"""
    factor_names = list(factors.keys())
    n_factors = len(factor_names)
    n_periods = len(factors[factor_names[0]])

    # compute average cross-sectional correlation between factors
    corr_matrix = np.zeros((n_factors, n_factors))
    for i in range(n_factors):
        for j in range(n_factors):
            f1 = factors[factor_names[i]]
            f2 = factors[factor_names[j]]
            corr_series = []
            for t in range(n_periods):
                if np.std(f1[t]) > 0 and np.std(f2[t]) > 0:
                    corr = np.corrcoef(f1[t], f2[t])[0, 1]
                else:
                    corr = 0
                corr_series.append(corr)
            corr_matrix[i, j] = np.mean(corr_series)

    # effective number of independent factors
    # 1/(1 + avg_pairwise_corr)
    off_diag = corr_matrix[np.triu_indices(n_factors, 1)]
    avg_corr = np.mean(np.abs(off_diag))

    if avg_corr > 0 and avg_corr < 1:
        effective_n = 1 / (1 + avg_corr)
    else:
        effective_n = n_factors

    # identify redundant factors (high correlation with any other)
    redundant = {}
    for i in range(n_factors):
        max_corr = np.max(np.abs(corr_matrix[i, np.arange(n_factors) != i]))
        if max_corr > 0.7:
            j = np.argmax(np.abs(corr_matrix[i, np.arange(n_factors) != i]))
            redundant[factor_names[i]] = {
                "max_corr": float(max_corr),
                "with": factor_names[j],
            }

    return {
        "corr_matrix": corr_matrix,
        "factor_names": factor_names,
        "avg_pairwise_corr": float(avg_corr),
        "effective_n_factors": float(effective_n),
        "redundant_factors": redundant,
    }


# ============================================================================
# 7. FACTOR RISK MODEL
# ============================================================================

def factor_risk_model(factor_returns: dict,
                      n_factors: int) -> dict:
    """Build a factor risk model.

    factor_returns: dict of factor_name -> (n_periods,) factor returns
    n_factors: number of factors"""
    factor_names = list(factor_returns.keys())
    n_periods = len(factor_returns[factor_names[0]])

    # factor return matrix
    ret_matrix = np.column_stack([factor_returns[name] for name in factor_names])

    # factor covariance matrix
    cov_matrix = np.cov(ret_matrix, rowvar=False) * 252  # annualized

    # factor variances
    variances = np.diag(cov_matrix)

    # factor correlation matrix
    corr_matrix = np.corrcoef(ret_matrix, rowvar=False)

    # factor Sharpe ratios
    sharpes = {}
    for i, name in enumerate(factor_names):
        rets = ret_matrix[:, i]
        sharpes[name] = float(rets.mean() / rets.std(ddof=1) * math.sqrt(252)) if rets.std(ddof=1) > 0 else 0

    # factor betas (exposure of each factor to a market factor)
    # Use the equal-weight factor portfolio as market
    market = np.mean(ret_matrix, axis=1)
    betas = {}
    for i, name in enumerate(factor_names):
        rets = ret_matrix[:, i]
        if np.std(market) > 0 and np.std(rets) > 0:
            beta = np.cov(rets, market)[0, 1] / np.var(market)
        else:
            beta = 0
        betas[name] = float(beta)

    # eigenvalue analysis
    eigenvalues = np.linalg.eigvalsh(cov_matrix)
    total_var = np.sum(variances)
    variance_explained = eigenvalues / total_var

    # number of factors explaining 95% of variance
    cum_var = np.cumsum(np.sort(variance_explained)[::-1])
    n_95 = np.searchsorted(cum_var, 0.95) + 1

    return {
        "cov_matrix": cov_matrix,
        "corr_matrix": corr_matrix,
        "variances": variances,
        "sharpes": sharpes,
        "betas": betas,
        "eigenvalues": eigenvalues,
        "variance_explained": variance_explained,
        "n_95_var": int(n_95),
        "total_variance": float(total_var),
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI FACTOR INVESTING & MULTI-FACTOR ALPHA — self-test")
    print("=" * 78)

    n_assets = 50
    n_periods = 250

    print(f"\n[1] FACTOR CONSTRUCTION")
    np.random.seed(2026)
    # generate synthetic prices with factor structure
    prices = np.zeros((n_periods, n_assets))
    fundamentals = np.zeros((n_periods, n_assets))

    # base prices
    prices[0] = np.random.uniform(20, 100, n_assets)
    fundamentals[0] = np.random.uniform(10, 50, n_assets)

    for t in range(1, n_periods):
        # returns with factor structure
        market_ret = np.random.normal(0.0005, 0.01)
        asset_ret = market_ret + np.random.normal(0, 0.015, n_assets)
        prices[t] = prices[t - 1] * (1 + asset_ret)
        fundamentals[t] = fundamentals[t - 1] * (1 + np.random.normal(0.001, 0.02, n_assets))

    factor_data = construct_factors(prices, fundamentals, n_assets, n_periods)
    factors = factor_data["factors"]
    print(f"  Factors constructed: {factor_data['n_factors']}")
    print(f"  Factor names: {list(factors.keys())}")

    print(f"\n[2] FACTOR EVALUATION")
    eval_result = factor_evaluation(factors, factor_data["returns"], n_assets)
    print(f"  {'Factor':14s} {'AvgIC':>7s} {'T-stat':>7s} {'HitRate':>8s} {'Mono':>6s} {'LSSharpe':>9s}")
    for name, r in eval_result["factor_results"].items():
        print(f"  {name:14s} {r['avg_ic']:7.3f} {r['ic_t_stat']:7.2f} {r['hit_rate']*100:7.1f}% "
              f"{r['monotonicity']:6.3f} {r['ls_sharpe']:9.2f}")

    print(f"\n[3] FACTOR COMBINATION")
    combo = factor_combination(factors, factor_data["returns"], n_assets)
    print(f"  {'Method':12s} {'AvgIC':>7s} {'IC-T':>7s} {'LS-Sharpe':>10s} {'LS-Ret%':>8s}")
    for name, r in combo["combinations"].items():
        if name in ("combined_signal", "ic_weights"):
            continue
        print(f"  {name:12s} {r['avg_ic']:7.3f} {r['ic_t_stat']:7.2f} "
              f"{r['ls_sharpe']:10.2f} {r['ls_return']*100:8.2f}")
    print(f"  IC weights: {dict((k, round(v, 3)) for k, v in combo['ic_weights'].items())}")

    print(f"\n[4] FACTOR PORTFOLIO CONSTRUCTION")
    # use the best combination
    best_combo = max(
        [(k, v) for k, v in combo["combinations"].items() if k not in ("combined_signal", "ic_weights")],
        key=lambda x: x[1]["ls_sharpe"])
    best_signal = best_combo[1]["combined_signal"]

    portfolio = factor_portfolio_construction(best_signal, factor_data["returns"], n_assets, n_quantiles=5)
    print(f"  Using combination: {best_combo[0]}")
    print(f"  Quantile portfolio returns (annualized):")
    for q in range(1, 6):
        stats = portfolio["quantile_stats"][f"Q{q}"]
        print(f"    Q{q}: {stats['annual_return']*100:.2f}%  "
              f"vol={stats['volatility']*100:.2f}%  Sharpe={stats['sharpe']:.2f}")
    print(f"  Long-short Sharpe: {portfolio['long_short_sharpe']:.2f}  "
          f"Annual return: {portfolio['long_short_annual']*100:.2f}%")
    print(f"  Top-bottom Sharpe: {portfolio['top_bottom_sharpe']:.2f}  "
          f"Monotonicity: {portfolio['monotonicity']:.3f}")

    print(f"\n[5] FACTOR DECAY & ROBUSTNESS")
    decay = factor_decay_robustness(factors, factor_data["returns"], n_assets)
    print(f"  Factor decay (IC by lag):")
    print(f"  {'Factor':14s} {'Lag1':>7s} {'Lag5':>7s} {'Lag10':>7s} {'Lag20':>7s}")
    for name, d in decay["decay_results"].items():
        print(f"  {name:14s} {d['lag_1']:7.3f} {d['lag_5']:7.3f} "
              f"{d['lag_10']:7.3f} {d['lag_20']:7.3f}")
    print(f"  Robustness (sub-period ICs):")
    for name, r in decay["robustness_results"].items():
        print(f"    {name}: avg_IC={r['avg_sub_ic']:.3f}  "
              f"std={r['ic_std_across_periods']:.3f}")

    print(f"\n[6] FACTOR CORRELATION ANALYSIS")
    fcorr = factor_correlation_analysis(factors)
    print(f"  Average pairwise correlation: {fcorr['avg_pairwise_corr']:.3f}")
    print(f"  Effective number of factors: {fcorr['effective_n_factors']:.2f}")
    print(f"  Correlation matrix:")
    header = "  " + " ".join(f"{n[:6]:>6s}" for n in fcorr["factor_names"])
    print(header)
    for i, name in enumerate(fcorr["factor_names"]):
        row = "  " + " ".join(f"{fcorr['corr_matrix'][i, j]:6.2f}" for j in range(len(fcorr["factor_names"])))
        print(row)
    if fcorr["redundant_factors"]:
        print(f"  Redundant factors: {fcorr['redundant_factors']}")
    else:
        print(f"  No redundant factors (threshold: 0.70)")

    print(f"\n[7] FACTOR RISK MODEL")
    # construct factor returns from long-short portfolios
    factor_returns_dict = {}
    for name in factors:
        factor = factors[name]
        returns = factor_data["returns"]
        ls_rets = []
        for t in range(1, len(returns)):
            f_t = factor[t - 1]
            r_t = returns[t]
            order = np.argsort(f_t)
            top = order[int(n_assets * 0.8):]
            bottom = order[:int(n_assets * 0.2)]
            ls_ret = np.mean(r_t[top]) - np.mean(r_t[bottom])
            ls_rets.append(ls_ret)
        factor_returns_dict[name] = np.array(ls_rets)

    risk_model = factor_risk_model(factor_returns_dict, len(factor_returns_dict))
    print(f"  Factor Sharpe ratios: {dict((k, round(v, 2)) for k, v in risk_model['sharpes'].items())}")
    print(f"  Factor betas: {dict((k, round(v, 3)) for k, v in risk_model['betas'].items())}")
    print(f"  Total variance: {risk_model['total_variance']:.6f}")
    print(f"  Factors explaining 95% variance: {risk_model['n_95_var']}")
    print(f"  Eigenvalues: {[f'{v:.4f}' for v in risk_model['eigenvalues']]}")

    print(f"\n[8] FACTOR INVESTING & MULTI-FACTOR ALPHA DASHBOARD")
    best_factor = max(eval_result["factor_results"].items(), key=lambda x: abs(x[1]["avg_ic"]))
    print(f"  Factors constructed: {factor_data['n_factors']}")
    print(f"  Best single factor: {best_factor[0]}  IC={best_factor[1]['avg_ic']:.3f}  "
          f"T={best_factor[1]['ic_t_stat']:.2f}")
    best_combo_name = max(
        [k for k in combo['combinations'] if k not in ('combined_signal', 'ic_weights')],
        key=lambda k: combo['combinations'][k]['ls_sharpe'])
    print(f"  Best combination: {best_combo_name}  "
          f"LS-Sharpe={combo['combinations'][best_combo_name]['ls_sharpe']:.2f}")
    print(f"  Portfolio: LS-Sharpe={portfolio['long_short_sharpe']:.2f}  "
          f"mono={portfolio['monotonicity']:.3f}")
    print(f"  Decay: {len(decay['decay_results'])} factors tested across 4 lags")
    print(f"  Correlation: effective_N={fcorr['effective_n_factors']:.2f}  "
          f"avg_corr={fcorr['avg_pairwise_corr']:.3f}")
    print(f"  Risk model: {risk_model['n_95_var']} factors explain 95% variance")
    print(f"  -> Factor investing builds and evaluates investment")
    print(f"    factors that explain cross-sectional returns. Factor")
    print(f"    construction creates value, momentum, quality, and")
    print(f"    other factors. Factor evaluation measures predictive")
    print(f"    power via IC and hit rate. Factor combination")
    print(f"    creates a composite signal. Portfolio construction")
    print(f"    builds quantile portfolios. Decay analysis tracks")
    print(f"    predictive power over time. Correlation analysis")
    print(f"    identifies redundant factors. The risk model captures")
    print(f"    factor covariance and exposure structure.")

    print("\n" + "=" * 78)
    print("  FACTOR INVESTING & MULTI-FACTOR ALPHA: factor")
    print("  construction, evaluation, combination, portfolios,")
    print("  decay, correlation, risk model. Building and")
    print("  combining factors for cross-sectional alpha.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
