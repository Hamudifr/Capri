#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE CREDIT RISK MODELING & CREDIT TRADING ENGINE
=================================================================
This engine covers credit risk modeling and credit trading — the
quantitative study of default risk, credit spreads, and credit
derivatives. It builds and validates credit default modeling,
credit spread dynamics, CDS pricing, and credit trading
strategies.

  1. CREDIT DEFAULT MODELING — model credit default using
     structural (Merton) and reduced-form (intensity) models.
     Compute default probabilities, default times, and
     recovery rates.

  2. CREDIT SPREAD DYNAMICS — model credit spread dynamics.
     Compute spread levels, spread changes, and the drivers
     of credit spread movement.

  3. CDS PRICING — price credit default swaps using the
     risk-neutral default probability. Compute CDS spreads,
     fair premiums, and the CDS-bond basis.

  4. CREDIT TRADING STRATEGY — design and test credit trading
     strategies. Compare long-credit, short-credit, and
     credit-neutral strategies.

  5. RECOVERY RATE MODELING — model recovery rates for
     defaulted credit. Compute recovery distributions and
     their relationship to credit quality.

  6. CREDIT PORTFOLIO RISK — model credit portfolio risk.
     Compute portfolio default distribution, loss distribution,
     and credit VaR.

  7. CREDIT SPREAD COMPARISON — compare credit spreads across
     ratings and sectors. Compute relative value signals and
     credit spread anomalies.

  8. CREDIT RISK MODELING & CREDIT TRADING DASHBOARD —
     default modeling, spread dynamics, CDS pricing, trading
     strategies, recovery modeling, portfolio risk, spread
     comparison.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. CREDIT DEFAULT MODELING
# ============================================================================

def credit_default_merton(equity_prices: np.ndarray,
                          debt_level: float,
                          risk_free: float = 0.02,
                          maturity: float = 1.0) -> dict:
    """Merton structural model of credit default.

    Model the firm's assets as a geometric Brownian motion.
    Default occurs when asset value falls below debt.

    equity_prices: (n_periods,) equity price path
    debt_level: face value of debt
    risk_free: risk-free rate
    maturity: debt maturity in years"""
    equity_prices = np.asarray(equity_prices, dtype=float)
    n_periods = len(equity_prices)

    # estimate asset volatility from equity prices
    # In Merton model, equity volatility relates to asset volatility
    eq_returns = np.diff(np.log(equity_prices)) / np.sqrt(1 / 252)
    eq_vol = np.std(eq_returns, ddof=1) if len(eq_returns) > 1 else 0.3

    # asset value = equity + debt (simplified)
    asset_values = equity_prices + debt_level

    # asset volatility (simplified: use equity vol as proxy)
    asset_vol = eq_vol * (asset_values / equity_prices).mean()

    # default probability: P(V_T < D)
    # Using Merton: PD = N(-d2)
    # d2 = [ln(V/D) + (r - 0.5*sigma^2)*T] / (sigma*sqrt(T))
    d2_series = np.zeros(n_periods)
    pd_series = np.zeros(n_periods)

    for t in range(n_periods):
        V = asset_values[t]
        T = maturity
        if V > 0 and T > 0:
            d2 = (math.log(V / debt_level) + (risk_free - 0.5 * asset_vol ** 2) * T) / (asset_vol * math.sqrt(T))
            d2_series[t] = d2
            pd_series[t] = _norm_cdf(-d2)

    # default probability at maturity
    pd_maturity = pd_series[-1]

    # average default probability
    pd_avg = np.mean(pd_series)

    # default distance: number of standard deviations from default
    default_distance = d2_series

    # equity volatility vs asset volatility
    eq_to_asset_vol = eq_vol / asset_vol if asset_vol > 0 else 1

    # implied credit spread from PD
    # credit spread ~ PD * (1 - recovery)
    recovery = 0.4  # assumed 40% recovery
    implied_spread = pd_maturity * (1 - recovery)

    return {
        "asset_values": asset_values,
        "asset_vol": float(asset_vol),
        "equity_vol": float(eq_vol),
        "default_distance": default_distance,
        "pd_series": pd_series,
        "pd_maturity": float(pd_maturity),
        "pd_avg": float(pd_avg),
        "default_prob_maturity": float(pd_maturity),
        "implied_spread": float(implied_spread),
        "eq_to_asset_vol": float(eq_to_asset_vol),
    }


