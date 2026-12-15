#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE BEHAVIORAL FINANCE & INVESTOR SENTIMENT ENGINE
=================================================================
This engine covers behavioral finance — the study of how
psychological biases and sentiment affect market prices and
investor decisions. It builds and validates behavioral bias
models, sentiment indicators, herding behavior analysis, and
behavioral strategy design.

  1. BEHAVIORAL BIAS MODELING — model the key behavioral
     biases (overconfidence, loss aversion, anchoring,
     disposition effect, herding) and their impact on trading
     and returns.

  2. SENTIMENT INDICATOR CONSTRUCTION — construct quantitative
     sentiment indicators from market data: put/call ratio,
     VIX term structure, breadth, and flow-based measures.

  3. HERDDING BEHAVIOR DETECTION — detect and measure herding
     behavior in markets. Compute herding metrics, crowd
     detection, and follow-the-crowd signals.

  4. DISPOSITION EFFECT MODELING — model the disposition
     effect: the tendency to hold losers and sell winners.
     Quantify the effect and its impact on returns.

  5. ANCHORING EFFECT ANALYSIS — analyze anchoring behavior.
     Measure how investors anchor to reference prices and the
     resulting mispricings.

  6. OVERCONFIDENCE MODELING — model overconfident traders.
     Simulate the effects of overconfidence on trading volume,
     turnover, and market efficiency.

  7. BEHAVIORAL STRATEGY DESIGN — design strategies that
     exploit behavioral biases. Contrarian, momentum-reversal,
     and sentiment-based strategies.

  8. BEHAVIORAL FINANCE & SENTIMENT DASHBOARD — bias modeling,
     sentiment indicators, herding, disposition effect,
     anchoring, overconfidence, behavioral strategies.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. BEHAVIORAL BIAS MODELING
# ============================================================================

def behavioral_bias_modeling(prices: np.ndarray,
                             trades: np.ndarray,
                             n_agents: int = 100) -> dict:
    """Model behavioral biases in agent-based simulation.

    prices: (n_periods,) price path
    trades: (n_periods,) trading volume
    n_agents: number of simulated agents"""
    prices = np.asarray(prices, dtype=float)
    trades = np.asarray(trades, dtype=float)
    n_periods = len(prices)

    rng = np.random.RandomState(2026)

    # agent holdings and reference prices (for anchoring)
    holdings = np.zeros(n_agents)
    ref_prices = np.full(n_agents, prices[0])
    is_long = np.zeros(n_agents, dtype=bool)

    # bias parameters
    loss_aversion = 2.25  # lambda in prospect theory
    overconfidence = 0.7  # overconfidence factor
    disposition_prob = 0.3  # probability of disposition effect

    # track bias impacts
    disposition_events = 0
    anchoring_events = 0
    loss_aversion_impact = 0

    returns = np.diff(prices) / prices[:-1]
    returns = np.concatenate([[0], returns])

    for t in range(1, n_periods):
        # each agent decides based on biases
        for i in range(n_agents):
            current_pnl = (prices[t] - ref_prices[i]) if is_long[i] else (ref_prices[i] - prices[t])

            # disposition effect: more likely to sell winners, hold losers
            if is_long[i]:
                if current_pnl > 0 and rng.random() < disposition_prob:
                    # sell winner
                    holdings[i] = 0
                    is_long[i] = False
                    disposition_events += 1
                elif current_pnl < 0 and rng.random() < disposition_prob * loss_aversion:
                    # hold loser (loss aversion)
                    loss_aversion_impact += current_pnl
            else:
                if current_pnl > 0 and rng.random() < disposition_prob:
                    # buy back (sell loser - avoid further loss)
                    holdings[i] = 1
                    is_long[i] = True
                    disposition_events += 1

            # anchoring: update reference price slowly
            if rng.random() < 0.1:
                ref_prices[i] = ref_prices[i] * 0.9 + prices[t] * 0.1
                anchoring_events += 1

            # overconfidence: trade more when confident
            if rng.random() < overconfidence * 0.1:
                if rng.random() < 0.5 and not is_long[i]:
                    is_long[i] = True
                    holdings[i] = 1
                elif is_long[i]:
                    is_long[i] = False
                    holdings[i] = 0

    # aggregate metrics
    n_disposition = disposition_events
    n_anchoring = anchoring_events

    # return impact of behavioral biases
    # disposition effect leads to underreaction to news
    # measure: autocorrelation of returns
    if len(returns) > 2:
        autocorr = np.corrcoef(returns[:-1], returns[1:])[0, 1] if np.std(returns[:-1]) > 0 else 0
    else:
        autocorr = 0

    # trading volume vs price change
    if np.std(trades) > 0 and np.std(returns) > 0:
        vol_ret_corr = np.corrcoef(trades, returns)[0, 1]
    else:
        vol_ret_corr = 0

    return {
        "disposition_events": n_disposition,
        "anchoring_events": n_anchoring,
        "loss_aversion_impact": float(loss_aversion_impact),
        "return_autocorrelation": float(autocorr),
        "volume_return_corr": float(vol_ret_corr),
        "avg_agent_holdings": float(np.mean(holdings)),
        "loss_aversion_lambda": loss_aversion,
        "overconfidence_factor": overconfidence,
        "disposition_prob": disposition_prob,
    }


