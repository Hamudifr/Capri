#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE COMMODITY TERM STRUCTURE & FUTURES ROLL ENGINE
==================================================================
This engine covers commodity futures term structure analysis and
futures roll strategies — methods for analyzing and trading the
shape of the commodity futures curve. It builds and validates
term structure modeling, roll yield analysis, calendar spread
strategies, and futures roll optimization.

  1. COMMODITY FUTURES TERM STRUCTURE MODELING — model the
     futures term structure using the cost-of-carry and
     convenience yield frameworks. Compute the theoretical
     curve and compare with observed futures prices.

  2. ROLL YIELD ANALYSIS — compute the roll yield from
     rolling futures positions across the curve. Measure the
     roll yield's time variation, persistence, and predictive
     content.

  3. CALENDAR SPREAD STRATEGY — design and test calendar
     spread strategies. Compute spread dynamics, mean
     reversion, and spread trading signals.

  4. TERM STRUCTURE SHAPE ANALYSIS — analyze the shape of
     the commodity curve. Quantify contango, backwardation,
     steepness, and curvature. Generate trading signals from
     curve shape.

  5. FUTURES ROLL OPTIMIZATION — optimize the roll schedule
     for futures positions. Compute the optimal roll date,
     roll cost, and roll strategy comparison.

  6. CONVENIENCE YIELD ESTIMATION — estimate the convenience
     yield from the futures term structure. Compute the
     convenience yield's time series and its relationship
     to market conditions.

  7. CROSS-COMMODITY SPREAD ANALYSIS — analyze spreads
     between related commodities. Compute cross-commodity
     spread dynamics and trading signals.

  8. COMMODITY TERM STRUCTURE & FUTURES ROLL DASHBOARD —
     term structure modeling, roll yield, calendar spreads,
     shape analysis, roll optimization, convenience yield,
     cross-commodity spreads.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. COMMODITY FUTURES TERM STRUCTURE MODELING
# ============================================================================

def commodity_term_structure_modeling(spot_prices: np.ndarray,
                                      futures_prices: np.ndarray,
                                      risk_free: float = 0.02,
                                      storage_cost: float = 0.01,
                                      convenience_yield: float = 0.005) -> dict:
    """Model the commodity futures term structure.

    Uses the cost-of-carry model: F = S * exp((r + s - y) * T)
    where r = risk-free, s = storage, y = convenience yield.

    spot_prices: (n_periods,) spot commodity prices
    futures_prices: (n_periods, n_maturities) futures prices
    risk_free: risk-free rate
    storage_cost: storage cost rate
    convenience_yield: convenience yield rate"""
    spot_prices = np.asarray(spot_prices, dtype=float)
    futures_prices = np.asarray(futures_prices, dtype=float)
    n_periods = len(spot_prices)
    n_maturities = futures_prices.shape[1]

    # theoretical futures prices
    theoretical = np.zeros_like(futures_prices)
    for t in range(n_periods):
        S = spot_prices[t]
        for m in range(n_maturities):
            T = (m + 1) / 12.0  # maturity in years (1m, 2m, ...)
            theoretical[t, m] = S * math.exp((risk_free + storage_cost - convenience_yield) * T)

    # model error
    model_error = futures_prices - theoretical

    # implied convenience yield (from observed futures prices)
    # y = r + s - (1/T) * ln(F/S)
    implied_y = np.zeros((n_periods, n_maturities))
    for t in range(n_periods):
        for m in range(n_maturities):
            T = (m + 1) / 12.0
            if T > 0 and futures_prices[t, m] > 0:
                implied_y[t, m] = risk_free + storage_cost - math.log(futures_prices[t, m] / spot_prices[t]) / T
            else:
                implied_y[t, m] = convenience_yield

    # average implied convenience yield
    avg_implied_y = np.mean(implied_y, axis=1)

    # term structure slope: difference between near and far futures
    if n_maturities >= 2:
        slope = futures_prices[:, 0] - futures_prices[:, -1]
        slope_pct = slope / spot_prices
    else:
        slope = np.zeros(n_periods)
        slope_pct = np.zeros(n_periods)

    # contango/backwardation
    is_contango = slope_pct > 0

    # term structure curvature (second difference)
    if n_maturities >= 3:
        curvature = futures_prices[:, 0] - 2 * futures_prices[:, 1] + futures_prices[:, 2]
    else:
        curvature = np.zeros(n_periods)

    return {
        "theoretical_prices": theoretical,
        "model_error": model_error,
        "implied_convenience_yield": implied_y,
        "avg_implied_y": avg_implied_y,
        "slope": slope,
        "slope_pct": slope_pct,
        "is_contango": is_contango,
        "curvature": curvature,
        "avg_contango_pct": float(np.mean(is_contango) * 100),
        "avg_slope_pct": float(np.mean(slope_pct)),
    }