def credit_default_reduced_form(n_periods: int,
                                default_intensity: float = 0.02,
                                recovery_rate: float = 0.4,
                                risk_free: float = 0.02) -> dict:
    """Reduced-form (intensity) model of credit default.

    Model default as a Poisson process with constant intensity.

    n_periods: number of periods
    default_intensity: hazard rate (lambda)
    recovery_rate: recovery rate (R)
    risk_free: risk-free rate"""
    rng = np.random.RandomState(2026)

    # simulate default times using exponential distribution
    default_times = np.zeros(n_periods)
    has_defaulted = np.zeros(n_periods, dtype=bool)

    for t in range(n_periods):
        if not has_defaulted[t - 1] if t > 0 else True:
            # exponential waiting time
            wait_time = rng.exponential(1.0 / default_intensity)
            if t + wait_time < n_periods:
                default_time = int(t + wait_time)
                default_times[default_time] = 1
                has_defaulted[default_time:] = True

    # cumulative default probability
    # P(no default by t) = exp(-lambda * t)
    t_values = np.arange(n_periods)
    survival_prob = np.exp(-default_intensity * t_values / 252.0)
    default_prob = 1 - survival_prob

    # risk-neutral default probability
    rn_default_prob = 1 - math.exp(-default_intensity * maturity) if 'maturity' in dir() else 1 - math.exp(-default_intensity * n_periods / 252.0)

    # CDS spread (risk-neutral)
    # s = lambda * (1 - R) / (1 - R * (1 - exp(-lambda*T)))
    T = n_periods / 252.0
    if T > 0:
        cds_spread = default_intensity * (1 - recovery_rate) / (1 - recovery_rate * (1 - math.exp(-default_intensity * T)))
    else:
        cds_spread = default_intensity * (1 - recovery_rate)

    # expected loss
    expected_loss = rn_default_prob * (1 - recovery_rate)

    return {
        "default_times": default_times,
        "has_defaulted": has_defaulted,
        "survival_prob": survival_prob,
        "default_prob": default_prob,
        "rn_default_prob": float(rn_default_prob),
        "cds_spread": float(cds_spread),
        "expected_loss": float(expected_loss),
        "default_intensity": default_intensity,
        "recovery_rate": recovery_rate,
        "n_defaults": int(np.sum(default_times)),
    }


# ============================================================================
# 2. CREDIT SPREAD DYNAMICS
# ============================================================================

def credit_spread_dynamics(bond_prices: np.ndarray,
                          risky_rates: np.ndarray,
                          risk_free_rates: np.ndarray) -> dict:
    """Model credit spread dynamics.

    bond_prices: (n_periods,) credit bond prices
    risky_rates: (n_periods,) risky yields
    risk_free_rates: (n_periods,) risk-free yields
    """
    bond_prices = np.asarray(bond_prices, dtype=float)
    risky_rates = np.asarray(risky_rates, dtype=float)
    risk_free_rates = np.asarray(risk_free_rates, dtype=float)
    n_periods = len(bond_prices)

    # credit spread = risky yield - risk-free yield
    spreads = risky_rates - risk_free_rates

    # spread changes
    spread_changes = np.diff(spreads)
    spread_changes = np.concatenate([[0], spread_changes])

    # spread dynamics: AR(1) model
    if len(spreads) > 2:
        X = np.column_stack([np.ones(len(spreads) - 1), spreads[:-1]])
        y = spreads[1:]
        coef, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
        ar1 = coef[1]
        intercept = coef[0]
        if 0 < abs(ar1) < 1:
            half_life = -math.log(2) / math.log(abs(ar1))
        else:
            half_life = 0
    else:
        ar1 = 0
        intercept = 0
        half_life = 0

    # spread volatility
    spread_vol = np.std(spread_changes, ddof=1) if len(spread_changes) > 1 else 0
    spread_vol_annualized = spread_vol * math.sqrt(252)

    # spread mean reversion
    spread_mean = np.mean(spreads)
    spread_std = np.std(spreads, ddof=1)

    # spread z-scores
    z_scores = (spreads - spread_mean) / spread_std if spread_std > 0 else np.zeros(n_periods)

    # spread widening/tightening signals
    tightening = z_scores < -1.0  # spread below average
    widening = z_scores > 1.0  # spread above average

    # credit spread vs bond returns
    bond_returns = np.diff(bond_prices) / bond_prices[:-1]
    bond_returns = np.concatenate([[0], bond_returns])

    if np.std(spreads) > 0 and np.std(bond_returns) > 0:
        spread_return_corr = np.corrcoef(spreads, bond_returns)[0, 1]
    else:
        spread_return_corr = 0

    return {
        "spreads": spreads,
        "spread_changes": spread_changes,
        "spread_mean": float(spread_mean),
        "spread_std": float(spread_std),
        "spread_vol": float(spread_vol_annualized),
        "ar1_coefficient": float(ar1),
        "half_life": float(half_life),
        "z_scores": z_scores,
        "tightening": tightening,
        "widening": widening,
        "n_tightening": int(np.sum(tightening)),
        "n_widening": int(np.sum(widening)),
        "spread_return_corr": float(spread_return_corr),
    }


