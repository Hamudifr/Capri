#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE VOLATILITY TRADING & VARIANCE SWAP ENGINE
=============================================================
This engine covers volatility trading and variance swaps —
strategies that trade volatility directly rather than direction.
It builds and validates VIX modeling, the volatility risk
premium, variance swap pricing, and volatility trading
strategies.

  1. IMPLIED VOLATILIITY MODELING — model the implied
     volatility surface from option prices. Compute the
     volatility skew, term structure, and implied vol
     dynamics.

  2. VOLATILITY RISK PREMUM — analyze the volatility risk
     premium: the difference between implied and realized
     volatility. Compute the premium's time variation,
     persistence, and predictive content.

  3. VARIANCE SWAP PRICING — price variance swaps using
     model-free variance. Compute the fair variance, the
     replication cost, and the variance swap basis.

  4. VOLATILITY TRADING STRATEGY — design and test volatility
     trading strategies. Compare short-vol, long-vol, and
     volatility-neutral strategies.

  5. REALIZED VARIANCE MODELING — model realized variance
     from high-frequency returns. Compute integrated variance,
     jump components, and variance forecasting.

  6. VIX FUTURES & TERM STRUCTURE — model VIX futures and
     the VIX term structure. Compute the roll yield, contango
     and backwardation, and VIX futures trading signals.

  7. VARIANCE SWAP ARBITRAGE — analyze variance swap
     arbitrage opportunities. Compare variance swap prices
     with model-free variance and identify mispricings.

  8. VOLATILITY TRADING & VARIANCE SWAP DASHBOARD — implied
     vol modeling, risk premium, variance swap pricing,
     trading strategies, realized variance, VIX futures,
     variance swap arbitrage.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. IMPLIED VOLATILITY MODELING
# ============================================================================

def implied_vol_modeling(spot: np.ndarray,
                         strikes: np.ndarray,
                         implied_vols: np.ndarray,
                         risk_free: float = 0.02,
                         dividend_yield: float = 0.0) -> dict:
    """Model the implied volatility surface.

    spot: (n_periods,) spot price path
    strikes: (n_strikes,) option strikes
    implied_vols: (n_periods, n_strikes) implied vol matrix
    risk_free: risk-free rate
    dividend_yield: dividend yield"""
    spot = np.asarray(spot, dtype=float)
    strikes = np.asarray(strikes, dtype=float)
    implied_vols = np.asarray(implied_vols, dtype=float)
    n_periods = len(spot)
    n_strikes = len(strikes)

    # ATM implied vol (closest strike to spot)
    atm_iv = np.zeros(n_periods)
    atm_strikes = np.zeros(n_periods, dtype=int)
    for t in range(n_periods):
        idx = np.argmin(np.abs(strikes - spot[t]))
        atm_strikes[t] = idx
        atm_iv[t] = implied_vols[t, idx]

    # volatility skew: slope of IV vs log-moneyness
    # log-moneyness = log(K/S)
    skew_slope = np.zeros(n_periods)
    for t in range(n_periods):
        lm = np.log(strikes / spot[t])
        if np.std(lm) > 0 and np.std(implied_vols[t]) > 0:
            skew_slope[t] = np.corrcoef(lm, implied_vols[t])[0, 1]
        else:
            skew_slope[t] = 0

    # volatility term structure: ATM IV at different expiries
    # (we use the strike axis as proxy for maturity)
    term_structure = np.mean(implied_vols, axis=0)

    # volatility of volatility
    vol_of_vol = np.std(implied_vols, axis=1)  # across strikes

    # average skew level
    avg_skew = np.mean(skew_slope)

    # IV changes
    iv_changes = np.diff(atm_iv)

    return {
        "atm_iv": atm_iv,
        "atm_strikes": atm_strikes,
        "skew_slope": skew_slope,
        "term_structure": term_structure,
        "vol_of_vol": vol_of_vol,
        "avg_skew": float(avg_skew),
        "iv_changes": iv_changes,
        "avg_atm_iv": float(np.mean(atm_iv)),
        "iv_volatility": float(np.std(atm_iv, ddof=1)),
    }


# ============================================================================
# 2. VOLATILITY RISK PREMUM
# ============================================================================

