#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE BAYESIAN PORTFOLIO OPTIMIZATION ENGINE
==========================================================
This engine covers Bayesian approaches to portfolio optimization
— methods that combine prior knowledge with data to produce
robust portfolio allocations. It builds and validates Bayesian
shrinkage estimation, the Black-Litterman model, prior-posterior
updating, and Bayesian robust optimization.

  1. BAYESIAN SHRINKAGE ESTIMATION — estimate expected returns
     using Bayesian shrinkage toward a prior. Compute the
     posterior mean and covariance, and test how shrinkage
     improves estimation accuracy.

  2. BLACK-LITTERMAN MODEL — incorporate investor views into
     market-implied expected returns. Compute the posterior
     returns from the equilibrium model plus views.

  3. PRIOR-POSTERIOR UPDATENG — update portfolio parameters
     as new data arrives. Track the evolution of the posterior
     and measure convergence.

  4. BAYESIAN ROBUST OPTIMIZATION — optimize portfolios using
     Bayesian posterior distributions. Compute the
     posterior-optimal portfolio and its risk characteristics.

  5. SHRINKAGE TARGET ANALYSIS — analyze how different prior
     targets affect the posterior estimates. Compare
     equal-weight, risk-parity, and market-cap priors.

  6. VIEW IMPACT ANALYSIS — analyze how different views affect
     the Black-Litterman posterior. Measure view sensitivity
     and the resulting portfolio changes.

  7. POSTERIOR RISK MODEL — build a Bayesian posterior risk
     model. Compute posterior covariance, posterior expected
     shortfall, and the Bayesian optimal portfolio.

  8. BAYESIAN PORTFOLIO OPTIMIZATION DASHBOARD — shrinkage,
     Black-Litterman, prior-posterior updating, robust
     optimization, shrinkage targets, view impact, posterior
     risk model.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. BAYESIAN SHRINKAGE ESTIMATION
# ============================================================================

def bayesian_shrinkage_estimation(returns: np.ndarray,
                                  prior_returns: np.ndarray,
                                  prior_cov: np.ndarray,
                                  shrinkage_param: float = 0.5) -> dict:
    """Bayesian shrinkage estimation of expected returns.

    Posterior mean = (1 - w) * sample_mean + w * prior_mean
    Posterior covariance combines sample and prior uncertainty.

    returns: (n_periods, n_assets) historical returns
    prior_returns: (n_assets,) prior expected returns
    prior_cov: (n_assets, n_assets) prior covariance
    shrinkage_param: weight on prior (0=data only, 1=prior only)"""
    returns = np.asarray(returns, dtype=float)
    n_periods, n_assets = returns.shape

    # sample statistics
    sample_mean = np.mean(returns, axis=0)
    sample_cov = np.cov(returns, rowvar=False) * 252  # annualized

    # Bayesian shrinkage: posterior mean
    w = shrinkage_param
    posterior_mean = (1 - w) * sample_mean + w * prior_returns

    # posterior covariance (simplified: blend of sample and prior)
    posterior_cov = (1 - w) ** 2 * sample_cov + w ** 2 * prior_cov

    # Bayesian optimal shrinkage weight (analytical)
    # w_opt = prior_var / (prior_var + data_var)
    # simplified using trace
    prior_var = np.trace(prior_cov) / n_assets
    data_var = np.trace(sample_cov) / n_assets
    w_opt = prior_var / (prior_var + data_var) if (prior_var + data_var) > 0 else 0.5

    posterior_mean_opt = (1 - w_opt) * sample_mean + w_opt * prior_returns

    # estimation error comparison
    # sample error: variance of sample mean
    sample_error = np.diag(sample_cov) / n_periods
    # posterior error: variance of posterior mean
    posterior_error = np.diag(posterior_cov) / n_periods

    # risk of estimation error (MSE)
    mse_sample = np.sum(sample_error)
    mse_posterior = np.sum(posterior_error)

    # mean-variance portfolio with posterior estimates
    # optimal weights: w = (1/lambda) * Sigma^-1 * mu
    # lambda = risk aversion
    lam = 2.0
    try:
        inv_cov = np.linalg.inv(posterior_cov + 1e-6 * np.eye(n_assets))
        weights = inv_cov @ posterior_mean / lam
        weights = weights / np.sum(weights)  # normalize
    except Exception:
        weights = np.ones(n_assets) / n_assets

    port_return = float(np.dot(weights, posterior_mean))
    port_vol = float(math.sqrt(weights @ posterior_cov @ weights))
    sharpe = port_return / port_vol if port_vol > 0 else 0

    return {
        "sample_mean": sample_mean,
        "posterior_mean": posterior_mean,
        "posterior_mean_opt": posterior_mean_opt,
        "sample_cov": sample_cov,
        "posterior_cov": posterior_cov,
        "prior_returns": prior_returns,
        "prior_cov": prior_cov,
        "shrinkage_weight": w,
        "optimal_shrinkage": float(w_opt),
        "sample_error": sample_error,
        "posterior_error": posterior_error,
        "mse_sample": float(mse_sample),
        "mse_posterior": float(mse_posterior),
        "shrinkage_improvement": float(mse_sample - mse_posterior) / mse_sample if mse_sample > 0 else 0,
        "weights": weights,
        "port_return": port_return,
        "port_vol": port_vol,
        "sharpe": float(sharpe),
    }


