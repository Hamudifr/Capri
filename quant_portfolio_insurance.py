#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE PORTFOLIO INSURANCE & RISK-CONTROLLED EQUITY
===============================================================
This engine covers portfolio insurance strategies and risk-
controlled equity allocation — methods that guarantee a floor
protection while participating in equity market upside. It
builds and validates CPPI, TIPP, drawdown-controlled allocation,
and dynamic risk budgeting frameworks.

  1. CPPI (CONSTANT PROPORTION PORTFOLIO INSURANCE) — the
     foundational portfolio insurance strategy. Compute the
     cushion, exposure multiplier, and dynamic risky/safe
     asset allocation to guarantee a floor while capturing
     equity upside.

  2. TIPP (TIME-INVARIANT PORTFOLIO PROTECTION) — an
     enhancement of CPPI that ratchets the floor upward as the
     portfolio grows. Compute the ratcheting floor, adaptive
     exposure, and protection dynamics.

  3. DRAWDOWN-CONTROLLED ALLOCATION — allocate between risky
     and safe assets based on the current drawdown from peak.
     Reduce exposure as drawdown deepens, increase as it
     recovers. Test drawdown-based risk control.

  4. DYNAMIC RISK BUDGETING — allocate risk dynamically based
     on a risk budget. Compute risk contributions, volatility
     targeting, and risk budget tracking over time.

  5. FLOOR GUARANTEE ANALYSIS — analyze how well the insurance
     strategies guarantee their floors. Measure floor breach
     frequency, maximum drawdown below floor, and protection
     efficiency across scenarios.

  6. VOLATility TARGETING — target a fixed volatility level by
     scaling equity exposure. Compute the volatility target
     allocation, exposure adjustments, and performance under
     different volatility regimes.

  7. RISK-CONTROLLED EQUITY STRATEGY — a composite strategy
     combining CPPI, drawdown control, and volatility targeting
     into a unified risk-controlled equity allocation framework.

  8. PORTFOLIO INSURANCE DASHBOARD — CPPI, TIPP, drawdown
     control, risk budgeting, floor guarantees, vol targeting,
     risk-controlled equity strategy.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. CPPI — CONSTANT PROPORTION PORTFOLIO INSURANCE
# ============================================================================

def cppi_strategy(equity_returns: np.ndarray,
                  floor_fraction: float = 0.80,
                  multiplier: float = 3.0,
                  initial_capital: float = 100000) -> dict:
    """Constant Proportion Portfolio Insurance strategy.

    equity_returns: (n_periods,) equity market returns
    floor_fraction: fraction of capital that forms the floor
    multiplier: exposure multiplier (how many times the cushion
                is allocated to the risky asset)
    initial_capital: starting capital"""
    equity_returns = np.asarray(equity_returns, dtype=float)
    n = len(equity_returns)

    wealth = np.zeros(n + 1)
    floor = np.zeros(n + 1)
    risky_alloc = np.zeros(n + 1)
    safe_alloc = np.zeros(n + 1)
    cushion = np.zeros(n)
    exposure = np.zeros(n)

    wealth[0] = initial_capital
    floor[0] = initial_capital * floor_fraction
    risky_alloc[0] = 0
    safe_alloc[0] = initial_capital

    for t in range(n):
        # compute cushion and exposure
        cushion[t] = wealth[t] - floor[t]
        exposure[t] = multiplier * cushion[t]

        # allocate to risky and safe
        risky_alloc[t + 1] = min(exposure[t], wealth[t])
        safe_alloc[t + 1] = wealth[t] - risky_alloc[t + 1]

        # compute next wealth
        wealth[t + 1] = risky_alloc[t + 1] * (1 + equity_returns[t]) + safe_alloc[t + 1] * (1 + 0.02 / 252)

        # floor grows at safe rate
        floor[t + 1] = floor[t] * (1 + 0.02 / 252)

    # performance metrics
    final_wealth = wealth[-1]
    total_return = final_wealth / initial_capital - 1

    # max drawdown
    max_dd = (wealth - np.maximum.accumulate(wealth)).min() / initial_capital

    # floor breach
    floor_breach = wealth < floor
    breach_count = np.sum(floor_breach)
    max_floor_gap = (wealth - floor).min() / initial_capital if breach_count > 0 else 0

    # equity (market) return for comparison
    equity_return = np.prod(1 + equity_returns) - 1

    sharpe = np.diff(wealth).mean() / np.diff(wealth).std(ddof=1) * math.sqrt(252) if np.std(np.diff(wealth)) > 0 else 0

    return {
        "wealth": wealth,
        "floor": floor,
        "risky_alloc": risky_alloc,
        "safe_alloc": safe_alloc,
        "cushion": cushion,
        "exposure": exposure,
        "total_return": float(total_return),
        "equity_return": float(equity_return),
        "max_drawdown": float(max_dd),
        "sharpe": float(sharpe),
        "breach_count": int(breach_count),
        "max_floor_gap": float(max_floor_gap),
        "floor_protected": bool(breach_count == 0),
    }