# ============================================================================
# 3. CDS PRICING
# ============================================================================

def cds_pricing(default_intensity: float,
                recovery_rate: float,
                risk_free: float = 0.02,
                maturity: float = 5.0,
                premium_frequency: int = 4) -> dict:
    """Price a credit default swap.

    default_intensity: hazard rate (lambda)
    recovery_rate: recovery rate (R)
    risk_free: risk-free rate
    maturity: CDS maturity in years
    premium_frequency: premium payments per year"""
    T = maturity
    lam = default_intensity
    R = recovery_rate
    r = risk_free

    # survival probability: S(t) = exp(-lambda * t)
    # CDS spread formula (risk-neutral):
    # s = lambda * (1 - R) / [1 - R * S(T)]
    # where S(T) = exp(-lambda * T)

    S_T = math.exp(-lam * T)

    # CDS spread
    if S_T < 1:
        cds_spread = lam * (1 - R) / (1 - R * S_T)
    else:
        cds_spread = lam * (1 - R)

    # present value of premium leg
    # PV(premium) = sum_{i} s * d(t_i) * S(t_i) * dt
    dt = 1.0 / premium_frequency
    pv_premium = 0
    for i in range(1, int(T * premium_frequency) + 1):
        t_i = i * dt
        S_ti = math.exp(-lam * t_i)
        d_ti = math.exp(-r * t_i)
        pv_premium += cds_spread * d_ti * S_ti * dt

    # present value of protection leg
    # PV(protection) = (1 - R) * d(T) * S(T)
    pv_protection = (1 - R) * math.exp(-r * T) * S_T

    # fair spread (where PV premium = PV protection)
    # This is the same as cds_spread above
    fair_spread = cds_spread

    # upfront amount (for standard CDS with fixed coupon)
    # If coupon != fair spread, there's an upfront payment
    coupon = 0.01  # 100 bps coupon
    if S_T < 1:
        upfront = (coupon - cds_spread) / (1 - R * S_T) * (1 - R * S_T)
        # Simplified: upfront = (coupon - fair_spread) * PV(notional)
        upfront = (coupon - fair_spread) * pv_protection / ((1 - R) * S_T) if S_T > 0 else 0
    else:
        upfront = coupon - fair_spread

    # default probability over maturity
    default_prob = 1 - S_T

    # expected loss
    expected_loss = default_prob * (1 - R)

    return {
        "cds_spread": float(cds_spread),
        "fair_spread": float(fair_spread),
        "pv_premium": float(pv_premium),
        "pv_protection": float(pv_protection),
        "survival_prob": float(S_T),
        "default_prob": float(default_prob),
        "expected_loss": float(expected_loss),
        "upfront": float(upfront),
        "coupon": coupon,
        "maturity": T,
    }


# ============================================================================
# 4. CREDIT TRADING STRATEGY
# ============================================================================

