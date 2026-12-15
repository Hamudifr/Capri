#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE FX TRADING & CURRENCY HEDGING ENGINE
=========================================================
This engine covers foreign exchange trading and currency hedging
— the quantitative methods for pricing, trading, and hedging
currency exposures. It builds and validates FX forward pricing,
carry trade analysis, currency hedging strategies, and FX
volatility modeling.

  1. FX FORWARD PRICING — price FX forwards using covered
     interest rate parity. Compute forward rates, forward
     points, and the interest rate differential.

  2. CARRY TRADE ANALYSIS — analyze carry trades. Compute
     carry returns, carry volatility, and the risk-adjusted
     carry trade Sharpe ratio. Test carry strategies across
     currency pairs.

  3. CURRENCY HEDGING STRATEGY — design and test currency
     hedging strategies. Compare hedged vs unhedged returns,
     hedge ratios, and hedging costs.

  4. FX VOLATILITY MODELING — model FX volatility. Compute
     realized and implied FX volatility, the FX volatility
     term structure, and volatility dynamics.

  5. FX TRIANGLE ARBITRAGE — detect and analyze FX triangle
     arbitrage opportunities. Compute cross rates, arbitrage
     signals, and arbitrage returns.

  6. CURRENCY CORRELATION & DIVERSIFICATION — analyze
     currency correlations. Compute correlation matrices,
     diversification benefits, and currency portfolio
     construction.

  7. FX OPTION PRICING — price FX options using Garman-
     Kohlhagen (Black-Scholes for FX). Compute FX option
     values, Greeks, and the FX volatility smile.

  8. FX TRADING & CURRENCY HEDGING DASHBOARD — FX forward
     pricing, carry trades, hedging, FX volatility, triangle
     arbitrage, currency correlations, FX options.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. FX FORWARD PRICING
# ============================================================================

def fx_forward_pricing(spot_rate: float,
                      domestic_rate: float,
                      foreign_rate: float,
                      time_to_maturity: float) -> dict:
    """Price an FX forward using covered interest rate parity.

    F = S * (1 + r_domestic * T) / (1 + r_foreign * T)
    or continuous: F = S * exp((r_dom - r_for) * T)

    spot_rate: current spot exchange rate (domestic per foreign)
    domestic_rate: domestic interest rate
    foreign_rate: foreign interest rate
    time_to_maturity: time to maturity in years"""
    # discrete compounding
    forward_discrete = spot_rate * (1 + domestic_rate * time_to_maturity) / (1 + foreign_rate * time_to_maturity)

    # continuous compounding
    forward_continuous = spot_rate * math.exp((domestic_rate - foreign_rate) * time_to_maturity)

    # forward points
    forward_points = forward_continuous - spot_rate

    # forward points as percentage
    forward_points_pct = forward_points / spot_rate

    # interest rate differential
    ir_diff = domestic_rate - foreign_rate

    # annualized forward premium/discount
    annualized_premium = (forward_continuous / spot_rate - 1) / time_to_maturity

    # parity check: forward should equal spot adjusted for rates
    parity_error = abs(forward_discrete - forward_continuous) / spot_rate

    return {
        "forward_rate": float(forward_continuous),
        "forward_discrete": float(forward_discrete),
        "forward_points": float(forward_points),
        "forward_points_pct": float(forward_points_pct),
        "ir_differential": float(ir_diff),
        "annualized_premium": float(annualized_premium),
        "parity_error": float(parity_error),
        "is_forward_premium": bool(forward_continuous > spot_rate),
    }


# ============================================================================
# 2. CARRY TRADE ANALYSIS
# ============================================================================