# ============================================================================
# 2. TIPP — TIME-INVARIANT PORTFOLIO PROTECTION
# ============================================================================

def tipp_strategy(equity_returns: np.ndarray,
                  floor_fraction: float = 0.80,
                  multiplier: float = 3.0,
                  ratchet_rate: float = 0.05,
                  initial_capital: float = 100000) -> dict:
    """Time-Invariant Portfolio Protection strategy.

    Like CPPI, but the floor ratchets upward as the portfolio
    grows, locking in gains.

    equity_returns: (n_periods,) equity market returns
    floor_fraction: initial floor fraction
    multiplier: exposure multiplier
    ratchet_rate: fraction of gains added to the floor
    initial_capital: starting capital"""
    equity_returns = np.asarray(equity_returns, dtype=float)
    n = len(equity_returns)

    wealth = np.zeros(n + 1)
    floor = np.zeros(n + 1)
    risky_alloc = np.zeros(n + 1)
    safe_alloc = np.zeros(n + 1)
    cushion = np.zeros(n)
    exposure = np.zeros(n)

    wealth[0] = initial_capital
    floor[0] = initial_capital * floor_fraction
    risky_alloc[0] = 0
    safe_alloc[0] = initial_capital

    peak_wealth = initial_capital

    for t in range(n):
        # ratchet the floor upward with gains
        peak_wealth = max(peak_wealth, wealth[t])
        # floor ratchets: floor grows with a portion of gains above previous floor
        new_floor = floor[t] * (1 + 0.02 / 252)  # safe growth
        # ratchet: add ratchet_rate of the gain above peak floor
        gain_above_floor = max(0, wealth[t] - floor[t])
        new_floor = max(new_floor, floor[t] + ratchet_rate * gain_above_floor * 0.01)
        # ratchet: move floor up to ratchet_rate fraction of total gain
        ratchet_gain = ratchet_rate * (wealth[t] - initial_capital)
        new_floor = max(new_floor, initial_capital * floor_fraction + ratchet_gain * 0.1)
        floor[t + 1] = min(new_floor, wealth[t])

        # compute cushion and exposure
        cushion[t] = wealth[t] - floor[t]
        exposure[t] = multiplier * cushion[t]

        # allocate
        risky_alloc[t + 1] = min(exposure[t], wealth[t])
        safe_alloc[t + 1] = wealth[t] - risky_alloc[t + 1]

        # compute next wealth
        wealth[t + 1] = risky_alloc[t + 1] * (1 + equity_returns[t]) + safe_alloc[t + 1] * (1 + 0.02 / 252)

    final_wealth = wealth[-1]
    total_return = final_wealth / initial_capital - 1

    max_dd = (wealth - np.maximum.accumulate(wealth)).min() / initial_capital

    floor_breach = wealth < floor
    breach_count = np.sum(floor_breach)
    max_floor_gap = (wealth - floor).min() / initial_capital if breach_count > 0 else 0

    equity_return = np.prod(1 + equity_returns) - 1
    sharpe = np.diff(wealth).mean() / np.diff(wealth).std(ddof=1) * math.sqrt(252) if np.std(np.diff(wealth)) > 0 else 0

    # ratchet amount
    total_ratchet = floor[-1] - initial_capital * floor_fraction

    return {
        "wealth": wealth,
        "floor": floor,
        "risky_alloc": risky_alloc,
        "safe_alloc": safe_alloc,
        "cushion": cushion,
        "exposure": exposure,
        "total_return": float(total_return),
        "equity_return": float(equity_return),
        "max_drawdown": float(max_dd),
        "sharpe": float(sharpe),
        "breach_count": int(breach_count),
        "max_floor_gap": float(max_floor_gap),
        "floor_protected": bool(breach_count == 0),
        "total_ratchet": float(total_ratchet),
    }