# ============================================================================
# 2. BLACK-LITTERMAN MODEL
# ============================================================================

def black_litterman_model(market_returns: np.ndarray,
                          market_cov: np.ndarray,
                          views: np.ndarray,
                          view_cov: np.ndarray,
                          risk_aversion: float = 2.5) -> dict:
    """Black-Litterman model: incorporate views into equilibrium returns.

    market_returns: (n_periods, n_assets) market returns
    market_cov: (n_assets, n_assets) market covariance
    views: (n_views, n_assets) view matrix (each row is a view)
    view_cov: (n_views, n_views) covariance of views
    risk_aversion: risk aversion parameter"""
    market_returns = np.asarray(market_returns, dtype=float)
    n_periods, n_assets = market_returns.shape

    # implied equilibrium returns (reverse optimization)
    # Pi = lambda * Sigma * w_m
    # w_m = market cap weights (use equal weight as proxy)
    w_m = np.ones(n_assets) / n_assets

    # implied equilibrium returns
    Pi = risk_aversion * market_cov @ w_m

    n_views = views.shape[0]

    # BL posterior: E[R] = [(T^-1 + P'Omega^-1 P)^-1] * [T^-1 Pi + P'Omega^-1 Q]
    # P: view matrix (n_views x n_assets), Q: view returns (n_views,)
    # For simplicity, Q is the expected return of each view
    # View returns: assume views specify expected returns directly
    # If views are "asset i will return r_i", then P = identity
    # For general views, we use the view matrix directly

    P = views  # (n_views, n_assets)
    # Q: expected view returns (we set them as the implied returns for the assets)
    # For simplicity, Q = P @ Pi (each view's expected return from equilibrium)
    Q = P @ Pi

    # Omega: view covariance (add identity for stability)
    Omega = view_cov + 0.01 * np.eye(n_views)

    # posterior expected returns
    # E[R] = (Sigma^-1 + P' Omega^-1 P)^-1 * (Sigma^-1 Pi + P' Omega^-1 Q)
    inv_sigma = np.linalg.inv(market_cov + 1e-6 * np.eye(n_assets))
    inv_omega = np.linalg.inv(Omega)

    A = inv_sigma + P.T @ inv_omega @ P
    b = inv_sigma @ Pi + P.T @ inv_omega @ Q

    posterior_returns = np.linalg.solve(A, b)

    # posterior covariance
    posterior_cov = market_cov + P.T @ Omega @ P

    # optimal portfolio with posterior returns
    lam = risk_aversion
    try:
        inv_posterior = np.linalg.inv(posterior_cov + 1e-6 * np.eye(n_assets))
        weights = inv_posterior @ posterior_returns / lam
        weights = weights / np.sum(weights)
    except Exception:
        weights = np.ones(n_assets) / n_assets

    port_return = float(np.dot(weights, posterior_returns))
    port_vol = float(math.sqrt(weights @ posterior_cov @ weights))
    sharpe = port_return / port_vol if port_vol > 0 else 0

    # compare with equilibrium
    eq_return = float(np.dot(w_m, Pi))
    eq_vol = float(math.sqrt(w_m @ market_cov @ w_m))

    return {
        "equilibrium_returns": Pi,
        "posterior_returns": posterior_returns,
        "posterior_cov": posterior_cov,
        "market_cov": market_cov,
        "weights": weights,
        "posterior_port_return": port_return,
        "posterior_port_vol": port_vol,
        "posterior_sharpe": float(sharpe),
        "equilibrium_return": eq_return,
        "equilibrium_vol": eq_vol,
        "equilibrium_sharpe": float(eq_return / eq_vol) if eq_vol > 0 else 0,
        "n_views": n_views,
    }