def carry_trade_analysis(fx_rates: dict,
                         domestic_rates: dict,
                         foreign_rates: dict,
                         n_periods: int) -> dict:
    """Analyze carry trade strategies.

    fx_rates: dict of pair_name -> (n_periods,) exchange rates
    domestic_rates: dict of pair_name -> (n_periods,) domestic rates
    foreign_rates: dict of pair_name -> (n_periods,) foreign rates
    n_periods: number of periods"""
    pair_names = list(fx_rates.keys())
    results = {}

    for pair in pair_names:
        rates = np.asarray(fx_rates[pair], dtype=float)
        dr = np.asarray(domestic_rates[pair], dtype=float)
        fr = np.asarray(foreign_rates[pair], dtype=float)

        # carry: interest rate differential
        carry = dr - fr

        # carry trade returns: hold foreign currency, earn foreign rate
        # return = FX return + foreign interest
        fx_returns = np.diff(rates) / rates[:-1]
        fx_returns = np.concatenate([[0], fx_returns])

        # carry trade return: foreign rate + FX change
        # (simplified: earn foreign rate on the position)
        carry_returns = fr + fx_returns

        # carry trade Sharpe
        sharpe = carry_returns[1:].mean() / carry_returns[1:].std(ddof=1) * math.sqrt(252) if carry_returns[1:].std(ddof=1) > 0 else 0

        # carry trade volatility
        carry_vol = carry_returns[1:].std(ddof=1) * math.sqrt(252)

        # carry return
        carry_return = np.prod(1 + carry_returns) - 1

        # max drawdown
        equity = np.cumprod(1 + carry_returns)
        max_dd = (equity - np.maximum.accumulate(equity)).min()

        # carry-to-volatility ratio (mean carry over annualized vol)
        carry_to_vol = float(np.mean(carry) / carry_vol) if carry_vol > 0 else 0.0

        # risk-adjusted carry
        # sharpe of pure carry (no FX exposure)
        pure_carry_sharpe = carry.mean() / carry.std(ddof=1) * math.sqrt(252) if carry.std(ddof=1) > 0 else 0

        results[pair] = {
            "carry_mean": float(np.mean(carry)),
            "carry_return": float(carry_return),
            "carry_sharpe": float(sharpe),
            "carry_vol": float(carry_vol),
            "max_drawdown": float(max_dd),
            "carry_to_vol": float(carry_to_vol),
            "pure_carry_sharpe": float(pure_carry_sharpe),
            "avg_fx_return": float(np.mean(fx_returns)),
        }

    best = max(results.items(), key=lambda x: x[1]["carry_sharpe"])

    return {
        "results": results,
        "best_pair": best[0],
        "best_sharpe": best[1]["carry_sharpe"],
        "n_pairs": len(results),
    }


# ============================================================================
# 3. CURRENCY HEDGING STRATEGY
# ============================================================================

def currency_hedging_strategy(foreign_returns: np.ndarray,
                              fx_returns: np.ndarray,
                              hedge_ratios: list = None,
                              hedge_cost: float = 0.0002) -> dict:
    """Design and test currency hedging strategies.

    foreign_returns: (n_periods,) foreign asset returns (unhedged)
    fx_returns: (n_periods,) FX returns (domestic per foreign)
    hedge_ratios: list of hedge ratios to test
    hedge_cost: transaction cost per period"""
    foreign_returns = np.asarray(foreign_returns, dtype=float)
    fx_returns = np.asarray(fx_returns, dtype=float)
    n_periods = len(foreign_returns)

    if hedge_ratios is None:
        hedge_ratios = [0.0, 0.25, 0.5, 0.75, 1.0]

    results = {}

    for hr in hedge_ratios:
        # hedged return: foreign return - hedge_ratio * FX return - cost
        hedged_returns = foreign_returns - hr * fx_returns - hedge_cost

        # performance metrics
        sharpe = hedged_returns[1:].mean() / hedged_returns[1:].std(ddof=1) * math.sqrt(252) if hedged_returns[1:].std(ddof=1) > 0 else 0
        total_return = np.prod(1 + hedged_returns) - 1

        equity = np.cumprod(1 + hedged_returns)
        max_dd = (equity - np.maximum.accumulate(equity)).min()

        # volatility reduction
        unhedged_vol = foreign_returns[1:].std(ddof=1) * math.sqrt(252)
        hedged_vol = hedged_returns[1:].std(ddof=1) * math.sqrt(252)
        vol_reduction = (unhedged_vol - hedged_vol) / unhedged_vol if unhedged_vol > 0 else 0

        results[f"H{hr:.2f}"] = {
            "hedge_ratio": hr,
            "sharpe": float(sharpe),
            "total_return": float(total_return),
            "max_drawdown": float(max_dd),
            "volatility": float(hedged_vol),
            "vol_reduction": float(vol_reduction),
        }

    # optimal hedge ratio (minimum variance)
    # hr_opt = -cov(foreign, fx) / var(fx)
    n_cov = min(len(foreign_returns[1:]), len(fx_returns[1:]))
    if n_cov > 1 and np.var(fx_returns[1:n_cov + 1]) > 0:
        cov = np.cov(foreign_returns[1:n_cov + 1], fx_returns[1:n_cov + 1])[0, 1]
        hr_opt = -cov / np.var(fx_returns[1:n_cov + 1])
        hr_opt = max(0, min(1, hr_opt))
    else:
        hr_opt = 0

    unhedged_sharpe = foreign_returns[1:].mean() / foreign_returns[1:].std(ddof=1) * math.sqrt(252) if foreign_returns[1:].std(ddof=1) > 0 else 0

    return {
        "results": results,
        "optimal_hedge_ratio": float(hr_opt),
        "unhedged_sharpe": float(unhedged_sharpe),
        "n_strategies": len(results),
    }


