#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE HIGH-FREQUENCY MARKET MICROSTRUCTURE ENGINE
==============================================================
This engine covers high-frequency market microstructure — the study
of how orders are matched, priced, and how order flow dynamics
create short-term trading opportunities at sub-second timescales.

  1. ORDER FLOW DYNAMICS — model limit order book dynamics,
     order arrival rates, cancellation rates, and book imbalance
     as predictors of short-term price movements.

  2. QUEUE POSITION & ORDER FRONT ANALYSIS — analyze limit
     order queue positions, execution probabilities, and the
     value of being at the front of the queue.

  3. LATENCY ARBITRAGE & TRADE EXECUTION — model the economics
     of latency arbitrage: the cost of speed, cross-venue
     latency, and the profitability of ultra-fast trading.

  4. ORDER FLOW IMBALANCE & PREDICTION — use order flow
     imbalance (buy vs sell pressure) as a predictor of price
     moves. Compute the predictive power of flow imbalance.

  5. MARKET IMPACT AT HIGH FREQUENCY — model short-term price
     impact at the millisecond level: how aggressive orders
     move the book and what the recovery dynamics look like.

  6. ADVERSE SELECTION & INVENTORY RISK — measure adverse
     selection costs and inventory risk for market makers.
     Optimize the bid-ask spread and inventory management.

  7. MICROPRICE DISCOVERY & EFFICIENT PRICE — analyze how
     prices are discovered at the micro level: quote efficiency,
     trade-through rates, and the speed of price adjustment.

  8. HF MICROSTRUCTURE DASHBOARD — order flow, queue position,
     latency arbitrage, flow imbalance, high-freq impact,
     adverse selection, price discovery.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. ORDER FLOW DYNAMICS
# ============================================================================

def order_flow_dynamics(mid_price: np.ndarray,
                        bid_volumes: np.ndarray,
                        ask_volumes: np.ndarray,
                        window: int = 20) -> dict:
    """Model order flow dynamics and book imbalance.

    mid_price: (n_periods,) mid-price path
    bid_volumes: (n_periods,) total bid volume at best level
    ask_volumes: (n_periods,) total ask volume at best level
    window: rolling window for imbalance computation"""
    mid_price = np.asarray(mid_price, dtype=float)
    bid_volumes = np.asarray(bid_volumes, dtype=float)
    ask_volumes = np.asarray(ask_volumes, dtype=float)
    n = len(mid_price)

    # book imbalance
    total_vol = bid_volumes + ask_volumes
    imbalance = (bid_volumes - ask_volumes) / (total_vol + 1e-9)

    # rolling imbalance
    rolling_imbalance = np.zeros(n)
    for t in range(n):
        if t >= window - 1:
            rolling_imbalance[t] = np.mean(imbalance[t - window + 1:t + 1])
        else:
            rolling_imbalance[t] = np.mean(imbalance[:t + 1])

    # order arrival rates
    buy_rate = np.zeros(n)
    sell_rate = np.zeros(n)
    for t in range(1, n):
        buy_rate[t] = bid_volumes[t] - bid_volumes[t - 1]
        sell_rate[t] = ask_volumes[t] - ask_volumes[t - 1]

    # order cancellation rate (proxy: volume changes that aren't trades)
    cancel_rate = np.zeros(n)
    for t in range(1, n):
        vol_change = abs(bid_volumes[t] - bid_volumes[t - 1]) + abs(ask_volumes[t] - ask_volumes[t - 1])
        trade_vol = mid_price[t] / mid_price[t - 1] * 1000  # rough trade volume proxy
        cancel_rate[t] = max(0, vol_change - trade_vol) / (vol_change + 1e-9)

    # predictive power: does imbalance predict next-period return?
    price_changes = np.diff(mid_price) / mid_price[:-1]

    # contemporaneous correlation (both length n-1)
    if len(imbalance) >= 2 and np.std(imbalance[:len(price_changes)]) > 0:
        contemp_corr = np.corrcoef(imbalance[:len(price_changes)], price_changes)[0, 1]
    else:
        contemp_corr = 0

    # lead correlation (imbalance at t predicts return at t+1)
    n_lead = min(len(rolling_imbalance) - 1, len(price_changes) - 1)
    if n_lead >= 2 and np.std(rolling_imbalance[:n_lead]) > 0:
        lead_corr = np.corrcoef(rolling_imbalance[:n_lead], price_changes[1:1 + n_lead])[0, 1]
    else:
        lead_corr = 0

    # order flow autocorrelation
    if np.std(imbalance) > 0:
        flow_autocorr = np.corrcoef(imbalance[:-1], imbalance[1:])[0, 1]
    else:
        flow_autocorr = 0

    return {
        "imbalance": imbalance,
        "rolling_imbalance": rolling_imbalance,
        "buy_rate": buy_rate,
        "sell_rate": sell_rate,
        "cancel_rate": cancel_rate,
        "contemp_corr": contemp_corr,
        "lead_corr": lead_corr,
        "flow_autocorr": flow_autocorr,
        "avg_imbalance": np.mean(imbalance),
        "imbalance_std": np.std(imbalance, ddof=1),
    }


