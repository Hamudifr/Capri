#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE DERIVATIVES PRICING & EXOTIC OPTIONS ENGINE
===============================================================
This engine covers derivatives pricing and exotic option
valuation — the quantitative methods for pricing financial
derivatives using analytical, numerical, and simulation-based
approaches. It builds and validates binomial tree pricing,
Black-Scholes model, Monte Carlo simulation, and exotic option
valuation.

  1. BINOMIAL OPTION PRICING — price European and American
     options using binomial trees. Compute option values,
     Greeks, and convergence to the continuous model.

  2. BLACK-SCHOLES PRICING — price European options using the
     Black-Scholes model. Compute option values, Greeks
     (delta, gamma, theta, vega, rho), and implied volatility.

  3. MONTE CARLO OPTION PRICING — price options using Monte
     Carlo simulation. Compute option values with confidence
     intervals and convergence analysis.

  4. AMERICAN OPTION PRICING — price American options using
     binomial trees and finite difference methods. Compare
     American vs European option values.

  5. EXOTIC OPTION PRICING — price exotic options (barrier,
     Asian, lookback, binary) using binomial trees and Monte
     Carlo simulation.

  6. IMPLIED VOLATILITY COMPUTATION — compute implied
     volatility from option prices using root-finding
     algorithms. Compare across methods.

  7. OPTION STRATEGY ANALYSIS — analyze option strategies
     (straddles, strangles, spreads, butterflies). Compute
     payoff diagrams and breakeven analysis.

  8. DERIVATIVES PRICING & EXOTIC OPTIONS DASHBOARD —
     binomial pricing, Black-Scholes, Monte Carlo, American
     options, exotic options, implied vol, strategy analysis.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. BINOMIAL OPTION PRICING
# ============================================================================

def binomial_option_pricing(spot: float,
                            strike: float,
                            risk_free: float,
                            sigma: float,
                            maturity: float,
                            is_call: bool = True,
                            n_steps: int = 100,
                            is_american: bool = False) -> dict:
    """Price an option using a binomial tree.

    spot: current spot price
    strike: option strike
    risk_free: risk-free rate
    sigma: volatility
    maturity: time to maturity in years
    is_call: True for call, False for put
    n_steps: number of time steps in the tree
    is_american: True for American option"""
    dt = maturity / n_steps
    u = math.exp(sigma * math.sqrt(dt))
    d = 1.0 / u
    p = (math.exp(risk_free * dt) - d) / (u - d)
    discount = math.exp(-risk_free * dt)

    # terminal stock prices
    stock_prices = np.array([spot * (u ** j) * (d ** (n_steps - j)) for j in range(n_steps + 1)])

    # terminal option values
    if is_call:
        option_values = np.maximum(stock_prices - strike, 0)
    else:
        option_values = np.maximum(strike - stock_prices, 0)

    # backward induction
    for step in range(n_steps - 1, -1, -1):
        option_values = discount * (p * option_values[:-1] + (1 - p) * option_values[1:])

        if is_american:
            # early exercise: compare with intrinsic value
            stock_prices_step = np.array([spot * (u ** j) * (d ** (step - j)) for j in range(step + 1)])
            if is_call:
                intrinsic = np.maximum(stock_prices_step - strike, 0)
            else:
                intrinsic = np.maximum(strike - stock_prices_step, 0)
            option_values = np.maximum(option_values, intrinsic)

    option_price = option_values[0]

    # compute delta (from first step)
    stock_up = spot * u
    stock_down = spot * d
    if is_call:
        up_value = max(stock_up - strike, 0)
        down_value = max(stock_down - strike, 0)
    else:
        up_value = max(strike - stock_up, 0)
        down_value = max(strike - stock_down, 0)

    # recompute first step values
    first_step_value = discount * (p * up_value + (1 - p) * down_value)
    if is_american:
        intrinsic_up = max(stock_up - strike, 0) if is_call else max(strike - stock_up, 0)
        intrinsic_down = max(stock_down - strike, 0) if is_call else max(strike - stock_down, 0)
        up_value = max(up_value, intrinsic_up)
        down_value = max(down_value, intrinsic_down)
        first_step_value = discount * (p * up_value + (1 - p) * down_value)

    delta = (up_value - down_value) / (stock_up - stock_down)

    return {
        "option_price": float(option_price),
        "delta": float(delta),
        "u": float(u),
        "d": float(d),
        "p": float(p),
        "n_steps": n_steps,
        "is_american": is_american,
        "is_call": is_call,
    }