# ============================================================================
# 3. DRAWDOWN-CONTROLLED ALLOCATION
# ============================================================================

def drawdown_controlled_allocation(equity_returns: np.ndarray,
                                   initial_capital: float = 100000,
                                   max_drawdown_limit: float = 0.20,
                                   base_exposure: float = 1.0) -> dict:
    """Drawdown-controlled allocation strategy.

    Reduce equity exposure proportionally to the current
    drawdown from peak. When drawdown reaches the limit,
    exposure goes to zero.

    equity_returns: (n_periods,) equity market returns
    initial_capital: starting capital
    max_drawdown_limit: maximum drawdown before full de-risking
    base_exposure: base equity exposure when drawdown is zero"""
    equity_returns = np.asarray(equity_returns, dtype=float)
    n = len(equity_returns)

    wealth = np.zeros(n + 1)
    peak = np.zeros(n + 1)
    exposure = np.zeros(n)
    drawdown = np.zeros(n)

    wealth[0] = initial_capital
    peak[0] = initial_capital

    for t in range(n):
        peak[t] = max(peak[t - 1], wealth[t])
        drawdown[t] = (peak[t] - wealth[t]) / peak[t]

        # exposure decreases linearly with drawdown
        exposure[t] = base_exposure * max(0, 1 - drawdown[t] / max_drawdown_limit)

        # next wealth
        risky_portion = wealth[t] * exposure[t]
        safe_portion = wealth[t] - risky_portion
        wealth[t + 1] = risky_portion * (1 + equity_returns[t]) + safe_portion * (1 + 0.02 / 252)

    final_wealth = wealth[-1]
    total_return = final_wealth / initial_capital - 1

    # actual max drawdown
    actual_peak = np.maximum.accumulate(wealth)
    actual_dd = (wealth - actual_peak) / actual_peak
    max_dd = actual_dd.min()

    equity_return = np.prod(1 + equity_returns) - 1
    sharpe = np.diff(wealth).mean() / np.diff(wealth).std(ddof=1) * math.sqrt(252) if np.std(np.diff(wealth)) > 0 else 0

    # average exposure
    avg_exposure = np.mean(exposure)

    return {
        "wealth": wealth,
        "exposure": exposure,
        "drawdown": drawdown,
        "total_return": float(total_return),
        "equity_return": float(equity_return),
        "max_drawdown": float(max_dd),
        "sharpe": float(sharpe),
        "avg_exposure": float(avg_exposure),
    }


# ============================================================================
# 4. DYNAMIC RISK BUDGETING
# ============================================================================

def dynamic_risk_budgeting(equity_returns: np.ndarray,
                           safe_returns: np.ndarray,
                           risk_budget: float = 0.15,
                           initial_capital: float = 100000) -> dict:
    """Dynamic risk budgeting strategy.

    Allocate to equity such that the portfolio volatility
    stays at or below the risk budget. Scale equity exposure
    based on the current equity volatility estimate.

    equity_returns: (n_periods,) equity returns
    safe_returns: (n_periods,) safe asset returns
    risk_budget: target portfolio volatility (annualized)
    initial_capital: starting capital"""
    equity_returns = np.asarray(equity_returns, dtype=float)
    safe_returns = np.asarray(safe_returns, dtype=float)
    n = len(equity_returns)

    wealth = np.zeros(n + 1)
    exposure = np.zeros(n)
    portfolio_vol = np.zeros(n)

    wealth[0] = initial_capital

    # rolling equity volatility estimate
    lookback = 20

    for t in range(n):
        # estimate equity volatility from trailing window
        if t >= 1:
            if t >= lookback:
                window = equity_returns[t - lookback:t]
            else:
                window = equity_returns[:t]
            eq_vol = np.std(window, ddof=1) * math.sqrt(252) if len(window) > 1 else 0.15
        else:
            eq_vol = 0.15

        # target exposure: risk_budget / eq_vol
        if eq_vol > 0:
            target_exposure = min(1.0, risk_budget / eq_vol)
        else:
            target_exposure = 1.0

        exposure[t] = target_exposure

        # compute portfolio
        risky_portion = wealth[t] * exposure[t]
        safe_portion = wealth[t] - risky_portion
        wealth[t + 1] = risky_portion * (1 + equity_returns[t]) + safe_portion * (1 + safe_returns[t])

        portfolio_vol[t] = exposure[t] * eq_vol

    final_wealth = wealth[-1]
    total_return = final_wealth / initial_capital - 1

    equity_return = np.prod(1 + equity_returns) - 1
    sharpe = np.diff(wealth).mean() / np.diff(wealth).std(ddof=1) * math.sqrt(252) if np.std(np.diff(wealth)) > 0 else 0
    max_dd = (wealth - np.maximum.accumulate(wealth)).min() / initial_capital

    return {
        "wealth": wealth,
        "exposure": exposure,
        "portfolio_vol": portfolio_vol,
        "total_return": float(total_return),
        "equity_return": float(equity_return),
        "max_drawdown": float(max_dd),
        "sharpe": float(sharpe),
        "avg_exposure": float(np.mean(exposure[1:])) if n > 1 else 0,
        "avg_portfolio_vol": float(np.mean(portfolio_vol[1:])) if n > 1 else 0,
    }