# ============================================================================
# 2. QUEUE POSITION & ORDER FRONT ANALYSIS
# ============================================================================

def queue_position_analysis(limit_book: dict,
                            queue_positions: np.ndarray,
                            n_trades: int = 100) -> dict:
    """Analyze limit order queue positions and execution
    probabilities.

    limit_book: dict with 'bid' and 'ask' arrays (prices and volumes)
    queue_positions: (n_trades,) queue position of the observer's
    order in the queue (0 = front, larger = further back)
    n_trades: number of trades to simulate"""
    positions = np.asarray(queue_positions, dtype=float)
    n = len(positions)

    # execution probability depends on queue position
    # front of queue executes first
    # Use an exponential decay model: P(exec) = exp(-k * position)
    k = 0.02  # decay rate
    execution_prob = np.exp(-k * positions)

    # expected time to execution
    # if execution rate is lambda per trade, expected trades = position
    expected_trades = positions

    # value of queue position: front orders get filled first
    # value = execution_prob * fill_size
    fill_size = 100  # shares per fill
    queue_value = execution_prob * fill_size

    # front vs back comparison
    front_value = queue_value[positions == 0].mean() if np.any(positions == 0) else 0
    back_value = queue_value[positions > 10].mean() if np.any(positions > 10) else 0

    # queue position distribution
    pos_stats = {
        "min_position": np.min(positions),
        "max_position": np.max(positions),
        "avg_position": np.mean(positions),
        "median_position": np.median(positions),
        "front_pct": np.mean(positions < 5),
        "back_pct": np.mean(positions > 20),
    }

    # slippage from queue position
    # deeper in queue = more adverse fill price
    slippage_bps = positions * 0.5  # rough: 0.5 bps per queue position
    avg_slippage = np.mean(slippage_bps)

    # queue jump analysis: how often does the order jump forward?
    # (other orders cancel, moving ours forward)
    queue_jumps = np.diff(positions)
    forward_jumps = np.sum(queue_jumps < 0)
    backward_jumps = np.sum(queue_jumps > 0)

    return {
        "queue_positions": positions,
        "execution_prob": execution_prob,
        "expected_trades": expected_trades,
        "queue_value": queue_value,
        "front_value": front_value,
        "back_value": back_value,
        "pos_stats": pos_stats,
        "avg_slippage_bps": avg_slippage,
        "forward_jumps": forward_jumps,
        "backward_jumps": backward_jumps,
        "front_advantage": front_value - back_value if back_value > 0 else front_value,
    }


# ============================================================================
# 3. LATENCY ARBITRAGE & TRADE EXECUTION
# ============================================================================