def volatility_risk_premium(spot: np.ndarray,
                            returns: np.ndarray,
                            implied_vols: np.ndarray,
                            strikes: np.ndarray,
                            window: int = 20) -> dict:
    """Analyze the volatility risk premium.

    spot: (n_periods,) spot price path
    returns: (n_periods,) asset returns
    implied_vols: (n_periods, n_strikes) implied vols
    strikes: (n_strikes,) option strikes
    window: rolling window for realized vol"""
    spot = np.asarray(spot, dtype=float)
    returns = np.asarray(returns, dtype=float)
    implied_vols = np.asarray(implied_vols, dtype=float)
    strikes = np.asarray(strikes, dtype=float)
    n_periods = len(spot)

    # ATM implied vol
    atm_iv = np.zeros(n_periods)
    for t in range(n_periods):
        idx = np.argmin(np.abs(strikes - spot[t]))
        atm_iv[t] = implied_vols[t, idx]

    # realized volatility (rolling)
    realized_vol = np.zeros(n_periods)
    for t in range(window, n_periods):
        realized_vol[t] = np.std(returns[t - window:t], ddof=1) * math.sqrt(252)

    # volatility risk premium
    vrp = atm_iv - realized_vol

    # VRP statistics
    vrp_mean = np.mean(vrp[window:])
    vrp_std = np.std(vrp[window:], ddof=1)
    vrp_t_stat = vrp_mean / (vrp_std / math.sqrt(len(vrp[window:]))) if vrp_std > 0 else 0

    # VRP persistence (autocorrelation)
    vrp_valid = vrp[window:]
    if len(vrp_valid) > 1 and np.std(vrp_valid[:-1]) > 0:
        vrp_autocorr = np.corrcoef(vrp_valid[:-1], vrp_valid[1:])[0, 1]
    else:
        vrp_autocorr = 0

    # VRP predictive content: does VRP predict future returns?
    if len(vrp_valid) > 2:
        future_rets = returns[window + 1:]
        n_cmp = min(len(vrp_valid), len(future_rets))
        if np.std(vrp_valid[:n_cmp]) > 0 and np.std(future_rets[:n_cmp]) > 0:
            vrp_ret_corr = np.corrcoef(vrp_valid[:n_cmp], future_rets[:n_cmp])[0, 1]
        else:
            vrp_ret_corr = 0
    else:
        vrp_ret_corr = 0

    # short VRP strategy: short vol when VRP is high
    # signal = -VRP (when VRP > 0, short vol)
    short_vol_signal = np.zeros(n_periods)
    for t in range(window, n_periods):
        if vrp[t] > 0:
            short_vol_signal[t] = -1  # short vol
        elif vrp[t] < -0.02:
            short_vol_signal[t] = 1  # long vol

    # strategy returns (approximate: signal * (-realized_vol_change))
    strategy_rets = np.zeros(n_periods)
    for t in range(window + 1, n_periods):
        realized_change = realized_vol[t] - realized_vol[t - 1]
        strategy_rets[t] = short_vol_signal[t - 1] * (-realized_change)

    strategy_rets = strategy_rets[window:]
    strategy_sharpe = strategy_rets.mean() / strategy_rets.std(ddof=1) * math.sqrt(252) if strategy_rets.std(ddof=1) > 0 else 0

    return {
        "atm_iv": atm_iv,
        "realized_vol": realized_vol,
        "vrp": vrp,
        "vrp_mean": float(vrp_mean),
        "vrp_std": float(vrp_std),
        "vrp_t_stat": float(vrp_t_stat),
        "vrp_autocorr": float(vrp_autocorr),
        "vrp_ret_corr": float(vrp_ret_corr),
        "strategy_sharpe": float(strategy_sharpe),
        "is_premium_positive": bool(vrp_mean > 0),
    }


# ============================================================================
# 3. VARIANCE SWAP PRICING
# ============================================================================