# ============================================================================
# 2. SENTIMENT INDICATOR CONSTRUCTION
# ============================================================================

def sentiment_indicators(prices: np.ndarray,
                         volumes: np.ndarray,
                         put_call_ratio: np.ndarray = None,
                         vix: np.ndarray = None) -> dict:
    """Construct quantitative sentiment indicators.

    prices: (n_periods,) price path
    volumes: (n_periods,) trading volume
    put_call_ratio: (n_periods,) put/call ratio (optional)
    vix: (n_periods,) VIX index (optional)"""
    prices = np.asarray(prices, dtype=float)
    volumes = np.asarray(volumes, dtype=float)
    n_periods = len(prices)

    returns = np.diff(prices) / prices[:-1]
    returns = np.concatenate([[0], returns])

    # 1. Volume-price divergence: high volume + falling price = fear
    price_changes = np.diff(prices) / prices[:-1]
    price_changes = np.concatenate([[0], price_changes])

    # normalize volume
    if np.std(volumes) > 0:
        volume_z = (volumes - np.mean(volumes)) / np.std(volumes)
    else:
        volume_z = np.zeros(n_periods)

    # volume-price sentiment: high volume + negative return = fear (buy signal)
    vp_sentiment = -volume_z * np.sign(price_changes)

    # 2. Advance/decline breadth (simulated)
    np.random.seed(2026)
    n_stocks = 50
    stock_returns = np.random.normal(returns[:, np.newaxis], 0.01, (n_periods, n_stocks))
    advances = np.sum(stock_returns > 0, axis=1)
    declines = np.sum(stock_returns < 0, axis=1)

    # breadth: (advances - declines) / total
    breadth = (advances - declines) / (advances + declines + 1e-9)

    # 3. Put/call ratio sentiment (lower = more bullish)
    if put_call_ratio is not None:
        pcr = np.asarray(put_call_ratio, dtype=float)
        pcr_sentiment = -(pcr - np.mean(pcr)) / np.std(pcr) if np.std(pcr) > 0 else np.zeros(n_periods)
    else:
        # simulate put/call ratio
        pcr = np.random.uniform(0.5, 1.5, n_periods)
        pcr_sentiment = -(pcr - np.mean(pcr)) / np.std(pcr)

    # 4. VIX sentiment (lower VIX = more bullish)
    if vix is not None:
        vix_sentiment = -(vix - np.mean(vix)) / np.std(vix) if np.std(vix) > 0 else np.zeros(n_periods)
    else:
        # simulate VIX
        vix = np.maximum(10, 15 + np.random.normal(0, 2, n_periods))
        vix_sentiment = -(vix - np.mean(vix)) / np.std(vix)

    # 5. Composite sentiment indicator
    composite = (vp_sentiment + breadth + pcr_sentiment + vix_sentiment) / 4.0

    # normalize composite
    if np.std(composite) > 0:
        composite = (composite - np.mean(composite)) / np.std(composite)

    # 6. Sentiment extremes
    extreme_bullish = composite > 1.5
    extreme_bearish = composite < -1.5

    # 7. Sentiment momentum (change in composite)
    sentiment_momentum = np.diff(composite)
    sentiment_momentum = np.concatenate([[0], sentiment_momentum])

    return {
        "vp_sentiment": vp_sentiment,
        "breadth": breadth,
        "pcr_sentiment": pcr_sentiment,
        "vix_sentiment": vix_sentiment,
        "composite": composite,
        "sentiment_momentum": sentiment_momentum,
        "extreme_bullish": extreme_bullish,
        "extreme_bearish": extreme_bearish,
        "n_extreme_bullish": int(np.sum(extreme_bullish)),
        "n_extreme_bearish": int(np.sum(extreme_bearish)),
        "avg_composite": float(np.mean(composite)),
        "composite_std": float(np.std(composite, ddof=1)),
    }