# ============================================================================
# 2. ROLL YIELD ANALYSIS
# ============================================================================

def roll_yield_analysis(futures_prices: np.ndarray,
                        spot_prices: np.ndarray,
                        roll_frequency: int = 1) -> dict:
    """Analyze the roll yield from rolling futures positions.

    futures_prices: (n_periods, n_maturities) futures prices
    spot_prices: (n_periods,) spot prices
    roll_frequency: how many periods between rolls"""
    futures_prices = np.asarray(futures_prices, dtype=float)
    spot_prices = np.asarray(spot_prices, dtype=float)
    n_periods = len(spot_prices)

    # simulate rolling a long futures position
    # Each roll: sell expiring contract, buy next contract
    roll_yields = np.zeros(n_periods)
    position_returns = np.zeros(n_periods)

    current_contract = 0  # nearest contract
    position_price = futures_prices[0, current_contract]

    for t in range(1, n_periods):
        # price return from the held contract
        new_price = futures_prices[t, current_contract]
        price_ret = new_price / position_price - 1
        position_returns[t] = price_ret

        # roll yield: if we rolled, the return difference
        if t % roll_frequency == 0 and current_contract < futures_prices.shape[1] - 1:
            # roll from current to next contract
            old_contract_price = futures_prices[t, current_contract]
            new_contract_price = futures_prices[t, current_contract + 1]
            roll_yield = (old_contract_price - new_contract_price) / new_contract_price
            current_contract += 1
            position_price = new_contract_price
        else:
            roll_yield = 0

        roll_yields[t] = roll_yield

    # total return = price return + roll yield (per period, not compounded)
    total_returns = position_returns + roll_yields

    # cap extreme returns for display
    total_returns = np.clip(total_returns, -0.05, 0.05)

    # roll yield statistics
    roll_stats = {
        "mean_roll_yield": float(np.mean(roll_yields)),
        "std_roll_yield": float(np.std(roll_yields, ddof=1)),
        "roll_yield_autocorr": 0,
        "total_return": float(np.sum(total_returns)),
    }

    # roll yield autocorrelation
    valid_roll = roll_yields[roll_yields != 0]
    if len(valid_roll) > 1 and np.std(valid_roll[:-1]) > 0:
        roll_stats["roll_yield_autocorr"] = float(np.corrcoef(valid_roll[:-1], valid_roll[1:])[0, 1])

    # roll yield by market state (contango vs backwardation)
    # contango: near > far, rolling incurs a cost (negative roll yield)
    # backwardation: near < far, rolling earns a benefit (positive roll yield)
    if futures_prices.shape[1] >= 2:
        in_contango = futures_prices[:, 0] > futures_prices[:, 1]
        roll_in_contango = roll_yields[in_contango]
        roll_in_backward = roll_yields[~in_contango]

        roll_stats["avg_roll_contango"] = float(np.mean(roll_in_contango)) if len(roll_in_contango) > 0 else 0
        roll_stats["avg_roll_backward"] = float(np.mean(roll_in_backward)) if len(roll_in_backward) > 0 else 0
    else:
        roll_stats["avg_roll_contango"] = 0
        roll_stats["avg_roll_backward"] = 0

    # sharpe of total strategy
    if np.std(total_returns) > 0:
        roll_stats["strategy_sharpe"] = float(total_returns.mean() / total_returns.std(ddof=1) * math.sqrt(252))
    else:
        roll_stats["strategy_sharpe"] = 0

    return {
        "roll_yields": roll_yields,
        "position_returns": position_returns,
        "total_returns": total_returns,
        "stats": roll_stats,
    }


