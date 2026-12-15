#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE MULTI-STRATEGY HEDGE FUND ENGINE
====================================================
This engine covers quantitative analysis of multi-strategy hedge
funds — combining diverse trading strategies (long/short equity,
global macro, event-driven, managed futures, etc.) into a unified
portfolio with style exposure analysis, risk decomposition, and
optimal strategy allocation.

  1. STRATEGY DECOMPOSITION — decompose a hedge fund's returns
     into contributions from individual strategies. Identify
     which strategies drive performance and risk.

  2. STYLE EXPOSURE ANALYSIS — measure a hedge fund's exposure
     to market factors (equity beta, interest rates, currencies,
     commodities, volatility). Style exposures change over time.

  3. STRATEGY CORRELATION & DIVERSIFICATION — analyze the
     correlation structure among strategies. Measure the
     diversification benefit of combining strategies.

  4. MULTI-STRATEGY OPTIMIZATION — find optimal weights across
     strategies to maximize risk-adjusted return, subject to
     constraints on gross/net exposure and strategy limits.

  5. EVENT-DRIVEN & ARBITRAGE ANALYSIS — model event-driven
     strategies (merger arbitrage, distressed debt, special
     situations) and their risk-return characteristics.

  6. MANAGED FUTURES & TREND-FOLLOWING — analyze managed
     futures/CTA strategies: trend-following, mean-reversion,
     and the diversification benefit in different market regimes.

  7. FUND-LEVEL RISK DECOMPOSITION — decompose fund-level risk
     into strategy risk, style risk, and idiosyncratic risk.
     Attribution of drawdowns to specific strategies.

  8. MULTI-STRATEGY HEDGE FUND DASHBOARD — strategy decomposition,
     style exposure, correlation/diversification, optimization,
     event-driven, managed futures, risk decomposition.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. STRATEGY DECOMPOSITION
# ============================================================================

def strategy_decomposition(fund_returns: np.ndarray,
                           strategy_returns: dict) -> dict:
    """Decompose fund returns into strategy contributions.

    fund_returns: (n_periods,) total fund returns
    strategy_returns: dict of strategy_name -> (n_periods,) returns"""
    fund_returns = np.asarray(fund_returns, dtype=float)
    n = len(fund_returns)

    strategy_names = list(strategy_returns.keys())

    # regress fund returns on strategy returns
    X = np.column_stack([
        np.asarray(strategy_returns[name], dtype=float)[:n]
        for name in strategy_names
    ])

    # add intercept
    X_with_intercept = np.column_stack([np.ones(n), X])

    # OLS regression
    y = fund_returns
    try:
        beta = np.linalg.lstsq(X_with_intercept, y, rcond=None)[0]
        intercept = beta[0]
        strategy_betas = beta[1:]
    except np.linalg.LinAlgError:
        intercept = 0
        strategy_betas = np.zeros(len(strategy_names))

    # predicted fund returns
    predicted = X_with_intercept @ beta
    residual = fund_returns - predicted

    # strategy contributions
    contributions = {}
    for i, name in enumerate(strategy_names):
        strategy_ret = np.asarray(strategy_returns[name], dtype=float)[:n]
        contrib = strategy_betas[i] * strategy_ret
        contributions[name] = {
            "beta": float(strategy_betas[i]),
            "avg_contribution": float(np.mean(contrib)),
            "total_contribution": float(np.sum(contrib)),
            "volatility": float(np.std(contrib, ddof=1)),
            "return": float(np.mean(strategy_ret)),
            "sharpe": float(np.mean(strategy_ret) / np.std(strategy_ret, ddof=1) * math.sqrt(252))
            if np.std(strategy_ret, ddof=1) > 0 else 0,
        }

    # R-squared
    ss_res = np.sum(residual ** 2)
    ss_tot = np.sum((fund_returns - np.mean(fund_returns)) ** 2)
    r_squared = 1 - ss_res / ss_tot if ss_tot > 0 else 0

    return {
        "strategy_contributions": contributions,
        "intercept": float(intercept),
        "r_squared": float(r_squared),
        "residual_vol": float(np.std(residual, ddof=1)),
        "total_return": float(np.mean(fund_returns)),
        "total_vol": float(np.std(fund_returns, ddof=1)),
        "sharpe": float(np.mean(fund_returns) / np.std(fund_returns, ddof=1) * math.sqrt(252))
        if np.std(fund_returns, ddof=1) > 0 else 0,
    }


