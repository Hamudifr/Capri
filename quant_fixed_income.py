#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE FIXED INCOME & INTEREST RATE MODELING ENGINE
===============================================================
This engine covers quantitative methods for fixed income markets —
bond pricing, yield curve modeling, duration/convexity, credit
spread analysis, and rate-sensitive investment strategies.

  1. BOND PRICING & YIELD CURVE MODELING — price bonds using
     discount curves. Model yield curves with Nelson-Siegel
     and Svensson parametric forms. Compute clean/dirty prices.

  2. DURATION & CONVEXITY — compute Macaulay, modified, and
     effective duration. Analyze convexity and its impact on
     bond price sensitivity to rate changes.

  3. CREDIT SPREAD ANALYSIS — model credit spreads across
     rating categories. Analyze spread dynamics, default
     probability, and recovery. Credit risk premium.

  4. RATE-SENSITIVE STRATEGIES — build and test strategies
     for interest rate environments: steepeners, flatteners,
     bull/bear spread trades, and carry strategies.

  5. YIELD CURVE FORECASTING — model yield curve evolution
     using principal component analysis (PCA) on curve changes.
     Forecast curve shifts and their impact on bond portfolios.

  6. MORTGAGE & PREPAYMENT MODELING — model mortgage pool
     cash flows with prepayment (PSA) assumptions. Analyze
     mortgage-backed securities (MBS) pricing and OAS.

  7. CARRY & ROLLOWN ANALYSIS — analyze the carry of
     fixed income positions, roll-down effects, and the
     total return decomposition of bond investments.

  8. FIXED INCOME DASHBOARD — bond pricing, duration/convexity,
     credit spreads, rate strategies, curve forecasting,
     MBS modeling, carry analysis.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. BOND PRICING & YIELD CURVE MODELING
# ============================================================================

def nelson_siegel_curve(tenors: np.ndarray,
                        beta0: float, beta1: float,
                        beta2: float, tau: float) -> np.ndarray:
    """Nelson-Siegel yield curve model.

    y(t) = beta0 + beta1 * (1 - exp(-t/tau)) / (t/tau)
           + beta2 * (1 - exp(-t/tau)) / (t/tau) - exp(-t/tau)

    tenors: (n_tenors,) time to maturity (years)
    beta0: long-term level
    beta1: short-term slope
    beta2: curvature
    tau: decay parameter"""
    tenors = np.asarray(tenors, dtype=float)
    t = tenors / tau

    # avoid division by zero
    t_safe = np.where(t == 0, 1e-9, t)

    term1 = (1 - np.exp(-t_safe)) / t_safe
    term2 = term1 - np.exp(-t_safe)

    yields = beta0 + beta1 * term1 + beta2 * term2
    return yields


def bond_price(coupon_rate: float, face_value: float,
               maturity: float, yield_to_maturity: float,
               freq: int = 2) -> dict:
    """Price a coupon bond.

    coupon_rate: annual coupon rate
    face_value: face/par value
    maturity: years to maturity
    yield_to_maturity: YTM (annual)
    freq: coupon frequency per year"""
    n_periods = int(maturity * freq)
    coupon = (coupon_rate * face_value) / freq
    ytm_per_period = yield_to_maturity / freq

    # discount factor
    discount_factors = [1 / (1 + ytm_per_period) ** t for t in range(1, n_periods + 1)]

    # PV of coupons
    pv_coupons = sum(coupon * df for df in discount_factors)

    # PV of face value
    pv_face = face_value * discount_factors[-1]

    price = pv_coupons + pv_face

    # Macaulay duration
    mac_duration = sum(
        t / freq * (coupon * df + (face_value * df if t == n_periods else 0))
        for t, df in enumerate(discount_factors, 1)
    ) / price

    # modified duration
    mod_duration = mac_duration / (1 + ytm_per_period)

    # convexity
    convexity = sum(
        (t / freq) * (t / freq + 1) / (1 + ytm_per_period) ** (t + 2)
        * (coupon * (t < n_periods) + face_value * (t == n_periods))
        for t in range(1, n_periods + 1)
    ) / price

    return {
        "price": price,
        "pv_coupons": pv_coupons,
        "pv_face": pv_face,
        "macaulay_duration": mac_duration,
        "modified_duration": mod_duration,
        "convexity": convexity,
        "n_periods": n_periods,
    }