# ============================================================================
# 5. FLOOR GUARANTEE ANALYSIS
# ============================================================================

def floor_guarantee_analysis(strategy_results: list,
                             labels: list) -> dict:
    """Analyze floor guarantee quality across strategies.

    strategy_results: list of strategy result dicts (each with 'wealth', 'floor', etc.)
    labels: list of strategy labels"""
    analysis = {}

    for result, label in zip(strategy_results, labels):
        wealth = result['wealth']
        floor = result.get('floor', np.zeros_like(wealth))

        breach = wealth < floor
        breach_pct = np.mean(breach)
        breach_count = np.sum(breach)

        # max gap below floor
        gap = (wealth - floor)
        max_gap = gap.min() / wealth[0] if len(gap) > 0 else 0

        # floor recovery
        if breach_count > 0:
            breach_periods = np.where(breach)[0]
            recovery_periods = []
            for b in breach_periods:
                # when does wealth return above floor?
                recovered = np.where(wealth[b:] >= floor[b:])[0]
                if len(recovered) > 0:
                    recovery_periods.append(recovered[0])
            avg_recovery = np.mean(recovery_periods) if recovery_periods else -1
        else:
            avg_recovery = 0

        # total return vs equity
        total_return = wealth[-1] / wealth[0] - 1

        analysis[label] = {
            "breach_pct": float(breach_pct),
            "breach_count": int(breach_count),
            "max_floor_gap": float(max_gap),
            "avg_recovery": float(avg_recovery),
            "total_return": float(total_return),
            "floor_protected": bool(breach_count == 0),
        }

    return analysis


# ============================================================================
# 6. VOLATILITY TARGETING
# ============================================================================

def volatility_targeting(equity_returns: np.ndarray,
                         safe_returns: np.ndarray,
                         target_vol: float = 0.10,
                         initial_capital: float = 100000) -> dict:
    """Volatility targeting strategy.

    Scale equity exposure to maintain a target portfolio
    volatility.

    equity_returns: (n_periods,) equity returns
    target_vol: target annualized volatility
    safe_returns: (n_periods,) safe asset returns
    initial_capital: starting capital"""
    equity_returns = np.asarray(equity_returns, dtype=float)
    safe_returns = np.asarray(safe_returns, dtype=float)
    n = len(equity_returns)

    wealth = np.zeros(n + 1)
    exposure = np.zeros(n)
    realized_vol = np.zeros(n)

    wealth[0] = initial_capital

    lookback = 20

    for t in range(n):
        # estimate equity vol
        if t >= 1:
            if t >= lookback:
                window = equity_returns[t - lookback:t]
            else:
                window = equity_returns[:t]
            eq_vol = np.std(window, ddof=1) * math.sqrt(252) if len(window) > 1 else 0.15
        else:
            eq_vol = 0.15
        realized_vol[t] = eq_vol

        # target exposure
        if eq_vol > 0:
            exposure[t] = min(1.0, max(0, target_vol / eq_vol))
        else:
            exposure[t] = 1.0

        risky = wealth[t] * exposure[t]
        safe = wealth[t] - risky
        wealth[t + 1] = risky * (1 + equity_returns[t]) + safe * (1 + safe_returns[t])

    final_wealth = wealth[-1]
    total_return = final_wealth / initial_capital - 1
    equity_return = np.prod(1 + equity_returns) - 1

    port_ret = np.diff(wealth) / wealth[:-1]
    port_vol = np.std(port_ret, ddof=1) * math.sqrt(252) if len(port_ret) > 1 else 0
    sharpe = port_ret.mean() / port_ret.std(ddof=1) * math.sqrt(252) if port_ret.std(ddof=1) > 0 else 0
    max_dd = (wealth - np.maximum.accumulate(wealth)).min() / initial_capital

    return {
        "wealth": wealth,
        "exposure": exposure,
        "realized_vol": realized_vol,
        "total_return": float(total_return),
        "equity_return": float(equity_return),
        "portfolio_vol": float(port_vol),
        "sharpe": float(sharpe),
        "max_drawdown": float(max_dd),
        "avg_exposure": float(np.mean(exposure[1:])) if n > 1 else 0,
        "vol_target_hit": bool(abs(port_vol - target_vol) / target_vol < 0.5),
    }