# ============================================================================
# 2. STYLE EXPOSURE ANALYSIS
# ============================================================================

def style_exposure_analysis(fund_returns: np.ndarray,
                            factor_returns: dict,
                            rolling_window: int = 60) -> dict:
    """Measure a hedge fund's exposure to market factors.

    fund_returns: (n_periods,) fund returns
    factor_returns: dict of factor_name -> (n_periods,) factor returns
    rolling_window: rolling window for exposure estimation"""
    fund_returns = np.asarray(fund_returns, dtype=float)
    n = len(fund_returns)

    factor_names = list(factor_returns.keys())

    # full-sample exposures
    X = np.column_stack([
        np.asarray(factor_returns[name], dtype=float)[:n]
        for name in factor_names
    ])
    X_with_intercept = np.column_stack([np.ones(n), X])

    try:
        beta = np.linalg.lstsq(X_with_intercept, fund_returns, rcond=None)[0]
        full_betas = beta[1:]
    except np.linalg.LinAlgError:
        full_betas = np.zeros(len(factor_names))

    # full-sample R-squared
    predicted = X_with_intercept @ beta
    ss_res = np.sum((fund_returns - predicted) ** 2)
    ss_tot = np.sum((fund_returns - np.mean(fund_returns)) ** 2)
    full_r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0

    # rolling exposures
    rolling_betas = {}
    for start in range(0, max(1, n - rolling_window + 1), rolling_window):
        end = start + rolling_window
        if end > n:
            break

        y_r = fund_returns[start:end]
        X_r = np.column_stack([
            np.ones(end - start),
            np.column_stack([
                np.asarray(factor_returns[name], dtype=float)[start:end]
                for name in factor_names
            ])
        ])

        try:
            beta_r = np.linalg.lstsq(X_r, y_r, rcond=None)[0]
            rolling_betas[f"period_{start}"] = {
                name: float(beta_r[i + 1])
                for i, name in enumerate(factor_names)
            }
        except np.linalg.LinAlgError:
            pass

    # exposure statistics
    exposure_stats = {}
    for i, name in enumerate(factor_names):
        betas = [r[name] for r in rolling_betas.values()]
        if betas:
            exposure_stats[name] = {
                "full_beta": float(full_betas[i]),
                "avg_rolling_beta": float(np.mean(betas)),
                "beta_std": float(np.std(betas, ddof=1)),
                "min_beta": float(np.min(betas)),
                "max_beta": float(np.max(betas)),
            }

    return {
        "full_betas": dict(zip(factor_names, full_betas)),
        "exposure_stats": exposure_stats,
        "full_r_squared": float(full_r2),
        "rolling_betas": rolling_betas,
        "factor_names": factor_names,
    }


# ============================================================================
# 3. STRATEGY CORRELATION & DIVERSIFICATION
# ============================================================================

