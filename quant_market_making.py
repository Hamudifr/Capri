#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE MARKET MAKING ENGINE
========================================
This engine covers market making — the business of continuously
quoting both bid and ask prices to earn the spread while managing
the resulting inventory risk. It builds and validates quote
placement strategies, inventory management, spread capture
optimization, and market-maker risk management frameworks.

  1. MARKET MARKET QUOTE PLACEMENT — model how a market maker
     places bid and ask quotes around a mid-price. Compute the
     spread, quote placement offsets, and the resulting order
     arrival and fill dynamics.

  2. INVENTORY MANAGEMENT — manage the inventory position
     accumulated from filling quotes. Compute inventory drift,
     skew, and the cost of inventory imbalance over time.

  3. SPREAD CAPTURE OPTIMIZATION — optimize the spread width
     and quote placement to maximize spread capture while
     balancing fill rate and inventory risk.

  4. ORDER FLOW MODELING — model the order flow that a market
     maker receives. Distinguish market orders (that fill
     quotes) from limit orders (that add to the book).

  5. INVENTORY RISK MODELING — model the risk of holding
     inventory. Compute the P&L volatility, inventory
     liquidation cost, and risk-adjusted spread capture.

  6. QUOTE ADAPTATION STRATEGY — adapt quote placement
     dynamically based on inventory position, volatility, and
     order flow imbalance. Compute the adaptation logic and
     resulting performance.

  7. MARKET MAKER COMPETITION — model competition between
     multiple market makers. Compute how competition affects
     spread compression, fill rates, and profitability.

  8. MARKET MAKING DASHBOARD — quote placement, inventory
     management, spread capture, order flow, inventory risk,
     quote adaptation, competition.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. MARKET MAKER QUOTE PLACEMENT
# ============================================================================

def quote_placement_model(mid_price: np.ndarray,
                          tick_size: float = 0.01,
                          base_spread_ticks: int = 2) -> dict:
    """Model market maker quote placement.

    mid_price: (n_periods,) mid-price path
    tick_size: minimum price increment
    base_spread_ticks: base spread in ticks"""
    mid_price = np.asarray(mid_price, dtype=float)
    n = len(mid_price)

    # bid and ask prices
    bid = mid_price - base_spread_ticks / 2 * tick_size
    ask = mid_price + base_spread_ticks / 2 * tick_size
    spread = ask - bid
    spread_ticks = spread / tick_size

    # spread value relative to mid
    spread_pct = spread / mid_price

    # mid-price movement
    price_changes = np.diff(mid_price) / mid_price[:-1]

    # quote midpoint (average of bid and ask)
    quote_mid = (bid + ask) / 2

    # quote offset from mid (0 = symmetric)
    bid_offset = (mid_price - bid) / mid_price
    ask_offset = (ask - mid_price) / mid_price

    # spread capture per unit traded
    spread_capture = spread / mid_price

    return {
        "bid": bid,
        "ask": ask,
        "spread": spread,
        "spread_ticks": spread_ticks,
        "spread_pct": spread_pct,
        "quote_mid": quote_mid,
        "bid_offset": bid_offset,
        "ask_offset": ask_offset,
        "price_changes": price_changes,
        "spread_capture": spread_capture,
    }


# ============================================================================
# 2. INVENTORY MANAGEMENT
# ============================================================================