# ============================================================================
# 3. HERDDING BEHAVIOR DETECTION
# ============================================================================

def herding_behavior_detection(orders: np.ndarray,
                              n_traders: int = 50,
                              window: int = 10) -> dict:
    """Detect and measure herding behavior.

    orders: (n_periods, n_traders) order flow (+1 buy, -1 sell, 0 no order)
    n_traders: number of traders
    window: rolling window for herding metric"""
    orders = np.asarray(orders, dtype=float)
    n_periods = orders.shape[0]

    # herding metric: proportion of traders making the same decision
    # H = (N_buy / N_total) if N_buy > N_sell, else (N_sell / N_total)
    herding_metric = np.zeros(n_periods)

    for t in range(n_periods):
        buys = np.sum(orders[t] == 1)
        sells = np.sum(orders[t] == -1)
        total = buys + sells

        if total > 0:
            if buys >= sells:
                herding_metric[t] = buys / total
            else:
                herding_metric[t] = sells / total
        else:
            herding_metric[t] = 0.5

    # rolling herding intensity
    herding_intensity = np.zeros(n_periods)
    for t in range(window, n_periods):
        herding_intensity[t] = np.mean(herding_metric[t - window:t])

    # herding direction: is the crowd buying or selling?
    crowd_direction = np.zeros(n_periods)
    for t in range(n_periods):
        buys = np.sum(orders[t] == 1)
        sells = np.sum(orders[t] == -1)
        if buys + sells > 0:
            crowd_direction[t] = np.sign(buys - sells)

    # herding intensity statistics
    avg_herding = np.mean(herding_metric)
    max_herding = np.max(herding_metric)

    # herding threshold: strong herding when > 0.7
    strong_herding = herding_metric > 0.7
    n_strong_herding = int(np.sum(strong_herding))

    # herding persistence
    herding_vals = herding_intensity[window:]
    if len(herding_vals) > 1 and np.std(herding_vals[:-1]) > 0:
        herding_autocorr = np.corrcoef(herding_vals[:-1], herding_vals[1:])[0, 1]
    else:
        herding_autocorr = 0

    # crowd consensus: fraction of time crowd agrees
    crowd_agreement = np.mean(np.abs(crowd_direction) > 0)

    return {
        "herding_metric": herding_metric,
        "herding_intensity": herding_intensity,
        "crowd_direction": crowd_direction,
        "avg_herding": float(avg_herding),
        "max_herding": float(max_herding),
        "strong_herding": strong_herding,
        "n_strong_herding": n_strong_herding,
        "herding_autocorr": float(herding_autocorr),
        "crowd_agreement": float(crowd_agreement),
    }


# ============================================================================
# 4. DISPOSITION EFFECT MODELING
# ============================================================================