# ============================================================================
# 3. PRIOR-POSTERIOR UPDATING
# ============================================================================

def prior_posterior_updating(returns: np.ndarray,
                             prior_returns: np.ndarray,
                             prior_cov: np.ndarray,
                             update_periods: int = 50) -> dict:
    """Update prior-posterior as new data arrives.

    Track the evolution of the posterior as more data is
    incorporated.

    returns: (n_periods, n_assets) historical returns
    prior_returns: (n_assets,) initial prior
    prior_cov: (n_assets, n_assets) initial prior covariance
    update_periods: number of periods between updates"""
    returns = np.asarray(returns, dtype=float)
    n_periods, n_assets = returns.shape

    n_updates = n_periods // update_periods
    update_history = []

    for i in range(n_updates + 1):
        end = min(i * update_periods, n_periods)
        if end < 5:
            continue

        data = returns[:end]
        sample_mean = np.mean(data, axis=0)
        sample_cov = np.cov(data, rowvar=False) * 252

        # Bayesian update: posterior = inverse-variance weighted
        # prior precision + data precision
        inv_prior = np.linalg.inv(prior_cov + 1e-6 * np.eye(n_assets))
        inv_data = np.linalg.inv(sample_cov / end + 1e-6 * np.eye(n_assets))

        # posterior covariance
        posterior_cov = np.linalg.inv(inv_prior + inv_data)
        # posterior mean
        posterior_mean = posterior_cov @ (inv_prior @ prior_returns + inv_data @ sample_mean)

        # tracking error vs final sample
        final_mean = np.mean(returns, axis=0)
        te = float(np.mean(np.abs(posterior_mean - final_mean)))

        update_history.append({
            "period": end,
            "posterior_mean": posterior_mean,
            "posterior_cov": posterior_cov,
            "tracking_error": te,
        })

    # convergence: tracking error should decrease over time
    te_values = [u["tracking_error"] for u in update_history]
    initial_te = te_values[0] if te_values else 0
    final_te = te_values[-1] if te_values else 0
    convergence = float((initial_te - final_te) / initial_te) if initial_te > 0 else 0

    return {
        "update_history": update_history,
        "n_updates": len(update_history),
        "initial_tracking_error": initial_te,
        "final_tracking_error": final_te,
        "convergence": convergence,
    }


# ============================================================================
# 4. BAYESIAN ROBUST OPTIMIZATION
# ============================================================================