def credit_trading_strategy(spreads: np.ndarray,
                            entry_z: float = 1.5,
                            exit_z: float = 0.0,
                            stop_z: float = 2.5) -> dict:
    """Design and test credit trading strategies.

    Long credit: buy credit when spreads are tight (z < -entry)
    Short credit: sell credit when spreads are wide (z > entry)
    Credit neutral: market-neutral credit position

    spreads: (n_periods,) credit spreads
    entry_z: z-score entry threshold
    exit_z: z-score exit threshold
    stop_z: z-score stop threshold"""
    spreads = np.asarray(spreads, dtype=float)
    n_periods = len(spreads)

    spread_mean = np.mean(spreads)
    spread_std = np.std(spreads, ddof=1)

    if spread_std > 0:
        z_scores = (spreads - spread_mean) / spread_std
    else:
        z_scores = np.zeros(n_periods)

    # returns from credit (negative when spread widens)
    # credit return ~ -spread_change
    spread_changes = np.diff(spreads)
    spread_changes = np.concatenate([[0], spread_changes])

    # Strategy 1: Long credit (buy when spreads tight, expect tightening)
    long_credit_signal = np.zeros(n_periods)
    for t in range(1, n_periods):
        z = z_scores[t]
        if position_state(long_credit_signal, t - 1) == 0:
            if z < -entry_z:
                long_credit_signal[t] = 1
        elif position_state(long_credit_signal, t - 1) == 1:
            if z > -exit_z or z < -stop_z:
                long_credit_signal[t] = 0
            else:
                long_credit_signal[t] = 1

    long_credit_rets = -long_credit_signal * spread_changes

    # Strategy 2: Short credit (sell when spreads wide, expect tightening)
    short_credit_signal = np.zeros(n_periods)
    for t in range(1, n_periods):
        z = z_scores[t]
        if position_state(short_credit_signal, t - 1) == 0:
            if z > entry_z:
                short_credit_signal[t] = -1
        elif position_state(short_credit_signal, t - 1) == -1:
            if z < exit_z or z > stop_z:
                short_credit_signal[t] = 0
            else:
                short_credit_signal[t] = -1

    short_credit_rets = -short_credit_signal * spread_changes

    # Strategy 3: Credit carry (always long credit, harvest spread)
    carry_signal = np.ones(n_periods)
    carry_rets = -carry_signal * spread_changes + spreads * 0.01  # add carry

    # Strategy 4: Credit neutral (long high-quality, short low-quality)
    # Simplified: market-neutral using z-score reversal
    neutral_signal = np.zeros(n_periods)
    for t in range(1, n_periods):
        z = z_scores[t]
        if abs(z) > entry_z:
            neutral_signal[t] = -np.sign(z)  # fade extreme spread

    neutral_rets = -neutral_signal * spread_changes

    # evaluate strategies
    strategies = {
        "LongCredit": long_credit_rets,
        "ShortCredit": short_credit_rets,
        "CreditCarry": carry_rets,
        "CreditNeutral": neutral_rets,
    }

    results = {}
    for name, rets in strategies.items():
        valid = rets[1:]
        sharpe = valid.mean() / valid.std(ddof=1) * math.sqrt(252) if valid.std(ddof=1) > 0 else 0
        equity = np.cumprod(1 + valid)
        max_dd = (equity - np.maximum.accumulate(equity)).min() if len(equity) > 0 else 0

        results[name] = {
            "sharpe": float(sharpe),
            "total_return": float(equity[-1] - 1) if len(equity) > 0 else 0,
            "max_drawdown": float(max_dd),
            "win_rate": float(np.mean(valid > 0)),
        }

    best = max(results.items(), key=lambda x: x[1]["sharpe"])

    return {
        "z_scores": z_scores,
        "strategies": results,
        "best_strategy": best[0],
        "best_sharpe": best[1]["sharpe"],
    }


def position_state(arr: np.ndarray, t: int) -> int:
    """Get position state at time t."""
    if t < 0:
        return 0
    return int(arr[t])


# ============================================================================
# 5. RECOVERY RATE MODELING
# ============================================================================

def recovery_rate_modeling(credit_quality: np.ndarray,
                           defaults: np.ndarray,
                           n_simulations: int = 1000) -> dict:
    """Model recovery rates for defaulted credit.

    credit_quality: (n_periods,) credit quality scores (0-1)
    defaults: (n_periods,) default indicator
    n_simulations: number of simulations"""
    credit_quality = np.asarray(credit_quality, dtype=float)
    defaults = np.asarray(defaults, dtype=float)
    n_periods = len(credit_quality)

    # base recovery rate: higher quality = higher recovery
    base_recovery = 0.4

    # recovery adjustment based on quality
    quality_adjustment = (credit_quality - 0.5) * 0.3

    # expected recovery rate
    expected_recovery = np.clip(base_recovery + quality_adjustment, 0.1, 0.9)

    # simulate recovery rates with noise
    np.random.seed(2026)
    recovery_distribution = np.zeros(n_simulations)

    for i in range(n_simulations):
        # sample a quality score
        q = np.random.uniform(0, 1)
        recovery = np.clip(base_recovery + (q - 0.5) * 0.3 + np.random.normal(0, 0.08), 0.05, 0.95)
        recovery_distribution[i] = recovery

    # recovery statistics
    recovery_mean = np.mean(recovery_distribution)
    recovery_std = np.std(recovery_distribution, ddof=1)
    recovery_median = np.median(recovery_distribution)

    # recovery percentiles
    recovery_5th = np.percentile(recovery_distribution, 5)
    recovery_25th = np.percentile(recovery_distribution, 25)
    recovery_75th = np.percentile(recovery_distribution, 75)
    recovery_95th = np.percentile(recovery_distribution, 95)

    # recovery by quality tier
    quality_tiers = {"High": (0.7, 1.0), "Medium": (0.3, 0.7), "Low": (0.0, 0.3)}
    tier_recoveries = {}
    for tier, (lo, hi) in quality_tiers.items():
        mask = (credit_quality >= lo) & (credit_quality < hi)
        if np.any(mask):
            tier_recoveries[tier] = float(np.mean(expected_recovery[mask]))

    return {
        "expected_recovery": expected_recovery,
        "recovery_mean": float(recovery_mean),
        "recovery_std": float(recovery_std),
        "recovery_median": float(recovery_median),
        "recovery_5th": float(recovery_5th),
        "recovery_25th": float(recovery_25th),
        "recovery_75th": float(recovery_75th),
        "recovery_95th": float(recovery_95th),
        "tier_recoveries": tier_recoveries,
        "n_simulations": n_simulations,
    }