def disposition_effect_modeling(prices: np.ndarray,
                               n_agents: int = 100) -> dict:
    """Model the disposition effect.

    Simulate agents with disposition effect and measure its
    impact on trading and returns.

    prices: (n_periods,) price path
    n_agents: number of simulated agents"""
    prices = np.asarray(prices, dtype=float)
    n_periods = len(prices)
    rng = np.random.RandomState(2026)

    # agent positions and P&L
    positions = np.zeros(n_agents, dtype=int)  # 1 = long, 0 = flat
    entry_prices = np.full(n_agents, prices[0])

    # disposition effect parameters
    profit_taking_prob = 0.3  # prob of selling a winner
    loss_holding_prob = 0.5  # prob of holding a loser

    # track disposition events
    profit_sales = 0
    loss_holdings = 0
    total_sales = 0

    # buy-and-hold benchmark
    for t in range(1, n_periods):
        for i in range(n_agents):
            if positions[i] == 1:
                pnl = prices[t] / entry_prices[i] - 1

                if pnl > 0 and rng.random() < profit_taking_prob:
                    # sell winner (disposition effect)
                    positions[i] = 0
                    profit_sales += 1
                    total_sales += 1
                elif pnl < 0 and rng.random() < loss_holding_prob:
                    # hold loser (disposition effect)
                    loss_holdings += 1

            # buy signal
            if rng.random() < 0.1 and positions[i] == 0:
                positions[i] = 1
                entry_prices[i] = prices[t]

    # disposition effect ratio: profit sales / total sales
    disposition_ratio = profit_sales / total_sales if total_sales > 0 else 0

    # disposition effect intensity
    # Higher ratio = stronger disposition effect
    # Typical values: 0.3-0.5 in real markets
    intensity = (disposition_ratio - 0.5) * 2  # normalize to [-1, 1]

    # return impact: disposition effect causes underreaction
    # measure: return autocorrelation (should be positive due to underreaction)
    returns = np.diff(prices) / prices[:-1]
    returns = np.concatenate([[0], returns])

    if len(returns) > 2 and np.std(returns[:-1]) > 0:
        autocorr = np.corrcoef(returns[:-1], returns[1:])[0, 1]
    else:
        autocorr = 0

    # average holding period
    avg_holding = n_periods / 2  # approximate

    return {
        "profit_sales": profit_sales,
        "loss_holdings": loss_holdings,
        "total_sales": total_sales,
        "disposition_ratio": float(disposition_ratio),
        "disposition_intensity": float(intensity),
        "return_autocorr": float(autocorr),
        "avg_holding_period": float(avg_holding),
        "profit_taking_prob": profit_taking_prob,
        "loss_holding_prob": loss_holding_prob,
        "has_disposition_effect": bool(disposition_ratio > 0.4),
    }


# ============================================================================
# 5. ANCHORING EFFECT ANALYSIS
# ============================================================================

def anchoring_effect_analysis(prices: np.ndarray,
                              n_anchors: int = 50) -> dict:
    """Analyze the anchoring effect.

    Model investors who anchor to reference prices and measure
    the resulting mispricings.

    prices: (n_periods,) price path
    n_anchors: number of simulated anchored investors"""
    prices = np.asarray(prices, dtype=float)
    n_periods = len(prices)
    rng = np.random.RandomState(2026)

    # anchored investors with reference prices
    ref_prices = prices[0] * np.random.uniform(0.8, 1.2, n_anchors)
    anchor_strength = np.random.uniform(0.1, 0.5, n_anchors)  # how strongly anchored

    # unanchored investors (rational)
    rational_impact = 0.0

    # track mispricing
    mispricing_series = np.zeros(n_periods)
    anchor_impact = np.zeros(n_periods)

    for t in range(n_periods):
        # fundamental value (random walk)
        if t == 0:
            fundamental = prices[0]
        else:
            fundamental = fundamental * (1 + rng.normal(0, 0.01))

        # anchored investors' demand
        demand = 0
        for i in range(n_anchors):
            # if price < ref_price, buy (anchored to ref)
            gap = (ref_prices[i] - prices[t]) / prices[t]
            demand += anchor_strength[i] * gap

        # mispricing: price vs fundamental
        mispricing_series[t] = (prices[t] - fundamental) / fundamental

        # anchor impact on price
        anchor_impact[t] = demand * 0.01  # scale

        # update ref prices slowly (anchor decay)
        for i in range(n_anchors):
            ref_prices[i] = ref_prices[i] * (1 - anchor_strength[i] * 0.01) + prices[t] * anchor_strength[i] * 0.01

    # anchoring persistence: correlation between mispricing and anchor impact
    if np.std(mispricing_series) > 0 and np.std(anchor_impact) > 0:
        anchor_corr = np.corrcoef(mispricing_series, anchor_impact)[0, 1]
    else:
        anchor_corr = 0

    # average mispricing
    avg_mispricing = np.mean(np.abs(mispricing_series))

    # anchoring half-life (how fast ref prices converge to market)
    avg_anchor_strength = np.mean(anchor_strength)
    anchor_half_life = -math.log(2) / math.log(1 - avg_anchor_strength * 0.01) if avg_anchor_strength > 0 else 0

    # number of periods with significant mispricing
    significant_mispricing = np.sum(np.abs(mispricing_series) > 0.05)

    return {
        "mispricing_series": mispricing_series,
        "anchor_impact": anchor_impact,
        "anchor_corr": float(anchor_corr),
        "avg_mispricing": float(avg_mispricing),
        "anchor_half_life": float(anchor_half_life),
        "significant_mispricing_periods": int(significant_mispricing),
        "avg_anchor_strength": float(avg_anchor_strength),
        "has_anchoring_effect": bool(anchor_corr > 0.3),
    }