def latency_arbitrage(venue_prices: dict,
                      venue_latencies: dict,
                      trade_size: float = 1000,
                      speed_advantage: float = 1.0) -> dict:
    """Model the economics of latency arbitrage.

    venue_prices: dict of venue -> price array
    venue_latencies: dict of venue -> latency in milliseconds
    trade_size: size of arbitrage trade
    speed_advantage: factor for the observer's speed advantage"""
    venues = list(venue_prices.keys())
    n_venues = len(venues)

    # find price discrepancies between venues
    discrepancies = {}
    n_periods = min(len(v) for v in venue_prices.values())

    for t in range(n_periods):
        prices_t = {v: venue_prices[v][t] for v in venues}
        min_v = min(prices_t, key=prices_t.get)
        max_v = max(prices_t, key=prices_t.get)
        spread = (prices_t[max_v] - prices_t[min_v]) / prices_t[min_v]

        # time to detect and execute
        # latency = detection latency + execution latency
        # With speed advantage, effective latency is reduced
        detection_lat = venue_latencies[min_v] / speed_advantage
        execution_lat = venue_latencies[max_v]

        # price moves during latency
        # assume price moves with volatility * sqrt(latency)
        vol_per_ms = 0.001  # 1 bps per ms (rough)
        price_drift = vol_per_ms * math.sqrt(detection_lat + execution_lat) * 2

        # net profit after drift
        net_spread = spread - price_drift

        discrepancies[f"period_{t}"] = {
            "buy_venue": min_v,
            "sell_venue": max_v,
            "spread": spread,
            "latency_ms": detection_lat + execution_lat,
            "price_drift": price_drift,
            "net_spread": net_spread,
        }

    spreads = [d['spread'] for d in discrepancies.values()]
    net_spreads = [d['net_spread'] for d in discrepancies.values()]

    # profitable arbitrage
    profitable = [d for d in discrepancies.values() if d['net_spread'] > 0]

    # total profit
    total_profit = 0.0
    for d in profitable:
        total_profit += d['net_spread'] * trade_size

    # average latency
    avg_latencies = {v: venue_latencies[v] for v in venues}
    avg_latency = np.mean(list(venue_latencies.values()))

    # breakeven speed advantage
    # at what speed does arbitrage become profitable?
    # net_spread = spread - vol * sqrt(lat/speed)
    # breakeven: spread = vol * sqrt(lat/speed)
    avg_spread = np.mean(spreads) if spreads else 0
    avg_lat = np.mean(list(venue_latencies.values()))
    if avg_spread > 0 and avg_lat > 0:
        breakeven_speed = (vol_per_ms ** 2 * avg_lat) / (avg_spread ** 2)
    else:
        breakeven_speed = 1.0

    return {
        "venues": venues,
        "venue_latencies": avg_latencies,
        "avg_latency_ms": avg_latency,
        "avg_spread": avg_spread,
        "avg_net_spread": np.mean(net_spreads) if net_spreads else 0,
        "profitable_periods": len(profitable),
        "opportunity_frequency": len(profitable) / n_periods if n_periods > 0 else 0,
        "total_profit": total_profit,
        "breakeven_speed": breakeven_speed,
        "max_spread": max(spreads) if spreads else 0,
    }


# ============================================================================
# 4. ORDER FLOW IMBALANCE & PREDICTION
# ============================================================================