# ============================================================================
# 4. FX VOLATILITY MODELING
# ============================================================================

def fx_volatility_modeling(fx_rates: np.ndarray,
                           implied_vols: np.ndarray = None,
                           window: int = 20) -> dict:
    """Model FX volatility.

    fx_rates: (n_periods,) FX exchange rate path
    implied_vols: (n_periods,) implied FX vol (optional)
    window: rolling window for realized vol"""
    fx_rates = np.asarray(fx_rates, dtype=float)
    n_periods = len(fx_rates)

    fx_returns = np.diff(np.log(fx_rates))
    fx_returns = np.concatenate([[0], fx_returns])

    # realized volatility (rolling)
    realized_vol = np.zeros(n_periods)
    for t in range(window, n_periods):
        realized_vol[t] = np.std(fx_returns[t - window:t], ddof=1) * math.sqrt(252)

    # volatility of volatility
    vol_of_vol = np.std(np.diff(realized_vol), ddof=1) * math.sqrt(252) if len(realized_vol) > 2 else 0

    # implied vs realized (vol risk premium)
    if implied_vols is not None:
        implied_vols = np.asarray(implied_vols, dtype=float)
        vrp = implied_vols - realized_vol
        vrp_mean = np.mean(vrp[window:])
        vrp_t_stat = vrp_mean / (np.std(vrp[window:], ddof=1) / math.sqrt(len(vrp[window:]))) if np.std(vrp[window:], ddof=1) > 0 else 0
    else:
        # simulate implied vols
        np.random.seed(2026)
        implied_vols = realized_vol + np.random.normal(0.005, 0.002, n_periods)
        vrp = implied_vols - realized_vol
        vrp_mean = np.mean(vrp[window:])
        vrp_t_stat = vrp_mean / (np.std(vrp[window:], ddof=1) / math.sqrt(len(vrp[window:]))) if np.std(vrp[window:], ddof=1) > 0 else 0

    # FX volatility term structure (simulate)
    term_structure = np.zeros((n_periods, 5))
    for t in range(n_periods):
        for i in range(5):
            T = (i + 1) / 12.0  # 1-month to 5-month
            term_structure[t, i] = realized_vol[t] * math.exp(-0.1 * i) + np.random.normal(0, 0.002)

    # FX vol autocorrelation (consecutive realized vols, equal length)
    if len(realized_vol[window:]) > 2 and np.std(realized_vol[window:-1]) > 0:
        vol_autocorr = np.corrcoef(realized_vol[window:-1], realized_vol[window + 1:])[0, 1]
    else:
        vol_autocorr = 0

    return {
        "fx_returns": fx_returns,
        "realized_vol": realized_vol,
        "implied_vols": implied_vols,
        "vol_of_vol": float(vol_of_vol),
        "vrp": vrp,
        "vrp_mean": float(vrp_mean),
        "vrp_t_stat": float(vrp_t_stat),
        "term_structure": term_structure,
        "vol_autocorr": float(vol_autocorr),
        "avg_realized_vol": float(np.mean(realized_vol[window:])) if n_periods > window else 0,
    }