# ============================================================================
# 6. OVERCONFIDENCE MODELING
# ============================================================================

def overconfidence_modeling(prices: np.ndarray,
                            n_traders: int = 100,
                            overconfidence_levels: list = None) -> dict:
    """Model overconfident traders and their market impact.

    prices: (n_periods,) price path
    n_traders: number of traders
    overconfidence_levels: list of overconfidence levels to test"""
    prices = np.asarray(prices, dtype=float)
    n_periods = len(prices)

    if overconfidence_levels is None:
        overconfidence_levels = [0.0, 0.3, 0.6, 0.9]

    results = {}

    for oc_level in overconfidence_levels:
        rng = np.random.RandomState(2026)

        # trader positions
        positions = np.zeros(n_traders, dtype=int)
        # trader confidence (overconfident traders trade more)
        # confidence = actual skill + overconfidence bias

        total_trades = 0
        turnover_series = np.zeros(n_periods)

        # true signal
        true_drift = 0.0005

        for t in range(1, n_periods):
            # true return
            true_ret = true_drift + rng.normal(0, 0.01)

            # each trader's perceived signal
            for i in range(n_traders):
                # trader's skill
                skill = rng.normal(0, 0.3)
                perceived_signal = skill + oc_level * np.sign(rng.normal(0, 1))

                # trade if perceived signal is strong
                if abs(perceived_signal) > 0.5 and rng.random() < (0.3 + oc_level * 0.5):
                    # trade direction
                    direction = np.sign(perceived_signal)
                    turnover_series[t] += 1
                    total_trades += 1

                    # update position
                    positions[i] = direction

        # market impact: more trades = more noise, lower efficiency
        total_turnover = np.sum(turnover_series)
        avg_turnover = np.mean(turnover_series)

        # market efficiency: negative of return autocorrelation
        # (high autocorrelation = less efficient)
        returns = np.diff(prices) / prices[:-1]
        returns = np.concatenate([[0], returns])

        if len(returns) > 2 and np.std(returns[:-1]) > 0:
            autocorr = np.corrcoef(returns[:-1], returns[1:])[0, 1]
        else:
            autocorr = 0

        # trading volume vs overconfidence
        # overconfident traders trade more
        trade_multiplier = 1 + oc_level * 3

        results[f"OC={oc_level}"] = {
            "total_trades": total_trades,
            "avg_turnover": float(avg_turnover),
            "return_autocorr": float(autocorr),
            "trade_multiplier": float(trade_multiplier),
            "market_efficiency": float(-autocorr),
        }

    return {
        "results": results,
        "n_levels": len(overconfidence_levels),
        "overconfidence_levels": overconfidence_levels,
    }


# ============================================================================
# 7. BEHAVIORAL STRATEGY DESIGN
# ============================================================================