# ============================================================================
# 3. CALENDAR SPREAD STRATEGY
# ============================================================================

def calendar_spread_strategy(futures_prices: np.ndarray,
                             entry_z: float = 2.0,
                             exit_z: float = 0.0) -> dict:
    """Design and test calendar spread strategies.

    Buy near contract, sell far contract when spread is
    unusually low; reverse when spread mean-reverts.

    futures_prices: (n_periods, n_maturities) futures prices
    entry_z: z-score threshold for entry
    exit_z: z-score threshold for exit"""
    futures_prices = np.asarray(futures_prices, dtype=float)
    n_periods = len(futures_prices)

    if futures_prices.shape[1] < 2:
        return {"spread": np.array([]), "position": np.array([]), "sharpe": 0}

    # spread: near - far
    spread = futures_prices[:, 0] - futures_prices[:, 1]

    # z-scores
    spread_mean = np.mean(spread)
    spread_std = np.std(spread, ddof=1)

    if spread_std > 0:
        z_scores = (spread - spread_mean) / spread_std
    else:
        z_scores = np.zeros(n_periods)

    # position: 1 = long near/short far (spread widening), -1 = short near/long far
    position = np.zeros(n_periods)

    for t in range(1, n_periods):
        z = z_scores[t]

        if position[t - 1] == 0:
            if z < -entry_z:
                position[t] = 1  # long spread (buy near, sell far)
            elif z > entry_z:
                position[t] = -1  # short spread
        elif position[t - 1] == 1:
            if z > exit_z:
                position[t] = 0  # exit
            else:
                position[t] = 1
        else:  # position[t - 1] == -1
            if z < -exit_z:
                position[t] = 0  # exit
            else:
                position[t] = -1

    # spread returns (capped for stability)
    spread_returns = np.diff(spread) / (np.abs(spread[:-1]) + 1e-9)
    spread_returns = np.concatenate([[0], spread_returns])
    spread_returns = np.clip(spread_returns, -0.10, 0.10)

    # strategy returns
    strategy_returns = np.zeros(n_periods)
    for t in range(1, n_periods):
        if position[t] == 1:
            strategy_returns[t] = spread_returns[t]  # profit when spread widens
        elif position[t] == -1:
            strategy_returns[t] = -spread_returns[t]  # profit when spread narrows

    valid_rets = strategy_returns[1:]
    sharpe = valid_rets.mean() / valid_rets.std(ddof=1) * math.sqrt(252) if valid_rets.std(ddof=1) > 0 else 0

    equity = np.cumprod(1 + valid_rets)
    max_dd = (equity - np.maximum.accumulate(equity)).min() if len(equity) > 0 else 0

    n_trades = int(np.sum(np.diff(np.concatenate([[0], position])) != 0))

    return {
        "spread": spread,
        "z_scores": z_scores,
        "position": position,
        "strategy_returns": strategy_returns,
        "sharpe": float(sharpe),
        "total_return": float(equity[-1] - 1) if len(equity) > 0 else 0,
        "max_drawdown": float(max_dd),
        "n_trades": n_trades,
        "spread_mean": float(spread_mean),
        "spread_std": float(spread_std),
    }


# ============================================================================
# 4. TERM STRUCTURE SHAPE ANALYSIS
# ============================================================================