def inventory_management(mid_price: np.ndarray,
                         bid_fills: np.ndarray,
                         ask_fills: np.ndarray,
                         initial_inventory: float = 0.0) -> dict:
    """Model market maker inventory management.

    Track inventory from bid and ask fills.

    mid_price: (n_periods,) mid-price path
    bid_fills: (n_periods,) volume filled on bid (buying)
    ask_fills: (n_periods,) volume filled on ask (selling)
    initial_inventory: starting inventory"""
    mid_price = np.asarray(mid_price, dtype=float)
    bid_fills = np.asarray(bid_fills, dtype=float)
    ask_fills = np.asarray(ask_fills, dtype=float)
    n = len(mid_price)

    # inventory path
    inventory = np.zeros(n)
    inventory[0] = initial_inventory

    for t in range(1, n):
        inventory[t] = inventory[t - 1] + bid_fills[t] - ask_fills[t]

    # inventory value (mark-to-market)
    inventory_value = inventory * mid_price

    # inventory drift
    inventory_drift = np.diff(inventory)

    # inventory skew (signed bias)
    total_fills = bid_fills + ask_fills
    inventory_skew = (bid_fills - ask_fills) / (total_fills + 1e-9)

    # inventory mean and std
    inventory_mean = np.mean(inventory)
    inventory_std = np.std(inventory, ddof=1)

    # max inventory
    max_inventory = np.max(np.abs(inventory))

    # liquidation cost (cost to unwind at bid)
    liquidation_cost = max_inventory * np.mean(mid_price) * 0.001  # 10 bps

    # P&L from inventory (mark-to-market)
    pnl = np.diff(inventory_value) - (bid_fills[1:] - ask_fills[1:]) * mid_price[1:]
    # Actually: P&L = spread captured - inventory holding cost
    spread_captured = (bid_fills[1:] + ask_fills[1:]) * 0.02  # 2 ticks spread

    # inventory holding cost (opportunity cost of capital)
    holding_cost = np.abs(inventory[1:]) * mid_price[1:] * 0.0002 / 252  # 20bps annual

    net_pnl = spread_captured - holding_cost

    return {
        "inventory": inventory,
        "inventory_value": inventory_value,
        "inventory_drift": inventory_drift,
        "inventory_skew": inventory_skew,
        "inventory_mean": float(inventory_mean),
        "inventory_std": float(inventory_std),
        "max_inventory": float(max_inventory),
        "liquidation_cost": float(liquidation_cost),
        "spread_captured": float(np.sum(spread_captured)),
        "holding_cost": float(np.sum(holding_cost)),
        "net_pnl": float(np.sum(net_pnl)),
        "avg_inventory": float(np.mean(np.abs(inventory))),
    }


# ============================================================================
# 3. SPREAD CAPTURE OPTIMIZATION
# ============================================================================

def spread_capture_optimization(mid_price: np.ndarray,
                                tick_size: float = 0.01,
                                max_spread_ticks: int = 10) -> dict:
    """Optimize spread width and quote placement.

    For different spread widths, compute the fill rate (which
    depends on spread) and the per-trade spread capture.

    mid_price: (n_periods,) mid-price path
    tick_size: minimum price increment
    max_spread_ticks: maximum spread to consider"""
    mid_price = np.asarray(mid_price, dtype=float)
    n = len(mid_price)

    # simulate order flow: tighter spread = more fills
    np.random.seed(2026)

    results = []
    for spread_ticks in range(1, max_spread_ticks + 1):
        spread = spread_ticks * tick_size
        spread_pct = spread / np.mean(mid_price)

        # fill rate: tighter spread = more fills
        # fill_prob ~ 1 / (1 + spread_ticks * 0.5)
        base_fill_rate = 1.0 / (1 + spread_ticks * 0.3)

        # per-trade capture
        per_trade_capture = spread / np.mean(mid_price)

        # expected capture per period = fill_rate * per_trade_capture
        expected_capture = base_fill_rate * per_trade_capture

        # inventory risk (wider spread = less fill, less inventory)
        inventory_risk = base_fill_rate * 0.001  # rough proxy

        # net capture (adjusted for inventory risk)
        net_capture = expected_capture - inventory_risk

        results.append({
            "spread_ticks": spread_ticks,
            "spread_pct": float(spread_pct * 100),
            "fill_rate": float(base_fill_rate),
            "per_trade_capture": float(per_trade_capture * 100),
            "expected_capture": float(expected_capture * 100),
            "inventory_risk": float(inventory_risk * 100),
            "net_capture": float(net_capture * 100),
        })

    best = max(results, key=lambda x: x["net_capture"])

    return {
        "results": results,
        "best_spread_ticks": best["spread_ticks"],
        "best_net_capture": best["net_capture"],
        "best_fill_rate": best["fill_rate"],
        "best_spread_pct": best["spread_pct"],
    }


