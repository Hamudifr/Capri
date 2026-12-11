#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE OPTIMAL EXECUTION WITH LIMIT ORDER BOOK ENGINE
================================================================
This engine covers optimal execution using limit order books —
strategies for placing and managing limit orders in the book,
queue position optimization, and slicing large orders across
the limit order book to minimize cost and risk.

  1. LIMIT ORDER BOOK MODELING — model the limit order book
     dynamics: bid/ask queues, price levels, volume changes,
     and order flow through the book.

  2. LIMIT ORDER PLACEMENT OPTIMIZATION — determine optimal
     limit order prices and sizes for buying/selling. Balance
     fill probability against price improvement and adverse
     selection risk.

  3. QUEUE MANAGEMENT STRATEGY — manage limit order queue
     positions over time. Optimize order placement to maintain
     favorable queue positions and respond to book changes.

  4. ORDER SLICING STRATEGY — decompose large orders into
     limit order slices across price levels and time. Optimize
     the slicing schedule to minimize impact and timing risk.

  5. FILL PROBABILITY MODELING — model the probability of
     limit order execution based on queue position, price
     proximity, and order book dynamics.

  6. ADVERSE SELECTION WITH LIMIT ORDERS — measure and
     manage adverse selection risk for resting limit orders.
     Optimize order placement to reduce selection costs.

  7. PASSIVE TRADING STRATEGY — design pure passive trading
     strategies that earn the bid-ask spread by placing limit
     orders and managing inventory.

  8. LIMIT ORDER BOOK OPTIMIZATION DASHBOARD — book modeling,
     placement optimization, queue management, order slicing,
     fill probability, adverse selection, passive trading.