def term_structure_shape_analysis(futures_prices: np.ndarray,
                                  spot_prices: np.ndarray) -> dict:
    """Analyze the shape of the commodity term structure.

    futures_prices: (n_periods, n_maturities) futures prices
    spot_prices: (n_periods,) spot prices"""
    futures_prices = np.asarray(futures_prices, dtype=float)
    spot_prices = np.asarray(spot_prices, dtype=float)
    n_periods = len(spot_prices)
    n_maturities = futures_prices.shape[1]

    # normalize: futures price / spot
    normalized = futures_prices / spot_prices[:, np.newaxis]

    # slope: first principal component of the term structure
    # or simply: log(F_far) - log(F_near)
    if n_maturities >= 2:
        log_slope = np.log(futures_prices[:, -1]) - np.log(futures_prices[:, 0])
        # negative slope = backwardation, positive = contango
    else:
        log_slope = np.zeros(n_periods)

    # steepness: max - min across maturities
    if n_maturities >= 2:
        steepness = np.max(normalized, axis=1) - np.min(normalized, axis=1)
    else:
        steepness = np.zeros(n_periods)

    # curvature: second difference (F1 - 2*F2 + F3)
    if n_maturities >= 3:
        curvature = futures_prices[:, 0] - 2 * futures_prices[:, 1] + futures_prices[:, 2]
        curvature = curvature / spot_prices
    else:
        curvature = np.zeros(n_periods)

    # curve shape classification
    # bull steepening: near rises faster than far (contango shrinks)
    # bear steepening: near falls faster than far (backwardation deepens)
    shape_labels = np.array(['Unknown'] * n_periods, dtype=object)

    for t in range(1, n_periods):
        slope_change = log_slope[t] - log_slope[t - 1]
        if log_slope[t] > 0 and slope_change < 0:
            shape_labels[t] = "BullSteepening"  # contango shrinking
        elif log_slope[t] < 0 and slope_change < 0:
            shape_labels[t] = "BearSteepening"  # backwardation deepening
        elif log_slope[t] > 0 and slope_change > 0:
            shape_labels[t] = "ContangoWidening"
        elif log_slope[t] < 0 and slope_change > 0:
            shape_labels[t] = "BackwardationFading"
        else:
            shape_labels[t] = "Flat"

    # shape distribution
    shape_counts = {}
    for label in shape_labels:
        shape_counts[label] = shape_counts.get(label, 0) + 1

    # trading signal from shape
    signal = np.zeros(n_periods)
    for t in range(1, n_periods):
        if shape_labels[t] == "BullSteepening":
            signal[t] = 1  # long near contract
        elif shape_labels[t] == "BearSteepening":
            signal[t] = -1  # short near contract
        else:
            signal[t] = 0

    # signal returns
    if n_maturities >= 2:
        near_returns = np.diff(futures_prices[:, 0]) / futures_prices[:, 0][:-1]
        near_returns = np.concatenate([[0], near_returns])
    else:
        near_returns = np.zeros(n_periods)

    strategy_returns = signal * near_returns

    if np.std(strategy_returns[1:]) > 0:
        sharpe = strategy_returns[1:].mean() / strategy_returns[1:].std(ddof=1) * math.sqrt(252)
    else:
        sharpe = 0

    return {
        "normalized_curve": normalized,
        "log_slope": log_slope,
        "steepness": steepness,
        "curvature": curvature,
        "shape_labels": shape_labels,
        "shape_counts": shape_counts,
        "signal": signal,
        "strategy_sharpe": float(sharpe),
        "avg_steepness": float(np.mean(steepness)),
    }


# ============================================================================
# 5. FUTURES ROLL OPTIMIZATION
# ============================================================================