def strategy_correlation_analysis(strategy_returns: dict) -> dict:
    """Analyze correlation and diversification among strategies.

    strategy_returns: dict of strategy_name -> (n_periods,) returns"""
    strategy_names = list(strategy_returns.keys())
    n_strategies = len(strategy_names)

    # build return matrix
    ret_matrix = np.column_stack([
        np.asarray(strategy_returns[name], dtype=float)
        for name in strategy_names
    ])

    # correlation matrix
    corr = np.corrcoef(ret_matrix, rowvar=False)

    # average pairwise correlation
    iu = np.triu_indices(n_strategies, k=1)
    avg_corr = np.mean(corr[iu]) if len(iu[0]) > 0 else 0

    # strategy statistics
    stats = {}
    for i, name in enumerate(strategy_names):
        rets = ret_matrix[i]
        stats[name] = {
            "return": float(np.mean(rets)),
            "volatility": float(np.std(rets, ddof=1)),
            "sharpe": float(np.mean(rets) / np.std(rets, ddof=1) * math.sqrt(252))
            if np.std(rets, ddof=1) > 0 else 0,
            "max_drawdown": float(np.min(np.cumprod(1 + rets) - np.maximum.accumulate(np.cumprod(1 + rets)))),
            "avg_corr_with_others": float(np.mean(np.abs(corr[i, np.arange(n_strategies) != i]))),
        }

    # effective number of bets
    enb = n_strategies / (1 + (n_strategies - 1) * abs(avg_corr)) if abs(avg_corr) < 1 else 1

    # diversification ratio: equal-weight portfolio vol vs avg strategy vol
    eq_weights = np.ones(n_strategies) / n_strategies
    eq_port_vol = math.sqrt(eq_weights @ np.cov(ret_matrix, rowvar=False) @ eq_weights)
    avg_vol = np.mean([stats[n]['volatility'] for n in strategy_names])
    div_ratio = avg_vol / eq_port_vol if eq_port_vol > 0 else 0

    return {
        "corr_matrix": corr,
        "strategy_names": strategy_names,
        "avg_pairwise_corr": float(avg_corr),
        "stats": stats,
        "effective_n": float(enb),
        "diversification_ratio": float(div_ratio),
        "equal_weight_vol": float(eq_port_vol),
        "avg_strategy_vol": float(avg_vol),
    }


# ============================================================================
# 4. MULTI-STRATEGY OPTIMIZATION
# ============================================================================

def multi_strategy_optimization(strategy_returns: dict,
                                risk_free: float = 0.02,
                                constraints: dict = None) -> dict:
    """Optimize weights across strategies.

    strategy_returns: dict of strategy_name -> (n_periods,) returns
    risk_free: risk-free rate
    constraints: dict with:
        'max_weight': max weight per strategy
        'min_weight': min weight per strategy
        'max_gross': max gross exposure
        'min_gross': min gross exposure"""
    strategy_names = list(strategy_returns.keys())
    n_strategies = len(strategy_names)

    ret_matrix = np.column_stack([
        np.asarray(strategy_returns[name], dtype=float)
        for name in strategy_names
    ])

    mu = ret_matrix.mean(axis=0) * 252
    cov = np.cov(ret_matrix, rowvar=False) * 252

    if constraints is None:
        constraints = {
            'max_weight': 0.40,
            'min_weight': 0.0,
            'max_gross': 1.0,
            'min_gross': 0.8,
        }

    # mean-variance optimization with constraints
    # maximize: w' * (mu - rf) - 0.5 * lambda * w' * cov * w
    # Start with unconstrained, then project

    inv_cov = np.linalg.inv(cov + 1e-8 * np.eye(n_strategies))
    w_uncon = inv_cov @ (mu - risk_free) / 2.0

    # apply constraints
    w = np.maximum(w_uncon, constraints['min_weight'])
    w = np.minimum(w, constraints['max_weight'])

    # gross exposure constraint
    gross = np.sum(np.abs(w))
    if gross > constraints['max_gross']:
        w = w * constraints['max_gross'] / gross
    elif gross < constraints['min_gross']:
        # scale up towards min gross
        deficit = constraints['min_gross'] - gross
        # add to strategies with available capacity
        capacity = constraints['max_weight'] - w
        if np.sum(capacity) > 0:
            w = w + deficit * capacity / np.sum(capacity)

    # normalize
    s = np.sum(w)
    if s > 0:
        w = w / s

    # re-apply constraints
    w = np.maximum(w, constraints['min_weight'])
    w = np.minimum(w, constraints['max_weight'])
    s2 = np.sum(w)
    if s2 > 0:
        w = w / s2

    # portfolio metrics
    port_ret = (mu @ w).item()
    port_vol = math.sqrt(max(w @ cov @ w, 0))
    sharpe = (port_ret - risk_free) / port_vol if port_vol > 0 else 0

    # equal-weight comparison
    eq_w = np.ones(n_strategies) / n_strategies
    eq_ret = (mu @ eq_w).item()
    eq_vol = math.sqrt(max(eq_w @ cov @ eq_w, 0))
    eq_sharpe = (eq_ret - risk_free) / eq_vol if eq_vol > 0 else 0

    # min-variance comparison
    w_minvar = inv_cov @ np.ones(n_strategies)
    w_minvar = w_minvar / w_minvar.sum()
    minvar_ret = (mu @ w_minvar).item()
    minvar_vol = math.sqrt(max(w_minvar @ cov @ w_minvar, 0))
    minvar_sharpe = (minvar_ret - risk_free) / minvar_vol if minvar_vol > 0 else 0

    # risk contribution
    rc = w * (cov @ w)
    rc_pct = rc / np.sum(rc)

    return {
        "weights": w,
        "strategy_names": strategy_names,
        "port_return": port_ret,
        "port_vol": port_vol,
        "sharpe": sharpe,
        "equal_return": eq_ret,
        "equal_vol": eq_vol,
        "equal_sharpe": eq_sharpe,
        "minvar_return": minvar_ret,
        "minvar_vol": minvar_vol,
        "minvar_sharpe": minvar_sharpe,
        "risk_contrib": rc_pct,
        "constraints": constraints,
        "gross_exposure": float(np.sum(np.abs(w))),
    }