"""
from __future__ import annotations
import math
import warnings
import numpy as np

warnings.filterwarnings("ignore", category=RuntimeWarning)


# ============================================================================
# 1. LIMIT ORDER BOOK MODELING
# ============================================================================

def limit_order_book_model(mid_price: np.ndarray,
                           bid_volumes: np.ndarray,
                           ask_volumes: np.ndarray,
                           tick_size: float = 0.01,
                           levels: int = 5) -> dict:
    """Model limit order book dynamics.

    Construct a multi-level limit order book from mid-price
    and volume data.

    mid_price: (n_periods,) mid-price path
    bid_volumes: (n_periods,) total bid volume at best level
    ask_volumes: (n_periods,) total ask volume at best level
    tick_size: minimum price increment
    levels: number of price levels to model"""
    mid_price = np.asarray(mid_price, dtype=float)
    bid_volumes = np.asarray(bid_volumes, dtype=float)
    ask_volumes = np.asarray(ask_volumes, dtype=float)
    n = len(mid_price)

    # build multi-level book
    bid_levels = np.zeros((n, levels))
    ask_levels = np.zeros((n, levels))
    bid_prices = np.zeros((n, levels))
    ask_prices = np.zeros((n, levels))

    for t in range(n):
        # distribute volume across levels (deeper levels get more)
        for lvl in range(levels):
            bid_levels[t, lvl] = bid_volumes[t] * (1 + lvl * 0.5)
            ask_levels[t, lvl] = ask_volumes[t] * (1 + lvl * 0.5)
            bid_prices[t, lvl] = mid_price[t] - (lvl + 1) * tick_size
            ask_prices[t, lvl] = mid_price[t] + (lvl + 1) * tick_size

    # book imbalance at each level
    imbalance = np.zeros((n, levels))
    for lvl in range(levels):
        total = bid_levels[:, lvl] + ask_levels[:, lvl]
        imbalance[:, lvl] = (bid_levels[:, lvl] - ask_levels[:, lvl]) / (total + 1e-9)

    # spread
    spread = ask_prices[:, 0] - bid_prices[:, 0]
    spread_ticks = spread / tick_size

    # depth (total volume on each side)
    bid_depth = np.sum(bid_levels, axis=1)
    ask_depth = np.sum(ask_levels, axis=1)

    # mid-price changes
    price_changes = np.diff(mid_price) / mid_price[:-1]

    # order flow: net flow through the book
    net_flow = (bid_volumes - ask_volumes) / (bid_volumes + ask_volumes + 1e-9)

    return {
        "bid_levels": bid_levels,
        "ask_levels": ask_levels,
        "bid_prices": bid_prices,
        "ask_prices": ask_prices,
        "imbalance": imbalance,
        "spread": spread,
        "spread_ticks": spread_ticks,
        "bid_depth": bid_depth,
        "ask_depth": ask_depth,
        "price_changes": price_changes,
        "net_flow": net_flow,
        "mid_price": mid_price,
    }


# ============================================================================
# 2. LIMIT ORDER PLACEMENT OPTIMIZATION
# ============================================================================

def limit_order_placement_optimization(mid_price: float,
                                      bid_volume: float,
                                      ask_volume: float,
                                      order_size: float,
                                      tick_size: float = 0.01,
                                      max_tick_offset: int = 5,
                                      adverse_selection_cost: float = 0.0005) -> dict:
    """Optimize limit order placement.

    For a buy order: place at bid (aggressive) or below mid
    (passive). Balance fill probability against price improvement
    and adverse selection.

    mid_price: current mid-price
    bid_volume: bid volume at best level
    ask_volume: ask volume at best level
    order_size: order size
    tick_size: minimum price increment
    max_tick_offset: max ticks away from mid to consider
    adverse_selection_cost: estimated adverse selection cost"""
    total_vol = bid_volume + ask_volume
    spread = 2 * tick_size  # assume 1 tick each side

    best_option = None
    best_score = -1e9
    options = []

    # consider placement at various tick offsets from mid
    for offset in range(-max_tick_offset, max_tick_offset + 1):
        limit_price = mid_price + offset * tick_size

        # for a BUY order: limit price must be <= mid (passive) or >= ask (aggressive)
        # If limit_price >= ask_price: gets immediate fill (aggressive)
        ask_price = mid_price + tick_size
        bid_price = mid_price - tick_size

        if limit_price >= ask_price:
            # aggressive: immediate fill at ask
            fill_price = ask_price
            fill_prob = 1.0
            price_improvement = bid_price - fill_price  # negative: paying up
            score = -price_improvement / mid_price - adverse_selection_cost
        elif limit_price <= bid_price:
            # resting at or below bid
            fill_prob = min(1.0, bid_volume / (bid_volume + order_size))
            if fill_prob > 0:
                fill_price = limit_price
                price_improvement = mid_price - limit_price  # positive: better than mid
            else:
                fill_price = mid_price
                price_improvement = 0
            score = fill_prob * price_improvement / mid_price - adverse_selection_cost * (1 - fill_prob)
        else:
            # between bid and mid: resting in the spread
            fill_prob = min(0.5, (mid_price - limit_price) / spread * 0.5)
            price_improvement = mid_price - limit_price
            score = fill_prob * price_improvement / mid_price - adverse_selection_cost * (1 - fill_prob)

        options.append({
            "limit_price": limit_price,
            "offset_ticks": offset,
            "fill_probability": fill_prob,
            "expected_fill_price": fill_price if fill_prob > 0 else mid_price,
            "price_improvement": price_improvement / mid_price,
            "score": score,
        })

        if score > best_score:
            best_score = score
            best_option = options[-1]

    return {
        "options": options,
        "best_placement": best_option,
        "best_score": best_score,
        "mid_price": mid_price,
        "spread": spread,
        "bid_price": bid_price,
        "ask_price": ask_price,
    }


# ============================================================================
# 3. QUEUE MANAGEMENT STRATEGY
# ============================================================================

def queue_management_strategy(mid_price: np.ndarray,
                              order_size: float,
                              tick_size: float = 0.01,
                              rebalance_threshold: float = 0.10) -> dict:
    """Manage limit order queue positions over time.

    Strategy: place orders at the front of the queue when
    possible, and rebalance (cancel and re-place) when the
    queue position degrades or the book changes significantly.

    mid_price: (n_periods,) mid-price path
    order_size: total order size to execute
    tick_size: minimum price increment
    rebalance_threshold: queue drift threshold for rebalancing"""
    mid_price = np.asarray(mid_price, dtype=float)
    n = len(mid_price)

    # simulate queue position
    queue_position = 0.0
    executed = 0.0
    equity = 1.0
    position = 0.0  # 0=flat, 1=long
    rebalances = 0
    fills = 0

    # track book changes
    price_changes = np.diff(mid_price) / mid_price[:-1]

    for t in range(1, n):
        # check if we should be in the market
        if position == 0 and executed < order_size:
            # place buy limit order at bid
            limit_price = mid_price[t] - tick_size
            position = 1
            queue_position = order_size - executed  # at back of queue

        # check for fill
        if position == 1 and mid_price[t] <= mid_price[t - 1]:
            # price moved toward our limit - possible fill
            fill_prob = min(0.3, abs(price_changes[t - 1]) / 0.01 * 0.1)
            if np.random.random() < fill_prob or queue_position <= 0:
                fill_qty = min(queue_position, order_size - executed)
                executed += fill_qty
                fills += 1
                queue_position -= fill_qty
                position = 0 if executed >= order_size else 1

        # rebalance if queue drift is too large
        if position == 1 and queue_position > order_size * rebalance_threshold:
            # cancel and re-place at current bid
            queue_position = order_size - executed
            rebalances += 1

        # equity tracking
        if position == 1:
            equity *= (1 + price_changes[t - 1])

    # completion metrics
    completion_rate = executed / order_size if order_size > 0 else 0

    return {
        "executed": executed,
        "completion_rate": completion_rate,
        "n_fills": fills,
        "n_rebalances": rebalances,
        "final_equity": equity,
        "total_return": equity - 1,
        "avg_queue_position": queue_position,
    }


# ============================================================================
# 4. ORDER SLICING STRATEGY
# ============================================================================

def order_slicing_strategy(mid_price: np.ndarray,
                           total_order: float,
                           n_slices: int = 10,
                           strategy: str = "vwap") -> dict:
    """Decompose a large order into limit order slices.

    Strategies:
    - 'vwap': slice proportional to volume/time
    - 'twap': equal slices over time
    - 'iceberg': random-sized slices with hidden total
    - 'sniper': place slices when price moves favorably

    mid_price: (n_periods,) price path
    total_order: total shares to execute
    n_slices: number of slices
    strategy: slicing strategy"""
    mid_price = np.asarray(mid_price, dtype=float)
    n = len(mid_price)

    slice_size = total_order / n_slices
    executed = 0.0
    equity = 1.0
    slice_times = []
    slice_prices = []

    if strategy == "vwap":
        # slice proportional to volume (assume higher volume = more liquid)
        volume = np.exp(-np.arange(n) / (n / 3))  # declining volume
        volume = volume / np.sum(volume)

        for s in range(n_slices):
            if executed >= total_order:
                break
            t = int(s * n / n_slices)
            qty = min(slice_size * (1 + volume[t] * 2), total_order - executed)

            limit_price = mid_price[t] - 0.01  # at bid
            # check if fill occurs
            if t < n - 1 and mid_price[t + 1] <= limit_price:
                executed += qty
                slice_times.append(t)
                slice_prices.append(limit_price)

    elif strategy == "twap":
        for s in range(n_slices):
            if executed >= total_order:
                break
            t = int(s * n / n_slices)
            limit_price = mid_price[t] - 0.01
            if t < n - 1 and mid_price[t + 1] <= limit_price:
                executed += slice_size
                slice_times.append(t)
                slice_prices.append(limit_price)

    elif strategy == "iceberg":
        np.random.seed(2026)
        for s in range(n_slices):
            if executed >= total_order:
                break
            t = int(s * n / n_slices)
            qty = slice_size * np.random.uniform(0.5, 1.5)
            limit_price = mid_price[t] - 0.01
            if t < n - 1 and mid_price[t + 1] <= limit_price:
                executed += qty
                slice_times.append(t)
                slice_prices.append(limit_price)

    elif strategy == "sniper":
        for t in range(n - 1):
            if executed >= total_order:
                break
            # only place when price drops
            if mid_price[t] < np.mean(mid_price[max(0, t - 10):t]):
                qty = min(slice_size, total_order - executed)
                limit_price = mid_price[t] - 0.01
                if mid_price[t + 1] <= limit_price:
                    executed += qty
                    slice_times.append(t)
                    slice_prices.append(limit_price)

    avg_fill_price = np.mean(slice_prices) if slice_prices else mid_price[-1]
    completion_rate = executed / total_order if total_order > 0 else 0
    market_vwap = np.mean(mid_price)

    return {
        "executed": executed,
        "completion_rate": completion_rate,
        "avg_fill_price": avg_fill_price,
        "market_vwap": market_vwap,
        "slicing_cost": avg_fill_price - market_vwap,
        "n_slices": len(slice_times),
        "slice_times": slice_times,
        "slice_prices": slice_prices,
    }


# ============================================================================
# 5. FILL PROBABILITY MODELING
# ============================================================================

def fill_probability_model(mid_price: np.ndarray,
                           bid_volume: np.ndarray,
                           order_size: np.ndarray,
                           limit_offset_ticks: np.ndarray) -> dict:
    """Model limit order fill probability.

    mid_price: (n_periods,) mid-price path
    bid_volume: (n_periods,) bid volume at best level
    order_size: (n_periods,) order sizes
    limit_offset_ticks: (n_periods,) how many ticks from mid the order is placed"""
    mid_price = np.asarray(mid_price, dtype=float)
    bid_volume = np.asarray(bid_volume, dtype=float)
    order_size = np.asarray(order_size, dtype=float)
    limit_offset_ticks = np.asarray(limit_offset_ticks, dtype=float)

    n = len(mid_price)

    # model: fill probability depends on queue position and price proximity
    # P(fill) = exp(-alpha * queue_position_ratio) * f(price_distance)
    alpha = 0.1

    fill_probs = np.zeros(n)
    for t in range(n):
        # queue position ratio: order_size / bid_volume
        queue_ratio = order_size[t] / (bid_volume[t] + 1e-9)

        # price distance: how far from mid
        price_dist = limit_offset_ticks[t] * 0.01 / mid_price[t]

        # fill probability
        fill_prob = math.exp(-alpha * min(queue_ratio, 5)) * math.exp(-price_dist * 5)
        fill_prob = min(1.0, max(0.0, fill_prob))
        fill_probs[t] = fill_prob

    # average fill probability
    avg_fill_prob = np.mean(fill_probs)

    # fill rate by queue ratio
    queue_ratios = order_size / (bid_volume + 1e-9)
    fill_by_ratio = {}
    for qr_bin in [0, 0.1, 0.5, 1.0, 2.0, 5.0]:
        mask = (queue_ratios >= qr_bin) & (queue_ratios < qr_bin + 0.5)
        if np.sum(mask) > 0:
            fill_by_ratio[f"{qr_bin:.1f}-{qr_bin + 0.5:.1f}"] = float(np.mean(fill_probs[mask]))

    return {
        "fill_probabilities": fill_probs,
        "avg_fill_prob": float(avg_fill_prob),
        "fill_by_queue_ratio": fill_by_ratio,
        "avg_queue_ratio": float(np.mean(queue_ratios)),
    }


# ============================================================================
# 6. ADVERSE SELECTION WITH LIMIT ORDERS
# ============================================================================

def adverse_selection_limit_orders(mid_price: np.ndarray,
                                   limit_order_positions: np.ndarray,
                                   bid_volume: np.ndarray) -> dict:
    """Measure adverse selection risk for resting limit orders.

    mid_price: (n_periods,) mid-price path
    limit_order_positions: (n_periods,) position of our limit order (0=at bid, 1=at ask, etc.)
    bid_volume: (n_periods,) bid volume at best level"""
    mid_price = np.asarray(mid_price, dtype=float)
    limit_order_positions = np.asarray(limit_order_positions, dtype=float)
    bid_volume = np.asarray(bid_volume, dtype=float)

    price_changes = np.diff(mid_price) / mid_price[:-1]

    # for a resting buy limit order:
    # if price goes up after fill: adverse selection (we bought and price rose)
    # if price goes down after fill: good (we bought and price fell)

    # identify fills (when limit order gets hit)
    fills = []
    for t in range(1, len(mid_price)):
        # assume fill when price drops to our limit
        if limit_order_positions[t] > 0 and price_changes[t - 1] < 0:
            fills.append({
                "period": t,
                "fill_price": mid_price[t] - 0.01,
                "next_return": price_changes[t] if t < len(price_changes) else 0,
            })

    if not fills:
        return {"avg_adverse_selection": 0, "n_fills": 0, "adverse_ratio": 0}

    # adverse selection: average return after fill
    next_returns = [f["next_return"] for f in fills]
    avg_adverse = np.mean(next_returns)  # positive = adverse (price rose after our buy)

    # adverse selection ratio
    adverse_ratio = np.mean([r > 0 for r in next_returns])

    # by queue position
    queue_positions = [f["period"] for f in fills]
    queue_adverse = {}
    for qp_bin in [0, 10, 50, 100]:
        mask = np.array([p < qp_bin for p in queue_positions])
        if np.any(mask):
            vals = [f["next_return"] for f, m in zip(fills, mask) if m]
            if vals:
                queue_adverse[f"<{qp_bin}"] = np.mean(vals)

    return {
        "n_fills": len(fills),
        "avg_adverse_selection": float(avg_adverse),
        "adverse_ratio": float(adverse_ratio),
        "queue_adverse": queue_adverse,
        "fill_returns": next_returns,
    }


# ============================================================================
# 7. PASSIVE TRADING STRATEGY
# ============================================================================

def passive_trading_strategy(mid_price: np.ndarray,
                             bid_volume: np.ndarray,
                             ask_volume: np.ndarray,
                             capital: float = 100000,
                             tick_size: float = 0.01,
                             inventory_limit: float = 0.10) -> dict:
    """Pure passive trading strategy: earn the spread by placing
    limit orders on both sides.

    mid_price: (n_periods,) mid-price path
    bid_volume: (n_periods,) bid volume
    ask_volume: (n_periods,) ask volume
    capital: starting capital
    tick_size: minimum price increment
    inventory_limit: max inventory as fraction of capital"""
    mid_price = np.asarray(mid_price, dtype=float)
    bid_volume = np.asarray(bid_volume, dtype=float)
    ask_volume = np.asarray(ask_volume, dtype=float)
    n = len(mid_price)

    cash = capital
    inventory = 0
    equity_history = [capital]
    spread_earnings = 0
    inventory_value_history = []

    # place buy limit at bid, sell limit at ask
    buy_limit = mid_price[0] - tick_size
    sell_limit = mid_price[0] + tick_size

    for t in range(1, n):
        price_change = mid_price[t] - mid_price[t - 1]

        # check if buy limit gets filled
        if mid_price[t] <= buy_limit and cash > 0 and inventory < inventory_limit * capital / mid_price[t]:
            buy_qty = min(bid_volume[t], cash / mid_price[t], inventory_limit * capital / mid_price[t] - inventory)
            if buy_qty > 0:
                cash -= buy_qty * buy_limit
                inventory += buy_qty
                spread_earnings += buy_qty * (sell_limit - buy_limit)

        # check if sell limit gets filled
        if mid_price[t] >= sell_limit and inventory > 0:
            sell_qty = min(ask_volume[t], inventory)
            if sell_qty > 0:
                cash += sell_qty * sell_limit
                inventory -= sell_qty
                spread_earnings += sell_qty * (sell_limit - buy_limit)

        # re-place limits
        buy_limit = mid_price[t] - tick_size
        sell_limit = mid_price[t] + tick_size

        # mark to market
        equity = cash + inventory * mid_price[t]
        equity_history.append(equity)
        inventory_value_history.append(inventory)

    final_equity = equity_history[-1]
    total_return = final_equity / capital - 1
    equity_arr = np.array(equity_history)
    sharpe = np.diff(equity_arr).mean() / np.diff(equity_arr).std(ddof=1) * math.sqrt(252) if np.std(np.diff(equity_arr)) > 0 else 0
    max_dd = (equity_arr - np.maximum.accumulate(equity_arr)).min() / capital

    return {
        "final_equity": final_equity,
        "total_return": total_return,
        "sharpe": float(sharpe),
        "max_drawdown": float(max_dd),
        "spread_earnings": spread_earnings,
        "spread_earnings_pct": spread_earnings / capital,
        "avg_inventory": float(np.mean(inventory_value_history)),
        "inventory_utilization": float(np.mean(inventory_value_history) / capital),
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI OPTIMAL EXECUTION WITH LIMIT ORDER BOOK — self-test")
    print("=" * 78)

    n_periods = 200

    print(f"\n[1] LIMIT ORDER BOOK MODELING")
    np.random.seed(2026)
    mid = np.zeros(n_periods)
    mid[0] = 100.0
    for t in range(1, n_periods):
        mid[t] = mid[t - 1] * (1 + np.random.normal(0, 0.001))

    bid_vol = np.clip(np.random.poisson(1000, n_periods), 100, None)
    ask_vol = np.clip(np.random.poisson(1000, n_periods), 100, None)

    book = limit_order_book_model(mid, bid_vol, ask_vol, levels=5)
    print(f"  Book: spread={book['spread'].mean()*100:.3f}%  "
          f"({book['spread_ticks'].mean():.1f} ticks)")
    print(f"  Avg bid depth: {book['bid_depth'].mean():.0f}  "
          f"Ask depth: {book['ask_depth'].mean():.0f}")
    print(f"  Avg imbalance (level 0): {book['imbalance'][:, 0].mean():.3f}")

    print(f"\n[2] LIMIT ORDER PLACEMENT OPTIMIZATION")
    placement = limit_order_placement_optimization(
        mid_price=100.0, bid_volume=1000, ask_volume=1000,
        order_size=500, max_tick_offset=3
    )
    print(f"  Best placement: limit_price={placement['best_placement']['limit_price']:.2f}  "
          f"offset={placement['best_placement']['offset_ticks']} ticks")
    print(f"  Fill probability: {placement['best_placement']['fill_probability']:.3f}  "
          f"Price improvement: {placement['best_placement']['price_improvement']*100:.3f}%")
    print(f"  Score: {placement['best_score']:.6f}")

    print(f"\n[3] QUEUE MANAGEMENT STRATEGY")
    qm = queue_management_strategy(mid, order_size=10000, rebalance_threshold=0.10)
    print(f"  Executed: {qm['executed']:.0f}/10000  "
          f"Completion: {qm['completion_rate']*100:.1f}%")
    print(f"  Fills: {qm['n_fills']}  Rebalances: {qm['n_rebalances']}")
    print(f"  Final equity: {qm['final_equity']:.4f}  Return: {qm['total_return']*100:.2f}%")

    print(f"\n[4] ORDER SLICING STRATEGY")
    for strat_name in ["vwap", "twap", "iceberg", "sniper"]:
        slice_result = order_slicing_strategy(mid, total_order=5000, n_slices=10, strategy=strat_name)
        print(f"  {strat_name:10s}: completion={slice_result['completion_rate']*100:.1f}%  "
              f"avg_fill=${slice_result['avg_fill_price']:.2f}  "
              f"cost={slice_result['slicing_cost']:.4f}  "
              f"slices={slice_result['n_slices']}")

    print(f"\n[5] FILL PROBABILITY MODELING")
    np.random.seed(2026)
    order_sizes = np.clip(np.random.normal(500, 200, n_periods), 10, None)
    limit_offsets = np.random.randint(-3, 1, n_periods)

    fp = fill_probability_model(mid, bid_vol, order_sizes, limit_offsets)
    print(f"  Avg fill probability: {fp['avg_fill_prob']:.3f}")
    print(f"  Avg queue ratio: {fp['avg_queue_ratio']:.2f}")
    print(f"  Fill probability by queue ratio:")
    for ratio, prob in fp['fill_by_queue_ratio'].items():
        print(f"    {ratio}: {prob:.3f}")

    print(f"\n[6] ADVERSE SELECTION WITH LIMIT ORDERS")
    np.random.seed(2026)
    limit_positions = np.random.randint(0, 3, n_periods)
    asi = adverse_selection_limit_orders(mid, limit_positions, bid_vol)
    print(f"  Fills: {asi['n_fills']}  "
          f"Avg adverse selection: {asi['avg_adverse_selection']*100:.4f}%")
    print(f"  Adverse ratio: {asi['adverse_ratio']*100:.1f}%")
    if asi['queue_adverse']:
        print(f"  Adverse by queue position:")
        for pos, val in asi['queue_adverse'].items():
            print(f"    {pos}: {val*100:.4f}%")

    print(f"\n[7] PASSIVE TRADING STRATEGY")
    passive = passive_trading_strategy(mid, bid_vol, ask_vol, capital=100000)
    print(f"  Final equity: ${passive['final_equity']:.2f}  "
          f"Return: {passive['total_return']*100:.2f}%")
    print(f"  Sharpe: {passive['sharpe']:.2f}  Max DD: {passive['max_drawdown']*100:.2f}%")
    print(f"  Spread earnings: ${passive['spread_earnings']:.2f}  "
          f"({passive['spread_earnings_pct']*100:.2f}%)")
    print(f"  Inventory utilization: {passive['inventory_utilization']*100:.1f}%")

    print(f"\n[8] LIMIT ORDER BOOK OPTIMIZATION DASHBOARD")
    print(f"  Book: spread={book['spread'].mean()*100:.3f}%  "
          f"depth={book['bid_depth'].mean():.0f}")
    print(f"  Placement: best={placement['best_placement']['limit_price']:.2f}  "
          f"fill_prob={placement['best_placement']['fill_probability']:.3f}")
    print(f"  Queue mgmt: completion={qm['completion_rate']*100:.1f}%  "
          f"rebalances={qm['n_rebalances']}")
    best_slice = max(
        [("vwap", order_slicing_strategy(mid, 5000, 10, "vwap")),
         ("twap", order_slicing_strategy(mid, 5000, 10, "twap")),
         ("iceberg", order_slicing_strategy(mid, 5000, 10, "iceberg")),
         ("sniper", order_slicing_strategy(mid, 5000, 10, "sniper"))],
        key=lambda x: x[1]['completion_rate'])
    print(f"  Best slicing: {best_slice[0]} (completion={best_slice[1]['completion_rate']*100:.1f}%)")
    print(f"  Fill prob: avg={fp['avg_fill_prob']:.3f}  "
          f"queue_ratio={fp['avg_queue_ratio']:.2f}")
    print(f"  Adverse selection: {asi['avg_adverse_selection']*100:.4f}%  "
          f"ratio={asi['adverse_ratio']*100:.1f}%")
    print(f"  Passive: Sharpe={passive['sharpe']:.2f}  "
          f"spread={passive['spread_earnings_pct']*100:.2f}%")
    print(f"  -> Limit order book execution optimizes order placement")
    print(f"    in the book. Placement optimization balances fill")
    print(f"    probability and price improvement. Queue management")
    print(f"    maintains favorable positions. Order slicing decomposes")
    print(f"    large orders. Fill probability models execution odds.")
    print(f"    Adverse selection measures the cost of resting orders.")
    print(f"    Passive trading earns the spread.")

    print("\n" + "=" * 78)
    print("  LIMIT ORDER BOOK OPTIMIZATION: book modeling,")
    print("  placement optimization, queue management, order")
    print("  slicing, fill probability, adverse selection,")
    print("  passive trading. Executing in the limit order book.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