# ============================================================================
# 4. ORDER FLOW MODELING
# ============================================================================

def order_flow_model(mid_price: np.ndarray,
                     bid_volume: np.ndarray,
                     ask_volume: np.ndarray,
                     market_order_prob: float = 0.4) -> dict:
    """Model the order flow a market maker receives.

    mid_price: (n_periods,) mid-price path
    bid_volume: (n_periods,) total bid volume (limit orders)
    ask_volume: (n_periods,) total ask volume (limit orders)
    market_order_prob: probability that an incoming order is
                       a market order (vs limit)"""
    mid_price = np.asarray(mid_price, dtype=float)
    bid_volume = np.asarray(bid_volume, dtype=float)
    ask_volume = np.asarray(ask_volume, dtype=float)
    n = len(mid_price)

    np.random.seed(2026)

    # market orders that hit the market maker's quotes
    # market buy orders hit the ask, market sell orders hit the bid
    market_buy_prob = market_order_prob * ask_volume / (bid_volume + ask_volume + 1e-9)
    market_sell_prob = market_order_prob * bid_volume / (bid_volume + ask_volume + 1e-9)

    # expected market order sizes
    market_buy_size = np.random.poisson(100, n) * market_buy_prob
    market_sell_size = np.random.poisson(100, n) * market_sell_prob

    # limit orders add to the book (not filled immediately)
    limit_bid_add = bid_volume * (1 - market_order_prob)
    limit_ask_add = ask_volume * (1 - market_order_prob)

    # order flow imbalance (market orders)
    flow_imbalance = (market_buy_size - market_sell_size) / (market_buy_size + market_sell_size + 1e-9)

    # net flow
    net_flow = market_buy_size - market_sell_size

    # mid-price changes
    price_changes = np.diff(mid_price) / mid_price[:-1]

    # correlation between flow and price changes
    if len(net_flow) > 1 and len(price_changes) > 1:
        n_corr = min(len(net_flow), len(price_changes))
        flow_price_corr = np.corrcoef(net_flow[:n_corr], price_changes[:n_corr])[0, 1]
    else:
        flow_price_corr = 0

    return {
        "market_buy_size": market_buy_size,
        "market_sell_size": market_sell_size,
        "limit_bid_add": limit_bid_add,
        "limit_ask_add": limit_ask_add,
        "flow_imbalance": flow_imbalance,
        "net_flow": net_flow,
        "flow_price_corr": float(flow_price_corr),
        "avg_buy_size": float(np.mean(market_buy_size)),
        "avg_sell_size": float(np.mean(market_sell_size)),
        "total_buy": float(np.sum(market_buy_size)),
        "total_sell": float(np.sum(market_sell_size)),
    }


# ============================================================================
# 5. INVENTORY RISK MODELING
# ============================================================================