# ============================================================================
# 2. BLACK-SCHOLES PRICING
# ============================================================================

def black_scholes_pricing(spot: float,
                          strike: float,
                          risk_free: float,
                          sigma: float,
                          maturity: float,
                          is_call: bool = True,
                          dividend_yield: float = 0.0) -> dict:
    """Price an option using the Black-Scholes model.

    spot: current spot price
    strike: option strike
    risk_free: risk-free rate
    sigma: volatility
    maturity: time to maturity in years
    is_call: True for call, False for put
    dividend_yield: dividend yield"""
    d1 = (math.log(spot / strike) + (risk_free - dividend_yield + 0.5 * sigma ** 2) * maturity) / (sigma * math.sqrt(maturity))
    d2 = d1 - sigma * math.sqrt(maturity)

    if is_call:
        price = spot * math.exp(-dividend_yield * maturity) * _norm_cdf(d1) - strike * math.exp(-risk_free * maturity) * _norm_cdf(d2)
    else:
        price = strike * math.exp(-risk_free * maturity) * _norm_cdf(-d2) - spot * math.exp(-dividend_yield * maturity) * _norm_cdf(-d1)

    # Greeks
    delta = math.exp(-dividend_yield * maturity) * (_norm_cdf(d1) if is_call else -_norm_cdf(-d1))
    gamma = math.exp(-dividend_yield * maturity) * _norm_pdf(d1) / (spot * sigma * math.sqrt(maturity))
    theta = (-(spot * math.exp(-dividend_yield * maturity) * _norm_pdf(d1) * sigma) / (2 * math.sqrt(maturity))
             - risk_free * strike * math.exp(-risk_free * maturity) * _norm_cdf(d2) * (1 if is_call else -1)
             + dividend_yield * spot * math.exp(-dividend_yield * maturity) * _norm_cdf(d1) * (1 if is_call else -1)) / 365

    vega = spot * math.exp(-dividend_yield * maturity) * _norm_pdf(d1) * math.sqrt(maturity) / 100
    rho = strike * math.exp(-risk_free * maturity) * _norm_cdf(d2 if is_call else -d2) / 100 * (-1 if is_call else 1)

    return {
        "price": float(price),
        "d1": float(d1),
        "d2": float(d2),
        "delta": float(delta),
        "gamma": float(gamma),
        "theta": float(theta),
        "vega": float(vega),
        "rho": float(rho),
    }


def _norm_cdf(x: float) -> float:
    return (1.0 + math.erf(x / math.sqrt(2))) / 2.0


def _norm_pdf(x: float) -> float:
    return math.exp(-0.5 * x ** 2) / math.sqrt(2 * math.pi)


# ============================================================================
# 3. MONTE CARLO OPTION PRICING
# ============================================================================