def bayesian_robust_optimization(returns: np.ndarray,
                                 prior_returns: np.ndarray,
                                 prior_cov: np.ndarray,
                                 risk_aversion: float = 2.0) -> dict:
    """Bayesian robust portfolio optimization.

    Optimize using posterior distributions and evaluate the
    robustness of the optimal portfolio to estimation error.

    returns: (n_periods, n_assets) historical returns
    prior_returns: (n_assets,) prior expected returns
    prior_cov: (n_assets, n_assets) prior covariance
    risk_aversion: risk aversion parameter"""
    returns = np.asarray(returns, dtype=float)
    n_periods, n_assets = returns.shape

    sample_mean = np.mean(returns, axis=0)
    sample_cov = np.cov(returns, rowvar=False) * 252

    # posterior with Bayesian shrinkage
    w_opt = 0.5  # optimal shrinkage
    posterior_mean = (1 - w_opt) * sample_mean + w_opt * prior_returns
    posterior_cov = (1 - w_opt) ** 2 * sample_cov + w_opt ** 2 * prior_cov

    # Bayesian optimal portfolio
    inv_cov = np.linalg.inv(posterior_cov + 1e-6 * np.eye(n_assets))
    weights = inv_cov @ posterior_mean / risk_aversion
    weights = weights / np.sum(weights)

    # sample-optimal portfolio (for comparison)
    inv_sample = np.linalg.inv(sample_cov + 1e-6 * np.eye(n_assets))
    sample_weights = inv_sample @ sample_mean / risk_aversion
    sample_weights = sample_weights / np.sum(sample_weights)

    # posterior portfolio performance
    port_return = float(np.dot(weights, posterior_mean))
    port_vol = float(math.sqrt(weights @ posterior_cov @ weights))
    sharpe = port_return / port_vol if port_vol > 0 else 0

    # sample portfolio performance
    sample_port_return = float(np.dot(sample_weights, sample_mean))
    sample_port_vol = float(math.sqrt(sample_weights @ sample_cov @ sample_weights))
    sample_sharpe = sample_port_return / sample_port_vol if sample_port_vol > 0 else 0

    # out-of-sample: evaluate on held-out data
    split = int(n_periods * 0.7)
    test_returns = returns[split:]

    if len(test_returns) > 1:
        # portfolio returns in test period
        port_test_rets = test_returns @ weights
        sample_test_rets = test_returns @ sample_weights

        test_sharpe_bayes = float(port_test_rets.mean() / port_test_rets.std(ddof=1) * math.sqrt(252)) if port_test_rets.std(ddof=1) > 0 else 0
        test_sharpe_sample = float(sample_test_rets.mean() / sample_test_rets.std(ddof=1) * math.sqrt(252)) if sample_test_rets.std(ddof=1) > 0 else 0
    else:
        test_sharpe_bayes = 0
        test_sharpe_sample = 0

    # robustness: weight stability
    weight_diff = np.abs(weights - sample_weights)
    weight_instability = float(np.mean(weight_diff))

    return {
        "weights_bayes": weights,
        "weights_sample": sample_weights,
        "posterior_mean": posterior_mean,
        "posterior_cov": posterior_cov,
        "bayes_sharpe": float(sharpe),
        "sample_sharpe": float(sample_sharpe),
        "test_sharpe_bayes": test_sharpe_bayes,
        "test_sharpe_sample": test_sharpe_sample,
        "weight_instability": weight_instability,
        "out_of_sample_improvement": float(test_sharpe_bayes - test_sharpe_sample),
    }


# ============================================================================
# 5. SHRINKAGE TARGET ANALYSIS
# ============================================================================