def inventory_risk_model(mid_price: np.ndarray,
                         inventory: np.ndarray,
                         tick_size: float = 0.01) -> dict:
    """Model the risk of holding market maker inventory.

    mid_price: (n_periods,) mid-price path
    inventory: (n_periods,) inventory position
    tick_size: minimum price increment"""
    mid_price = np.asarray(mid_price, dtype=float)
    inventory = np.asarray(inventory, dtype=float)

    price_changes = np.diff(mid_price) / mid_price[:-1]

    # P&L from inventory (value change)
    inventory_value = inventory * mid_price
    inventory_pnl = np.diff(inventory_value)

    # P&L volatility
    pnl_vol = np.std(inventory_pnl, ddof=1) if len(inventory_pnl) > 1 else 0
    pnl_vol_annualized = pnl_vol * math.sqrt(252)

    # inventory risk per unit
    # risk = |inventory| * price_vol
    price_vol = np.std(price_changes, ddof=1) * math.sqrt(252) if len(price_changes) > 1 else 0
    inventory_risk = np.abs(inventory[1:]) * mid_price[1:] * price_vol

    # liquidation cost (bid-ask spread when unwinding)
    liquidation_cost = np.abs(inventory[1:]) * mid_price[1:] * 0.001  # 10 bps

    # max inventory exposure
    max_exposure = np.max(np.abs(inventory_value))

    # VaR (95%) of inventory P&L
    if len(inventory_pnl) > 1:
        var_95 = np.percentile(inventory_pnl, 5)
    else:
        var_95 = 0

    # expected shortfall (worst 5%)
    if len(inventory_pnl) > 1:
        es_5 = inventory_pnl[inventory_pnl <= var_95].mean() if np.sum(inventory_pnl <= var_95) > 0 else var_95
    else:
        es_5 = 0

    # Sharpe of inventory P&L
    sharpe = inventory_pnl.mean() / inventory_pnl.std(ddof=1) * math.sqrt(252) if inventory_pnl.std(ddof=1) > 0 else 0

    return {
        "inventory_pnl": inventory_pnl,
        "pnl_vol": float(pnl_vol),
        "pnl_vol_annualized": float(pnl_vol_annualized),
        "price_vol": float(price_vol),
        "inventory_risk": float(np.mean(inventory_risk)),
        "liquidation_cost": float(np.sum(liquidation_cost)),
        "max_exposure": float(max_exposure),
        "var_95": float(var_95),
        "expected_shortfall": float(es_5),
        "sharpe": float(sharpe),
        "avg_risk": float(np.mean(inventory_risk)),
    }


# ============================================================================
# 6. QUOTE ADAPTATION STRATEGY
# ============================================================================

def quote_adaptation_strategy(mid_price: np.ndarray,
                              market_buy_size: np.ndarray,
                              market_sell_size: np.ndarray,
                              tick_size: float = 0.01,
                              base_spread_ticks: int = 2,
                              max_inventory: float = 5000) -> dict:
    """Adaptive quote placement strategy.

    Adjust spread width and quote offsets based on inventory
    position, volatility, and order flow imbalance.

    mid_price: (n_periods,) mid-price path
    market_buy_size: (n_periods,) market buy sizes
    market_sell_size: (n_periods,) market sell sizes
    tick_size: minimum price increment
    base_spread_ticks: base spread in ticks
    max_inventory: max desired inventory"""
    mid_price = np.asarray(mid_price, dtype=float)
    market_buy_size = np.asarray(market_buy_size, dtype=float)
    market_sell_size = np.asarray(market_sell_size, dtype=float)
    n = len(mid_price)

    # track inventory
    inventory = np.zeros(n)
    bid_prices = np.zeros(n)
    ask_prices = np.zeros(n)
    spread_ticks_arr = np.zeros(n)
    spread_captures = np.zeros(n)
    pnl = np.zeros(n)

    for t in range(n):
        # current inventory
        if t > 0:
            inventory[t] = inventory[t - 1] + market_buy_size[t] - market_sell_size[t]

        # adapt spread based on inventory
        inventory_ratio = abs(inventory[t]) / max_inventory if max_inventory > 0 else 0

        # wider spread when inventory is high
        spread_ticks = base_spread_ticks * (1 + inventory_ratio * 2)
        spread_ticks = min(spread_ticks, 10)
        spread_ticks = max(spread_ticks, 1)
        spread_ticks_arr[t] = spread_ticks

        # adjust quote offset based on inventory direction
        # if long inventory, move bid down and ask up (steer away)
        inventory_bias = inventory[t] / max_inventory if max_inventory > 0 else 0

        bid_offset = (spread_ticks / 2) - inventory_bias * 2
        ask_offset = (spread_ticks / 2) + inventory_bias * 2
        bid_offset = max(0, bid_offset)
        ask_offset = max(0, ask_offset)

        bid_prices[t] = mid_price[t] - bid_offset * tick_size
        ask_prices[t] = mid_price[t] + ask_offset * tick_size

        # spread capture from fills
        spread = ask_prices[t] - bid_prices[t]
        total_fills = market_buy_size[t] + market_sell_size[t]
        spread_capture = total_fills * spread
        spread_captures[t] = spread_capture

        # P&L: spread capture - inventory holding cost
        holding_cost = abs(inventory[t]) * mid_price[t] * 0.0002 / 252
        pnl[t] = spread_capture - holding_cost

    total_pnl = np.sum(pnl)
    total_spread = np.sum(spread_captures)
    avg_spread_ticks = np.mean(spread_ticks_arr)
    max_inv = np.max(np.abs(inventory))

    sharpe = pnl.mean() / pnl.std(ddof=1) * math.sqrt(252) if pnl.std(ddof=1) > 0 else 0
    max_dd = (pnl - np.maximum.accumulate(pnl)).min() if len(pnl) > 0 else 0

    return {
        "inventory": inventory,
        "bid_prices": bid_prices,
        "ask_prices": ask_prices,
        "spread_ticks": spread_ticks_arr,
        "spread_captures": spread_captures,
        "pnl": pnl,
        "total_pnl": float(total_pnl),
        "total_spread": float(total_spread),
        "avg_spread_ticks": float(avg_spread_ticks),
        "max_inventory": float(max_inv),
        "sharpe": float(sharpe),
        "max_drawdown": float(max_dd),
    }