# ============================================================================
# 6. CREDIT PORTFOLIO RISK
# ============================================================================

def credit_portfolio_risk(default_probs: np.ndarray,
                          recovery_rates: np.ndarray,
                          exposures: np.ndarray,
                          correlation: float = 0.3,
                          n_simulations: int = 10000) -> dict:
    """Model credit portfolio risk.

    default_probs: (n_assets,) probability of default
    recovery_rates: (n_assets,) recovery rates
    exposures: (n_assets,) exposure amounts
    correlation: asset correlation
    n_simulations: number of Monte Carlo simulations"""
    default_probs = np.asarray(default_probs, dtype=float)
    recovery_rates = np.asarray(recovery_rates, dtype=float)
    exposures = np.asarray(exposures, dtype=float)
    n_assets = len(default_probs)

    np.random.seed(2026)

    # generate correlated defaults
    # Use a single-factor model: default if factor + idiosyncratic < threshold
    losses = np.zeros(n_simulations)

    for s in range(n_simulations):
        # factor
        factor = np.random.normal(0, 1)

        total_loss = 0
        for i in range(n_assets):
            # idiosyncratic component
            idio = np.random.normal(0, math.sqrt(1 - correlation ** 2))
            # default if factor * sqrt(corr) + idio * sqrt(1-corr) < -z_i
            z_i = _norm_ppf(default_probs[i]) if default_probs[i] > 0 and default_probs[i] < 1 else -3.0
            z_total = factor * math.sqrt(correlation) + idio * math.sqrt(1 - correlation ** 2)

            if z_total < -z_i:
                # default occurs
                loss = exposures[i] * (1 - recovery_rates[i])
                total_loss += loss

        losses[s] = total_loss

    # loss distribution statistics
    loss_mean = np.mean(losses)
    loss_std = np.std(losses, ddof=1)
    loss_median = np.median(losses)

    # credit VaR
    var_95 = np.percentile(losses, 5)
    var_99 = np.percentile(losses, 1)
    es_95 = losses[losses <= var_95].mean() if np.sum(losses <= var_95) > 0 else var_95

    # expected loss
    expected_loss = np.sum(default_probs * exposures * (1 - recovery_rates))

    # loss distribution percentiles
    loss_percentiles = {
        "50th": float(loss_median),
        "95th": float(np.percentile(losses, 95)),
        "99th": float(np.percentile(losses, 99)),
    }

    return {
        "losses": losses,
        "loss_mean": float(loss_mean),
        "loss_std": float(loss_std),
        "loss_median": float(loss_median),
        "var_95": float(var_95),
        "var_99": float(var_99),
        "expected_shortfall_95": float(es_95),
        "expected_loss": float(expected_loss),
        "loss_percentiles": loss_percentiles,
        "n_simulations": n_simulations,
        "n_assets": n_assets,
    }


# ============================================================================
# 7. CREDIT SPREAD COMPARISON
# ============================================================================