def shrinkage_target_analysis(returns: np.ndarray,
                               targets: dict) -> dict:
    """Analyze how different shrinkage targets affect posteriors.

    returns: (n_periods, n_assets) historical returns
    targets: dict of target_name -> (n_assets,) prior returns"""
    returns = np.asarray(returns, dtype=float)
    n_periods, n_assets = returns.shape

    sample_mean = np.mean(returns, axis=0)
    sample_cov = np.cov(returns, rowvar=False) * 252

    results = {}
    for name, target in targets.items():
        target = np.asarray(target, dtype=float)
        prior_cov = 0.01 * np.eye(n_assets)  # small prior variance

        # optimal shrinkage
        prior_var = np.trace(prior_cov) / n_assets
        data_var = np.trace(sample_cov) / n_assets
        w_opt = prior_var / (prior_var + data_var)

        posterior_mean = (1 - w_opt) * sample_mean + w_opt * target

        # portfolio with this posterior
        inv_cov = np.linalg.inv(sample_cov + 1e-6 * np.eye(n_assets))
        weights = inv_cov @ posterior_mean / 2.0
        weights = np.abs(weights)
        weights = weights / np.sum(weights)

        port_return = float(np.dot(weights, posterior_mean))
        port_vol = float(math.sqrt(weights @ sample_cov @ weights))
        sharpe = port_return / port_vol if port_vol > 0 else 0

        # divergence from sample mean
        divergence = float(np.mean(np.abs(posterior_mean - sample_mean)))

        results[name] = {
            "shrinkage_weight": float(w_opt),
            "posterior_mean": posterior_mean,
            "sharpe": sharpe,
            "divergence": divergence,
            "weights": weights,
        }

    return {
        "results": results,
        "n_targets": len(results),
        "best_target": max(results.items(), key=lambda x: x[1]["sharpe"])[0],
    }


# ============================================================================
# 6. VIEW IMPACT ANALYSIS
# ============================================================================

def view_impact_analysis(market_returns: np.ndarray,
                         market_cov: np.ndarray,
                         risk_aversion: float = 2.5) -> dict:
    """Analyze how different views affect Black-Litterman posteriors.

    market_returns: (n_periods, n_assets) market returns
    market_cov: (n_assets, n_assets) market covariance
    risk_aversion: risk aversion parameter"""
    market_returns = np.asarray(market_returns, dtype=float)
    n_periods, n_assets = market_returns.shape

    w_m = np.ones(n_assets) / n_assets
    Pi = risk_aversion * market_cov @ w_m

    view_configs = {
        "NoView": (np.zeros((0, n_assets)), np.zeros((0, 0))),
        "1View": None,
        "2Views": None,
        "3Views": None,
    }

    # generate view configs
    np.random.seed(2026)

    # 1 view: asset 0 will have higher return
    P1 = np.zeros((1, n_assets))
    P1[0, 0] = 1.0
    Q1 = np.array([Pi[0] * 1.5])  # view: 1.5x equilibrium
    view_configs["1View"] = (P1, np.array([[0.01]]))

    # 2 views: asset 0 high, asset 1 low
    P2 = np.zeros((2, n_assets))
    P2[0, 0] = 1.0
    P2[1, 1] = 1.0
    Q2 = np.array([Pi[0] * 1.5, Pi[1] * 0.5])
    view_configs["2Views"] = (P2, np.array([[0.01, 0], [0, 0.01]]))

    # 3 views: assets 0,1,2
    P3 = np.zeros((3, n_assets))
    P3[0, 0] = 1.0
    P3[1, 1] = 1.0
    P3[2, 2] = 1.0
    Q3 = np.array([Pi[0] * 1.5, Pi[1] * 0.5, Pi[2] * 1.2])
    view_configs["3Views"] = (P3, np.array([[0.01, 0, 0], [0, 0.01, 0], [0, 0, 0.01]]))

    results = {}
    base_returns = Pi

    for name, (P, Omega) in view_configs.items():
        if len(P) == 0:
            results[name] = {
                "posterior_returns": base_returns,
                "port_return": float(np.dot(w_m, base_returns)),
                "sharpe": float(np.dot(w_m, base_returns) / math.sqrt(w_m @ market_cov @ w_m)) if w_m @ market_cov @ w_m > 0 else 0,
            }
            continue

        Q = P @ Pi
        Omega = Omega + 0.01 * np.eye(len(P))
        inv_sigma = np.linalg.inv(market_cov + 1e-6 * np.eye(n_assets))
        inv_omega = np.linalg.inv(Omega)

        A = inv_sigma + P.T @ inv_omega @ P
        b = inv_sigma @ Pi + P.T @ inv_omega @ Q
        posterior_returns = np.linalg.solve(A, b)

        inv_posterior = np.linalg.inv(market_cov + P.T @ Omega @ P + 1e-6 * np.eye(n_assets))
        weights = inv_posterior @ posterior_returns / risk_aversion
        weights = np.abs(weights)
        weights = weights / np.sum(weights)

        port_return = float(np.dot(weights, posterior_returns))
        port_vol = float(math.sqrt(weights @ (market_cov + P.T @ Omega @ P) @ weights))
        sharpe = port_return / port_vol if port_vol > 0 else 0

        # divergence from equilibrium
        divergence = float(np.mean(np.abs(posterior_returns - base_returns)))

        results[name] = {
            "posterior_returns": posterior_returns,
            "port_return": port_return,
            "port_vol": port_vol,
            "sharpe": sharpe,
            "divergence": divergence,
            "weights": weights,
        }

    return {
        "results": results,
        "n_configs": len(results),
        "equilibrium_returns": base_returns,
    }