# ============================================================================
# 5. FX TRIANGLE ARBITRAGE
# ============================================================================

def fx_triangle_arbitrage(rates: dict,
                          pair_ab: str,
                          pair_bc: str,
                          pair_ac: str,
                          n_periods: int) -> dict:
    """Detect and analyze FX triangle arbitrage.

    rates: dict of pair_name -> (n_periods,) exchange rates
    pair_ab: exchange rate A/B
    pair_bc: exchange rate B/C
    pair_ac: exchange rate A/C
    n_periods: number of periods"""
    ra = np.asarray(rates[pair_ab], dtype=float)
    rb = np.asarray(rates[pair_bc], dtype=float)
    rc = np.asarray(rates[pair_ac], dtype=float)

    # cross rate: A/B * B/C = A/C
    cross_rate = ra * rb

    # arbitrage: if cross_rate != actual A/C rate
    arb_spread = rc - cross_rate

    # arbitrage signal: buy where cheap, sell where expensive
    # if cross_rate < rc, buy cross (A/B * B/C), sell A/C
    arb_signal = np.sign(-arb_spread)

    # arbitrage return (simplified)
    arb_returns = arb_signal * (arb_spread / cross_rate)

    # filter: only trade when spread is significant
    threshold = 0.0001  # 1 bp
    arb_valid = np.abs(arb_spread) > threshold

    arb_returns = np.where(arb_valid, arb_returns, 0)

    # statistics
    n_arb = int(np.sum(arb_valid))
    arb_pct = n_arb / n_periods * 100
    avg_spread = np.mean(np.abs(arb_spread[arb_valid])) if n_arb > 0 else 0
    avg_return = np.mean(arb_returns[arb_valid]) if n_arb > 0 else 0

    # total arbitrage return
    total_return = np.sum(arb_returns)

    # sharpe
    if np.std(arb_returns[1:]) > 0:
        sharpe = arb_returns[1:].mean() / arb_returns[1:].std(ddof=1) * math.sqrt(252)
    else:
        sharpe = 0

    # largest arbitrage opportunity
    max_arb = np.max(np.abs(arb_spread))

    return {
        "cross_rate": cross_rate,
        "arb_spread": arb_spread,
        "arb_signal": arb_signal,
        "arb_returns": arb_returns,
        "n_arb_opportunities": n_arb,
        "arb_pct": float(arb_pct),
        "avg_spread": float(avg_spread),
        "avg_return": float(avg_return),
        "total_return": float(total_return),
        "sharpe": float(sharpe),
        "max_arb": float(max_arb),
    }


# ============================================================================
# 6. CURRENCY CORRELATION & DIVERSIFICATION
# ============================================================================