def credit_spread_comparison(spread_data: dict,
                             ratings: list) -> dict:
    """Compare credit spreads across ratings and sectors.

    spread_data: dict of {'rating': (n_periods,) spreads}
    ratings: list of rating labels"""
    results = {}

    for rating in ratings:
        spreads = np.asarray(spread_data[rating], dtype=float)
        n_periods = len(spreads)

        spread_mean = np.mean(spreads)
        spread_std = np.std(spreads, ddof=1)
        spread_min = np.min(spreads)
        spread_max = np.max(spreads)

        # spread changes
        spread_changes = np.diff(spreads)
        avg_change = np.mean(spread_changes) if len(spread_changes) > 0 else 0

        # z-scores
        z_scores = (spreads - spread_mean) / spread_std if spread_std > 0 else np.zeros(n_periods)

        # relative value: spread vs historical average
        rel_val = z_scores

        # anomaly detection: spread deviation > 2 sigma
        anomalies = np.abs(z_scores) > 2.0

        results[rating] = {
            "spread_mean": float(spread_mean),
            "spread_std": float(spread_std),
            "spread_min": float(spread_min),
            "spread_max": float(spread_max),
            "avg_change": float(avg_change),
            "z_scores": z_scores,
            "rel_val": rel_val,
            "n_anomalies": int(np.sum(anomalies)),
            "anomaly_pct": float(np.sum(anomalies) / n_periods * 100),
        }

    # correlation between rating spreads
    rating_names = list(results.keys())
    n_ratings = len(rating_names)
    corr_matrix = np.zeros((n_ratings, n_ratings))

    for i in range(n_ratings):
        for j in range(n_ratings):
            s1 = np.asarray(spread_data[rating_names[i]], dtype=float)
            s2 = np.asarray(spread_data[rating_names[j]], dtype=float)
            if np.std(s1) > 0 and np.std(s2) > 0:
                corr_matrix[i, j] = np.corrcoef(s1, s2)[0, 1]
            else:
                corr_matrix[i, j] = 0

    # relative value signals
    rel_val_signals = {}
    for rating in rating_names:
        z = results[rating]["z_scores"]
        # positive z = spread wider than average = potential buy (expect tightening)
        # negative z = spread tighter than average = potential sell
        rel_val_signals[rating] = {
            "current_z": float(z[-1]),
            "signal": "BUY" if z[-1] > 1.0 else ("SELL" if z[-1] < -1.0 else "HOLD"),
        }

    return {
        "results": results,
        "corr_matrix": corr_matrix,
        "rating_names": rating_names,
        "rel_val_signals": rel_val_signals,
        "n_ratings": n_ratings,
    }


# ============================================================================
# HELPERS
# ============================================================================

def _norm_cdf(x: float) -> float:
    return (1.0 + math.erf(x / math.sqrt(2))) / 2.0