# ============================================================================
# 7. RISK-CONTROLLED EQUITY STRATEGY (COMPOSITE)
# ============================================================================

def risk_controlled_equity(equity_returns: np.ndarray,
                           safe_returns: np.ndarray,
                           initial_capital: float = 100000) -> dict:
    """Composite risk-controlled equity strategy.

    Combines CPPI-style floor protection, drawdown control,
    and volatility targeting into a unified allocation framework.

    equity_returns: (n_periods,) equity returns
    safe_returns: (n_periods,) safe asset returns
    initial_capital: starting capital"""
    equity_returns = np.asarray(equity_returns, dtype=float)
    safe_returns = np.asarray(safe_returns, dtype=float)
    n = len(equity_returns)

    wealth = np.zeros(n + 1)
    floor = np.zeros(n + 1)
    exposure = np.zeros(n)
    components = {}

    wealth[0] = initial_capital
    floor[0] = initial_capital * 0.80

    for t in range(n):
        # CPPI component: cushion-based exposure
        cushion = wealth[t] - floor[t]
        cppi_exposure = 3.0 * cushion / wealth[t] if wealth[t] > 0 else 0
        cppi_exposure = min(1.5, max(0, cppi_exposure))

        # Drawdown component
        peak = np.max(wealth[:t + 1]) if t > 0 else initial_capital
        current_dd = (peak - wealth[t]) / peak if peak > 0 else 0
        dd_exposure = max(0, 1 - current_dd / 0.20)

        # Volatility targeting component
        if t > 0:
            if t >= 20:
                window = equity_returns[t - 20:t]
            else:
                window = equity_returns[:t]
            eq_vol = np.std(window, ddof=1) * math.sqrt(252) if len(window) > 1 else 0.15
            vol_exposure = min(1.5, max(0, 0.10 / eq_vol)) if eq_vol > 0 else 1.0
        else:
            vol_exposure = 1.0

        # Combine: take the minimum exposure (most conservative)
        exposure[t] = min(cppi_exposure, dd_exposure * vol_exposure)
        exposure[t] = max(0, exposure[t])

        components['cppi'] = cppi_exposure
        components['drawdown'] = dd_exposure
        components['vol_target'] = vol_exposure

        # allocate
        risky = wealth[t] * exposure[t]
        safe = wealth[t] - risky
        wealth[t + 1] = risky * (1 + equity_returns[t]) + safe * (1 + safe_returns[t])

        # floor grows at safe rate
        floor[t + 1] = floor[t] * (1 + safe_returns[t])

    final_wealth = wealth[-1]
    total_return = final_wealth / initial_capital - 1
    equity_return = np.prod(1 + equity_returns) - 1

    port_ret = np.diff(wealth) / wealth[:-1]
    sharpe = port_ret.mean() / port_ret.std(ddof=1) * math.sqrt(252) if port_ret.std(ddof=1) > 0 else 0
    max_dd = (wealth - np.maximum.accumulate(wealth)).min() / initial_capital

    breach = wealth < floor
    breach_count = np.sum(breach)

    return {
        "wealth": wealth,
        "floor": floor,
        "exposure": exposure,
        "total_return": float(total_return),
        "equity_return": float(equity_return),
        "sharpe": float(sharpe),
        "max_drawdown": float(max_dd),
        "avg_exposure": float(np.mean(exposure)),
        "breach_count": int(breach_count),
        "floor_protected": bool(breach_count == 0),
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI PORTFOLIO INSURANCE & RISK-CONTROLLED EQUITY — self-test")
    print("=" * 78)

    n_periods = 252

    print(f"\n[1] CPPI (CONSTANT PROPORTION PORTFOLIO INSURANCE)")
    np.random.seed(2026)
    # simulate equity returns with realistic volatility and a crash
    equity_rets = np.random.normal(0.0006, 0.015, n_periods)
    equity_rets[100:105] = -0.03  # market crash

    safe_rets = np.full(n_periods, 0.02 / 252)

    cppi = cppi_strategy(equity_rets, floor_fraction=0.80, multiplier=3.0, initial_capital=100000)
    print(f"  Final wealth: ${cppi['wealth'][-1]:.2f}  "
          f"Return: {cppi['total_return']*100:.2f}%  "
          f"vs Equity: {cppi['equity_return']*100:.2f}%")
    print(f"  Max drawdown: {cppi['max_drawdown']*100:.2f}%  "
          f"Sharpe: {cppi['sharpe']:.2f}")
    print(f"  Floor breaches: {cppi['breach_count']}  "
          f"Floor protected: {cppi['floor_protected']}")
    print(f"  Avg exposure: {np.mean(cppi['exposure'])/100000*100:.1f}%")

    print(f"\n[2] TIPP (TIME-INVARIANT PORTFOLIO PROTECTION)")
    tipp = tipp_strategy(equity_rets, floor_fraction=0.80, multiplier=3.0,
                         ratchet_rate=0.05, initial_capital=100000)
    print(f"  Final wealth: ${tipp['wealth'][-1]:.2f}  "
          f"Return: {tipp['total_return']*100:.2f}%  "
          f"vs Equity: {tipp['equity_return']*100:.2f}%")
    print(f"  Max drawdown: {tipp['max_drawdown']*100:.2f}%  "
          f"Sharpe: {tipp['sharpe']:.2f}")
    print(f"  Floor breaches: {tipp['breach_count']}  "
          f"Floor protected: {tipp['floor_protected']}")
    print(f"  Total ratchet: ${tipp['total_ratchet']:.2f}")

    print(f"\n[3] DRAWDOWN-CONTROLLED ALLOCATION")
    dd_ctrl = drawdown_controlled_allocation(equity_rets, max_drawdown_limit=0.20, base_exposure=1.0)
    print(f"  Final wealth: ${dd_ctrl['wealth'][-1]:.2f}  "
          f"Return: {dd_ctrl['total_return']*100:.2f}%  "
          f"vs Equity: {dd_ctrl['equity_return']*100:.2f}%")
    print(f"  Max drawdown: {dd_ctrl['max_drawdown']*100:.2f}%  "
          f"Sharpe: {dd_ctrl['sharpe']:.2f}")
    print(f"  Avg exposure: {dd_ctrl['avg_exposure']*100:.1f}%")

    print(f"\n[4] DYNAMIC RISK BUDGETING")
    risk_bud = dynamic_risk_budgeting(equity_rets, safe_rets, risk_budget=0.15, initial_capital=100000)
    print(f"  Final wealth: ${risk_bud['wealth'][-1]:.2f}  "
          f"Return: {risk_bud['total_return']*100:.2f}%  "
          f"vs Equity: {risk_bud['equity_return']*100:.2f}%")
    print(f"  Max drawdown: {risk_bud['max_drawdown']*100:.2f}%  "
          f"Sharpe: {risk_bud['sharpe']:.2f}")
    print(f"  Avg exposure: {risk_bud['avg_exposure']*100:.1f}%  "
          f"Avg portfolio vol: {risk_bud['avg_portfolio_vol']*100:.2f}%")

    print(f"\n[5] FLOOR GUARANTEE ANALYSIS")
    # stress test with severe crash
    np.random.seed(42)
    stress_rets = np.random.normal(0.0003, 0.012, n_periods)
    stress_rets[50:60] = -0.04  # severe crash
    stress_rets[150:160] = -0.035  # second crash

    cppi_stress = cppi_strategy(stress_rets, floor_fraction=0.80, multiplier=3.0, initial_capital=100000)
    tipp_stress = tipp_strategy(stress_rets, floor_fraction=0.80, multiplier=3.0,
                                ratchet_rate=0.05, initial_capital=100000)

    fg = floor_guarantee_analysis([cppi_stress, tipp_stress], ["CPPI", "TIPP"])
    print(f"  Stress test scenario (2 crashes):")
    for label, stats in fg.items():
        print(f"    {label}: breach_pct={stats['breach_pct']*100:.1f}%  "
              f"max_gap={stats['max_floor_gap']*100:.2f}%  "
              f"return={stats['total_return']*100:.2f}%  "
              f"protected={stats['floor_protected']}")

    print(f"\n[6] VOLATILITY TARGETING")
    vol_target = volatility_targeting(equity_rets, safe_rets, target_vol=0.10, initial_capital=100000)
    print(f"  Final wealth: ${vol_target['wealth'][-1]:.2f}  "
          f"Return: {vol_target['total_return']*100:.2f}%  "
          f"vs Equity: {vol_target['equity_return']*100:.2f}%")
    print(f"  Portfolio vol: {vol_target['portfolio_vol']*100:.2f}%  "
          f"Target: 10.00%  Hit: {vol_target['vol_target_hit']}")
    print(f"  Max drawdown: {vol_target['max_drawdown']*100:.2f}%  "
          f"Sharpe: {vol_target['sharpe']:.2f}")
    print(f"  Avg exposure: {vol_target['avg_exposure']*100:.1f}%")

    print(f"\n[7] RISK-CONTROLLED EQUITY STRATEGY (COMPOSITE)")
    composite = risk_controlled_equity(equity_rets, safe_rets, initial_capital=100000)
    print(f"  Final wealth: ${composite['wealth'][-1]:.2f}  "
          f"Return: {composite['total_return']*100:.2f}%  "
          f"vs Equity: {composite['equity_return']*100:.2f}%")
    print(f"  Max drawdown: {composite['max_drawdown']*100:.2f}%  "
          f"Sharpe: {composite['sharpe']:.2f}")
    print(f"  Avg exposure: {composite['avg_exposure']*100:.1f}%  "
          f"Floor breaches: {composite['breach_count']}")

    print(f"\n[8] PORTFOLIO INSURANCE DASHBOARD")
    strategies = [
        ("CPPI", cppi['total_return'], cppi['max_drawdown'], cppi['sharpe'], cppi['breach_count']),
        ("TIPP", tipp['total_return'], tipp['max_drawdown'], tipp['sharpe'], tipp['breach_count']),
        ("DrawdownCtrl", dd_ctrl['total_return'], dd_ctrl['max_drawdown'], dd_ctrl['sharpe'], 0),
        ("RiskBudget", risk_bud['total_return'], risk_bud['max_drawdown'], risk_bud['sharpe'], 0),
        ("VolTarget", vol_target['total_return'], vol_target['max_drawdown'], vol_target['sharpe'], 0),
        ("Composite", composite['total_return'], composite['max_drawdown'], composite['sharpe'], composite['breach_count']),
    ]
    print(f"  {'Strategy':14s} {'Return':>8s} {'MaxDD':>8s} {'Sharpe':>7s} {'Breach':>7s}")
    print(f"  {'-'*14} {'-'*8} {'-'*8} {'-'*7} {'-'*7}")
    for label, ret, dd, sharpe, breach in strategies:
        print(f"  {label:14s} {ret*100:7.2f}% {dd*100:7.2f}% {sharpe:7.2f} {breach:7d}")
    print(f"\n  Equity benchmark: {cppi['equity_return']*100:.2f}%")
    print(f"  -> Portfolio insurance strategies guarantee a floor")
    print(f"    while participating in equity upside. CPPI allocates")
    print(f"    to risky assets based on the cushion above the floor.")
    print(f"    TIPP ratchets the floor upward to lock in gains.")
    print(f"    Drawdown control reduces exposure as losses deepen.")
    print(f"    Dynamic risk budgeting targets a volatility budget.")
    print(f"    Floor guarantee analysis stress-tests protection.")
    print(f"    Volatility targeting scales exposure to a target vol.")
    print(f"    The composite combines all methods for robust protection.")

    print("\n" + "=" * 78)
    print("  PORTFOLIO INSURANCE & RISK-CONTROLLED EQUITY: CPPI,")
    print("  TIPP, drawdown control, dynamic risk budgeting,")
    print("  floor guarantees, volatility targeting, composite")
    print("  risk-controlled equity. Guaranteeing floors, capturing upside.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