def currency_correlation_diversification(currency_returns: dict) -> dict:
    """Analyze currency correlations and diversification.

    currency_returns: dict of currency_name -> (n_periods,) returns"""
    currency_names = list(currency_returns.keys())
    n_currencies = len(currency_names)
    n_periods = len(currency_returns[currency_names[0]])

    # build return matrix
    ret_matrix = np.column_stack([np.asarray(currency_returns[name], dtype=float) for name in currency_names])

    # correlation matrix
    corr_matrix = np.corrcoef(ret_matrix, rowvar=False)

    # average pairwise correlation
    off_diag = corr_matrix[np.triu_indices(n_currencies, 1)]
    avg_corr = np.mean(off_diag)

    # effective number of currencies
    if avg_corr > 0 and avg_corr < 1:
        effective_n = 1 / (1 + avg_corr)
    else:
        effective_n = n_currencies

    # equal-weight portfolio
    eq_weights = np.ones(n_currencies) / n_currencies
    port_returns = np.mean(ret_matrix, axis=1)

    port_sharpe = port_returns[1:].mean() / port_returns[1:].std(ddof=1) * math.sqrt(252) if port_returns[1:].std(ddof=1) > 0 else 0

    # average individual Sharpe
    individual_sharpes = {}
    for i, name in enumerate(currency_names):
        rets = ret_matrix[:, i]
        sharpe = rets[1:].mean() / rets[1:].std(ddof=1) * math.sqrt(252) if rets[1:].std(ddof=1) > 0 else 0
        individual_sharpes[name] = float(sharpe)

    avg_individual_sharpe = np.mean(list(individual_sharpes.values()))

    # diversification ratio
    div_ratio = port_sharpe / avg_individual_sharpe if avg_individual_sharpe > 0 else 0

    # portfolio volatility reduction
    avg_vol = np.mean([ret_matrix[:, i].std(ddof=1) for i in range(n_currencies)]) * math.sqrt(252)
    port_vol = port_returns[1:].std(ddof=1) * math.sqrt(252)
    vol_reduction = (avg_vol - port_vol) / avg_vol if avg_vol > 0 else 0

    return {
        "corr_matrix": corr_matrix,
        "currency_names": currency_names,
        "avg_pairwise_corr": float(avg_corr),
        "effective_n_currencies": float(effective_n),
        "port_sharpe": float(port_sharpe),
        "individual_sharpes": individual_sharpes,
        "avg_individual_sharpe": float(avg_individual_sharpe),
        "diversification_ratio": float(div_ratio),
        "port_vol": float(port_vol),
        "avg_vol": float(avg_vol),
        "vol_reduction": float(vol_reduction),
        "port_return": float(np.prod(1 + port_returns) - 1),
    }


# ============================================================================
# 7. FX OPTION PRICING
# ============================================================================

def fx_option_pricing(spot: float,
                      strike: float,
                      domestic_rate: float,
                      foreign_rate: float,
                      sigma: float,
                      maturity: float,
                      is_call: bool = True) -> dict:
    """Price an FX option using Garman-Kohlhagen model.

    This is Black-Scholes adapted for FX with two interest rates.

    spot: current spot FX rate
    strike: option strike
    domestic_rate: domestic interest rate
    foreign_rate: foreign interest rate
    sigma: FX volatility
    maturity: time to maturity
    is_call: True for call, False for put"""
    # Garman-Kohlhagen: replace domestic rate with (r_dom - r_foreign)
    # and add foreign rate as dividend yield
    r_diff = domestic_rate - foreign_rate

    d1 = (math.log(spot / strike) + (r_diff + 0.5 * sigma ** 2) * maturity) / (sigma * math.sqrt(maturity))
    d2 = d1 - sigma * math.sqrt(maturity)

    if is_call:
        price = spot * math.exp(-foreign_rate * maturity) * _norm_cdf(d1) - strike * math.exp(-domestic_rate * maturity) * _norm_cdf(d2)
    else:
        price = strike * math.exp(-domestic_rate * maturity) * _norm_cdf(-d2) - spot * math.exp(-foreign_rate * maturity) * _norm_cdf(-d1)

    # Greeks
    delta = math.exp(-foreign_rate * maturity) * (_norm_cdf(d1) if is_call else -_norm_cdf(-d1))
    gamma = math.exp(-foreign_rate * maturity) * _norm_pdf(d1) / (spot * sigma * math.sqrt(maturity))
    vega = spot * math.exp(-foreign_rate * maturity) * _norm_pdf(d1) * math.sqrt(maturity) / 100
    rho_domestic = -strike * math.exp(-domestic_rate * maturity) * _norm_cdf(d2 if is_call else -d2) * maturity / 100
    rho_foreign = spot * math.exp(-foreign_rate * maturity) * _norm_cdf(d1 if is_call else -d1) * maturity / 100

    return {
        "price": float(price),
        "d1": float(d1),
        "d2": float(d2),
        "delta": float(delta),
        "gamma": float(gamma),
        "vega": float(vega),
        "rho_domestic": float(rho_domestic),
        "rho_foreign": float(rho_foreign),
    }