def order_flow_imbalance_prediction(mid_price: np.ndarray,
                                    bid_volume: np.ndarray,
                                    ask_volume: np.ndarray,
                                    predict_horizon: int = 1) -> dict:
    """Use order flow imbalance to predict short-term price moves.

    mid_price: (n_periods,) mid-price path
    bid_volume: (n_periods,) bid volume at best level
    ask_volume: (n_periods,) ask volume at best level
    predict_horizon: how many periods ahead to predict"""
    mid_price = np.asarray(mid_price, dtype=float)
    bid_volume = np.asarray(bid_volume, dtype=float)
    ask_volume = np.asarray(ask_volume, dtype=float)
    n = len(mid_price)

    # compute imbalance
    total = bid_volume + ask_volume
    imbalance = (bid_volume - ask_volume) / (total + 1e-9)

    # price changes at horizon
    price_changes = (mid_price[predict_horizon:] - mid_price[:-predict_horizon]) / mid_price[:-predict_horizon]

    # build predictor features
    features = {
        "imbalance": imbalance[:-predict_horizon],
        "rolling_imbalance_5": np.convolve(imbalance, np.ones(5) / 5, mode='valid')[:-predict_horizon + 4]
        if len(imbalance) >= 5 else imbalance[:-predict_horizon],
        "imbalance_change": np.diff(imbalance)[:-predict_horizon],
    }

    results = {}
    for name, feature in features.items():
        if len(feature) != len(price_changes):
            # align
            diff = len(price_changes) - len(feature)
            if diff > 0:
                feature = np.concatenate([feature, np.full(diff, feature[-1] if len(feature) > 0 else 0)])
            elif diff < 0:
                feature = feature[:len(price_changes)]

        if np.std(feature) > 0:
            corr = np.corrcoef(feature, price_changes)[0, 1]
            # IC-like: rank correlation
            if len(feature) > 10:
                rank_corr = np.corrcoef(
                    np.argsort(np.argsort(feature)),
                    np.argsort(np.argsort(price_changes))
                )[0, 1]
            else:
                rank_corr = corr
        else:
            corr = 0
            rank_corr = 0

        results[name] = {
            "corr": corr,
            "rank_corr": rank_corr,
            "abs_corr": abs(corr),
        }

    # strategy: trade on imbalance signal
    signal = imbalance.copy()
    position = np.sign(signal)
    strategy_returns = position[:-predict_horizon] * price_changes

    sharpe = strategy_returns.mean() / strategy_returns.std(ddof=1) * math.sqrt(252) if strategy_returns.std(ddof=1) > 0 else 0
    equity = np.cumprod(1 + strategy_returns)

    # buy-and-hold comparison
    bh_returns = price_changes
    bh_sharpe = bh_returns.mean() / bh_returns.std(ddof=1) * math.sqrt(252) if bh_returns.std(ddof=1) > 0 else 0

    return {
        "imbalance": imbalance,
        "feature_results": results,
        "best_predictor": max(results.items(), key=lambda x: x[1]['abs_corr'])[0],
        "strategy_sharpe": sharpe,
        "strategy_return": equity[-1] - 1,
        "buy_hold_sharpe": bh_sharpe,
        "buy_hold_return": np.prod(1 + bh_returns) - 1,
        "signal_autocorr": np.corrcoef(signal[:-1], signal[1:])[0, 1] if np.std(signal) > 0 else 0,
    }


# ============================================================================
# 5. MARKET IMPACT AT HIGH FREQUENCY
# ============================================================================

def hf_market_impact(mid_price: np.ndarray,
                     trade_sizes: np.ndarray,
                     book_depth: np.ndarray,
                     impact_model: str = "square_root") -> dict:
    """Model high-frequency market impact.

    mid_price: (n_trades,) mid-price before each trade
    trade_sizes: (n_trades,) signed trade sizes (buy=+, sell=-)
    book_depth: (n_trades,) available depth at best level
    impact_model: 'linear', 'square_root', or 'log'"""
    mid_price = np.asarray(mid_price, dtype=float)
    trade_sizes = np.asarray(trade_sizes, dtype=float)
    book_depth = np.asarray(book_depth, dtype=float)

    # participation ratio
    participation = np.abs(trade_sizes) / (book_depth + 1e-9)
    participation = np.clip(participation, 0, 1)

    # price impact
    if impact_model == "square_root":
        impact_bps = 100 * math.sqrt(1e-4) * np.sqrt(participation)  # scaled
        impact_bps = np.abs(impact_bps)
    elif impact_model == "linear":
        impact_bps = 100 * 0.001 * participation
    else:  # log
        impact_bps = 100 * 0.001 * np.log1p(participation * 100)

    # signed impact: buys push price up, sells push down
    signed_impact_bps = np.sign(trade_sizes) * impact_bps

    # immediate price move
    immediate_impact = signed_impact_bps / 10000

    # permanent impact (fraction of immediate)
    permanent_frac = 0.5
    permanent_impact = immediate_impact * permanent_frac

    # temporary impact (the rest)
    temporary_impact = immediate_impact - permanent_impact

    # recovery: temporary impact decays
    # model recovery as exponential decay
    recovery_rate = 0.3  # 30% of temporary impact recovers per period
    recovered_impact = temporary_impact * recovery_rate

    # net impact after recovery
    net_impact = permanent_impact + temporary_impact - recovered_impact

    # impact statistics
    avg_impact_bps = np.mean(np.abs(immediate_impact)) * 10000
    max_impact_bps = np.max(np.abs(immediate_impact)) * 10000 if len(immediate_impact) > 0 else 0

    # impact vs trade size relationship
    if np.std(participation) > 0:
        # regression: |impact| ~ f(participation)
        # for sqrt model: impact ~ sqrt(participation)
        corr = np.corrcoef(np.sqrt(participation), np.abs(immediate_impact) * 10000)[0, 1]
    else:
        corr = 0

    # total impact cost
    total_cost = np.sum(np.abs(immediate_impact) * np.abs(trade_sizes) * mid_price)

    return {
        "participation": participation,
        "impact_bps": impact_bps,
        "signed_impact_bps": signed_impact_bps,
        "immediate_impact": immediate_impact,
        "permanent_impact": permanent_impact,
        "temporary_impact": temporary_impact,
        "recovered_impact": recovered_impact,
        "net_impact": net_impact,
        "avg_impact_bps": avg_impact_bps,
        "max_impact_bps": max_impact_bps,
        "impact_corr": corr,
        "total_cost": total_cost,
        "permanent_frac": permanent_frac,
    }