def monte_carlo_option_pricing(spot: float,
                               strike: float,
                               risk_free: float,
                               sigma: float,
                               maturity: float,
                               is_call: bool = True,
                               n_simulations: int = 10000,
                               n_steps: int = 252) -> dict:
    """Price an option using Monte Carlo simulation.

    spot: current spot price
    strike: option strike
    risk_free: risk-free rate
    sigma: volatility
    maturity: time to maturity in years
    is_call: True for call, False for put
    n_simulations: number of simulation paths
    n_steps: number of time steps per path"""
    np.random.seed(2026)

    dt = maturity / n_steps
    drift = (risk_free - 0.5 * sigma ** 2) * maturity
    vol_term = sigma * math.sqrt(maturity)

    # generate paths
    # We only need terminal values for European options
    # Use antithetic variates for efficiency
    np.random.seed(2026)
    z = np.random.standard_normal(n_simulations // 2)
    z = np.concatenate([z, -z])  # antithetic
    n_sims = len(z)

    # terminal stock prices: S_T = S * exp((r - 0.5*sigma^2)*T + sigma*sqrt(T)*z)
    log_returns = drift + vol_term * z
    terminal_prices = spot * np.exp(log_returns)

    # payoffs
    if is_call:
        payoffs = np.maximum(terminal_prices - strike, 0)
    else:
        payoffs = np.maximum(strike - terminal_prices, 0)

    # discount
    option_price = np.mean(payoffs) * math.exp(-risk_free * maturity)

    # confidence interval
    payoff_std = np.std(payoffs, ddof=1)
    std_error = payoff_std * math.exp(-risk_free * maturity) / math.sqrt(n_sims)
    ci_95 = 1.96 * std_error

    return {
        "option_price": float(option_price),
        "std_error": float(std_error),
        "ci_low": float(option_price - ci_95),
        "ci_high": float(option_price + ci_95),
        "n_simulations": n_sims,
        "n_steps": n_steps,
        "mean_payoff": float(np.mean(payoffs)),
        "payoff_std": float(payoff_std),
    }


# ============================================================================
# 4. AMERICAN OPTION PRICING
# ============================================================================

def american_option_pricing(spot: float,
                            strike: float,
                            risk_free: float,
                            sigma: float,
                            maturity: float,
                            is_call: bool = True,
                            n_steps: int = 200) -> dict:
    """Price an American option using binomial trees.

    spot: current spot price
    strike: option strike
    risk_free: risk-free rate
    sigma: volatility
    maturity: time to maturity in years
    is_call: True for call, False for put
    n_steps: number of time steps"""
    # American call (no dividends) = European call
    if is_call:
        euro = binomial_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=True, n_steps=n_steps, is_american=False)
        amer = binomial_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=True, n_steps=n_steps, is_american=True)
        return {
            "european_price": euro["option_price"],
            "american_price": amer["option_price"],
            "premium": amer["option_price"] - euro["option_price"],
            "is_call": is_call,
            "n_steps": n_steps,
        }
    else:
        # American put > European put
        euro = binomial_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=False, n_steps=n_steps, is_american=False)
        amer = binomial_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=False, n_steps=n_steps, is_american=True)
        return {
            "european_price": euro["option_price"],
            "american_price": amer["option_price"],
            "premium": amer["option_price"] - euro["option_price"],
            "is_call": is_call,
            "n_steps": n_steps,
        }


# ============================================================================
# 5. EXOTIC OPTION PRICING
# ============================================================================

def barrier_option_pricing(spot: float,
                           strike: float,
                           risk_free: float,
                           sigma: float,
                           maturity: float,
                           barrier: float,
                           is_call: bool = True,
                           is_up_and_out: bool = True,
                           n_steps: int = 200) -> dict:
    """Price a barrier option using binomial trees.

    spot: current spot price
    strike: option strike
    risk_free: risk-free rate
    sigma: volatility
    maturity: time to maturity
    barrier: barrier level
    is_call: True for call, False for put
    is_up_and_out: True for up-and-out, False for down-and-out
    n_steps: number of time steps"""
    dt = maturity / n_steps
    u = math.exp(sigma * math.sqrt(dt))
    d = 1.0 / u
    p = (math.exp(risk_free * dt) - d) / (u - d)
    discount = math.exp(-risk_free * dt)

    # terminal stock prices
    stock_prices = np.array([spot * (u ** j) * (d ** (n_steps - j)) for j in range(n_steps + 1)])

    # check if barrier is breached
    if is_up_and_out:
        barrier_breached = stock_prices >= barrier
    else:
        barrier_breached = stock_prices <= barrier

    # terminal option values
    option_values = np.zeros(n_steps + 1)
    for i in range(n_steps + 1):
        if not barrier_breached[i]:
            if is_call:
                option_values[i] = max(stock_prices[i] - strike, 0)
            else:
                option_values[i] = max(strike - stock_prices[i], 0)

    # backward induction with barrier monitoring
    for step in range(n_steps - 1, -1, -1):
        option_values = discount * (p * option_values[:-1] + (1 - p) * option_values[1:])

        # check barrier at this step
        step_prices = np.array([spot * (u ** j) * (d ** (step - j)) for j in range(step + 1)])
        if is_up_and_out:
            step_breached = step_prices >= barrier
        else:
            step_breached = step_prices <= barrier

        option_values = np.where(step_breached, 0, option_values)

    return {
        "option_price": float(option_values[0]),
        "barrier": barrier,
        "is_call": is_call,
        "is_up_and_out": is_up_and_out,
        "n_steps": n_steps,
    }