def _norm_cdf(x: float) -> float:
    return (1.0 + math.erf(x / math.sqrt(2))) / 2.0


def _norm_pdf(x: float) -> float:
    return math.exp(-0.5 * x ** 2) / math.sqrt(2 * math.pi)


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI FX TRADING & CURRENCY HEDGING — self-test")
    print("=" * 78)

    n_periods = 200

    print(f"\n[1] FX FORWARD PRICING")
    # USD/EUR: spot 1.10, US rate 2%, EUR rate -0.5%
    fx = fx_forward_pricing(spot_rate=1.10, domestic_rate=0.02, foreign_rate=-0.005, time_to_maturity=1.0)
    print(f"  Spot: 1.10  US rate: 2.00%  EUR rate: -0.50%  T: 1.0y")
    print(f"  Forward rate: {fx['forward_rate']:.4f}  "
          f"Forward points: {fx['forward_points']:.4f} ({fx['forward_points_pct']*100:.3f}%)")
    print(f"  IR differential: {fx['ir_differential']*100:.3f}%  "
          f"Forward premium: {fx['annualized_premium']*100:.3f}%")
    print(f"  Parity error: {fx['parity_error']:.6f}  Is premium: {fx['is_forward_premium']}")

    # forward term structure
    print(f"  Forward term structure (6m, 12m, 18m, 24m):")
    for T in [0.5, 1.0, 1.5, 2.0]:
        f = fx_forward_pricing(1.10, 0.02, -0.005, T)
        print(f"    T={T:.1f}y: F={f['forward_rate']:.4f}  points={f['forward_points']:.4f}")

    print(f"\n[2] CARRY TRADE ANALYSIS")
    np.random.seed(2026)
    # generate FX rates and rates for multiple pairs
    fx_rates = {}
    dom_rates = {}
    for_rates = {}

    pairs = ["USD/JPY", "EUR/USD", "GBP/USD", "AUD/USD"]
    for pair in pairs:
        base = np.random.uniform(0.7, 1.5, 1)
        rates = np.zeros(n_periods)
        rates[0] = base[0]
        for t in range(1, n_periods):
            rates[t] = rates[t - 1] * (1 + np.random.normal(0.0001, 0.006))
        fx_rates[pair] = rates

        # rates: higher-yield currency for carry
        if pair == "USD/JPY":
            dom_rates[pair] = np.full(n_periods, 0.001)  # JPY low
            for_rates[pair] = np.full(n_periods, 0.045)  # USD high
        elif pair == "EUR/USD":
            dom_rates[pair] = np.full(n_periods, -0.005)
            for_rates[pair] = np.full(n_periods, 0.02)
        elif pair == "GBP/USD":
            dom_rates[pair] = np.full(n_periods, 0.005)
            for_rates[pair] = np.full(n_periods, 0.02)
        else:
            dom_rates[pair] = np.full(n_periods, -0.01)
            for_rates[pair] = np.full(n_periods, 0.035)

    carry = carry_trade_analysis(fx_rates, dom_rates, for_rates, n_periods)
    print(f"  {'Pair':10s} {'Carry%':>7s} {'Ret%':>7s} {'Sharpe':>7s} {'Vol%':>7s} {'MaxDD%':>7s}")
    for pair, r in carry["results"].items():
        print(f"  {pair:10s} {r['carry_mean']*100:7.3f} {r['carry_return']*100:7.2f} "
              f"{r['carry_sharpe']:7.2f} {r['carry_vol']*100:7.2f} {r['max_drawdown']*100:7.2f}")
    print(f"  Best carry pair: {carry['best_pair']}  Sharpe: {carry['best_sharpe']:.2f}")

    print(f"\n[3] CURRENCY HEDGING STRATEGY")
    # foreign asset returns (e.g., European equities)
    foreign_rets = np.random.normal(0.0005, 0.012, n_periods)
    fx_rets = np.diff(fx_rates["EUR/USD"]) / fx_rates["EUR/USD"][:-1]
    fx_rets = np.concatenate([[0], fx_rets])

    hedging = currency_hedging_strategy(foreign_rets, fx_rets, hedge_cost=0.0001)
    print(f"  {'Hedge':6s} {'Sharpe':>7s} {'Ret%':>7s} {'MaxDD%':>7s} {'Vol%':>7s} {'VolRed%':>8s}")
    for name, r in hedging["results"].items():
        print(f"  {name:6s} {r['sharpe']:7.2f} {r['total_return']*100:7.2f} "
              f"{r['max_drawdown']*100:7.2f} {r['volatility']*100:7.2f} {r['vol_reduction']*100:8.1f}")
    print(f"  Optimal hedge ratio: {hedging['optimal_hedge_ratio']:.2f}  "
          f"Unhedged Sharpe: {hedging['unhedged_sharpe']:.2f}")

    print(f"\n[4] FX VOLATILITY MODELING")
    np.random.seed(2026)
    fx_vol = fx_volatility_modeling(fx_rates["USD/JPY"], window=20)
    print(f"  Avg realized vol: {fx_vol['avg_realized_vol']*100:.2f}%")
    print(f"  Vol of vol: {fx_vol['vol_of_vol']*100:.2f}%  "
          f"Vol autocorrelation: {fx_vol['vol_autocorr']:.3f}")
    print(f"  VRP (implied - realized): {fx_vol['vrp_mean']*100:.3f}%  T-stat: {fx_vol['vrp_t_stat']:.2f}")
    ts_vals = [f"{np.mean(fx_vol['term_structure'][:, i]) * 100:.2f}%" for i in range(5)]
    print(f"  Term structure (avg by maturity): {ts_vals}")

    print(f"\n[5] FX TRIANGLE ARBITRAGE")
    np.random.seed(2026)
    # USD/JPY, JPY/EUR, USD/EUR
    # generate consistent rates with occasional arbitrage
    rates_tri = {
        "USD/JPY": np.zeros(n_periods),
        "JPY/EUR": np.zeros(n_periods),
        "USD/EUR": np.zeros(n_periods),
    }
    rates_tri["USD/JPY"][0] = 150.0
    rates_tri["JPY/EUR"][0] = 0.007
    for t in range(1, n_periods):
        rates_tri["USD/JPY"][t] = rates_tri["USD/JPY"][t-1] * (1 + np.random.normal(0, 0.003))
        rates_tri["JPY/EUR"][t] = rates_tri["JPY/EUR"][t-1] * (1 + np.random.normal(0, 0.003))
        # introduce occasional arbitrage
        if np.random.random() < 0.1:
            rates_tri["USD/EUR"][t] = rates_tri["USD/JPY"][t] * rates_tri["JPY/EUR"][t] * (1 + np.random.uniform(0.0002, 0.001))
        else:
            rates_tri["USD/EUR"][t] = rates_tri["USD/JPY"][t] * rates_tri["JPY/EUR"][t]

    tri = fx_triangle_arbitrage(rates_tri, "USD/JPY", "JPY/EUR", "USD/EUR", n_periods)
    print(f"  Cross rate (USD/JPY * JPY/EUR): mean={np.mean(tri['cross_rate']):.6f}")
    print(f"  Actual USD/EUR: mean={np.mean(rates_tri['USD/EUR']):.6f}")
    print(f"  Arb opportunities: {tri['n_arb_opportunities']} ({tri['arb_pct']:.1f}%)")
    print(f"  Avg spread: {tri['avg_spread']:.6f}  Avg return: {tri['avg_return']*100:.4f}%")
    print(f"  Total arb return: {tri['total_return']*100:.4f}%  Sharpe: {tri['sharpe']:.2f}")
    print(f"  Max arbitrage: {tri['max_arb']:.6f}")

    print(f"\n[6] CURRENCY CORRELATION & DIVERSIFICATION")
    np.random.seed(2026)
    currency_rets = {}
    for c in ["USD", "EUR", "JPY", "GBP", "CHF"]:
        currency_rets[c] = np.random.normal(0.0002, 0.008, n_periods)

    corr = currency_correlation_diversification(currency_rets)
    print(f"  Average pairwise correlation: {corr['avg_pairwise_corr']:.3f}")
    print(f"  Effective number of currencies: {corr['effective_n_currencies']:.2f}")
    print(f"  Portfolio Sharpe: {corr['port_sharpe']:.2f}  "
          f"vs avg individual: {corr['avg_individual_sharpe']:.2f}")
    print(f"  Diversification ratio: {corr['diversification_ratio']:.2f}")
    print(f"  Portfolio vol: {corr['port_vol']*100:.2f}%  "
          f"Avg vol: {corr['avg_vol']*100:.2f}%  "
          f"Vol reduction: {corr['vol_reduction']*100:.1f}%")
    print(f"  Individual Sharpes: {dict((k, round(v, 2)) for k, v in corr['individual_sharpes'].items())}")

    print(f"\n[7] FX OPTION PRICING (Garman-Kohlhagen)")
    fx_call = fx_option_pricing(spot=1.10, strike=1.10, domestic_rate=0.02, foreign_rate=-0.005,
                                sigma=0.08, maturity=1.0, is_call=True)
    fx_put = fx_option_pricing(spot=1.10, strike=1.10, domestic_rate=0.02, foreign_rate=-0.005,
                               sigma=0.08, maturity=1.0, is_call=False)
    print(f"  FX Call: ${fx_call['price']:.4f}  Delta: {fx_call['delta']:.4f}  "
          f"Gamma: {fx_call['gamma']:.4f}  Vega: {fx_call['vega']:.4f}")
    print(f"  FX Put: ${fx_put['price']:.4f}  Delta: {fx_put['delta']:.4f}  "
          f"Gamma: {fx_put['gamma']:.4f}  Vega: {fx_put['vega']:.4f}")
    print(f"  Rho (domestic): {fx_call['rho_domestic']:.4f}  "
          f"Rho (foreign): {fx_call['rho_foreign']:.4f}")

    print(f"\n[8] FX TRADING & CURRENCY HEDGING DASHBOARD")
    print(f"  FX forward: {fx['forward_rate']:.4f}  points={fx['forward_points']:.4f}  "
          f"premium={fx['annualized_premium']*100:.3f}%")
    print(f"  Carry trades: {carry['n_pairs']} pairs  best={carry['best_pair']}  "
          f"Sharpe={carry['best_sharpe']:.2f}")
    print(f"  Hedging: optimal_ratio={hedging['optimal_hedge_ratio']:.2f}  "
          f"strategies={hedging['n_strategies']}")
    print(f"  FX volatility: avg={fx_vol['avg_realized_vol']*100:.2f}%  "
          f"VRP={fx_vol['vrp_mean']*100:.3f}%  T={fx_vol['vrp_t_stat']:.2f}")
    print(f"  Triangle arb: {tri['n_arb_opportunities']} opps  "
          f"return={tri['total_return']*100:.4f}%  Sharpe={tri['sharpe']:.2f}")
    print(f"  Currency corr: avg={corr['avg_pairwise_corr']:.3f}  "
          f"effective_N={corr['effective_n_currencies']:.2f}  "
          f"div_ratio={corr['diversification_ratio']:.2f}")
    print(f"  FX options: call=${fx_call['price']:.4f}  put=${fx_put['price']:.4f}")
    print(f"  -> FX trading and currency hedging manage currency")
    print(f"    exposures. FX forward pricing uses interest rate")
    print(f"    parity. Carry trades earn the interest rate")
    print(f"    differential. Currency hedging reduces FX risk.")
    print(f"    FX volatility modeling tracks currency risk. Triangle")
    print(f"    arbitrage exploits cross-rate mispricings. Currency")
    print(f"    correlations enable diversification. FX options use")
    print(f"    Garman-Kohlhagen for pricing currency derivatives.")

    print("\n" + "=" * 78)
    print("  FX TRADING & CURRENCY HEDGING: FX forwards, carry")
    print("  trades, hedging strategies, FX volatility, triangle")
    print("  arbitrage, currency correlations, FX options.")
    print("  Trading currencies, hedging FX risk.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