# ============================================================================
# 5. EVENT-DRIVEN & ARBITRAGE ANALYSIS
# ============================================================================

def event_driven_analysis(deal_spreads: np.ndarray,
                          deal_outcomes: np.ndarray,
                          holding_period: int = 60) -> dict:
    """Analyze event-driven strategies (merger arbitrage, etc.).

    deal_spreads: (n_deals,) initial deal spreads (%)
    deal_outcomes: (n_deals,) actual outcomes (0 = deal fails, 1 = deal closes)
    holding_period: typical holding period in days"""
    deal_spreads = np.asarray(deal_spreads, dtype=float) / 100
    deal_outcomes = np.asarray(deal_outcomes, dtype=float)
    n = len(deal_spreads)

    # deal success rate
    success_rate = np.mean(deal_outcomes)
    failure_rate = 1 - success_rate

    # expected return from successful deals
    # if deal closes: earn the spread
    success_return = np.mean(deal_spreads[deal_outcomes == 1]) if np.any(deal_outcomes == 1) else 0

    # loss from failed deals
    # if deal fails: lose the spread (stock falls back to pre-deal price)
    failure_loss = np.mean(deal_spreads[deal_outcomes == 0]) if np.any(deal_outcomes == 0) else 0

    # expected return
    expected_return = success_rate * success_return - failure_rate * failure_loss

    # annualized return
    annual_return = expected_return / (holding_period / 252)

    # win/loss distribution
    win_returns = deal_spreads[deal_outcomes == 1] if np.any(deal_outcomes == 1) else np.array([0])
    loss_returns = -deal_spreads[deal_outcomes == 0] if np.any(deal_outcomes == 0) else np.array([0])

    # Sharpe ratio (simplified)
    all_returns = np.concatenate([
        np.full(len(win_returns), success_return),
        np.full(len(loss_returns), -failure_loss)
    ]) if len(loss_returns) > 0 else win_returns
    sharpe = all_returns.mean() / all_returns.std(ddof=1) * math.sqrt(252 / holding_period) if all_returns.std(ddof=1) > 0 else 0

    # spread distribution
    spread_stats = {
        "avg_spread": float(np.mean(deal_spreads)),
        "min_spread": float(np.min(deal_spreads)),
        "max_spread": float(np.max(deal_spreads)),
        "spread_std": float(np.std(deal_spreads, ddof=1)),
    }

    # breakeven success rate
    # expected_return = 0 => success_rate * success_return = (1 - success_rate) * failure_loss
    if success_return + failure_loss > 0:
        breakeven_rate = failure_loss / (success_return + failure_loss)
    else:
        breakeven_rate = 0.5

    # deal count
    deal_stats = {
        "n_deals": n,
        "n_successful": int(np.sum(deal_outcomes == 1)),
        "n_failed": int(np.sum(deal_outcomes == 0)),
        "success_rate": float(success_rate),
    }

    return {
        "expected_return": float(expected_return),
        "annual_return": float(annual_return),
        "sharpe": float(sharpe),
        "success_return": float(success_return),
        "failure_loss": float(failure_loss),
        "breakeven_success_rate": float(breakeven_rate),
        "spread_stats": spread_stats,
        "deal_stats": deal_stats,
        "profitable": expected_return > 0,
    }