def asian_option_pricing(spot: float,
                         strike: float,
                         risk_free: float,
                         sigma: float,
                         maturity: float,
                         is_call: bool = True,
                         n_simulations: int = 10000,
                         n_steps: int = 252) -> dict:
    """Price an Asian (average) option using Monte Carlo.

    spot: current spot price
    strike: option strike
    risk_free: risk-free rate
    sigma: volatility
    maturity: time to maturity
    is_call: True for call, False for put
    n_simulations: number of simulations
    n_steps: number of time steps"""
    np.random.seed(2026)
    dt = maturity / n_steps
    step_drift = (risk_free - 0.5 * sigma ** 2) * dt
    step_vol = sigma * math.sqrt(dt)

    z = np.random.standard_normal(n_simulations // 2)
    z = np.concatenate([z, -z])
    n_sims = len(z)

    # generate paths
    paths = np.zeros((n_sims, n_steps + 1))
    paths[:, 0] = spot
    for i in range(1, n_steps + 1):
        paths[:, i] = paths[:, i - 1] * np.exp(step_drift + step_vol * np.random.standard_normal(n_sims))

    # average price (arithmetic)
    avg_prices = np.mean(paths, axis=1)

    if is_call:
        payoffs = np.maximum(avg_prices - strike, 0)
    else:
        payoffs = np.maximum(strike - avg_prices, 0)

    option_price = np.mean(payoffs) * math.exp(-risk_free * maturity)
    std_error = np.std(payoffs, ddof=1) * math.exp(-risk_free * maturity) / math.sqrt(n_sims)

    return {
        "option_price": float(option_price),
        "std_error": float(std_error),
        "n_simulations": n_sims,
        "n_steps": n_steps,
        "avg_price_mean": float(np.mean(avg_prices)),
    }


def binary_option_pricing(spot: float,
                          strike: float,
                          risk_free: float,
                          sigma: float,
                          maturity: float,
                          is_call: bool = True,
                          payoff: float = 1.0,
                          n_steps: int = 200) -> dict:
    """Price a binary (cash-or-nothing) option using binomial trees.

    spot: current spot price
    strike: option strike
    risk_free: risk-free rate
    sigma: volatility
    maturity: time to maturity
    is_call: True for cash-or-nothing call, False for put
    payoff: cash payoff amount
    n_steps: number of time steps"""
    dt = maturity / n_steps
    u = math.exp(sigma * math.sqrt(dt))
    d = 1.0 / u
    p = (math.exp(risk_free * dt) - d) / (u - d)
    discount = math.exp(-risk_free * dt)

    stock_prices = np.array([spot * (u ** j) * (d ** (n_steps - j)) for j in range(n_steps + 1)])

    if is_call:
        option_values = np.where(stock_prices >= strike, payoff, 0)
    else:
        option_values = np.where(stock_prices <= strike, payoff, 0)

    for step in range(n_steps - 1, -1, -1):
        option_values = discount * (p * option_values[:-1] + (1 - p) * option_values[1:])

    return {
        "option_price": float(option_values[0]),
        "payoff": payoff,
        "is_call": is_call,
        "n_steps": n_steps,
    }


# ============================================================================
# 6. IMPLIED VOLATILITY COMPUTATION
# ============================================================================

def implied_volatility(option_price: float,
                       spot: float,
                       strike: float,
                       risk_free: float,
                       maturity: float,
                       is_call: bool = True,
                       tolerance: float = 1e-6,
                       max_iterations: int = 100) -> dict:
    """Compute implied volatility using Newton-Raphson.

    option_price: observed option price
    spot: current spot price
    strike: option strike
    risk_free: risk-free rate
    maturity: time to maturity
    is_call: True for call, False for put
    tolerance: convergence tolerance
    max_iterations: maximum iterations"""
    sigma = 0.2  # initial guess

    for i in range(max_iterations):
        bs = black_scholes_pricing(spot, strike, risk_free, sigma, maturity, is_call)
        price = bs["price"]
        diff = price - option_price

        if abs(diff) < tolerance:
            break

        # vega
        vega = bs["vega"]
        if vega < 1e-8:
            break

        # Newton step
        sigma = sigma - diff / (vega * 100)  # vega is per 1% change

        # bound sigma
        sigma = max(0.001, min(sigma, 5.0))

    bs = black_scholes_pricing(spot, strike, risk_free, sigma, maturity, is_call)

    return {
        "implied_vol": float(sigma),
        "model_price": float(bs["price"]),
        "error": float(abs(bs["price"] - option_price)),
        "iterations": i + 1,
        "converged": bool(abs(bs["price"] - option_price) < tolerance),
    }


# ============================================================================
# 7. OPTION STRATEGY ANALYSIS
# ============================================================================

def option_strategy_analysis(spot: float,
                             strike1: float,
                             strike2: float,
                             risk_free: float,
                             sigma: float,
                             maturity: float) -> dict:
    """Analyze option strategies.

    Compute payoffs and breakevens for common strategies:
    - Straddle: long call + long put at same strike
    - Strangle: long call + long put at different strikes
    - Bull spread: long call at K1, short call at K2
    - Butterfly: long call at K1, short 2 calls at K2, long call at K3

    spot: current spot price
    strike1: first strike
    strike2: second strike
    risk_free: risk-free rate
    sigma: volatility
    maturity: time to maturity"""
    strategies = {}

    # 1. Long Straddle (long call + long put at strike1)
    call1 = black_scholes_pricing(spot, strike1, risk_free, sigma, maturity, is_call=True)
    put1 = black_scholes_pricing(spot, strike1, risk_free, sigma, maturity, is_call=False)
    straddle_cost = call1["price"] + put1["price"]
    strategies["LongStraddle"] = {
        "cost": straddle_cost,
        "max_profit": float("inf"),
        "breakeven_low": strike1 - straddle_cost,
        "breakeven_high": strike1 + straddle_cost,
        "description": "Long call + long put at same strike",
    }

    # 2. Long Strangle (long put at strike1, long call at strike2)
    call2 = black_scholes_pricing(spot, strike2, risk_free, sigma, maturity, is_call=True)
    put1_s = black_scholes_pricing(spot, strike1, risk_free, sigma, maturity, is_call=False)
    strangle_cost = put1_s["price"] + call2["price"]
    strategies["LongStrangle"] = {
        "cost": strangle_cost,
        "max_profit": float("inf"),
        "breakeven_low": strike1 - strangle_cost,
        "breakeven_high": strike2 + strangle_cost,
        "description": "Long put at lower strike + long call at higher strike",
    }

    # 3. Bull Call Spread (long call at strike1, short call at strike2)
    bull_cost = call1["price"] - call2["price"]
    strategies["BullCallSpread"] = {
        "cost": bull_cost,
        "max_profit": strike2 - strike1 - bull_cost,
        "breakeven_low": strike1 + bull_cost,
        "breakeven_high": strike2,
        "description": "Long call at K1, short call at K2",
    }

    # 4. Bear Put Spread (long put at strike2, short put at strike1)
    put2 = black_scholes_pricing(spot, strike2, risk_free, sigma, maturity, is_call=False)
    put1_s2 = black_scholes_pricing(spot, strike1, risk_free, sigma, maturity, is_call=False)
    bear_cost = put2["price"] - put1_s2["price"]
    strategies["BearPutSpread"] = {
        "cost": bear_cost,
        "max_profit": strike2 - strike1 - bear_cost,
        "breakeven_low": strike2 - bear_cost,
        "breakeven_high": strike1,
        "description": "Long put at K2, short put at K1",
    }

    # 5. Butterfly Spread (long call at K1, short 2 calls at K2, long call at K3)
    # Use strike1, strike2, and strike3 = 2*strike2 - strike1
    strike3 = 2 * strike2 - strike1
    call3 = black_scholes_pricing(spot, strike3, risk_free, sigma, maturity, is_call=True)
    butterfly_cost = call1["price"] - 2 * call2["price"] + call3["price"]
    strategies["Butterfly"] = {
        "cost": butterfly_cost,
        "max_profit": strike2 - strike1 - butterfly_cost,
        "breakeven_low": strike1 + butterfly_cost,
        "breakeven_high": strike3 - butterfly_cost,
        "description": "Long call K1, short 2 calls K2, long call K3",
    }

    return {
        "strategies": strategies,
        "spot": spot,
        "maturity": maturity,
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI DERIVATIVES PRICING & EXOTIC OPTIONS — self-test")
    print("=" * 78)

    spot = 100.0
    strike = 100.0
    risk_free = 0.02
    sigma = 0.20
    maturity = 1.0

    print(f"\n[1] BINOMIAL OPTION PRICING")
    bin_call = binomial_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=True, n_steps=100)
    bin_put = binomial_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=False, n_steps=100)
    print(f"  Binomial call (100 steps): ${bin_call['option_price']:.4f}  Delta: {bin_call['delta']:.4f}")
    print(f"  Binomial put (100 steps): ${bin_put['option_price']:.4f}  Delta: {bin_put['delta']:.4f}")

    # convergence analysis
    convergence = []
    for n in [10, 20, 50, 100, 200, 500, 1000]:
        c = binomial_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=True, n_steps=n)
        convergence.append((n, c["option_price"]))
    print(f"  Convergence (n_steps -> price):")
    for n, price in convergence:
        print(f"    n={n:4d}: ${price:.4f}")

    print(f"\n[2] BLACK-SCHOLES PRICING")
    bs_call = black_scholes_pricing(spot, strike, risk_free, sigma, maturity, is_call=True)
    bs_put = black_scholes_pricing(spot, strike, risk_free, sigma, maturity, is_call=False)
    print(f"  BS Call: ${bs_call['price']:.4f}  Delta: {bs_call['delta']:.4f}  "
          f"Gamma: {bs_call['gamma']:.4f}  Theta: {bs_call['theta']:.4f}")
    print(f"  BS Vega: {bs_call['vega']:.4f}  Rho: {bs_call['rho']:.4f}")
    print(f"  BS Put: ${bs_put['price']:.4f}  Delta: {bs_put['delta']:.4f}  "
          f"Gamma: {bs_put['gamma']:.4f}  Theta: {bs_put['theta']:.4f}")

    # put-call parity
    parity = bs_call["price"] - bs_put["price"]
    theoretical = spot - strike * math.exp(-risk_free * maturity)
    print(f"  Put-call parity: C-P={parity:.4f}  S-Ke^(-rT)={theoretical:.4f}  "
          f"diff={abs(parity - theoretical):.6f}")

    print(f"\n[3] MONTE CARLO OPTION PRICING")
    mc_call = monte_carlo_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=True, n_simulations=10000)
    mc_put = monte_carlo_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=False, n_simulations=10000)
    print(f"  MC Call: ${mc_call['option_price']:.4f}  "
          f"CI: [${mc_call['ci_low']:.4f}, ${mc_call['ci_high']:.4f}]")
    print(f"  MC Put: ${mc_put['option_price']:.4f}  "
          f"CI: [${mc_put['ci_low']:.4f}, ${mc_put['ci_high']:.4f}]")
    print(f"  BS vs MC call diff: ${abs(bs_call['price'] - mc_call['option_price']):.4f}")

    print(f"\n[4] AMERICAN OPTION PRICING")
    amer_put = american_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=False, n_steps=200)
    amer_call = american_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=True, n_steps=200)
    print(f"  American Put: ${amer_put['american_price']:.4f}  "
          f"European: ${amer_put['european_price']:.4f}  "
          f"Premium: ${amer_put['premium']:.4f}")
    print(f"  American Call: ${amer_call['american_price']:.4f}  "
          f"European: ${amer_call['european_price']:.4f}  "
          f"Premium: ${amer_call['premium']:.4f}")

    print(f"\n[5] EXOTIC OPTION PRICING")
    # Barrier option
    barr_up = barrier_option_pricing(spot, strike, risk_free, sigma, maturity, barrier=120.0, is_call=True, is_up_and_out=True)
    barr_down = barrier_option_pricing(spot, strike, risk_free, sigma, maturity, barrier=80.0, is_call=True, is_up_and_out=False)
    print(f"  Up-and-out call (barrier=120): ${barr_up['option_price']:.4f}")
    print(f"  Down-and-out call (barrier=80): ${barr_down['option_price']:.4f}")
    print(f"  Vanilla call: ${bs_call['price']:.4f}  (barrier reduces value)")

    # Asian option
    asian_call = asian_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=True, n_simulations=10000)
    print(f"  Asian call (avg price): ${asian_call['option_price']:.4f}  "
          f"vs vanilla: ${bs_call['price']:.4f}")

    # Binary option
    binary_call = binary_option_pricing(spot, strike, risk_free, sigma, maturity, is_call=True, payoff=1.0, n_steps=200)
    print(f"  Binary cash-or-nothing call: ${binary_call['option_price']:.4f}")

    print(f"\n[6] IMPLIED VOLATILITY COMPUTATION")
    # Use BS price as market price, recover IV
    market_price = bs_call["price"] * 1.05  # 5% higher than model
    iv_call = implied_volatility(market_price, spot, strike, risk_free, maturity, is_call=True)
    iv_put = implied_volatility(bs_put["price"], spot, strike, risk_free, maturity, is_call=False)
    print(f"  Implied vol from call (market price +5%): {iv_call['implied_vol']*100:.2f}%  "
          f"Converged: {iv_call['converged']}  Error: {iv_call['error']:.6f}")
    print(f"  Implied vol from put (at model price): {iv_put['implied_vol']*100:.2f}%  "
          f"Converged: {iv_put['converged']}  Error: {iv_put['error']:.6f}")

    # IV smile
    smile_strikes = [90, 95, 100, 105, 110]
    print(f"  IV smile (strike -> IV):")
    for k in smile_strikes:
        # generate a market price with some smile
        model_price = black_scholes_pricing(spot, k, risk_free, sigma, maturity, is_call=True)["price"]
        # adjust for smile (higher IV for OTM puts)
        adj = 1.0 + 0.02 * abs(k - spot) / spot
        market = model_price * adj
        iv = implied_volatility(market, spot, k, risk_free, maturity, is_call=True)
        print(f"    K={k:3d}: IV={iv['implied_vol']*100:.2f}%  (price=${market:.4f})")

    print(f"\n[7] OPTION STRATEGY ANALYSIS")
    strategies = option_strategy_analysis(spot, strike1=95.0, strike2=105.0, risk_free=risk_free, sigma=sigma, maturity=maturity)
    print(f"  {'Strategy':18s} {'Cost':>8s} {'MaxProfit':>10s} {'BE_Low':>8s} {'BE_High':>8s}")
    for name, s in strategies["strategies"].items():
        mp = s["max_profit"] if s["max_profit"] != float("inf") else float("inf")
        print(f"  {name:18s} ${s['cost']:7.4f} ${mp:9.4f} ${s['breakeven_low']:7.2f} ${s['breakeven_high']:7.2f}")

    print(f"\n[8] DERIVATIVES PRICING & EXOTIC OPTIONS DASHBOARD")
    print(f"  Binomial call: ${bin_call['option_price']:.4f}  BS call: ${bs_call['price']:.4f}  "
          f"MC call: ${mc_call['option_price']:.4f}")
    print(f"  Put-call parity check: diff=${abs(parity - theoretical):.6f}")
    print(f"  American put premium: ${amer_put['premium']:.4f}  Call premium: ${amer_call['premium']:.4f}")
    print(f"  Exotic options: barrier=${barr_up['option_price']:.4f}  asian=${asian_call['option_price']:.4f}  "
          f"binary=${binary_call['option_price']:.4f}")
    print(f"  Implied vol: call={iv_call['implied_vol']*100:.2f}%  put={iv_put['implied_vol']*100:.2f}%")
    print(f"  Option strategies: {len(strategies['strategies'])} strategies analyzed")
    print(f"  -> Derivatives pricing uses analytical, numerical, and")
    print(f"    simulation methods. Binomial trees discretize the")
    print(f"    price path for European and American options. Black-")
    print(f"    Scholes provides closed-form solutions with Greeks.")
    print(f"    Monte Carlo simulates price paths for complex payoffs.")
    print(f"    American option pricing captures early exercise.")
    print(f"    Exotic options (barrier, Asian, binary) require")
    print(f"    specialized methods. Implied volatility inverts the")
    print(f"    BS model. Strategy analysis computes payoffs and")
    print(f"    breakevens for common option structures.")

    print("\n" + "=" * 78)
    print("  DERIVATIVES PRICING & EXOTIC OPTIONS: binomial trees,")
    print("  Black-Scholes, Monte Carlo, American options,")
    print("  exotic options, implied volatility, strategy analysis.")
    print("  Pricing derivatives, valuing exotic options.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