# ============================================================================
# 6. ADVERSE SELECTION & INVENTORY RISK
# ============================================================================

def adverse_selection_inventory(mid_price: np.ndarray,
                                bid_volume: np.ndarray,
                                ask_volume: np.ndarray,
                                inventory: np.ndarray) -> dict:
    """Measure adverse selection costs and inventory risk for
    market makers.

    mid_price: (n_periods,) mid-price path
    bid_volume: (n_periods,) bid volume
    ask_volume: (n_periods,) ask volume
    inventory: (n_periods,) market maker inventory position"""
    mid_price = np.asarray(mid_price, dtype=float)
    bid_volume = np.asarray(bid_volume, dtype=float)
    ask_volume = np.asarray(ask_volume, dtype=float)
    inventory = np.asarray(inventory, dtype=float)
    n = len(mid_price)

    price_changes = np.diff(mid_price) / mid_price[:-1]

    # adverse selection: after a trade on one side, price moves
    # against the market maker

    # buy trades: market maker sells, price goes up (adverse)
    buy_pressure = bid_volume[:-1] / (bid_volume[:-1] + ask_volume[:-1] + 1e-9)
    sell_pressure = ask_volume[:-1] / (bid_volume[:-1] + ask_volume[:-1] + 1e-9)

    # adverse selection on buys: price goes up after buys
    buy_adverse = buy_pressure[:-1] * price_changes[1:]
    # adverse selection on sells: price goes down after sells
    sell_adverse = sell_pressure[:-1] * (-price_changes[1:])

    # total adverse selection
    adverse_selection = buy_adverse + sell_adverse

    # inventory risk: variance of inventory
    inventory_var = np.var(inventory, ddof=1)
    inventory_std = np.std(inventory, ddof=1)

    # inventory autocorrelation (how persistent is inventory?)
    if np.std(inventory) > 0:
        inv_autocorr = np.corrcoef(inventory[:-1], inventory[1:])[0, 1]
    else:
        inv_autocorr = 0

    # optimal spread (simplified Avellaneda-Stoikov)
    # spread = 2 * (adverse_selection_cost + inventory_risk_premium)
    adverse_cost = float(np.mean(np.abs(adverse_selection)))
    inventory_premium = float(0.01 * inventory_std)
    optimal_spread_bps = float((adverse_cost + inventory_premium) * 10000 * 2)

    # symmetric vs asymmetric spreads
    # when inventory is high, widen quotes on that side
    inventory_skew = inventory / (np.abs(inventory).max() + 1e-9) if np.abs(inventory).max() > 0 else np.zeros_like(inventory)
    asymmetric_spread_bps = float(optimal_spread_bps * (1 + np.abs(inventory_skew).mean() * 0.5))

    # market maker P&L
    # P&L = spread captured - adverse selection - inventory cost
    spread_captured = np.mean(bid_volume + ask_volume) * 0.0001  # rough spread revenue
    total_cost = adverse_cost + inventory_premium
    mm_pnl = spread_captured - total_cost

    return {
        "buy_pressure": buy_pressure,
        "sell_pressure": sell_pressure,
        "adverse_selection": adverse_selection,
        "avg_adverse_cost": adverse_cost,
        "inventory_var": inventory_var,
        "inventory_std": inventory_std,
        "inv_autocorr": inv_autocorr,
        "optimal_spread_bps": optimal_spread_bps,
        "asymmetric_spread_bps": asymmetric_spread_bps,
        "inventory_skew": inventory_skew,
        "spread_captured": spread_captured,
        "total_cost": total_cost,
        "mm_pnl": mm_pnl,
        "pnl_positive": mm_pnl > 0,
    }