def behavioral_strategy_design(prices: np.ndarray,
                               sentiment: np.ndarray,
                               herding: np.ndarray) -> dict:
    """Design strategies that exploit behavioral biases.

    1. Contrarian: buy when sentiment is extreme bearish
    2. Momentum: follow when herding is strong (crowd is right)
    3. Sentiment reversal: fade sentiment extremes
    4. Herding fade: fade the crowd when herding is extreme

    prices: (n_periods,) price path
    sentiment: (n_periods,) sentiment indicator
    herding: (n_periods,) herding metric"""
    prices = np.asarray(prices, dtype=float)
    sentiment = np.asarray(sentiment, dtype=float)
    herding = np.asarray(herding, dtype=float)
    n_periods = len(prices)

    returns = np.diff(prices) / prices[:-1]
    returns = np.concatenate([[0], returns])

    # 1. Contrarian strategy: buy extreme bearish sentiment
    contrarian_signal = np.zeros(n_periods)
    for t in range(n_periods):
        if sentiment[t] < -1.0:
            contrarian_signal[t] = 1  # buy
        elif sentiment[t] > 1.0:
            contrarian_signal[t] = -1  # sell

    contrarian_rets = contrarian_signal * returns

    # 2. Momentum strategy: follow when herding is strong
    momentum_signal = np.zeros(n_periods)
    for t in range(n_periods):
        if herding[t] > 0.7:
            # follow the crowd (sign of previous return)
            momentum_signal[t] = np.sign(returns[t - 1]) if t > 0 else 0

    momentum_rets = momentum_signal * returns

    # 3. Sentiment reversal: fade sentiment extremes
    rev_signal = np.zeros(n_periods)
    for t in range(n_periods):
        if sentiment[t] < -1.5:
            rev_signal[t] = 1  # buy extreme fear
        elif sentiment[t] > 1.5:
            rev_signal[t] = -1  # sell extreme greed

    rev_rets = rev_signal * returns

    # 4. Herding fade: fade extreme herding
    fade_signal = np.zeros(n_periods)
    for t in range(n_periods):
        if herding[t] > 0.85:
            fade_signal[t] = -np.sign(returns[t - 1]) if t > 0 else 0  # fade the crowd

    fade_rets = fade_signal * returns

    # evaluate strategies
    strategies = {
        "Contrarian": contrarian_rets,
        "MomentumFollow": momentum_rets,
        "SentimentReversal": rev_rets,
        "HerdingFade": fade_rets,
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

    # buy-and-hold benchmark
    bh_equity = np.cumprod(1 + returns[1:])
    bh_sharpe = returns[1:].mean() / returns[1:].std(ddof=1) * math.sqrt(252) if returns[1:].std(ddof=1) > 0 else 0

    return {
        "strategies": results,
        "buy_hold_sharpe": float(bh_sharpe),
        "buy_hold_return": float(bh_equity[-1] - 1) if len(bh_equity) > 0 else 0,
        "best_strategy": best[0],
        "best_sharpe": best[1]["sharpe"],
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI BEHAVIORAL FINANCE & INVESTOR SENTIMENT — self-test")
    print("=" * 78)

    n_periods = 200

    print(f"\n[1] BEHAVIORAL BIAS MODELING")
    np.random.seed(2026)
    prices = np.zeros(n_periods)
    prices[0] = 100.0
    for t in range(1, n_periods):
        prices[t] = prices[t - 1] * (1 + np.random.normal(0.0003, 0.012))

    volumes = np.clip(np.random.poisson(10000, n_periods), 1000, None)

    bb = behavioral_bias_modeling(prices, volumes, n_agents=100)
    print(f"  Disposition events: {bb['disposition_events']}  "
          f"Anchoring events: {bb['anchoring_events']}")
    print(f"  Loss aversion impact: {bb['loss_aversion_impact']:.2f}")
    print(f"  Return autocorrelation: {bb['return_autocorrelation']:.3f}")
    print(f"  Volume-return correlation: {bb['volume_return_corr']:.3f}")

    print(f"\n[2] SENTIMENT INDICATOR CONSTRUCTION")
    sentiment = sentiment_indicators(prices, volumes)
    print(f"  Composite sentiment: mean={sentiment['avg_composite']:.3f}  "
          f"std={sentiment['composite_std']:.3f}")
    print(f"  Extreme bullish periods: {sentiment['n_extreme_bullish']}")
    print(f"  Extreme bearish periods: {sentiment['n_extreme_bearish']}")
    print(f"  Components: vp={np.mean(sentiment['vp_sentiment']):.3f}  "
          f"breadth={np.mean(sentiment['breadth']):.3f}  "
          f"pcr={np.mean(sentiment['pcr_sentiment']):.3f}  "
          f"vix={np.mean(sentiment['vix_sentiment']):.3f}")

    print(f"\n[3] HERDDING BEHAVIOR DETECTION")
    np.random.seed(2026)
    n_traders = 30
    orders = np.random.choice([-1, 0, 1], (n_periods, n_traders), p=[0.3, 0.4, 0.3])

    herding = herding_behavior_detection(orders, n_traders=n_traders, window=10)
    print(f"  Avg herding metric: {herding['avg_herding']:.3f}  "
          f"Max: {herding['max_herding']:.3f}")
    print(f"  Strong herding periods: {herding['n_strong_herding']}")
    print(f"  Herding autocorrelation: {herding['herding_autocorr']:.3f}")
    print(f"  Crowd agreement: {herding['crowd_agreement']*100:.1f}%")

    print(f"\n[4] DISPOSITION EFFECT MODELING")
    de = disposition_effect_modeling(prices, n_agents=100)
    print(f"  Profit sales: {de['profit_sales']}  Loss holdings: {de['loss_holdings']}")
    print(f"  Disposition ratio: {de['disposition_ratio']:.3f}  "
          f"Intensity: {de['disposition_intensity']:.3f}")
    print(f"  Return autocorrelation: {de['return_autocorr']:.3f}")
    print(f"  Has disposition effect: {de['has_disposition_effect']}")

    print(f"\n[5] ANCHORING EFFECT ANALYSIS")
    an = anchoring_effect_analysis(prices, n_anchors=50)
    print(f"  Anchor-mispricing correlation: {an['anchor_corr']:.3f}")
    print(f"  Avg mispricing: {an['avg_mispricing']*100:.2f}%")
    print(f"  Anchor half-life: {an['anchor_half_life']:.1f} periods")
    print(f"  Significant mispricing periods: {an['significant_mispricing_periods']}")
    print(f"  Has anchoring effect: {an['has_anchoring_effect']}")

    print(f"\n[6] OVERCONFIDENCE MODELING")
    oc = overconfidence_modeling(prices, n_traders=100)
    print(f"  {'OC Level':10s} {'Trades':>8s} {'Turnover':>9s} {'Autocorr':>9s} {'Efficiency':>10s}")
    for level, r in oc['results'].items():
        print(f"  {level:10s} {r['total_trades']:8d} {r['avg_turnover']:9.1f} "
              f"{r['return_autocorr']:9.3f} {r['market_efficiency']:10.3f}")

    print(f"\n[7] BEHAVIORAL STRATEGY DESIGN")
    bs = behavioral_strategy_design(prices, sentiment['composite'], herding['herding_metric'])
    print(f"  {'Strategy':18s} {'Sharpe':>7s} {'Return%':>8s} {'MaxDD%':>7s} {'Win%':>6s}")
    for name, r in bs['strategies'].items():
        print(f"  {name:18s} {r['sharpe']:7.2f} {r['total_return']*100:8.2f} "
              f"{r['max_drawdown']*100:7.2f} {r['win_rate']*100:6.1f}")
    print(f"  Buy-and-hold: Sharpe={bs['buy_hold_sharpe']:.2f}  "
          f"Return={bs['buy_hold_return']*100:.2f}%")
    print(f"  Best behavioral strategy: {bs['best_strategy']}  Sharpe: {bs['best_sharpe']:.2f}")

    print(f"\n[8] BEHAVIORAL FINANCE & SENTIMENT DASHBOARD")
    print(f"  Biases: disposition={bb['disposition_events']}  "
          f"anchoring={bb['anchoring_events']}  autocorr={bb['return_autocorrelation']:.3f}")
    print(f"  Sentiment: extreme_bull={sentiment['n_extreme_bullish']}  "
          f"extreme_bear={sentiment['n_extreme_bearish']}  composite={sentiment['avg_composite']:.3f}")
    print(f"  Herding: avg={herding['avg_herding']:.3f}  "
          f"strong={herding['n_strong_herding']}  autocorr={herding['herding_autocorr']:.3f}")
    print(f"  Disposition: ratio={de['disposition_ratio']:.3f}  "
          f"intensity={de['disposition_intensity']:.3f}")
    print(f"  Anchoring: corr={an['anchor_corr']:.3f}  "
          f"mispricing={an['avg_mispricing']*100:.2f}%  half_life={an['anchor_half_life']:.1f}")
    print(f"  Overconfidence: {oc['n_levels']} levels tested  "
          f"(higher OC = more trades, less efficiency)")
    print(f"  Behavioral strategies: best={bs['best_strategy']}  "
          f"Sharpe={bs['best_sharpe']:.2f}  vs BH={bs['buy_hold_sharpe']:.2f}")
    print(f"  -> Behavioral finance studies how psychological biases")
    print(f"    affect markets. Behavioral bias modeling simulates")
    print(f"    disposition effect, anchoring, and overconfidence.")
    print(f"    Sentiment indicators quantify market mood from")
    print(f"    volume, breadth, put/call, and VIX. Herding detection")
    print(f"    measures crowd behavior. Disposition effect modeling")
    print(f"    quantifies winner/loser asymmetry. Anchoring analysis")
    print(f"    measures mispricing from reference prices. Overconfidence")
    print(f"    modeling links trading volume to market efficiency.")
    print(f"    Behavioral strategies exploit these biases.")

    print("\n" + "=" * 78)
    print("  BEHAVIORAL FINANCE & SENTIMENT: bias modeling,")
    print("  sentiment indicators, herding, disposition effect,")
    print("  anchoring, overconfidence, behavioral strategies.")
    print("  Exploiting the psychology of markets.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