# ============================================================================
# 6. MANAGED FUTURES & TREND-FOLLOWING
# ============================================================================

def managed_futures_analysis(trend_returns: np.ndarray,
                              mr_returns: np.ndarray,
                              market_returns: np.ndarray = None) -> dict:
    """Analyze managed futures / CTA strategies.

    trend_returns: (n_periods,) trend-following strategy returns
    mr_returns: (n_periods,) mean-reversion strategy returns
    market_returns: (n_periods,) broad market returns"""
    trend_returns = np.asarray(trend_returns, dtype=float)
    mr_returns = np.asarray(mr_returns, dtype=float)

    # combined strategy (equal weight)
    combined = (trend_returns + mr_returns) / 2

    # strategy statistics
    def compute_stats(rets, name):
        sharpe = rets.mean() / rets.std(ddof=1) * math.sqrt(252) if rets.std(ddof=1) > 0 else 0
        equity = np.cumprod(1 + rets)
        mdd = (equity - np.maximum.accumulate(equity)).min()
        return {
            "name": name,
            "return": float(rets.mean()),
            "volatility": float(rets.std(ddof=1)),
            "sharpe": float(sharpe),
            "max_drawdown": float(mdd),
        }

    results = {
        "trend_following": compute_stats(trend_returns, "Trend Following"),
        "mean_reversion": compute_stats(mr_returns, "Mean Reversion"),
        "combined": compute_stats(combined, "Combined"),
    }

    # correlation between strategies
    if np.std(trend_returns) > 0 and np.std(mr_returns) > 0:
        corr = np.corrcoef(trend_returns, mr_returns)[0, 1]
    else:
        corr = 0

    # market exposure analysis
    if market_returns is not None:
        market_returns = np.asarray(market_returns, dtype=float)
        if len(market_returns) == len(trend_returns):
            # beta to market
            beta_trend = np.cov(trend_returns, market_returns)[0, 1] / (np.var(market_returns) + 1e-9)
            beta_mr = np.cov(mr_returns, market_returns)[0, 1] / (np.var(market_returns) + 1e-9)
            beta_combined = np.cov(combined, market_returns)[0, 1] / (np.var(market_returns) + 1e-9)

            results["market_beta"] = {
                "trend": float(beta_trend),
                "mean_rev": float(beta_mr),
                "combined": float(beta_combined),
            }

    # crisis alpha: performance in down markets
    if market_returns is not None and len(market_returns) == len(trend_returns):
        down_market = market_returns < 0
        if np.any(down_market):
            trend_down = np.mean(trend_returns[down_market])
            mr_down = np.mean(mr_returns[down_market])
            comb_down = np.mean(combined[down_market])
            results["crisis_alpha"] = {
                "trend": float(trend_down),
                "mean_rev": float(mr_down),
                "combined": float(comb_down),
                "down_periods": int(np.sum(down_market)),
            }

    results["trend_mr_corr"] = float(corr)

    return results


# ============================================================================
# 7. FUND-LEVEL RISK DECOMPOSITION
# ============================================================================