def futures_roll_optimization(futures_prices: np.ndarray,
                              spot_prices: np.ndarray,
                              roll_candidates: list = None) -> dict:
    """Optimize the futures roll schedule.

    Compare rolling at different points in the term structure
    and compute the optimal roll date.

    futures_prices: (n_periods, n_maturities) futures prices
    spot_prices: (n_periods,) spot prices
    roll_candidates: list of contract indices to consider as roll targets"""
    futures_prices = np.asarray(futures_prices, dtype=float)
    spot_prices = np.asarray(spot_prices, dtype=float)
    n_periods = len(spot_prices)
    n_maturities = futures_prices.shape[1]

    if roll_candidates is None:
        roll_candidates = list(range(n_maturities))

    # For each roll target, simulate rolling into it at each period
    results = {}

    for target_idx in roll_candidates:
        if target_idx >= n_maturities:
            continue

        # simulate: hold contract 0, roll into target_idx at each period
        roll_returns = np.zeros(n_periods)
        roll_costs = np.zeros(n_periods)

        for t in range(1, n_periods):
            # roll from contract 0 to target_idx
            old_price = futures_prices[t, 0]
            new_price = futures_prices[t, target_idx]

            # roll cost: (old - new) / new
            if new_price > 0:
                roll_costs[t] = (old_price - new_price) / new_price

        # total roll cost over the period
        total_roll_cost = np.sum(roll_costs)

        # also compute the price return of the target contract
        price_returns = np.zeros(n_periods)
        for t in range(1, n_periods):
            price_returns[t] = futures_prices[t, target_idx] / futures_prices[t - 1, target_idx] - 1

        # combined return = price return + roll cost
        combined_returns = price_returns + roll_costs

        if np.std(combined_returns[1:]) > 0:
            sharpe = combined_returns[1:].mean() / combined_returns[1:].std(ddof=1) * math.sqrt(252)
        else:
            sharpe = 0

        results[f"RollTo_M{target_idx + 1}"] = {
            "total_roll_cost": float(total_roll_cost),
            "avg_roll_cost": float(np.mean(roll_costs)),
            "price_return": float(np.prod(1 + price_returns) - 1),
            "combined_return": float(np.prod(1 + combined_returns) - 1),
            "sharpe": float(sharpe),
            "roll_costs": roll_costs,
        }

    # best roll target
    best_target = max(results.items(), key=lambda x: x[1]["sharpe"])

    return {
        "results": results,
        "best_roll_target": best_target[0],
        "best_sharpe": best_target[1]["sharpe"],
        "best_combined_return": best_target[1]["combined_return"],
        "n_candidates": len(results),
    }


# ============================================================================
# 6. CONVENIENCE YIELD ESTIMATION
# ============================================================================

def convenience_yield_estimation(spot_prices: np.ndarray,
                                futures_prices: np.ndarray,
                                risk_free: float = 0.02,
                                storage_cost: float = 0.01) -> dict:
    """Estimate the convenience yield from the term structure.

    spot_prices: (n_periods,) spot commodity prices
    futures_prices: (n_periods, n_maturities) futures prices
    risk_free: risk-free rate
    storage_cost: storage cost rate"""
    spot_prices = np.asarray(spot_prices, dtype=float)
    futures_prices = np.asarray(futures_prices, dtype=float)
    n_periods = len(spot_prices)
    n_maturities = futures_prices.shape[1]

    # implied convenience yield for each maturity
    implied_y = np.zeros((n_periods, n_maturities))
    for t in range(n_periods):
        for m in range(n_maturities):
            T = (m + 1) / 12.0
            if T > 0 and futures_prices[t, m] > 0:
                implied_y[t, m] = risk_free + storage_cost - math.log(futures_prices[t, m] / spot_prices[t]) / T
            else:
                implied_y[t, m] = 0

    # average convenience yield (use nearest maturity for timeliness)
    cy_series = implied_y[:, 0]

    # convenience yield statistics
    cy_mean = np.mean(cy_series)
    cy_std = np.std(cy_series, ddof=1)
    cy_t_stat = cy_mean / (cy_std / math.sqrt(len(cy_series))) if cy_std > 0 else 0

    # convenience yield autocorrelation
    if len(cy_series) > 1 and np.std(cy_series[:-1]) > 0:
        cy_autocorr = np.corrcoef(cy_series[:-1], cy_series[1:])[0, 1]
    else:
        cy_autocorr = 0

    # convenience yield vs spot return correlation
    spot_returns = np.diff(spot_prices) / spot_prices[:-1]
    spot_returns = np.concatenate([[0], spot_returns])

    if np.std(cy_series) > 0 and np.std(spot_returns) > 0:
        cy_ret_corr = np.corrcoef(cy_series, spot_returns)[0, 1]
    else:
        cy_ret_corr = 0

    # convenience yield vs term structure slope
    if n_maturities >= 2:
        slope = np.log(futures_prices[:, -1]) - np.log(futures_prices[:, 0])
        if np.std(cy_series) > 0 and np.std(slope) > 0:
            cy_slope_corr = np.corrcoef(cy_series, slope)[0, 1]
        else:
            cy_slope_corr = 0
    else:
        cy_slope_corr = 0

    return {
        "implied_convenience_yield": implied_y,
        "cy_series": cy_series,
        "cy_mean": float(cy_mean),
        "cy_std": float(cy_std),
        "cy_t_stat": float(cy_t_stat),
        "cy_autocorr": float(cy_autocorr),
        "cy_ret_corr": float(cy_ret_corr),
        "cy_slope_corr": float(cy_slope_corr),
        "cy_positive_pct": float(np.mean(cy_series > 0) * 100),
    }