def yield_curve_analysis(tenors: np.ndarray,
                         yields: np.ndarray) -> dict:
    """Analyze a yield curve: shape, spreads, and term structure.

    tenors: (n_tenors,) maturities in years
    yields: (n_tenors,) corresponding yields"""
    tenors = np.asarray(tenors, dtype=float)
    yields = np.asarray(yields, dtype=float)

    # curve shape metrics
    curve_slope = yields[-1] - yields[0]  # long-short spread
    curvature = 2 * yields[len(yields) // 2] - yields[0] - yields[-1]  # rough curvature

    # term premium
    term_premium = yields[-1] - yields[0]

    # key spreads
    spreads = {}
    for i in range(1, len(tenors)):
        spread = yields[i] - yields[i - 1]
        spreads[f"{tenors[i-1]:.0f}y_to_{tenors[i]:.0f}y"] = spread

    # curve segments
    segments = {
        "short_term": yields[0],
        "medium_term": yields[len(yields) // 2],
        "long_term": yields[-1],
    }

    # inversion check
    is_inverted = yields[0] > yields[-1]

    # yield volatility (proxy: spread between high and low)
    yield_range = np.max(yields) - np.min(yields)

    return {
        "yields": yields,
        "tenors": tenors,
        "curve_slope": float(curve_slope),
        "curvature": float(curvature),
        "term_premium": float(term_premium),
        "spreads": spreads,
        "segments": segments,
        "is_inverted": is_inverted,
        "yield_range": float(yield_range),
    }


# ============================================================================
# 2. DURATION & CONVEXITY
# ============================================================================

def duration_convexity_analysis(coupon_rate: float = 0.04,
                                face_value: float = 100,
                                maturities: list = None,
                                yield_changes: list = None) -> dict:
    """Analyze duration and convexity across maturities and
    yield changes.

    coupon_rate: bond coupon rate
    face_value: bond face value
    maturities: list of maturity years
    yield_changes: list of yield changes to test"""
    if maturities is None:
        maturities = [1, 2, 5, 10, 20, 30]
    if yield_changes is None:
        yield_changes = [-0.02, -0.01, -0.005, 0.005, 0.01, 0.02]

    base_yield = 0.04

    results = {}
    for mat in maturities:
        bond = bond_price(coupon_rate, face_value, mat, base_yield)

        # price changes for different yield shocks
        price_changes = {}
        for dy in yield_changes:
            new_ytm = base_yield + dy
            new_price = bond_price(coupon_rate, face_value, mat, new_ytm)['price']
            actual_change = (new_price - bond['price']) / bond['price']

            # duration-based approximation
            approx_change = -bond['modified_duration'] * dy + 0.5 * bond['convexity'] * dy ** 2

            price_changes[f"{dy:+.2%}"] = {
                "actual": actual_change,
                "approx": approx_change,
                "error": actual_change - approx_change,
            }

        results[f"{mat}y"] = {
            "price": bond['price'],
            "mac_duration": bond['macaulay_duration'],
            "mod_duration": bond['modified_duration'],
            "convexity": bond['convexity'],
            "price_changes": price_changes,
        }

    return results


# ============================================================================
# 3. CREDIT SPREAD ANALYSIS
# ============================================================================

def credit_spread_model(treasury_yields: np.ndarray,
                        credit_yields: dict,
                        ratings: list = None) -> dict:
    """Model credit spreads across rating categories.

    treasury_yields: (n_periods,) risk-free Treasury yields
    credit_yields: dict of rating -> (n_periods,) credit yields
    ratings: list of rating categories"""
    treasury_yields = np.asarray(treasury_yields, dtype=float)
    n = len(treasury_yields)

    if ratings is None:
        ratings = list(credit_yields.keys())

    spread_results = {}
    for rating in ratings:
        if rating not in credit_yields:
            continue
        credit_y = np.asarray(credit_yields[rating], dtype=float)
        spread = credit_y - treasury_yields

        # spread dynamics
        spread_mean = np.mean(spread)
        spread_std = np.std(spread, ddof=1)
        spread_min = np.min(spread)
        spread_max = np.max(spread)

        # default probability (simplified: spread ~ PD * LGD)
        # PD ≈ spread / LGD, with LGD ~ 0.6
        lgd = 0.6
        implied_pd = spread_mean / lgd / 100 if spread_mean > 0 else 0

        # credit risk premium (excess over expected loss)
        risk_premium = spread_mean - implied_pd * lgd * 100

        # spread change (widening or tightening)
        spread_change = spread[-1] - spread[0]

        spread_results[rating] = {
            "spread": spread,
            "mean_spread": spread_mean,
            "std_spread": spread_std,
            "min_spread": spread_min,
            "max_spread": spread_max,
            "spread_change": spread_change,
            "implied_default_prob": implied_pd,
            "credit_risk_premium": risk_premium,
            "yield_level": np.mean(credit_y),
        }

    # spread curve (by rating)
    spread_curve = {
        rating: spread_results[rating]['mean_spread']
        for rating in ratings if rating in spread_results
    }

    # spread correlation (how spreads move together)
    if len(ratings) >= 2:
        spread_matrix = np.array([spread_results[r]['spread'] for r in ratings if r in spread_results])
        if spread_matrix.shape[0] >= 2:
            avg_corr = np.mean(np.corrcoef(spread_matrix))
        else:
            avg_corr = 0
    else:
        avg_corr = 0

    return {
        "spread_results": spread_results,
        "spread_curve": spread_curve,
        "avg_spread_corr": float(avg_corr),
        "widest_spread": max(spread_curve, key=spread_curve.get) if spread_curve else None,
        "tightest_spread": min(spread_curve, key=spread_curve.get) if spread_curve else None,
    }


# ============================================================================
# 4. RATE-SENSITIVE STRATEGIES
# ============================================================================

def rate_strategy_analysis(curve_scenarios: list,
                           strategy_params: dict = None) -> dict:
    """Build and test rate-sensitive trading strategies.

    curve_scenarios: list of dicts with:
        'name': scenario name
        'short_yield': short-term yield
        'long_yield': long-term yield
        'spread': long - short

    strategy_params: parameters for strategies"""
    if strategy_params is None:
        strategy_params = {
            "position_size": 100000,
            "carry_cost": 0.001,
        }

    strategies = {
        "steepener": {
            "description": "Buy long-term, sell short-term (expect spread to widen)",
            "profit_fn": lambda s: s['spread_change'] * strategy_params['position_size'],
        },
        "flattener": {
            "description": "Buy short-term, sell long-term (expect spread to narrow)",
            "profit_fn": lambda s: -s['spread_change'] * strategy_params['position_size'],
        },
        "bull_spread": {
            "description": "Buy long-term, sell short-term (expect rates to fall)",
            "profit_fn": lambda s: s['rate_change'] * strategy_params['position_size'] * 2,
        },
        "bear_spread": {
            "description": "Buy short-term, sell long-term (expect rates to rise)",
            "profit_fn": lambda s: -s['rate_change'] * strategy_params['position_size'] * 2,
        },
        "carry": {
            "description": "Buy long-term, finance at short-term (earn spread)",
            "profit_fn": lambda s: s['spread'] * strategy_params['position_size'],
        },
    }

    results = {}
    for strat_name, strat in strategies.items():
        total_profit = 0
        period_profits = []
        for scenario in curve_scenarios:
            spread_change = scenario.get('spread_change', 0)
            rate_change = scenario.get('rate_change', 0)
            scenario_profit = strat['profit_fn']({
                'spread_change': spread_change,
                'rate_change': rate_change,
                'spread': scenario.get('spread', 0),
            })
            scenario_profit -= strategy_params['carry_cost'] * strategy_params['position_size']
            total_profit += scenario_profit
            period_profits.append(scenario_profit)

        period_profits = np.array(period_profits)
        sharpe = period_profits.mean() / period_profits.std(ddof=1) * math.sqrt(252) if period_profits.std(ddof=1) > 0 else 0

        results[strat_name] = {
            "description": strat['description'],
            "total_profit": total_profit,
            "avg_profit": np.mean(period_profits),
            "sharpe": sharpe,
            "win_rate": np.mean(period_profits > 0),
        }

    return results


# ============================================================================
# 5. YIELD CURVE FORECASTING (PCA)
# ============================================================================

def yield_curve_pca(curve_history: np.ndarray) -> dict:
    """Forecast yield curve using PCA on curve changes.

    curve_history: (n_periods, n_tenors) yield curve history
    Each row is a yield curve observation"""
    curve_history = np.asarray(curve_history, dtype=float)
    n_periods, n_tenors = curve_history.shape

    # compute changes
    curve_changes = np.diff(curve_history, axis=0)

    # PCA on curve changes
    mean_changes = np.mean(curve_changes, axis=0)
    centered = curve_changes - mean_changes

    # SVD
    U, S, Vt = np.linalg.svd(centered, full_matrices=False)

    # variance explained
    explained = (S ** 2) / np.sum(S ** 2)

    # loadings (principal components)
    loadings = Vt[:3]  # top 3 components

    # reconstruct curves using top 3 PCs
    recon = np.zeros_like(centered)
    for i in range(min(3, n_tenors)):
        recon += U[:, i:i + 1] * S[i] * Vt[i:i + 1]

    # residual variance
    residual_var = np.var(centered - recon, axis=0).mean()

    # PC interpretation
    # PC1: parallel shift (all tenors move together)
    # PC2: slope change (short vs long)
    # PC3: curvature change

    pc_interpretation = {}
    for i in range(min(3, n_tenors)):
        loading = loadings[i]
        # parallel component: sum of loadings
        parallel = np.sum(loading) / n_tenors
        # slope: difference between long and short
        slope = loading[-1] - loading[0]
        pc_interpretation[f"PC{i+1}"] = {
            "parallel_weight": float(parallel),
            "slope_weight": float(slope),
            "variance_explained": float(explained[i]),
        }

    # forecast: project recent changes onto PCs
    if n_periods > 5:
        recent = curve_changes[-5:].mean(axis=0)
        forecast_pc = []
        for i in range(min(3, n_tenors)):
            forecast_pc.append(np.dot(recent, loadings[i]) * loadings[i])

        forecast_change = np.sum(forecast_pc, axis=0)
        forecast_curve = curve_history[-1] + forecast_change
    else:
        forecast_curve = curve_history[-1]

    return {
        "variance_explained": explained[:3],
        "loadings": loadings,
        "pc_interpretation": pc_interpretation,
        "forecast_curve": forecast_curve,
        "last_curve": curve_history[-1],
        "residual_var": float(residual_var),
    }


# ============================================================================
# 6. MORTGAGE & PREPAYMENT MODELING
# ============================================================================

def mortgage_prepayment_model(original_principal: float,
                              interest_rate: float,
                              loan_term: int = 30,
                              psa_rate: float = 1.0,
                              current_rate: float = None,
                              prepayment_model: str = "psa") -> dict:
    """Model mortgage pool cash flows with prepayment.

    original_principal: total mortgage principal
    interest_rate: original mortgage rate
    loan_term: loan term in years
    psa_rate: PSA prepayment rate (percentage of original per year at 100%)
    current_rate: current mortgage rate (for refinancing incentive)
    prepayment_model: 'psa' or 'rational'"""
    if current_rate is None:
        current_rate = interest_rate

    n_months = loan_term * 12
    monthly_rate = interest_rate / 12

    # monthly payment (fully amortizing)
    if monthly_rate > 0:
        monthly_payment = original_principal * (
            monthly_rate * (1 + monthly_rate) ** n_months
        ) / ((1 + monthly_rate) ** n_months - 1)
    else:
        monthly_payment = original_principal / n_months

    # prepayment rate (PSA model)
    # PSA: 0.2% per month for first 30 months, then 6% per year
    monthly_prepay_rates = []
    for m in range(1, n_months + 1):
        if m <= 30:
            psa = 0.002 * m / 30  # ramp up from 0 to 0.2%
        else:
            psa = 0.005  # 6% annual = 0.5% monthly

        # adjust for rate incentive
        if prepayment_model == "rational" and current_rate < interest_rate:
            # lower rates -> more refinancing
            incentive = max(0, (interest_rate - current_rate) / 0.01)
            psa *= (1 + incentive)

        monthly_prepay_rates.append(min(psa * psa_rate, 0.15))  # cap at 15%/month

    # simulate cash flows
    balance = original_principal
    cash_flows = []
    total_interest = 0
    total_principal = 0
    total_prepayment = 0

    for m in range(1, n_months + 1):
        interest = balance * monthly_rate
        scheduled_principal = monthly_payment - interest

        # prepayment
        prepay = balance * monthly_prepay_rates[m - 1]
        prepay = min(prepay, balance - scheduled_principal)

        principal_payment = scheduled_principal + prepay
        cash_flow = monthly_payment + prepay

        balance -= principal_payment
        balance = max(0, balance)

        cash_flows.append(cash_flow)
        total_interest += interest
        total_principal += scheduled_principal
        total_prepayment += prepay

        if balance <= 0:
            break

    # MBS yield (OAS)
    mbs_yield = interest_rate + 0.005  # 50 bps OAS

    # weighted average life (WAL)
    total_cash_flows = sum(cash_flows)
    wal = sum(m * cf for m, cf in enumerate(cash_flows, 1)) / total_cash_flows if total_cash_flows > 0 else 0
    wal_years = wal / 12

    # average life (weighted by PV of cash flows)
    pv_cf = [cf / (1 + mbs_yield / 12) ** m for m, cf in enumerate(cash_flows, 1)]
    total_pv = sum(pv_cf)
    avg_life = sum(m * pv for m, pv in enumerate(pv_cf, 1)) / total_pv if total_pv > 0 else 0
    avg_life_years = avg_life / 12

    # discount cash flows to get price
    pv = sum(cf / (1 + mbs_yield / 12) ** m for m, cf in enumerate(cash_flows, 1))
    price = pv / original_principal

    # conditional prepayment rate (CPR)
    cpr = total_prepayment / original_principal / (len(cash_flows) / 12) if len(cash_flows) > 0 else 0

    return {
        "cash_flows": cash_flows,
        "total_cash_flows": total_cash_flows,
        "total_interest": total_interest,
        "total_prepayment": total_prepayment,
        "wal_years": wal_years,
        "avg_life_years": avg_life_years,
        "cpr": cpr,
        "price": price,
        "monthly_payment": monthly_payment,
        "n_months": len(cash_flows),
    }


# ============================================================================
# 7. CARRY & ROLLDOWN ANALYSIS
# ============================================================================

def carry_rolldown_analysis(bond_positions: list,
                            yield_curve: np.ndarray,
                            tenors: np.ndarray) -> dict:
    """Analyze carry and roll-down returns for bond positions.

    bond_positions: list of dicts with:
        'name': bond name
        'coupon': coupon rate
        'maturity': years to maturity
        'face': face value
    yield_curve: (n_tenors,) yields at each tenor
    tenors: (n_tenors,) tenor points"""
    yield_curve = np.asarray(yield_curve, dtype=float)
    tenors = np.asarray(tenors, dtype=float)

    results = {}
    for bond in bond_positions:
        coupon = bond['coupon']
        maturity = bond['maturity']
        face = bond.get('face', 100)

        # find yield at current maturity (interpolate)
        current_yield = np.interp(maturity, tenors, yield_curve)

        # find yield at maturity one year later (roll-down)
        roll_maturity = max(0, maturity - 1)
        roll_yield = np.interp(roll_maturity, tenors, yield_curve)

        # price at current and rolled
        current_price = bond_price(coupon, face, maturity, current_yield)['price']
        rolled_price = bond_price(coupon, face, roll_maturity, roll_yield)['price'] if roll_maturity > 0 else face

        # carry return (coupon income)
        carry_return = coupon * face / current_price

        # roll-down return (price appreciation from rolling down curve)
        roll_return = (rolled_price - current_price) / current_price

        # total return (carry + roll-down)
        total_return = carry_return + roll_return

        # modified duration
        mod_dur = bond_price(coupon, face, maturity, current_yield)['modified_duration']

        # risk-adjusted return
        risk_adj = total_return / mod_dur

        results[bond['name']] = {
            "coupon": coupon,
            "maturity": maturity,
            "current_yield": current_yield,
            "roll_yield": roll_yield,
            "current_price": current_price,
            "rolled_price": rolled_price,
            "carry_return": carry_return,
            "roll_return": roll_return,
            "total_return": total_return,
            "modified_duration": mod_dur,
            "risk_adjusted": risk_adj,
        }

    return results


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI FIXED INCOME & INTEREST RATE MODELING — self-test")
    print("=" * 78)

    print(f"\n[1] BOND PRICING & YIELD CURVE MODELING")
    tenors = np.array([0.5, 1, 2, 3, 5, 7, 10, 20, 30])
    # Nelson-Siegel parameters
    ns_yields = nelson_siegel_curve(tenors, beta0=0.045, beta1=-0.02, beta2=0.01, tau=2.0)
    curve = yield_curve_analysis(tenors, ns_yields)

    print(f"  Nelson-Siegel curve:")
    print(f"  {'Tenor':6s} {'Yield':>8s}")
    for t, y in zip(tenors, ns_yields):
        print(f"  {t:5.1f}y {y*100:7.3f}%")
    print(f"  Curve slope (10y-0.5y): {curve['curve_slope']*100:.3f}%")
    print(f"  Term premium: {curve['term_premium']*100:.3f}%")
    print(f"  Inverted: {curve['is_inverted']}")

    # bond pricing
    bond = bond_price(coupon_rate=0.04, face_value=100, maturity=10, yield_to_maturity=0.045)
    print(f"\n  Bond (10y, 4% coupon, 4.5% YTM):")
    print(f"  Price: ${bond['price']:.2f}  "
          f"Macaulay dur: {bond['macaulay_duration']:.2f}y  "
          f"Mod dur: {bond['modified_duration']:.2f}")
    print(f"  Convexity: {bond['convexity']:.2f}")

    print(f"\n[2] DURATION & CONVEXITY")
    dc = duration_convexity_analysis(maturities=[1, 2, 5, 10, 20, 30])
    print(f"  {'Maturity':8s} {'Price':>8s} {'MacDur':>7s} {'ModDur':>7s} {'Convex':>7s}")
    for mat, r in dc.items():
        print(f"  {mat:8s} {r['price']:8.2f} {r['mac_duration']:7.2f} "
              f"{r['mod_duration']:7.2f} {r['convexity']:7.2f}")

    # show price change for 10y bond under yield shocks
    r10 = dc['10y']
    print(f"  10y bond price changes under yield shocks:")
    for dy, pc in r10['price_changes'].items():
        print(f"    {dy}: actual={pc['actual']*100:.3f}%  "
              f"approx={pc['approx']*100:.3f}%  "
              f"error={pc['error']*100:.4f}%")

    print(f"\n[3] CREDIT SPREAD ANALYSIS")
    np.random.seed(2026)
    n_periods = 120
    treasury = 0.035 + np.sin(np.arange(n_periods) / 20) * 0.002 + np.random.normal(0, 0.001, n_periods)
    credit_yields = {
        "AAA": treasury + 0.005 + np.random.normal(0, 0.0005, n_periods),
        "AA": treasury + 0.008 + np.random.normal(0, 0.001, n_periods),
        "A": treasury + 0.012 + np.random.normal(0, 0.0015, n_periods),
        "BBB": treasury + 0.020 + np.random.normal(0, 0.0025, n_periods),
        "BB": treasury + 0.035 + np.random.normal(0, 0.004, n_periods),
        "B": treasury + 0.055 + np.random.normal(0, 0.006, n_periods),
    }
    cs = credit_spread_model(treasury, credit_yields)
    print(f"  {'Rating':6s} {'Spread':>8s} {'Std':>7s} {'ImpliedPD':>10s} {'RiskPrem':>9s}")
    for rating, r in cs['spread_results'].items():
        print(f"  {rating:6s} {r['mean_spread']*100:7.2f}% {r['std_spread']*100:6.3f}% "
              f"{r['implied_default_prob']*100:9.2f}% {r['credit_risk_premium']*100:8.3f}%")
    print(f"  Avg spread correlation: {cs['avg_spread_corr']:.3f}")

    print(f"\n[4] RATE-SENSITIVE STRATEGIES")
    scenarios = [
        {"name": "Normal", "short_yield": 0.03, "long_yield": 0.045, "spread": 0.015,
         "spread_change": 0, "rate_change": 0},
        {"name": "Steepening", "short_yield": 0.03, "long_yield": 0.05, "spread": 0.02,
         "spread_change": 0.005, "rate_change": 0.002},
        {"name": "Flattening", "short_yield": 0.035, "long_yield": 0.04, "spread": 0.005,
         "spread_change": -0.005, "rate_change": 0.003},
        {"name": "Rates fall", "short_yield": 0.02, "long_yield": 0.035, "spread": 0.015,
         "spread_change": 0, "rate_change": -0.01},
        {"name": "Rates rise", "short_yield": 0.04, "long_yield": 0.055, "spread": 0.015,
         "spread_change": 0, "rate_change": 0.01},
        {"name": "Bear steepening", "short_yield": 0.04, "long_yield": 0.06, "spread": 0.02,
         "spread_change": 0.005, "rate_change": 0.01},
    ]
    rs = rate_strategy_analysis(scenarios)
    print(f"  {'Strategy':15s} {'TotalProfit':>12s} {'Sharpe':>7s} {'WinRate':>7s}")
    for name, r in rs.items():
        print(f"  {name:15s} ${r['total_profit']:11.0f} {r['sharpe']:7.2f} {r['win_rate']*100:6.1f}%")

    print(f"\n[5] YIELD CURVE FORECASTING (PCA)")
    np.random.seed(2026)
    # generate curve history
    n_periods = 120
    n_tenors = 8
    curve_tenors = np.array([1, 2, 3, 5, 7, 10, 20, 30])
    curve_history = np.zeros((n_periods, n_tenors))
    base_curve = np.array([0.03, 0.032, 0.034, 0.038, 0.042, 0.045, 0.052, 0.055])
    for t in range(n_periods):
        # parallel shift + slope change + noise
        shift = np.random.normal(0, 0.002)
        slope = np.random.normal(0, 0.001) * (curve_tenors - 15) / 15
        noise = np.random.normal(0, 0.0005, n_tenors)
        curve_history[t] = base_curve + shift + slope + noise

    pca = yield_curve_pca(curve_history)
    print(f"  Variance explained: PC1={pca['variance_explained'][0]*100:.1f}%  "
          f"PC2={pca['variance_explained'][1]*100:.1f}%  "
          f"PC3={pca['variance_explained'][2]*100:.1f}%")
    print(f"  PC1 interpretation: parallel={pca['pc_interpretation']['PC1']['parallel_weight']:.3f}  "
          f"slope={pca['pc_interpretation']['PC1']['slope_weight']:.3f}")
    print(f"  PC2 interpretation: parallel={pca['pc_interpretation']['PC2']['parallel_weight']:.3f}  "
          f"slope={pca['pc_interpretation']['PC2']['slope_weight']:.3f}")
    print(f"  Forecast curve vs last:")
    for t, fc, lc in zip(curve_tenors, pca['forecast_curve'], pca['last_curve']):
        print(f"    {t:4.0f}y: last={lc*100:.3f}%  forecast={fc*100:.3f}%  "
              f"change={(fc-lc)*100:+.3f}%")

    print(f"\n[6] MORTGAGE & PREPAYMENT MODELING")
    mbs = mortgage_prepayment_model(original_principal=10000000,
                                    interest_rate=0.045, loan_term=30,
                                    psa_rate=1.0, current_rate=0.035)
    print(f"  Principal: $10M  Rate: 4.5%  Term: 30y  Current rate: 3.5%")
    print(f"  WAL: {mbs['wal_years']:.1f} years  Avg life: {mbs['avg_life_years']:.1f} years")
    print(f"  CPR: {mbs['cpr']*100:.2f}%  Total prepayment: ${mbs['total_prepayment']:,.0f}")
    print(f"  Price: {mbs['price']:.4f}  Monthly payment: ${mbs['monthly_payment']:.0f}")

    print(f"\n[7] CARRY & ROLLDOWN ANALYSIS")
    positions = [
        {"name": "2y Bond", "coupon": 0.035, "maturity": 2, "face": 100},
        {"name": "5y Bond", "coupon": 0.04, "maturity": 5, "face": 100},
        {"name": "10y Bond", "coupon": 0.045, "maturity": 10, "face": 100},
        {"name": "30y Bond", "coupon": 0.05, "maturity": 30, "face": 100},
    ]
    cr = carry_rolldown_analysis(positions, ns_yields, tenors)
    print(f"  {'Bond':12s} {'Carry':>7s} {'RollDn':>7s} {'Total':>7s} {'ModDur':>7s} {'RiskAdj':>7s}")
    for name, r in cr.items():
        print(f"  {name:12s} {r['carry_return']*100:6.3f}% {r['roll_return']*100:6.3f}% "
              f"{r['total_return']*100:6.3f}% {r['modified_duration']:7.2f} "
              f"{r['risk_adjusted']*100:6.4f}%")

    print(f"\n[8] FIXED INCOME DASHBOARD")
    print(f"  Curve: slope={curve['curve_slope']*100:.3f}%  "
          f"term_premium={curve['term_premium']*100:.3f}%")
    print(f"  Bond: price=${bond['price']:.2f}  mod_dur={bond['modified_duration']:.2f}")
    print(f"  Credit: widest={cs['widest_spread']} "
          f"({cs['spread_results'][cs['widest_spread']]['mean_spread']*100:.2f}%)")
    print(f"  Rate strategies: best={max(rs.items(), key=lambda x: x[1]['total_profit'])[0]} "
          f"(${max(r['total_profit'] for r in rs.values()):.0f})")
    print(f"  PCA: PC1={pca['variance_explained'][0]*100:.1f}%  "
          f"residual_var={pca['residual_var']:.6f}")
    print(f"  MBS: WAL={mbs['wal_years']:.1f}y  CPR={mbs['cpr']*100:.2f}%")
    print(f"  Carry: best={max(cr, key=lambda x: cr[x]['total_return'])} "
          f"({max(r['total_return'] for r in cr.values())*100:.3f}%)")
    print(f"  -> Fixed income pricing relies on yield curves and")
    print(f"    discounting. Duration and convexity measure rate")
    print(f"    sensitivity. Credit spreads encode default risk.")
    print(f"    Rate strategies exploit curve changes. PCA forecasts")
    print(f"    curve evolution. MBS modeling captures prepayments.")
    print(f"    Carry and roll-down decompose bond returns.")

    print("\n" + "=" * 78)
    print("  FIXED INCOME & INTEREST RATE MODELING: bond")
    print("  pricing, yield curves, duration/convexity, credit")
    print("  spreads, rate strategies, PCA forecasting, MBS,")
    print("  carry & roll-down. Quantifying the bond market.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