def fund_risk_decomposition(fund_returns: np.ndarray,
                            strategy_returns: dict,
                            factor_returns: dict = None) -> dict:
    """Decompose fund-level risk into strategy, style, and
    idiosyncratic components.

    fund_returns: (n_periods,) fund returns
    strategy_returns: dict of strategy_name -> (n_periods,) returns
    factor_returns: dict of factor_name -> (n_periods,) returns"""
    fund_returns = np.asarray(fund_returns, dtype=float)
    n = len(fund_returns)

    total_var = np.var(fund_returns, ddof=1)

    # strategy risk: variance explained by strategy returns
    strategy_names = list(strategy_returns.keys())
    X_strat = np.column_stack([
        np.asarray(strategy_returns[name], dtype=float)[:n]
        for name in strategy_names
    ])
    X_strat = np.column_stack([np.ones(n), X_strat])

    try:
        beta_strat = np.linalg.lstsq(X_strat, fund_returns, rcond=None)[0]
        strat_pred = X_strat @ beta_strat
        strat_residual = fund_returns - strat_pred
        strat_var = np.var(strat_pred, ddof=1)
        strat_r2 = 1 - np.var(strat_residual, ddof=1) / total_var if total_var > 0 else 0
    except np.linalg.LinAlgError:
        strat_var = 0
        strat_r2 = 0

    # factor risk: variance explained by factors (if provided)
    if factor_returns is not None and len(factor_returns) > 0:
        factor_names = list(factor_returns.keys())
        X_fac = np.column_stack([
            np.asarray(factor_returns[name], dtype=float)[:n]
            for name in factor_names
        ])
        X_fac = np.column_stack([np.ones(n), X_fac])

        try:
            beta_fac = np.linalg.lstsq(X_fac, fund_returns, rcond=None)[0]
            fac_pred = X_fac @ beta_fac
            fac_residual = fund_returns - fac_pred
            fac_var = np.var(fac_pred, ddof=1)
            fac_r2 = 1 - np.var(fac_residual, ddof=1) / total_var if total_var > 0 else 0
        except np.linalg.LinAlgError:
            fac_var = 0
            fac_r2 = 0
    else:
        fac_var = 0
        fac_r2 = 0

    # idiosyncratic risk: residual after both
    if factor_returns is not None:
        # combine strategy and factor predictors
        all_predictors = np.column_stack([
            np.ones(n),
            np.column_stack([
                np.asarray(strategy_returns[name], dtype=float)[:n]
                for name in strategy_names
            ]),
            np.column_stack([
                np.asarray(factor_returns[name], dtype=float)[:n]
                for name in factor_returns.keys()
            ])
        ])

        try:
            beta_all = np.linalg.lstsq(all_predictors, fund_returns, rcond=None)[0]
            all_pred = all_predictors @ beta_all
            idio_residual = fund_returns - all_pred
            idio_var = np.var(idio_residual, ddof=1)
            combined_r2 = 1 - idio_var / total_var if total_var > 0 else 0
        except np.linalg.LinAlgError:
            idio_var = 0
            combined_r2 = 0
    else:
        idio_var = np.var(strat_residual, ddof=1)
        combined_r2 = strat_r2

    # percentage contributions
    strat_pct = strat_var / total_var if total_var > 0 else 0
    fac_pct = fac_var / total_var if total_var > 0 else 0
    idio_pct = idio_var / total_var if total_var > 0 else 0

    return {
        "total_var": float(total_var),
        "strategy_var": float(strat_var),
        "strategy_pct": float(strat_pct),
        "factor_var": float(fac_var),
        "factor_pct": float(fac_pct),
        "idiosyncratic_var": float(idio_var),
        "idiosyncratic_pct": float(idio_pct),
        "strategy_r2": float(strat_r2),
        "factor_r2": float(fac_r2),
        "combined_r2": float(combined_r2),
        "total_vol": float(math.sqrt(total_var)),
        "strategy_vol": float(math.sqrt(strat_var)),
        "factor_vol": float(math.sqrt(fac_var)),
        "idio_vol": float(math.sqrt(idio_var)),
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI MULTI-STRATEGY HEDGE FUND — self-test")
    print("=" * 78)

    n_periods = 252

    print(f"\n[1] STRATEGY DECOMPOSITION")
    np.random.seed(2026)
    strategy_returns = {
        "LongShort_Equity": np.random.normal(0.0006, 0.01, n_periods),
        "Global_Macro": np.random.normal(0.0004, 0.008, n_periods),
        "Event_Driven": np.random.normal(0.0005, 0.007, n_periods),
        "Managed_Futures": np.random.normal(0.0003, 0.006, n_periods),
        "Credit": np.random.normal(0.0004, 0.005, n_periods),
    }

    # construct fund returns as combination + noise
    strat_matrix = np.column_stack([strategy_returns[k] for k in strategy_returns])
    weights = np.array([0.3, 0.2, 0.2, 0.15, 0.15])
    fund_ret = strat_matrix @ weights + np.random.normal(0, 0.002, n_periods)

    decomp = strategy_decomposition(fund_ret, strategy_returns)
    print(f"  Fund: return={decomp['total_return']*100:.3f}%  "
          f"vol={decomp['total_vol']*100:.3f}%  Sharpe={decomp['sharpe']:.2f}")
    print(f"  R-squared: {decomp['r_squared']:.3f}  Residual vol: {decomp['residual_vol']*100:.3f}%")
    print(f"  Strategy contributions:")
    print(f"  {'Strategy':20s} {'Beta':>7s} {'AvgContrib':>10s} {'Sharpe':>7s}")
    for name, r in decomp['strategy_contributions'].items():
        print(f"  {name:20s} {r['beta']:7.3f} {r['avg_contribution']*100:9.4f}% "
              f"{r['sharpe']:7.2f}")

    print(f"\n[2] STYLE EXPOSURE ANALYSIS")
    np.random.seed(2026)
    factor_returns = {
        "Equity": np.random.normal(0.0005, 0.01, n_periods),
        "InterestRate": np.random.normal(0.0002, 0.003, n_periods),
        "Currency": np.random.normal(0.0001, 0.004, n_periods),
        "Commodity": np.random.normal(0.0003, 0.005, n_periods),
        "Volatility": np.random.normal(0.0001, 0.004, n_periods),
    }

    style = style_exposure_analysis(fund_ret, factor_returns)
    print(f"  Full-sample R²: {style['full_r_squared']:.3f}")
    print(f"  Factor exposures:")
    print(f"  {'Factor':15s} {'Beta':>7s} {'AvgRoll':>8s} {'Std':>7s} {'Min':>7s} {'Max':>7s}")
    for name, r in style['exposure_stats'].items():
        print(f"  {name:15s} {r['full_beta']:7.3f} {r['avg_rolling_beta']:8.3f} "
              f"{r['beta_std']:7.3f} {r['min_beta']:7.3f} {r['max_beta']:7.3f}")

    print(f"\n[3] STRATEGY CORRELATION & DIVERSIFICATION")
    corr = strategy_correlation_analysis(strategy_returns)
    print(f"  Avg pairwise correlation: {corr['avg_pairwise_corr']:.3f}")
    print(f"  Effective N: {corr['effective_n']:.2f}")
    print(f"  Diversification ratio: {corr['diversification_ratio']:.2f}")
    print(f"  Equal-weight vol: {corr['equal_weight_vol']*100:.3f}%  "
          f"Avg strategy vol: {corr['avg_strategy_vol']*100:.3f}%")
    print(f"  {'Strategy':20s} {'Return':>8s} {'Vol':>7s} {'Sharpe':>7s} {'AvgCorr':>8s}")
    for name, r in corr['stats'].items():
        print(f"  {name:20s} {r['return']*100:7.3f}% {r['volatility']*100:6.3f}% "
              f"{r['sharpe']:7.2f} {r['avg_corr_with_others']:8.3f}")

    print(f"\n[4] MULTI-STRATEGY OPTIMIZATION")
    opt = multi_strategy_optimization(strategy_returns)
    print(f"  Optimized weights: {dict(zip(opt['strategy_names'], opt['weights']))}")
    print(f"  Optimized: return={opt['port_return']*100:.2f}%  "
          f"vol={opt['port_vol']*100:.2f}%  Sharpe={opt['sharpe']:.2f}")
    print(f"  Equal-weight: Sharpe={opt['equal_sharpe']:.2f}")
    print(f"  Min-variance: Sharpe={opt['minvar_sharpe']:.2f}  "
          f"vol={opt['minvar_vol']*100:.2f}%")
    print(f"  Gross exposure: {opt['gross_exposure']:.2f}")
    print(f"  Risk contributions: {dict(zip(opt['strategy_names'], opt['risk_contrib']))}")

    print(f"\n[5] EVENT-DRIVEN & ARBITRAGE ANALYSIS")
    np.random.seed(2026)
    n_deals = 500
    deal_spreads = np.clip(np.random.normal(3.0, 1.5, n_deals), 0.5, 10)
    deal_outcomes = np.random.choice([0, 1], n_deals, p=[0.15, 0.85])
    ed = event_driven_analysis(deal_spreads, deal_outcomes, holding_period=60)
    print(f"  Deals: {ed['deal_stats']['n_deals']}  "
          f"Success rate: {ed['deal_stats']['success_rate']*100:.1f}%")
    print(f"  Expected return: {ed['expected_return']*100:.3f}%  "
          f"Annualized: {ed['annual_return']*100:.2f}%")
    print(f"  Sharpe: {ed['sharpe']:.2f}  "
          f"Breakeven success: {ed['breakeven_success_rate']*100:.1f}%")
    print(f"  Profitable: {ed['profitable']}")

    print(f"\n[6] MANAGED FUTURES & TREND-FOLLOWING")
    np.random.seed(2026)
    trend = np.random.normal(0.0006, 0.008, n_periods)
    mr = np.random.normal(0.0003, 0.006, n_periods)
    market = np.random.normal(0.0004, 0.01, n_periods)
    mf = managed_futures_analysis(trend, mr, market)
    print(f"  {'Strategy':15s} {'Return':>8s} {'Vol':>7s} {'Sharpe':>7s} {'MDD':>7s}")
    for name, r in mf.items():
        if name in ("trend_following", "mean_reversion", "combined"):
            print(f"  {r['name']:15s} {r['return']*100:7.3f}% {r['volatility']*100:6.3f}% "
                  f"{r['sharpe']:7.2f} {r['max_drawdown']*100:6.2f}%")
    print(f"  Trend/MR correlation: {mf['trend_mr_corr']:.3f}")
    if "crisis_alpha" in mf:
        ca = mf["crisis_alpha"]
        print(f"  Crisis alpha (down markets): trend={ca['trend']*100:.3f}%  "
              f"MR={ca['mean_rev']*100:.3f}%  combined={ca['combined']*100:.3f}%")

    print(f"\n[7] FUND-LEVEL RISK DECOMPOSITION")
    risk = fund_risk_decomposition(fund_ret, strategy_returns, factor_returns)
    print(f"  Total vol: {risk['total_vol']*100:.3f}%")
    print(f"  Strategy risk: {risk['strategy_pct']*100:.1f}%  "
          f"Factor risk: {risk['factor_pct']*100:.1f}%  "
          f"Idiosyncratic: {risk['idiosyncratic_pct']*100:.1f}%")
    print(f"  Strategy R²: {risk['strategy_r2']:.3f}  "
          f"Factor R²: {risk['factor_r2']:.3f}  "
          f"Combined R²: {risk['combined_r2']:.3f}")

    print(f"\n[8] MULTI-STRATEGY HEDGE FUND DASHBOARD")
    print(f"  Decomposition: R²={decomp['r_squared']:.3f}  "
          f"top strategy={max(decomp['strategy_contributions'], key=lambda x: abs(decomp['strategy_contributions'][x]['avg_contribution']))}")
    print(f"  Style: top factor={max(style['exposure_stats'], key=lambda x: abs(style['exposure_stats'][x]['full_beta']))} "
          f"(beta={max(abs(r['full_beta']) for r in style['exposure_stats'].values()):.2f})")
    print(f"  Diversification: ENB={corr['effective_n']:.2f}  "
          f"div_ratio={corr['diversification_ratio']:.2f}")
    print(f"  Optimization: Sharpe={opt['sharpe']:.2f}  "
          f"vs equal={opt['equal_sharpe']:.2f}")
    print(f"  Event-driven: return={ed['annual_return']*100:.2f}%  "
          f"profitable={ed['profitable']}")
    print(f"  Managed futures: combined Sharpe={mf['combined']['sharpe']:.2f}")
    print(f"  Risk: strategy={risk['strategy_pct']*100:.1f}%  "
          f"factor={risk['factor_pct']*100:.1f}%  "
          f"idio={risk['idiosyncratic_pct']*100:.1f}%")
    print(f"  -> Multi-strategy hedge funds combine diverse trading")
    print(f"    strategies. Decomposition reveals what drives returns.")
    print(f"    Style exposure measures market sensitivity. Correlation")
    print(f"    analysis quantifies diversification. Optimization finds")
    print(f"    the best mix. Event-driven and managed futures add")
    print(f"    distinct return sources. Risk decomposition separates")
    print(f"    strategy, style, and idiosyncratic risk.")

    print("\n" + "=" * 78)
    print("  MULTI-STRATEGY HEDGE FUND: strategy decomposition,")
    print("  style exposure, correlation & diversification,")
    print("  multi-strategy optimization, event-driven,")
    print("  managed futures, fund-level risk decomposition.")
    print("  Allocating across the hedge fund strategy space.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