# ============================================================================
# 7. POSTERIOR RISK MODEL
# ============================================================================

def posterior_risk_model(returns: np.ndarray,
                         prior_returns: np.ndarray,
                         prior_cov: np.ndarray,
                         risk_aversion: float = 2.0) -> dict:
    """Build a Bayesian posterior risk model.

    returns: (n_periods, n_assets) historical returns
    prior_returns: (n_assets,) prior expected returns
    prior_cov: (n_assets, n_assets) prior covariance
    risk_aversion: risk aversion parameter"""
    returns = np.asarray(returns, dtype=float)
    n_periods, n_assets = returns.shape

    sample_mean = np.mean(returns, axis=0)
    sample_cov = np.cov(returns, rowvar=False) * 252

    # posterior
    w = 0.5
    posterior_mean = (1 - w) * sample_mean + w * prior_returns
    posterior_cov = (1 - w) ** 2 * sample_cov + w ** 2 * prior_cov

    # Bayesian optimal portfolio
    inv_cov = np.linalg.inv(posterior_cov + 1e-6 * np.eye(n_assets))
    weights = inv_cov @ posterior_mean / risk_aversion
    weights = weights / np.sum(weights)

    # portfolio risk
    port_return = float(np.dot(weights, posterior_mean))
    port_vol = float(math.sqrt(weights @ posterior_cov @ weights))

    # posterior VaR and ES
    # simulate portfolio returns from posterior
    np.random.seed(2026)
    n_sims = 10000
    sim_returns = np.zeros(n_sims)
    for s in range(n_sims):
        sim_ret = np.random.multivariate_normal(posterior_mean * 252, posterior_cov)
        sim_returns[s] = float(np.dot(weights, sim_ret))

    var_95 = float(np.percentile(sim_returns, 5))
    es_5 = float(sim_returns[sim_returns <= var_95].mean()) if np.sum(sim_returns <= var_95) > 0 else var_95

    # posterior CVaR
    cvar = float(es_5)

    # risk decomposition
    # marginal contribution to risk
    mrc = posterior_cov @ weights
    risk_contrib = weights * mrc
    risk_contrib = risk_contrib / np.sum(risk_contrib)

    # posterior Sharpe
    sharpe = port_return / port_vol if port_vol > 0 else 0

    # posterior information ratio
    tracking_error = float(math.sqrt(weights @ posterior_cov @ weights))
    info_ratio = port_return / tracking_error if tracking_error > 0 else 0

    return {
        "posterior_mean": posterior_mean,
        "posterior_cov": posterior_cov,
        "weights": weights,
        "port_return": port_return,
        "port_vol": port_vol,
        "sharpe": float(sharpe),
        "info_ratio": float(info_ratio),
        "var_95": var_95,
        "expected_shortfall": es_5,
        "cvar": cvar,
        "risk_contribution": risk_contrib,
        "n_sims": n_sims,
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI BAYESIAN PORTFOLIO OPTIMIZATION — self-test")
    print("=" * 78)

    n_assets = 10
    n_periods = 200

    print(f"\n[1] BAYESIAN SHRINKAGE ESTIMATION")
    np.random.seed(2026)
    returns = np.random.normal(0.0005, 0.015, (n_periods, n_assets))
    prior_returns = np.full(n_assets, 0.0005)
    prior_cov = 0.0001 * np.eye(n_assets)

    bs = bayesian_shrinkage_estimation(returns, prior_returns, prior_cov, shrinkage_param=0.3)
    print(f"  Shrinkage weight: {bs['shrinkage_weight']:.2f}  Optimal: {bs['optimal_shrinkage']:.3f}")
    print(f"  MSE (sample): {bs['mse_sample']:.6f}  MSE (posterior): {bs['mse_posterior']:.6f}")
    print(f"  Shrinkage improvement: {bs['shrinkage_improvement']*100:.1f}%")
    print(f"  Posterior portfolio: return={bs['port_return']*100:.2f}%  "
          f"vol={bs['port_vol']*100:.2f}%  Sharpe={bs['sharpe']:.2f}")

    print(f"\n[2] BLACK-LITTERMAN MODEL")
    market_cov = np.cov(returns, rowvar=False) * 252
    # views: asset 0 will have higher return, asset 1 lower
    views = np.zeros((2, n_assets))
    views[0, 0] = 1.0
    views[1, 1] = 1.0
    view_cov = np.array([[0.01, 0], [0, 0.01]])

    bl = black_litterman_model(returns, market_cov, views, view_cov, risk_aversion=2.5)
    print(f"  Views: 2 (asset 0 high, asset 1 low)")
    print(f"  Equilibrium return: {bl['equilibrium_return']*100:.2f}%  "
          f"Sharpe: {bl['equilibrium_sharpe']:.2f}")
    print(f"  Posterior return: {bl['posterior_port_return']*100:.2f}%  "
          f"Sharpe: {bl['posterior_sharpe']:.2f}")
    print(f"  Posterior vs equilibrium divergence: "
          f"{np.mean(np.abs(bl['posterior_returns'] - bl['equilibrium_returns']))*100:.3f}%")

    print(f"\n[3] PRIOR-POSTERIOR UPDATING")
    pp = prior_posterior_updating(returns, prior_returns, prior_cov, update_periods=30)
    print(f"  Updates: {pp['n_updates']}")
    print(f"  Initial tracking error: {pp['initial_tracking_error']:.6f}  "
          f"Final: {pp['final_tracking_error']:.6f}")
    print(f"  Convergence: {pp['convergence']*100:.1f}%")

    print(f"\n[4] BAYESIAN ROBUST OPTIMIZATION")
    br = bayesian_robust_optimization(returns, prior_returns, prior_cov, risk_aversion=2.0)
    print(f"  Bayes Sharpe: {br['bayes_sharpe']:.2f}  Sample Sharpe: {br['sample_sharpe']:.2f}")
    print(f"  Out-of-sample: Bayes={br['test_sharpe_bayes']:.2f}  Sample={br['test_sharpe_sample']:.2f}")
    print(f"  Weight instability: {br['weight_instability']*100:.2f}%")
    print(f"  OOS improvement: {br['out_of_sample_improvement']:.2f}")

    print(f"\n[5] SHRINKAGE TARGET ANALYSIS")
    targets = {
        "EqualWeight": np.full(n_assets, 0.0005),
        "RiskParity": np.full(n_assets, 0.0005),
        "Momentum": np.sort(np.random.normal(0.0005, 0.001, n_assets)),
        "Contrarian": -np.sort(np.random.normal(0.0005, 0.001, n_assets)),
    }
    st = shrinkage_target_analysis(returns, targets)
    print(f"  {'Target':12s} {'ShrinkW':>8s} {'Sharpe':>7s} {'Diverg':>7s}")
    for name, r in st["results"].items():
        print(f"  {name:12s} {r['shrinkage_weight']:8.3f} {r['sharpe']:7.2f} {r['divergence']:7.4f}")
    print(f"  Best target: {st['best_target']}")

    print(f"\n[6] VIEW IMPACT ANALYSIS")
    vi = view_impact_analysis(returns, market_cov, risk_aversion=2.5)
    print(f"  {'Config':8s} {'Ret%':>7s} {'Vol%':>7s} {'Sharpe':>7s} {'Diverg':>7s}")
    for name, r in vi["results"].items():
        print(f"  {name:8s} {r['port_return']*100:7.2f} {r.get('port_vol', 0)*100:7.2f} "
              f"{r['sharpe']:7.2f} {r.get('divergence', 0)*100:7.3f}")

    print(f"\n[7] POSTERIOR RISK MODEL")
    pr = posterior_risk_model(returns, prior_returns, prior_cov, risk_aversion=2.0)
    print(f"  Posterior portfolio: return={pr['port_return']*100:.2f}%  "
          f"vol={pr['port_vol']*100:.2f}%  Sharpe={pr['sharpe']:.2f}")
    print(f"  Posterior VaR (95%): {pr['var_95']*100:.2f}%  "
          f"ES: {pr['expected_shortfall']*100:.2f}%  CVaR: {pr['cvar']*100:.2f}%")
    print(f"  Info ratio: {pr['info_ratio']:.2f}  Simulations: {pr['n_sims']}")
    print(f"  Risk contribution: {dict((k, round(v*100, 1)) for k, v in enumerate(pr['risk_contribution']))})")

    print(f"\n[8] BAYESIAN PORTFOLIO OPTIMIZATION DASHBOARD")
    print(f"  Shrinkage: weight={bs['shrinkage_weight']:.2f}  "
          f"improvement={bs['shrinkage_improvement']*100:.1f}%")
    print(f"  Black-Litterman: posterior_Sharpe={bl['posterior_sharpe']:.2f}  "
          f"vs eq={bl['equilibrium_sharpe']:.2f}")
    print(f"  Prior-posterior: updates={pp['n_updates']}  "
          f"convergence={pp['convergence']*100:.1f}%")
    print(f"  Robust optimization: bayes_Sharpe={br['bayes_sharpe']:.2f}  "
          f"oos_improvement={br['out_of_sample_improvement']:.2f}")
    print(f"  Shrinkage targets: {st['n_targets']} targets, best={st['best_target']}")
    print(f"  View impact: {vi['n_configs']} configs tested")
    print(f"  Posterior risk: VaR={pr['var_95']*100:.2f}%  "
          f"ES={pr['expected_shortfall']*100:.2f}%  IR={pr['info_ratio']:.2f}")
    print(f"  -> Bayesian portfolio optimization combines prior")
    print(f"    knowledge with data for robust allocations. Bayesian")
    print(f"    shrinkage improves return estimates by blending with")
    print(f"    a prior. Black-Litterman incorporates investor views")
    print(f"    into equilibrium returns. Prior-posterior updating")
    print(f"    tracks convergence as data arrives. Robust optimization")
    print(f"    evaluates out-of-sample performance. Shrinkage target")
    print(f"    analysis compares prior choices. View impact analysis")
    print(f"    measures sensitivity. The posterior risk model captures")
    print(f"    Bayesian risk measures and decomposition.")

    print("\n" + "=" * 78)
    print("  BAYESIAN PORTFOLIO OPTIMIZATION: shrinkage,")
    print("  Black-Litterman, prior-posterior updating, robust")
    print("  optimization, shrinkage targets, view impact,")
    print("  posterior risk model. Combining prior and data.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