def variance_swap_pricing(spot: np.ndarray,
                          strikes: np.ndarray,
                          prices: np.ndarray,
                          risk_free: float = 0.02,
                          dividend_yield: float = 0.0,
                          maturity: float = 1.0) -> dict:
    """Price variance swaps using model-free variance.

    spot: (n_periods,) spot price
    strikes: (n_strikes,) option strikes
    prices: (n_periods, n_strikes) option prices
    risk_free: risk-free rate
    dividend_yield: dividend yield
    maturity: time to expiry in years"""
    spot = np.asarray(spot, dtype=float)
    strikes = np.asarray(strikes, dtype=float)
    prices = np.asarray(prices, dtype=float)
    n_periods = len(spot)
    n_strikes = len(strikes)

    # model-free variance (strip integral of option prices)
    # Use trapezoidal integration over the strike grid
    model_free_var = np.zeros(n_periods)

    for t in range(n_periods):
        S = spot[t]
        # Divide strikes into OTM puts (K < S) and OTM calls (K > S)
        otm_puts = strikes[strikes <= S]
        otm_calls = strikes[strikes > S]

        if len(otm_puts) == 0 or len(otm_calls) == 0:
            model_free_var[t] = 0
            continue

        # Put prices for K <= S
        put_prices = prices[t, strikes <= S]
        # Call prices for K > S
        call_prices = prices[t, strikes > S]

        # Integration using trapezoidal rule
        # Variance = 2/T * [integral of OTM put prices / K^2 + integral of OTM call prices / K^2]
        # Simplified: use the average of implied variances

        # Compute implied vols from prices (simplified, using BSM)
        def bsm_price(S, K, T, r, q, sigma, is_call):
            d1 = (math.log(S / K) + (r - q + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
            d2 = d1 - sigma * math.sqrt(T)
            if is_call:
                return S * math.exp(-q * T) * _norm_cdf(d1) - K * math.exp(-r * T) * _norm_cdf(d2)
            else:
                return K * math.exp(-r * T) * _norm_cdf(-d2) - S * math.exp(-q * T) * _norm_cdf(-d1)

        # Invert to get implied variance (simplified: use average delta)
        # For model-free variance, we use the strip method
        # Simplified: average of ATM implied variance
        # Find ATM strike
        atm_idx = np.argmin(np.abs(strikes - S))
        atm_var = (implied_vols := 0)  # placeholder

        # Use a simpler approach: model-free variance from option strip
        # K_0 = forward strike (ATM)
        F = S * math.exp((risk_free - dividend_yield) * maturity)
        K0 = F

        # Find K0 in strikes
        k0_idx = np.argmin(np.abs(strikes - K0))

        # Integration weights
        if k0_idx > 0 and k0_idx < n_strikes - 1:
            # Trapezoidal integration: sigma^2 = (2/T) * sum[price / K^2 * dK]
            # Left side (puts, K < K0)
            left_sum = 0
            for i in range(k0_idx):
                K = strikes[i]
                if i > 0:
                    dK = (strikes[i + 1] - strikes[i - 1]) / 2.0
                else:
                    dK = strikes[i + 1] - strikes[i]
                left_sum += prices[t, i] * dK / (K ** 2)

            # Right side (calls, K > K0)
            right_sum = 0
            for i in range(k0_idx, n_strikes - 1):
                K = strikes[i]
                if i > 0:
                    dK = (strikes[i + 1] - strikes[i - 1]) / 2.0
                else:
                    dK = strikes[i + 1] - strikes[i]
                right_sum += prices[t, i] * dK / (K ** 2)

            model_free_var[t] = 2.0 * (left_sum + right_sum) / maturity
        else:
            # ATM variance approximation
            model_free_var[t] = 0

    # fair variance swap price
    fair_variance = np.mean(model_free_var)

    # variance swap basis: model-free var vs realized var
    # realized variance over the period
    realized_var = np.var(np.diff(np.log(spot)), ddof=1) * 252

    # variance swap basis
    vs_basis = fair_variance - realized_var

    # replication cost (simplified)
    replication_cost = fair_variance * 0.02  # 2% replication cost

    # fair strike for variance swap
    fair_strike = math.sqrt(fair_variance)

    return {
        "model_free_var": model_free_var,
        "fair_variance": float(fair_variance),
        "realized_var": float(realized_var),
        "vs_basis": float(vs_basis),
        "replication_cost": float(replication_cost),
        "fair_strike": float(fair_strike),
        "is_variance_expensive": bool(fair_variance > realized_var),
    }


def _norm_cdf(x: float) -> float:
    """Standard normal CDF."""
    return (1.0 + math.erf(x / math.sqrt(2))) / 2.0


# ============================================================================
# 4. VOLATILITY TRADING STRATEGY
# ============================================================================

def volatility_trading_strategy(spot: np.ndarray,
                                returns: np.ndarray,
                                atm_iv: np.ndarray,
                                entry_threshold: float = 0.05,
                                window: int = 20) -> dict:
    """Design and test volatility trading strategies.

    spot: (n_periods,) spot price path
    returns: (n_periods,) asset returns
    atm_iv: (n_periods,) ATM implied vol
    entry_threshold: VRP threshold for entry
    window: rolling window for realized vol"""
    spot = np.asarray(spot, dtype=float)
    returns = np.asarray(returns, dtype=float)
    atm_iv = np.asarray(atm_iv, dtype=float)
    n_periods = len(spot)

    # realized vol
    realized_vol = np.zeros(n_periods)
    for t in range(window, n_periods):
        realized_vol[t] = np.std(returns[t - window:t], ddof=1) * math.sqrt(252)

    # VRP
    vrp = atm_iv - realized_vol

    # Strategy 1: Short Vol (sell vol when VRP is high)
    short_vol_signal = np.zeros(n_periods)
    for t in range(window, n_periods):
        if vrp[t] > entry_threshold:
            short_vol_signal[t] = -1  # short vol
        else:
            short_vol_signal[t] = 0

    short_vol_rets = np.zeros(n_periods)
    for t in range(window + 1, n_periods):
        vol_change = realized_vol[t] - realized_vol[t - 1]
        short_vol_rets[t] = short_vol_signal[t - 1] * (-vol_change)

    # Strategy 2: Long Vol (buy vol when VRP is very negative)
    long_vol_signal = np.zeros(n_periods)
    for t in range(window, n_periods):
        if vrp[t] < -entry_threshold:
            long_vol_signal[t] = 1  # long vol
        else:
            long_vol_signal[t] = 0

    long_vol_rets = np.zeros(n_periods)
    for t in range(window + 1, n_periods):
        vol_change = realized_vol[t] - realized_vol[t - 1]
        long_vol_rets[t] = long_vol_signal[t - 1] * vol_change

    # Strategy 3: Volatility Neutral (delta-hedged, pure vol exposure)
    neutral_signal = np.ones(n_periods)  # always long vol (capture VRP)
    neutral_rets = np.zeros(n_periods)
    for t in range(window + 1, n_periods):
        vol_change = realized_vol[t] - realized_vol[t - 1]
        # long vol: profit when vol rises, but lose the VRP decay
        neutral_rets[t] = 1 * vol_change + vrp[t - 1] * 0.5

    # Strategy 4: VRP Harvesting (short vol when VRP > 0)
    vrp_signal = np.zeros(n_periods)
    for t in range(window, n_periods):
        if vrp[t] > 0:
            vrp_signal[t] = -1  # short vol
        else:
            vrp_signal[t] = 0

    vrp_rets = np.zeros(n_periods)
    for t in range(window + 1, n_periods):
        vol_change = realized_vol[t] - realized_vol[t - 1]
        vrp_rets[t] = vrp_signal[t - 1] * (-vol_change)

    # Performance metrics
    strategies = {
        "ShortVol": short_vol_rets,
        "LongVol": long_vol_rets,
        "VolNeutral": neutral_rets,
        "VRPHarvest": vrp_rets,
    }

    results = {}
    for name, rets in strategies.items():
        valid = rets[window:]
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
        "strategies": results,
        "realized_vol": realized_vol,
        "vrp": vrp,
        "best_strategy": best[0],
        "best_sharpe": best[1]["sharpe"],
    }


# ============================================================================
# 5. REALIZED VARIANCE MODELING
# ============================================================================

def realized_variance_modeling(returns: np.ndarray,
                               window: int = 20,
                               n_intraday: int = 24) -> dict:
    """Model realized variance from high-frequency returns.

    returns: (n_periods,) asset returns (daily)
    window: rolling window
    n_intraday: number of intraday intervals per day"""
    returns = np.asarray(returns, dtype=float)
    n_periods = len(returns)

    # simulate intraday returns from daily returns
    np.random.seed(2026)
    intraday_returns = np.zeros((n_periods, n_intraday))
    for t in range(n_periods):
        # split daily return into intraday returns
        sigma = abs(returns[t]) / math.sqrt(n_intraday) if returns[t] != 0 else 0.01 / math.sqrt(n_intraday)
        intraday_returns[t] = np.random.normal(0, sigma, n_intraday)
        intraday_returns[t, -1] = returns[t] - np.sum(intraday_returns[t, :-1])

    # realized variance (sum of squared intraday returns)
    realized_var = np.zeros(n_periods)
    for t in range(n_periods):
        realized_var[t] = np.sum(intraday_returns[t] ** 2) * n_intraday * 252

    # bipower variation (to detect jumps)
    bipower_var = np.zeros(n_periods)
    for t in range(1, n_periods):
        r1 = intraday_returns[t]
        r0 = intraday_returns[t - 1]
        # sum |r_i| * |r_{i-1}|
        bp = np.sum(np.abs(r1) * np.abs(r0))
        bipower_var[t] = bp * n_intraday * 252 * math.sqrt(2 / math.pi)

    # jump component
    jump_var = realized_var - bipower_var
    jump_var = np.maximum(jump_var, 0)

    # continuous (integrated) variance
    continuous_var = bipower_var

    # variance ratio: realized vs model-free
    # forecast: AR(1) on realized variance
    if len(realized_var) > 2:
        X = np.column_stack([np.ones(len(realized_var) - 1), realized_var[:-1]])
        y = realized_var[1:]
        coef, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
        ar1 = coef[1]
        half_life = -math.log(2) / math.log(abs(ar1)) if 0 < abs(ar1) < 1 else 0
    else:
        ar1 = 0
        half_life = 0

    # jump frequency
    jump_freq = np.mean(jump_var > 0.0001)

    return {
        "realized_var": realized_var,
        "bipower_var": bipower_var,
        "jump_var": jump_var,
        "continuous_var": continuous_var,
        "ar1_coefficient": float(ar1),
        "half_life": float(half_life),
        "jump_frequency": float(jump_freq),
        "avg_realized_var": float(np.mean(realized_var)),
        "avg_jump_var": float(np.mean(jump_var)),
    }


# ============================================================================
# 6. VIX FUTURES & TERM STRUCTURE
# ============================================================================

def vix_futures_term_structure(vix: np.ndarray,
                               vix_futures: np.ndarray,
                               maturities: np.ndarray) -> dict:
    """Model VIX futures and the VIX term structure.

    vix: (n_periods,) VIX index
    vix_futures: (n_periods, n_maturities) VIX futures prices
    maturities: (n_maturities,) time to maturity in days"""
    vix = np.asarray(vix, dtype=float)
    vix_futures = np.asarray(vix_futures, dtype=float)
    maturities = np.asarray(maturities, dtype=float)
    n_periods = len(vix)
    n_mat = len(maturities)

    # term structure slope: difference between near and far futures
    if n_mat >= 2:
        ts_slope = vix_futures[:, 0] - vix_futures[:, -1]
    else:
        ts_slope = np.zeros(n_periods)

    # contango/backwardation
    is_contango = ts_slope > 0  # near > far = contango (normal for VIX)

    # roll yield: return from rolling near to far future
    roll_yield = np.zeros(n_periods)
    if n_mat >= 2:
        for t in range(1, n_periods):
            # roll from near (maturity 0) to far (maturity 1)
            # P&L = change in far future - change in near future
            roll_yield[t] = (vix_futures[t, 1] - vix_futures[t - 1, 1]) - (vix_futures[t, 0] - vix_futures[t - 1, 0])

    # VIX futures trading signal
    # Short VIX futures when term structure is in steep contango (VRP harvesting)
    signal = np.zeros(n_periods)
    for t in range(1, n_periods):
        if ts_slope[t] > np.mean(ts_slope) and vix[t] > np.mean(vix):
            signal[t] = -1  # short VIX futures
        elif ts_slope[t] < np.mean(ts_slope) * 0.5 and vix[t] < np.mean(vix):
            signal[t] = 1  # long VIX futures

    # strategy returns
    strategy_rets = np.zeros(n_periods)
    for t in range(1, n_periods):
        vix_change = vix[t] - vix[t - 1]
        strategy_rets[t] = signal[t - 1] * (-vix_change / vix[t - 1])

    strategy_rets = strategy_rets[1:]
    sharpe = strategy_rets.mean() / strategy_rets.std(ddof=1) * math.sqrt(252) if strategy_rets.std(ddof=1) > 0 else 0

    # term structure statistics
    avg_slope = np.mean(ts_slope)
    avg_contango_pct = np.mean(is_contango) * 100

    # VIX futures basis: futures vs spot VIX
    futures_basis = np.zeros(n_periods)
    for t in range(n_periods):
        if n_mat >= 1:
            futures_basis[t] = vix_futures[t, 0] - vix[t]

    return {
        "term_structure_slope": ts_slope,
        "is_contango": is_contango,
        "roll_yield": roll_yield,
        "signal": signal,
        "strategy_returns": strategy_rets,
        "strategy_sharpe": float(sharpe),
        "avg_slope": float(avg_slope),
        "contango_pct": float(avg_contango_pct),
        "futures_basis": futures_basis,
        "avg_vix": float(np.mean(vix)),
    }


# ============================================================================
# 7. VARIANCE SWAP ARBITRAGE
# ============================================================================

def variance_swap_arbitrage(spot: np.ndarray,
                            strikes: np.ndarray,
                            prices: np.ndarray,
                            risk_free: float = 0.02,
                            maturity: float = 1.0) -> dict:
    """Analyze variance swap arbitrage opportunities.

    spot: (n_periods,) spot price
    strikes: (n_strikes,) option strikes
    prices: (n_periods, n_strikes) option prices
    risk_free: risk-free rate
    maturity: time to expiry"""
    spot = np.asarray(spot, dtype=float)
    strikes = np.asarray(strikes, dtype=float)
    prices = np.asarray(prices, dtype=float)
    n_periods = len(spot)

    # compute model-free variance for each period
    mf_vars = np.zeros(n_periods)
    for t in range(n_periods):
        S = spot[t]
        F = S * math.exp(risk_free * maturity)
        K0 = F

        k0_idx = np.argmin(np.abs(strikes - K0))

        if 0 < k0_idx < len(strikes) - 1:
            left_sum = 0
            for i in range(k0_idx):
                K = strikes[i]
                if i > 0:
                    dK = (strikes[i + 1] - strikes[i - 1]) / 2.0
                else:
                    dK = strikes[i + 1] - strikes[i]
                left_sum += prices[t, i] * dK / (K ** 2)

            right_sum = 0
            for i in range(k0_idx, len(strikes) - 1):
                K = strikes[i]
                if i > 0:
                    dK = (strikes[i + 1] - strikes[i - 1]) / 2.0
                else:
                    dK = strikes[i + 1] - strikes[i]
                right_sum += prices[t, i] * dK / (K ** 2)

            mf_vars[t] = 2.0 * (left_sum + right_sum) / maturity
        else:
            mf_vars[t] = 0

    # compute actual realized variance (forward-looking)
    realized_vars = np.zeros(n_periods)
    for t in range(n_periods - 1):
        # realized variance over the next maturity period
        forward_rets = np.diff(np.log(spot[t:t + int(maturity * 252) + 1])) if t + int(maturity * 252) + 1 < n_periods else np.diff(np.log(spot[t:]))
        if len(forward_rets) > 1:
            realized_vars[t] = np.var(forward_rets, ddof=1) * 252

    # variance swap basis: model-free vs realized
    vs_basis = mf_vars - realized_vars

    # arbitrage signal
    signal = np.zeros(n_periods)
    for t in range(n_periods):
        if vs_basis[t] > 0.02:  # variance expensive
            signal[t] = -1  # short variance swap
        elif vs_basis[t] < -0.02:  # variance cheap
            signal[t] = 1  # long variance swap

    # arbitrage returns (simplified: signal * basis change)
    arb_rets = np.zeros(n_periods)
    for t in range(1, n_periods):
        basis_change = vs_basis[t] - vs_basis[t - 1]
        arb_rets[t] = signal[t - 1] * (-basis_change)

    arb_rets = arb_rets[1:]
    sharpe = arb_rets.mean() / arb_rets.std(ddof=1) * math.sqrt(252) if arb_rets.std(ddof=1) > 0 else 0

    # arbitrage opportunities
    n_arb = np.sum(np.abs(vs_basis) > 0.02)
    arb_pct = n_arb / n_periods * 100

    # average basis
    avg_basis = np.mean(vs_basis[vs_basis != 0]) if np.any(vs_basis != 0) else 0

    return {
        "model_free_vars": mf_vars,
        "realized_vars": realized_vars,
        "vs_basis": vs_basis,
        "signal": signal,
        "arb_returns": arb_rets,
        "arb_sharpe": float(sharpe),
        "n_arb_opportunities": int(n_arb),
        "arb_pct": float(arb_pct),
        "avg_basis": float(avg_basis),
        "is_var_overpriced": bool(np.mean(vs_basis) > 0),
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI VOLATILITY TRADING & VARIANCE SWAP — self-test")
    print("=" * 78)

    n_periods = 200

    print(f"\n[1] IMPLIED VOLATILITY MODELING")
    np.random.seed(2026)
    spot = np.zeros(n_periods)
    spot[0] = 100.0
    for t in range(1, n_periods):
        spot[t] = spot[t - 1] * (1 + np.random.normal(0, 0.01))

    n_strikes = 10
    strikes = np.linspace(80, 120, n_strikes)

    # generate implied vols with skew
    atm_iv_base = 0.20
    implied_vols = np.zeros((n_periods, n_strikes))
    for t in range(n_periods):
        for i, K in enumerate(strikes):
            log_m = math.log(K / spot[t])
            # skew: higher IV for OTM puts
            skew = -0.3 * log_m
            implied_vols[t, i] = atm_iv_base + skew + np.random.normal(0, 0.01)
            implied_vols[t, i] = max(0.05, implied_vols[t, i])

    iv_model = implied_vol_modeling(spot, strikes, implied_vols)
    print(f"  Avg ATM IV: {iv_model['avg_atm_iv']*100:.2f}%  "
          f"IV volatility: {iv_model['iv_volatility']*100:.2f}%")
    print(f"  Avg skew slope: {iv_model['avg_skew']:.3f}")
    print(f"  Vol of vol (avg): {np.mean(iv_model['vol_of_vol'])*100:.2f}%")

    print(f"\n[2] VOLATILITY RISK PREMUM")
    returns = np.diff(spot) / spot[:-1]
    returns = np.concatenate([[0], returns])

    vrp = volatility_risk_premium(spot, returns, implied_vols, strikes, window=20)
    print(f"  VRP mean: {vrp['vrp_mean']*100:.3f}%  T-stat: {vrp['vrp_t_stat']:.2f}")
    print(f"  VRP autocorrelation: {vrp['vrp_autocorr']:.3f}")
    print(f"  VRP-return correlation: {vrp['vrp_ret_corr']:.3f}")
    print(f"  VRP positive: {vrp['is_premium_positive']}")
    print(f"  Short-vol strategy Sharpe: {vrp['strategy_sharpe']:.2f}")

    print(f"\n[3] VARIANCE SWAP PRICING")
    # generate option prices from implied vols (BSM)
    prices = np.zeros((n_periods, n_strikes))
    T = 1.0
    r = 0.02
    for t in range(n_periods):
        for i, K in enumerate(strikes):
            iv = implied_vols[t, i]
            d1 = (math.log(spot[t] / K) + (r + 0.5 * iv ** 2) * T) / (iv * math.sqrt(T))
            d2 = d1 - iv * math.sqrt(T)
            price = spot[t] * _norm_cdf(d1) - K * math.exp(-r * T) * _norm_cdf(d2)
            prices[t, i] = max(0.01, price)

    vs = variance_swap_pricing(spot, strikes, prices, risk_free=0.02, maturity=1.0)
    print(f"  Fair variance: {vs['fair_variance']*100:.2f}%  "
          f"Realized: {vs['realized_var']*100:.2f}%")
    print(f"  VS basis: {vs['vs_basis']*100:.3f}%  "
          f"Fair strike: {vs['fair_strike']*100:.2f}%")
    print(f"  Variance expensive: {vs['is_variance_expensive']}")

    print(f"\n[4] VOLATILITY TRADING STRATEGY")
    atm_iv = np.zeros(n_periods)
    for t in range(n_periods):
        idx = np.argmin(np.abs(strikes - spot[t]))
        atm_iv[t] = implied_vols[t, idx]

    vt = volatility_trading_strategy(spot, returns, atm_iv, entry_threshold=0.03, window=20)
    print(f"  {'Strategy':14s} {'Sharpe':>7s} {'Return%':>8s} {'MaxDD%':>7s} {'Win%':>6s}")
    for name, r in vt["strategies"].items():
        print(f"  {name:14s} {r['sharpe']:7.2f} {r['total_return']*100:8.2f} "
              f"{r['max_drawdown']*100:7.2f} {r['win_rate']*100:6.1f}")
    print(f"  Best strategy: {vt['best_strategy']}  Sharpe: {vt['best_sharpe']:.2f}")

    print(f"\n[5] REALIZED VARIANCE MODELING")
    rv = realized_variance_modeling(returns, window=20, n_intraday=24)
    print(f"  Avg realized var: {rv['avg_realized_var']*100:.2f}%")
    print(f"  Avg continuous var: {np.mean(rv['continuous_var'])*100:.2f}%  "
          f"Avg jump var: {rv['avg_jump_var']*100:.2f}%")
    print(f"  AR(1) coefficient: {rv['ar1_coefficient']:.4f}  "
          f"Half-life: {rv['half_life']:.1f} periods")
    print(f"  Jump frequency: {rv['jump_frequency']*100:.1f}%")

    print(f"\n[6] VIX FUTURES & TERM STRUCTURE")
    # generate VIX and VIX futures
    vix = np.zeros(n_periods)
    vix[0] = 15.0
    for t in range(1, n_periods):
        vix[t] = max(10, vix[t - 1] + np.random.normal(0, 1))

    maturities = np.array([1, 5, 20, 40])  # days
    vix_futures = np.zeros((n_periods, len(maturities)))
    for t in range(n_periods):
        for i, mat in enumerate(maturities):
            # contango: futures > spot VIX
            vix_futures[t, i] = vix[t] * math.exp(0.0005 * mat) + np.random.normal(0, 0.2)

    tf = vix_futures_term_structure(vix, vix_futures, maturities)
    print(f"  Avg VIX: {tf['avg_vix']:.2f}  Contango: {tf['contango_pct']:.1f}%")
    print(f"  Avg term structure slope: {tf['avg_slope']:.3f}")
    print(f"  Strategy Sharpe: {tf['strategy_sharpe']:.2f}")

    print(f"\n[7] VARIANCE SWAP ARBITRAGE")
    arb = variance_swap_arbitrage(spot, strikes, prices, risk_free=0.02, maturity=1.0)
    print(f"  Arb opportunities: {arb['n_arb_opportunities']} ({arb['arb_pct']:.1f}%)")
    print(f"  Avg VS basis: {arb['avg_basis']*100:.3f}%  "
          f"Var overpriced: {arb['is_var_overpriced']}")
    print(f"  Arb strategy Sharpe: {arb['arb_sharpe']:.2f}")

    print(f"\n[8] VOLATILITY TRADING & VARIANCE SWAP DASHBOARD")
    print(f"  IV modeling: avg_ATM_IV={iv_model['avg_atm_iv']*100:.2f}%  "
          f"skew={iv_model['avg_skew']:.3f}")
    print(f"  VRP: mean={vrp['vrp_mean']*100:.3f}%  T={vrp['vrp_t_stat']:.2f}  "
          f"autocorr={vrp['vrp_autocorr']:.3f}")
    print(f"  VS pricing: fair_var={vs['fair_variance']*100:.2f}%  "
          f"basis={vs['vs_basis']*100:.3f}%")
    print(f"  Vol trading: best={vt['best_strategy']}  Sharpe={vt['best_sharpe']:.2f}")
    print(f"  Realized var: AR1={rv['ar1_coefficient']:.3f}  "
          f"half_life={rv['half_life']:.1f}  jumps={rv['jump_frequency']*100:.1f}%")
    print(f"  VIX term: contango={tf['contango_pct']:.1f}%  "
          f"slope={tf['avg_slope']:.3f}  Sharpe={tf['strategy_sharpe']:.2f}")
    print(f"  VS arb: opportunities={arb['n_arb_opportunities']}  "
          f"Sharpe={arb['arb_sharpe']:.2f}")
    print(f"  -> Volatility trading trades volatility directly")
    print(f"    rather than direction. Implied vol modeling captures")
    print(f"    the volatility surface and skew. The volatility risk")
    print(f"    premium is the gap between implied and realized vol.")
    print(f"    Variance swaps price model-free variance. Volatility")
    print(f"    trading strategies harvest the VRP. Realized variance")
    print(f"    modeling separates continuous and jump components.")
    print(f"    VIX futures term structure reveals contango and roll")
    print(f"    yields. Variance swap arbitrage exploits mispricings.")

    print("\n" + "=" * 78)
    print("  VOLATILITY TRADING & VARIANCE SWAP: implied vol")
    print("  modeling, volatility risk premium, variance swap")
    print("  pricing, trading strategies, realized variance, VIX")
    print("  futures, variance swap arbitrage. Trading volatility.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