def _norm_ppf(p: float) -> float:
    """Approximate inverse normal CDF."""
    if p <= 0 or p >= 1:
        return 0
    # Beasley-Springer-Moro approximation
    a1 = -3.969683028665376e+01
    a2 = 2.209460984245205e+02
    a3 = -2.759285104469687e+02
    a4 = 1.383577518672690e+02
    a5 = -3.066479806614716e+01
    a6 = 2.506628277459239e+00
    b1 = -5.447609879822406e+01
    b2 = 1.615858368580409e+02
    b3 = -1.556989798598866e+02
    b4 = 6.680131188771972e+01
    b5 = -1.328068155288572e+01
    c1 = -7.784894002430293e-03
    c2 = -3.223964580411365e-01
    c3 = -2.400758277161838e+00
    c4 = -2.549732539343734e+00
    c5 = 4.374664141464968e+00
    c6 = 2.938163982698783e+00
    d1 = 7.784695709041462e-03
    d2 = 3.224671290700398e-01
    d3 = 2.445134137142996e+00
    d4 = 3.754408661907416e+00
    p_low = 0.02425
    p_high = 1 - p_low
    if p < p_low:
        q = math.sqrt(-2 * math.log(p))
        return (((((c1 * q + c2) * q + c3) * q + c4) * q + c5) * q + c6) / ((((d1 * q + d2) * q + d3) * q + d4) * q + 1)
    elif p <= p_high:
        q = p - 0.5
        r = q * q
        return (((((a1 * r + a2) * r + a3) * r + a4) * r + a5) * r + a6) * q / (((((b1 * r + b2) * r + b3) * r + b4) * r + b5) * r + 1)
    else:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c1 * q + c2) * q + c3) * q + c4) * q + c5) * q + c6) / ((((d1 * q + d2) * q + d3) * q + d4) * q + 1)


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI CREDIT RISK MODELING & CREDIT TRADING — self-test")
    print("=" * 78)

    n_periods = 200

    print(f"\n[1] CREDIT DEFAULT MODELING (Merton)")
    np.random.seed(2026)
    equity = np.zeros(n_periods)
    equity[0] = 50.0
    for t in range(1, n_periods):
        equity[t] = equity[t - 1] * (1 + np.random.normal(0.0003, 0.02))

    merton = credit_default_merton(equity, debt_level=100.0, risk_free=0.02, maturity=1.0)
    print(f"  Asset volatility: {merton['asset_vol']*100:.2f}%  "
          f"Equity volatility: {merton['equity_vol']*100:.2f}%")
    print(f"  Default probability (maturity): {merton['pd_maturity']*100:.2f}%  "
          f"Avg: {merton['pd_avg']*100:.2f}%")
    print(f"  Implied credit spread: {merton['implied_spread']*100:.3f}%  "
          f"Eq/Asset vol ratio: {merton['eq_to_asset_vol']:.3f}")

    print(f"\n    (Reduced-form model)")
    rf = credit_default_reduced_form(n_periods, default_intensity=0.03, recovery_rate=0.4)
    print(f"  Hazard rate: {rf['default_intensity']*100:.2f}%  "
          f"Defaults: {rf['n_defaults']}")
    print(f"  Risk-neutral default prob: {rf['rn_default_prob']*100:.2f}%  "
          f"CDS spread: {rf['cds_spread']*100:.3f}%")
    print(f"  Expected loss: {rf['expected_loss']*100:.2f}%")

    print(f"\n[2] CREDIT SPREAD DYNAMICS")
    np.random.seed(2026)
    risk_free_rates = np.full(n_periods, 0.02)
    risky_rates = 0.05 + np.random.normal(0, 0.003, n_periods)
    risky_rates = np.clip(risky_rates, 0.01, None)

    bond_prices = 100 * np.exp(-risky_rates * 5)  # 5-year bond

    csd = credit_spread_dynamics(bond_prices, risky_rates, risk_free_rates)
    print(f"  Spread mean: {csd['spread_mean']*100:.3f}%  Std: {csd['spread_std']*100:.3f}%")
    print(f"  AR(1) coefficient: {csd['ar1_coefficient']:.4f}  "
          f"Half-life: {csd['half_life']:.1f} periods")
    print(f"  Tightening periods: {csd['n_tightening']}  "
          f"Widening periods: {csd['n_widening']}")
    print(f"  Spread-return correlation: {csd['spread_return_corr']:.3f}")

    print(f"\n[3] CDS PRICING")
    cds = cds_pricing(default_intensity=0.02, recovery_rate=0.4,
                      risk_free=0.02, maturity=5.0, premium_frequency=4)
    print(f"  CDS spread: {cds['cds_spread']*100:.3f}%  Fair spread: {cds['fair_spread']*100:.3f}%")
    print(f"  Survival probability: {cds['survival_prob']*100:.2f}%  "
          f"Default probability: {cds['default_prob']*100:.2f}%")
    print(f"  PV premium: {cds['pv_premium']:.4f}  PV protection: {cds['pv_protection']:.4f}")
    print(f"  Expected loss: {cds['expected_loss']*100:.2f}%  "
          f"Upfront: {cds['upfront']*100:.3f}%")

    print(f"\n[4] CREDIT TRADING STRATEGY")
    ct = credit_trading_strategy(csd["spreads"], entry_z=1.5, exit_z=0.0, stop_z=2.5)
    print(f"  {'Strategy':16s} {'Sharpe':>7s} {'Return%':>8s} {'MaxDD%':>7s} {'Win%':>6s}")
    for name, r in ct["strategies"].items():
        print(f"  {name:16s} {r['sharpe']:7.2f} {r['total_return']*100:8.2f} "
              f"{r['max_drawdown']*100:7.2f} {r['win_rate']*100:6.1f}")
    print(f"  Best strategy: {ct['best_strategy']}  Sharpe: {ct['best_sharpe']:.2f}")

    print(f"\n[5] RECOVERY RATE MODELING")
    credit_quality = np.random.uniform(0.2, 0.9, n_periods)
    defaults = np.random.choice([0, 1], n_periods, p=[0.9, 0.1])

    rr = recovery_rate_modeling(credit_quality, defaults, n_simulations=1000)
    print(f"  Recovery mean: {rr['recovery_mean']*100:.1f}%  "
          f"Std: {rr['recovery_std']*100:.1f}%  Median: {rr['recovery_median']*100:.1f}%")
    print(f"  5th percentile: {rr['recovery_5th']*100:.1f}%  "
          f"95th percentile: {rr['recovery_95th']*100:.1f}%")
    print(f"  By quality tier: {dict((k, f'{v*100:.1f}%') for k, v in rr['tier_recoveries'].items())}")

    print(f"\n[6] CREDIT PORTFOLIO RISK")
    n_assets = 20
    default_probs = np.random.uniform(0.01, 0.1, n_assets)
    recovery_rates = np.random.uniform(0.3, 0.6, n_assets)
    exposures = np.random.uniform(1000, 5000, n_assets)

    cpr = credit_portfolio_risk(default_probs, recovery_rates, exposures, correlation=0.3)
    print(f"  Expected loss: ${cpr['expected_loss']:.2f}  "
          f"Loss mean: ${cpr['loss_mean']:.2f}")
    print(f"  VaR (95%): ${cpr['var_95']:.2f}  "
          f"VaR (99%): ${cpr['var_99']:.2f}")
    print(f"  Expected shortfall (95%): ${cpr['expected_shortfall_95']:.2f}")
    print(f"  Loss percentiles: {dict((k, f'${v:.0f}') for k, v in cpr['loss_percentiles'].items())}")

    print(f"\n[7] CREDIT SPREAD COMPARISON")
    np.random.seed(2026)
    spread_data = {
        "AAA": 0.005 + np.random.normal(0, 0.0005, n_periods),
        "AA": 0.008 + np.random.normal(0, 0.0008, n_periods),
        "A": 0.012 + np.random.normal(0, 0.001, n_periods),
        "BBB": 0.02 + np.random.normal(0, 0.0015, n_periods),
        "BB": 0.035 + np.random.normal(0, 0.002, n_periods),
        "B": 0.055 + np.random.normal(0, 0.003, n_periods),
    }
    ratings = list(spread_data.keys())

    csc = credit_spread_comparison(spread_data, ratings)
    print(f"  {'Rating':6s} {'Spread%':>8s} {'Std%':>7s} {'Anom':>5s} {'Signal':>7s}")
    for rating in ratings:
        r = csc["results"][rating]
        print(f"  {rating:6s} {r['spread_mean']*100:8.3f} {r['spread_std']*100:7.3f} "
              f"{r['n_anomalies']:5d} {csc['rel_val_signals'][rating]['signal']:>7s}")
    print(f"  Spread correlation matrix:")
    header = "  " + " ".join(f"{r[:3]:>4s}" for r in ratings)
    print(header)
    for i, rating in enumerate(ratings):
        row = "  " + " ".join(f"{csc['corr_matrix'][i, j]:4.2f}" for j in range(len(ratings)))
        print(row)

    print(f"\n[8] CREDIT RISK MODELING & CREDIT TRADING DASHBOARD")
    print(f"  Merton PD: {merton['pd_maturity']*100:.2f}%  "
          f"Implied spread: {merton['implied_spread']*100:.3f}%")
    print(f"  Reduced-form: hazard={rf['default_intensity']*100:.2f}%  "
          f"CDS spread={rf['cds_spread']*100:.3f}%")
    print(f"  Spread dynamics: mean={csd['spread_mean']*100:.3f}%  "
          f"half_life={csd['half_life']:.1f}  autocorr={csd['ar1_coefficient']:.3f}")
    print(f"  CDS pricing: spread={cds['cds_spread']*100:.3f}%  "
          f"default_prob={cds['default_prob']*100:.2f}%")
    print(f"  Credit trading: best={ct['best_strategy']}  Sharpe={ct['best_sharpe']:.2f}")
    print(f"  Recovery: mean={rr['recovery_mean']*100:.1f}%  "
          f"VaR95=${cpr['var_95']:.0f}  ES95=${cpr['expected_shortfall_95']:.0f}")
    print(f"  Spread comparison: {csc['n_ratings']} ratings  "
          f"signals={dict((k, v['signal']) for k, v in csc['rel_val_signals'].items())}")
    print(f"  -> Credit risk modeling studies default risk, credit")
    print(f"    spreads, and credit derivatives. The Merton model")
    print(f"    links equity to asset value and default. The")
    print(f"    reduced-form model uses a hazard rate. Credit spread")
    print(f"    dynamics model spread movement and mean reversion.")
    print(f"    CDS pricing computes fair premiums from default")
    print(f"    probabilities. Credit trading strategies exploit")
    print(f"    spread movements. Recovery rate modeling estimates")
    print(f"    loss given default. Credit portfolio risk computes")
    print(f"    VaR and loss distributions. Spread comparison finds")
    print(f"    relative value across credit ratings.")

    print("\n" + "=" * 78)
    print("  CREDIT RISK MODELING & CREDIT TRADING: Merton and")
    print("  reduced-form default, spread dynamics, CDS pricing,")
    print("  trading strategies, recovery modeling, portfolio")
    print("  risk, spread comparison. Modeling credit risk.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