# ============================================================================
# 7. MICROPRICE DISCOVERY & EFFICIENT PRICE
# ============================================================================

def microprice_discovery(bid_prices: np.ndarray,
                         ask_prices: np.ndarray,
                         trade_prices: np.ndarray,
                         mid_prices: np.ndarray) -> dict:
    """Analyze microprice discovery and efficient price.

    bid_prices: (n_periods,) best bid prices
    ask_prices: (n_periods,) best ask prices
    trade_prices: (n_periods,) executed trade prices
    mid_prices: (n_periods,) mid-price path"""
    bid_prices = np.asarray(bid_prices, dtype=float)
    ask_prices = np.asarray(ask_prices, dtype=float)
    trade_prices = np.asarray(trade_prices, dtype=float)
    mid_prices = np.asarray(mid_prices, dtype=float)
    n = len(mid_prices)

    # microprice: volume-weighted mid (or tick-weighted)
    # simpler: use the mid but adjust for book imbalance
    spread = ask_prices - bid_prices
    microprice = mid_prices + (spread / 2) * (bid_prices - ask_prices) / (bid_prices + ask_prices)

    # tick size
    tick = 0.01
    spread_ticks = spread / tick

    # quote efficiency: how often is the microprice close to trade price?
    trade_vs_micro = np.abs(trade_prices - microprice) / mid_prices
    avg_trade_micro_diff = np.mean(trade_vs_micro)

    # trade-through rate: trades that execute beyond the best quote
    trade_through = np.sum(np.abs(trade_prices - mid_prices) > spread / 2)
    trade_through_rate = trade_through / n

    # price efficiency: how fast does the microprice adjust to
    # trade prices? (autocorrelation of price changes)
    micro_changes = np.diff(microprice) / microprice[:-1]
    if np.std(micro_changes) > 0:
        price_autocorr = np.corrcoef(micro_changes[:-1], micro_changes[1:])[0, 1]
    else:
        price_autocorr = 0

    # quote mid vs trade mid
    trade_changes = np.diff(trade_prices) / trade_prices[:-1]
    if np.std(trade_changes) > 0 and np.std(micro_changes) > 0:
        price_corr = np.corrcoef(trade_changes, micro_changes)[0, 1]
    else:
        price_corr = 0

    # tick efficiency: fraction of quotes at integer tick
    # (simplified: assume all quotes are at tick)
    tick_efficient = 1.0

    # quote update frequency (proxy: number of price changes)
    quote_changes = np.sum(np.abs(np.diff(mid_prices)) > 0)
    quote_change_rate = quote_changes / n

    # spread dynamics
    avg_spread = np.mean(spread)
    spread_std = np.std(spread, ddof=1)
    spread_corr = np.corrcoef(spread[:-1], spread[1:])[0, 1] if np.std(spread) > 0 else 0

    # effective spread: twice the average trade-to-mid distance
    effective_spread = 2 * np.mean(np.abs(trade_prices - mid_prices))

    return {
        "microprice": microprice,
        "spread": spread,
        "avg_spread": avg_spread,
        "spread_std": spread_std,
        "spread_corr": spread_corr,
        "avg_trade_micro_diff": avg_trade_micro_diff,
        "trade_through_rate": trade_through_rate,
        "price_autocorr": price_autocorr,
        "price_corr": price_corr,
        "quote_change_rate": quote_change_rate,
        "effective_spread": effective_spread,
        "tick_efficient": tick_efficient,
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI HIGH-FREQUENCY MARKET MICROSTRUCTURE — self-test")
    print("=" * 78)

    n_periods = 500

    print(f"\n[1] ORDER FLOW DYNAMICS")
    np.random.seed(2026)
    mid_price = np.zeros(n_periods)
    mid_price[0] = 100.0
    for t in range(1, n_periods):
        mid_price[t] = mid_price[t - 1] * (1 + np.random.normal(0, 0.001))

    bid_vol = np.clip(np.random.poisson(500, n_periods), 10, None)
    ask_vol = np.clip(np.random.poisson(500, n_periods), 10, None)

    ofd = order_flow_dynamics(mid_price, bid_vol, ask_vol, window=20)
    print(f"  Avg imbalance: {ofd['avg_imbalance']:.4f}  Std: {ofd['imbalance_std']:.4f}")
    print(f"  Contemporaneous corr: {ofd['contemp_corr']:.4f}")
    print(f"  Lead corr (predicts next): {ofd['lead_corr']:.4f}")
    print(f"  Flow autocorrelation: {ofd['flow_autocorr']:.4f}")

    print(f"\n[2] QUEUE POSITION & ORDER FRONT ANALYSIS")
    np.random.seed(2026)
    queue_positions = np.random.exponential(10, 100).astype(int)
    queue_positions = np.clip(queue_positions, 0, 50)
    limit_book = {"bid": np.array([99.99, 99.98, 99.97]),
                  "ask": np.array([100.01, 100.02, 100.03])}

    qp = queue_position_analysis(limit_book, queue_positions)
    print(f"  Queue positions: min={qp['pos_stats']['min_position']}  "
          f"max={qp['pos_stats']['max_position']}  "
          f"avg={qp['pos_stats']['avg_position']:.1f}")
    print(f"  Front of queue value: {qp['front_value']:.0f}  "
          f"Back value: {qp['back_value']:.0f}")
    print(f"  Front advantage: {qp['front_advantage']:.0f} shares")
    print(f"  Avg slippage: {qp['avg_slippage_bps']:.1f} bps")
    print(f"  Forward jumps: {qp['forward_jumps']}  Backward: {qp['backward_jumps']}")

    print(f"\n[3] LATENCY ARBITRAGE & TRADE EXECUTION")
    np.random.seed(2026)
    venue_prices = {
        "Venue_A": mid_price * (1 + np.random.normal(0, 0.0005, n_periods)),
        "Venue_B": mid_price * (1 + np.random.normal(0, 0.0005, n_periods)),
        "Venue_C": mid_price * (1 + np.random.normal(0, 0.0005, n_periods)),
    }
    venue_latencies = {"Venue_A": 2.0, "Venue_B": 5.0, "Venue_C": 1.0}

    la = latency_arbitrage(venue_prices, venue_latencies, trade_size=1000, speed_advantage=1.5)
    print(f"  Venues: {la['venues']}  Latencies (ms): {la['venue_latencies']}")
    print(f"  Avg spread: {la['avg_spread']*100:.4f}%  "
          f"Net spread: {la['avg_net_spread']*100:.4f}%")
    print(f"  Profitable periods: {la['profitable_periods']}/{n_periods}  "
          f"Frequency: {la['opportunity_frequency']*100:.1f}%")
    print(f"  Total profit: ${la['total_profit']:.0f}  "
          f"Breakeven speed: {la['breakeven_speed']:.1f}x")

    print(f"\n[4] ORDER FLOW IMBALANCE & PREDICTION")
    ofip = order_flow_imbalance_prediction(mid_price, bid_vol, ask_vol, predict_horizon=1)
    print(f"  {'Feature':20s} {'Corr':>8s} {'RankCorr':>9s}")
    for name, r in ofip['feature_results'].items():
        print(f"  {name:20s} {r['corr']:8.4f} {r['rank_corr']:9.4f}")
    print(f"  Best predictor: {ofip['best_predictor']}")
    print(f"  Strategy Sharpe: {ofip['strategy_sharpe']:.2f}  "
          f"Return: {ofip['strategy_return']*100:.2f}%")
    print(f"  Buy-hold Sharpe: {ofip['buy_hold_sharpe']:.2f}  "
          f"Return: {ofip['buy_hold_return']*100:.2f}%")

    print(f"\n[5] MARKET IMPACT AT HIGH FREQUENCY")
    np.random.seed(2026)
    trade_sizes = np.random.choice([-500, -100, 100, 500], n_periods // 2, p=[0.2, 0.3, 0.3, 0.2])
    book_depth = np.clip(np.random.normal(1000, 300, len(trade_sizes)), 100, None)
    hf_impact = hf_market_impact(mid_price[:len(trade_sizes)], trade_sizes, book_depth, impact_model="square_root")
    print(f"  Participation range: [{hf_impact['participation'].min():.3f}, "
          f"{hf_impact['participation'].max():.3f}]")
    print(f"  Avg impact: {hf_impact['avg_impact_bps']:.2f} bps  "
          f"Max: {hf_impact['max_impact_bps']:.2f} bps")
    print(f"  Impact model corr: {hf_impact['impact_corr']:.3f}")
    print(f"  Total impact cost: ${hf_impact['total_cost']:.0f}")
    print(f"  Permanent fraction: {hf_impact['permanent_frac']:.0%}")

    print(f"\n[6] ADVERSE SELECTION & INVENTORY RISK")
    np.random.seed(2026)
    inventory = np.cumsum(np.random.choice([-10, -5, 5, 10], n_periods, p=[0.2, 0.3, 0.3, 0.2]))
    inventory = np.clip(inventory, -200, 200)

    asi = adverse_selection_inventory(mid_price, bid_vol, ask_vol, inventory)
    print(f"  Avg adverse selection cost: {asi['avg_adverse_cost']*100:.4f}%")
    print(f"  Inventory std: {asi['inventory_std']:.1f}  "
          f"Autocorr: {asi['inv_autocorr']:.3f}")
    print(f"  Optimal spread: {asi['optimal_spread_bps']:.1f} bps  "
          f"Asymmetric: {asi['asymmetric_spread_bps']:.1f} bps")
    print(f"  MM P&L: {asi['mm_pnl']:.4f}  "
          f"Positive: {asi['pnl_positive']}")

    print(f"\n[7] MICROPRICE DISCOVERY & EFFICIENT PRICE")
    bid_prices = mid_price - 0.005 - np.random.normal(0, 0.001, n_periods)
    ask_prices = mid_price + 0.005 + np.random.normal(0, 0.001, n_periods)
    trade_prices = mid_price + np.random.normal(0, 0.002, n_periods)

    mpd = microprice_discovery(bid_prices, ask_prices, trade_prices, mid_price)
    print(f"  Avg spread: {mpd['avg_spread']:.4f}  "
          f"Effective spread: {mpd['effective_spread']:.4f}")
    print(f"  Trade-micro diff: {mpd['avg_trade_micro_diff']*100:.4f}%")
    print(f"  Trade-through rate: {mpd['trade_through_rate']*100:.1f}%")
    print(f"  Price autocorrelation: {mpd['price_autocorr']:.4f}")
    print(f"  Quote change rate: {mpd['quote_change_rate']:.2f} per period")

    print(f"\n[8] HF MICROSTRUCTURE DASHBOARD")
    print(f"  Order flow: lead corr={ofd['lead_corr']:.4f}  "
          f"autocorr={ofd['flow_autocorr']:.4f}")
    print(f"  Queue: front advantage={qp['front_advantage']:.0f}  "
          f"slippage={qp['avg_slippage_bps']:.1f}bps")
    print(f"  Latency: freq={la['opportunity_frequency']*100:.1f}%  "
          f"profit=${la['total_profit']:.0f}")
    print(f"  Flow prediction: best={ofip['best_predictor']} "
          f"(corr={ofip['feature_results'][ofip['best_predictor']]['corr']:.4f})")
    print(f"  Impact: avg={hf_impact['avg_impact_bps']:.1f}bps  "
          f"corr={hf_impact['impact_corr']:.3f}")
    print(f"  Adverse selection: cost={asi['avg_adverse_cost']*100:.4f}%  "
          f"spread={asi['optimal_spread_bps']:.1f}bps")
    print(f"  Price discovery: eff_spread={mpd['effective_spread']:.4f}  "
          f"autocorr={mpd['price_autocorr']:.4f}")
    print(f"  -> High-frequency microstructure studies how orders")
    print(f"    are matched and how flow dynamics create opportunities.")
    print(f"    Order imbalance predicts short-term moves. Queue")
    print(f"    position determines execution. Latency arbitrage")
    print(f"    exploits speed. Market impact and adverse selection")
    print(f"    shape market maker economics. Price discovery happens")
    print(f"    at the micro level.")

    print("\n" + "=" * 78)
    print("  HF MARKET MICROSTRUCTURE: order flow dynamics,")
    print("  queue position, latency arbitrage, flow imbalance,")
    print("  high-freq impact, adverse selection, price discovery.")
    print("  The structure of the market at the fastest scale.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