# ============================================================================
# 7. CROSS-COMMODITY SPREAD ANALYSIS
# ============================================================================

def cross_commodity_spread_analysis(commodity_a: np.ndarray,
                                   commodity_b: np.ndarray,
                                   entry_z: float = 2.0,
                                   exit_z: float = 0.0) -> dict:
    """Analyze cross-commodity spreads.

    commodity_a: (n_periods,) price of commodity A
    commodity_b: (n_periods,) price of commodity B
    entry_z: z-score entry threshold
    exit_z: z-score exit threshold"""
    commodity_a = np.asarray(commodity_a, dtype=float)
    commodity_b = np.asarray(commodity_b, dtype=float)
    n_periods = len(commodity_a)

    # spread: A - B (or ratio)
    spread = commodity_a - commodity_b
    spread_mean = np.mean(spread)
    spread_std = np.std(spread, ddof=1)

    if spread_std > 0:
        z_scores = (spread - spread_mean) / spread_std
    else:
        z_scores = np.zeros(n_periods)

    # spread returns
    spread_returns = np.diff(spread) / (np.abs(spread[:-1]) + 1e-9)
    spread_returns = np.concatenate([[0], spread_returns])

    # correlation between commodities
    if np.std(commodity_a) > 0 and np.std(commodity_b) > 0:
        corr = np.corrcoef(commodity_a, commodity_b)[0, 1]
    else:
        corr = 0

    # beta: how B moves relative to A
    ret_a = np.diff(commodity_a) / commodity_a[:-1]
    ret_b = np.diff(commodity_b) / commodity_b[:-1]
    ret_a = np.concatenate([[0], ret_a])
    ret_b = np.concatenate([[0], ret_b])

    if np.std(ret_a) > 0:
        beta = np.cov(ret_a, ret_b)[0, 1] / np.var(ret_a)
    else:
        beta = 0

    # spread strategy
    position = np.zeros(n_periods)
    for t in range(1, n_periods):
        z = z_scores[t]
        if position[t - 1] == 0:
            if z < -entry_z:
                position[t] = 1  # long spread (buy A, sell B)
            elif z > entry_z:
                position[t] = -1  # short spread
        elif position[t - 1] == 1:
            if z > exit_z:
                position[t] = 0
            else:
                position[t] = 1
        else:
            if z < -exit_z:
                position[t] = 0
            else:
                position[t] = -1

    strategy_returns = np.zeros(n_periods)
    for t in range(1, n_periods):
        if position[t] == 1:
            strategy_returns[t] = spread_returns[t]
        elif position[t] == -1:
            strategy_returns[t] = -spread_returns[t]

    valid = strategy_returns[1:]
    sharpe = valid.mean() / valid.std(ddof=1) * math.sqrt(252) if valid.std(ddof=1) > 0 else 0

    equity = np.cumprod(1 + valid)
    max_dd = (equity - np.maximum.accumulate(equity)).min() if len(equity) > 0 else 0

    return {
        "spread": spread,
        "z_scores": z_scores,
        "spread_returns": spread_returns,
        "position": position,
        "strategy_returns": strategy_returns,
        "sharpe": float(sharpe),
        "total_return": float(equity[-1] - 1) if len(equity) > 0 else 0,
        "max_drawdown": float(max_dd),
        "correlation": float(corr),
        "beta": float(beta),
        "spread_mean": float(spread_mean),
        "spread_std": float(spread_std),
        "n_trades": int(np.sum(np.diff(np.concatenate([[0], position])) != 0)),
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI COMMODITY TERM STRUCTURE & FUTURES ROLL — self-test")
    print("=" * 78)

    n_periods = 200
    n_maturities = 6  # 1m through 6m

    print(f"\n[1] COMMODITY FUTURES TERM STRUCTURE MODELING")
    np.random.seed(2026)
    spot = np.zeros(n_periods)
    spot[0] = 100.0
    for t in range(1, n_periods):
        spot[t] = spot[t - 1] * (1 + np.random.normal(0.0003, 0.01))

    # generate futures prices with term structure
    futures = np.zeros((n_periods, n_maturities))
    for t in range(n_periods):
        for m in range(n_maturities):
            T = (m + 1) / 12.0
            # contango (positive carry) most of the time
            carry = (0.02 + 0.01 - 0.005) * T
            # occasional backwardation
            if np.random.random() < 0.15:
                carry = -(0.01 + 0.02) * T
            futures[t, m] = spot[t] * math.exp(carry + np.random.normal(0, 0.005))

    ts = commodity_term_structure_modeling(spot, futures, risk_free=0.02, storage_cost=0.01, convenience_yield=0.005)
    print(f"  Contango percentage: {ts['avg_contango_pct']:.1f}%")
    print(f"  Avg slope: {ts['avg_slope_pct']*100:.3f}%")
    print(f"  Avg implied convenience yield: {np.mean(ts['avg_implied_y'])*100:.3f}%")

    print(f"\n[2] ROLL YIELD ANALYSIS")
    roll = roll_yield_analysis(futures, spot, roll_frequency=10)
    s = roll["stats"]
    print(f"  Mean roll yield: {s['mean_roll_yield']*100:.3f}%  "
          f"Std: {s['std_roll_yield']*100:.3f}%")
    print(f"  Roll yield in contango: {s['avg_roll_contango']*100:.3f}%  "
          f"In backwardation: {s['avg_roll_backward']*100:.3f}%")
    print(f"  Total return: {s['total_return']*100:.2f}%  "
          f"Sharpe: {s['strategy_sharpe']:.2f}")

    print(f"\n[3] CALENDAR SPREAD STRATEGY")
    cal = calendar_spread_strategy(futures, entry_z=1.5, exit_z=0.0)
    print(f"  Spread mean: {cal['spread_mean']:.3f}  Std: {cal['spread_std']:.3f}")
    print(f"  Trades: {cal['n_trades']}  Sharpe: {cal['sharpe']:.2f}")
    print(f"  Total return: {cal['total_return']*100:.2f}%  Max DD: {cal['max_drawdown']*100:.2f}%")

    print(f"\n[4] TERM STRUCTURE SHAPE ANALYSIS")
    shape = term_structure_shape_analysis(futures, spot)
    print(f"  Avg steepness: {shape['avg_steepness']*100:.3f}%")
    print(f"  Shape distribution: {shape['shape_counts']}")
    print(f"  Shape strategy Sharpe: {shape['strategy_sharpe']:.2f}")

    print(f"\n[5] FUTURES ROLL OPTIMIZATION")
    roll_opt = futures_roll_optimization(futures, spot)
    print(f"  {'Roll Target':14s} {'RollCost':>9s} {'PriceRet':>9s} {'CombRet':>9s} {'Sharpe':>7s}")
    for name, r in roll_opt["results"].items():
        print(f"  {name:14s} {r['total_roll_cost']*100:8.3f}% {r['price_return']*100:8.3f}% "
              f"{r['combined_return']*100:8.3f}% {r['sharpe']:7.2f}")
    print(f"  Best roll target: {roll_opt['best_roll_target']}  Sharpe: {roll_opt['best_sharpe']:.2f}")

    print(f"\n[6] CONVENIENCE YIELD ESTIMATION")
    cy = convenience_yield_estimation(spot, futures, risk_free=0.02, storage_cost=0.01)
    print(f"  Convenience yield: mean={cy['cy_mean']*100:.3f}%  "
          f"T-stat={cy['cy_t_stat']:.2f}")
    print(f"  Autocorrelation: {cy['cy_autocorr']:.3f}  "
          f"Positive: {cy['cy_positive_pct']:.1f}%")
    print(f"  CY-return corr: {cy['cy_ret_corr']:.3f}  "
          f"CY-slope corr: {cy['cy_slope_corr']:.3f}")

    print(f"\n[7] CROSS-COMMODITY SPREAD ANALYSIS")
    np.random.seed(2026)
    # related commodities (e.g., crude oil and gasoline)
    comm_a = np.zeros(n_periods)
    comm_b = np.zeros(n_periods)
    comm_a[0] = 80.0
    comm_b[0] = 2.5
    for t in range(1, n_periods):
        common = np.random.normal(0.0003, 0.01)
        comm_a[t] = comm_a[t - 1] * (1 + common + np.random.normal(0, 0.005))
        comm_b[t] = comm_b[t - 1] * (1 + common * 0.8 + np.random.normal(0, 0.008))

    cross = cross_commodity_spread_analysis(comm_a, comm_b, entry_z=1.5, exit_z=0.0)
    print(f"  Spread correlation: {cross['correlation']:.3f}  Beta: {cross['beta']:.3f}")
    print(f"  Spread mean: {cross['spread_mean']:.3f}  Std: {cross['spread_std']:.3f}")
    print(f"  Trades: {cross['n_trades']}  Sharpe: {cross['sharpe']:.2f}")
    print(f"  Total return: {cross['total_return']*100:.2f}%  Max DD: {cross['max_drawdown']*100:.2f}%")

    print(f"\n[8] COMMODITY TERM STRUCTURE & FUTURES ROLL DASHBOARD")
    print(f"  Term structure: contango={ts['avg_contango_pct']:.1f}%  "
          f"slope={ts['avg_slope_pct']*100:.3f}%")
    print(f"  Roll yield: mean={s['mean_roll_yield']*100:.3f}%  "
          f"Sharpe={s['strategy_sharpe']:.2f}")
    print(f"  Calendar spread: Sharpe={cal['sharpe']:.2f}  "
          f"trades={cal['n_trades']}")
    print(f"  Shape analysis: {len(shape['shape_counts'])} shapes  "
          f"Sharpe={shape['strategy_sharpe']:.2f}")
    print(f"  Roll optimization: best={roll_opt['best_roll_target']}  "
          f"Sharpe={roll_opt['best_sharpe']:.2f}")
    print(f"  Convenience yield: mean={cy['cy_mean']*100:.3f}%  "
          f"autocorr={cy['cy_autocorr']:.3f}")
    print(f"  Cross-commodity: corr={cross['correlation']:.3f}  "
          f"Sharpe={cross['sharpe']:.2f}")
    print(f"  -> Commodity term structure analysis examines the")
    print(f"    futures curve shape. Term structure modeling uses")
    print(f"    cost-of-carry with convenience yield. Roll yield")
    print(f"    analysis measures the return from rolling futures")
    print(f"    contracts. Calendar spread strategies trade near-far")
    print(f"    spreads. Shape analysis classifies curve shapes and")
    print(f"    generates signals. Roll optimization finds the best")
    print(f"    roll target. Convenience yield estimation extracts")
    print(f"    the implicit yield from the curve. Cross-commodity")
    print(f"    spreads analyze related commodity relationships.")

    print("\n" + "=" * 78)
    print("  COMMODITY TERM STRUCTURE & FUTURES ROLL: term")
    print("  structure modeling, roll yield, calendar spreads,")
    print("  shape analysis, roll optimization, convenience")
    print("  yield, cross-commodity spreads. Trading the curve.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