# ============================================================================
# 7. MARKET MAKER COMPETITION
# ============================================================================

def market_maker_competition(mid_price: np.ndarray,
                             n_competitors: int = 3,
                             tick_size: float = 0.01) -> dict:
    """Model competition between multiple market makers.

    mid_price: (n_periods,) mid-price path
    n_competitors: number of competing market makers
    tick_size: minimum price increment"""
    mid_price = np.asarray(mid_price, dtype=float)
    n = len(mid_price)

    np.random.seed(2026)

    # each competitor has a different base spread and fill rate
    competitor_results = []

    for c in range(n_competitors):
        # each competitor chooses a spread (lower = more competitive)
        spread_ticks = 1 + c  # first is most aggressive
        fill_rate = 1.0 / (1 + spread_ticks * 0.3)
        spread = spread_ticks * tick_size

        # simulate fills
        fills = np.random.poisson(200 * fill_rate, n)
        spread_capture = fills * spread

        # inventory
        inventory = np.cumsum(np.random.choice([-1, 1], n, p=[0.5, 0.5]) * fills * 0.1)
        holding_cost = np.abs(inventory) * mid_price * 0.0002 / 252
        net_pnl = spread_capture - holding_cost

        competitor_results.append({
            "spread_ticks": spread_ticks,
            "fill_rate": float(fill_rate),
            "total_pnl": float(np.sum(net_pnl)),
            "total_fills": int(np.sum(fills)),
            "avg_spread": float(np.mean(spread_capture)),
            "max_inventory": float(np.max(np.abs(inventory))),
        })

    # market spread compression: tightest competitor sets the spread
    market_spread = min(r["spread_ticks"] for r in competitor_results)

    # winner (highest PnL)
    winner = max(competitor_results, key=lambda x: x["total_pnl"])

    # total market PnL
    total_market_pnl = sum(r["total_pnl"] for r in competitor_results)

    return {
        "competitors": competitor_results,
        "market_spread_ticks": market_spread,
        "winner_spread": winner["spread_ticks"],
        "winner_pnl": winner["total_pnl"],
        "total_market_pnl": float(total_market_pnl),
        "n_competitors": n_competitors,
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI QUANTITATIVE MARKET MAKING — self-test")
    print("=" * 78)

    n_periods = 200

    print(f"\n[1] MARKET MAKER QUOTE PLACEMENT")
    np.random.seed(2026)
    mid = np.zeros(n_periods)
    mid[0] = 100.0
    for t in range(1, n_periods):
        mid[t] = mid[t - 1] * (1 + np.random.normal(0, 0.001))

    qp = quote_placement_model(mid, tick_size=0.01, base_spread_ticks=2)
    print(f"  Avg spread: {qp['spread'].mean()*100:.3f}%  "
          f"({qp['spread_ticks'].mean():.1f} ticks)")
    print(f"  Avg bid offset: {qp['bid_offset'].mean()*100:.3f}%  "
          f"Ask offset: {qp['ask_offset'].mean()*100:.3f}%")
    print(f"  Spread capture: {qp['spread_capture'].mean()*100:.4f}% per trade")

    print(f"\n[2] INVENTORY MANAGEMENT")
    np.random.seed(2026)
    bid_fills = np.clip(np.random.poisson(100, n_periods), 0, None)
    ask_fills = np.clip(np.random.poisson(100, n_periods), 0, None)

    im = inventory_management(mid, bid_fills, ask_fills, initial_inventory=0)
    print(f"  Avg inventory: {im['avg_inventory']:.1f}  "
          f"Max inventory: {im['max_inventory']:.1f}")
    print(f"  Spread captured: ${im['spread_captured']:.2f}  "
          f"Holding cost: ${im['holding_cost']:.2f}")
    print(f"  Net P&L: ${im['net_pnl']:.2f}  "
          f"Liquidation cost: ${im['liquidation_cost']:.2f}")
    print(f"  Inventory skew (avg): {im['inventory_skew'].mean():.3f}")

    print(f"\n[3] SPREAD CAPTURE OPTIMIZATION")
    sc = spread_capture_optimization(mid, tick_size=0.01, max_spread_ticks=8)
    print(f"  {'Ticks':>5s} {'Spread%':>8s} {'FillRate':>8s} {'Capture%':>9s} {'Net%':>7s}")
    for r in sc["results"]:
        print(f"  {r['spread_ticks']:5d} {r['spread_pct']:8.3f} {r['fill_rate']:8.3f} "
              f"{r['expected_capture']:9.4f} {r['net_capture']:7.4f}")
    print(f"  Best spread: {sc['best_spread_ticks']} ticks  "
          f"Net capture: {sc['best_net_capture']:.4f}%  "
          f"Fill rate: {sc['best_fill_rate']:.3f}")

    print(f"\n[4] ORDER FLOW MODELING")
    bid_vol = np.clip(np.random.poisson(1000, n_periods), 100, None)
    ask_vol = np.clip(np.random.poisson(1000, n_periods), 100, None)

    of = order_flow_model(mid, bid_vol, ask_vol, market_order_prob=0.4)
    print(f"  Avg market buy: {of['avg_buy_size']:.1f}  "
          f"Avg market sell: {of['avg_sell_size']:.1f}")
    print(f"  Total buy: {of['total_buy']:.0f}  Total sell: {of['total_sell']:.0f}")
    print(f"  Flow-price correlation: {of['flow_price_corr']:.3f}")
    print(f"  Avg flow imbalance: {of['flow_imbalance'].mean():.3f}")

    print(f"\n[5] INVENTORY RISK MODELING")
    # generate inventory from order flow
    np.random.seed(2026)
    inventory = np.cumsum(np.random.choice([-1, 1], n_periods, p=[0.5, 0.5]) * np.random.poisson(50, n_periods))

    ir = inventory_risk_model(mid, inventory, tick_size=0.01)
    print(f"  P&L volatility (ann): {ir['pnl_vol_annualized']:.2f}")
    print(f"  Price vol (ann): {ir['price_vol']*100:.2f}%")
    print(f"  Max exposure: ${ir['max_exposure']:.2f}")
    print(f"  VaR (95%): ${ir['var_95']:.2f}  "
          f"Expected shortfall: ${ir['expected_shortfall']:.2f}")
    print(f"  Liquidation cost: ${ir['liquidation_cost']:.2f}  "
          f"Inventory Sharpe: {ir['sharpe']:.2f}")

    print(f"\n[6] QUOTE ADAPTATION STRATEGY")
    np.random.seed(2026)
    market_buy = np.clip(np.random.poisson(100, n_periods), 0, None)
    market_sell = np.clip(np.random.poisson(100, n_periods), 0, None)

    qa = quote_adaptation_strategy(mid, market_buy, market_sell,
                                   tick_size=0.01, base_spread_ticks=2, max_inventory=5000)
    print(f"  Total P&L: ${qa['total_pnl']:.2f}  "
          f"Total spread: ${qa['total_spread']:.2f}")
    print(f"  Avg spread: {qa['avg_spread_ticks']:.1f} ticks  "
          f"Max inventory: {qa['max_inventory']:.1f}")
    print(f"  Sharpe: {qa['sharpe']:.2f}  Max DD: ${qa['max_drawdown']:.2f}")

    print(f"\n[7] MARKET MAKER COMPETITION")
    mc = market_maker_competition(mid, n_competitors=3, tick_size=0.01)
    print(f"  Competitors: {mc['n_competitors']}  Market spread: {mc['market_spread_ticks']} ticks")
    print(f"  {'MM':>3s} {'Spread':>6s} {'FillRate':>8s} {'PnL':>10s} {'Fills':>6s}")
    for i, c in enumerate(mc["competitors"]):
        print(f"  MM{i+1:2d} {c['spread_ticks']:6d} {c['fill_rate']:8.3f} "
              f"{c['total_pnl']:10.2f} {c['total_fills']:6d}")
    print(f"  Winner: MM with spread {mc['winner_spread']} ticks  "
          f"PnL: ${mc['winner_pnl']:.2f}")
    print(f"  Total market PnL: ${mc['total_market_pnl']:.2f}")

    print(f"\n[8] MARKET MAKING DASHBOARD")
    print(f"  Quote placement: spread={qp['spread'].mean()*100:.3f}%  "
          f"capture={qp['spread_capture'].mean()*100:.4f}%")
    print(f"  Inventory mgmt: net_pnl=${im['net_pnl']:.2f}  "
          f"max_inv={im['max_inventory']:.1f}  skew={im['inventory_skew'].mean():.3f}")
    print(f"  Spread opt: best={sc['best_spread_ticks']} ticks  "
          f"net_capture={sc['best_net_capture']:.4f}%")
    print(f"  Order flow: buy={of['total_buy']:.0f} sell={of['total_sell']:.0f}  "
          f"corr={of['flow_price_corr']:.3f}")
    print(f"  Inventory risk: VaR=${ir['var_95']:.2f}  "
          f"max_exp=${ir['max_exposure']:.2f}  Sharpe={ir['sharpe']:.2f}")
    print(f"  Quote adaptation: PnL=${qa['total_pnl']:.2f}  "
          f"Sharpe={qa['sharpe']:.2f}  avg_spread={qa['avg_spread_ticks']:.1f}")
    print(f"  Competition: winner=MM{mc['competitors'].index(max(mc['competitors'], key=lambda x: x['total_pnl']))+1}  "
          f"market_spread={mc['market_spread_ticks']} ticks")
    print(f"  -> Market making earns the bid-ask spread by")
    print(f"    continuously quoting both sides. Quote placement")
    print(f"    sets the spread and offsets. Inventory management")
    print(f"    tracks the position from fills. Spread capture")
    print(f"    optimization balances fill rate and capture. Order")
    print(f"    flow modeling separates market and limit orders.")
    print(f"    Inventory risk models holding cost and VaR. Quote")
    print(f"    adaptation adjusts dynamically. Competition drives")
    print(f"    spread compression and profitability.")

    print("\n" + "=" * 78)
    print("  MARKET MAKING: quote placement, inventory management,")
    print("  spread capture optimization, order flow, inventory")
    print("  risk, quote adaptation, competition. Quoting both")
    print("  sides, managing inventory, capturing the spread.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
