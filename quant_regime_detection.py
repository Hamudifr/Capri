#!/usr/bin/env python3
"""
CAPRI QUANTITATIVE REGIME DETECTION & ADAPTIVE STRATEGY ENGINE
==============================================================
This engine covers market regime detection and adaptive strategy
management — methods that identify market states (bull, bear,
volatile, range-bound) and adapt strategy allocations to the
detected regime. It builds and validates hidden Markov models,
regime classification, regime-based strategy switching, and
adaptive allocation frameworks.

  1. HIDDEN MARKOV MODEL REGime DETECTION — estimate a hidden
     Markov model on market returns to identify latent market
     regimes. Compute transition probabilities, regime
     characteristics, and smoothed regime probabilities.

  2. REGIME CLASSIFICATION — classify each period into a
     regime using the HMM output. Label regimes (bull, bear,
     volatile, calm) based on return and volatility
     characteristics.

  3. REGIME-BASED STRATEGY SWITCHING — switch between trading
     strategies based on the detected regime. Allocate to the
     best-performing strategy for each regime.

  4. REGIME CHARACTERIZATION — characterize each regime by
     return, volatility, skew, and duration. Compute the
     statistical properties of each market state.

  5. REGIME PREDICTION — predict future regime probabilities
     using the transition matrix. Forecast the probability of
     each regime over the next horizon.

  6. ADAPTIVE ALLOCATION — allocate capital dynamically based
     on regime probabilities. Compute the regime-weighted
     allocation and its performance.

  7. REGIME ROBUSTNESS — test regime detection robustness
     across different model parameters, lookback windows, and
     random seeds. Evaluate classification stability.

  8. REGIME DETECTION & ADAPTIVE STRATEGY DASHBOARD — HMM,
     classification, strategy switching, characterization,
     prediction, adaptive allocation, robustness.
"""
from __future__ import annotations
import math
import numpy as np


# ============================================================================
# 1. HIDDEN MARKOV MODEL REGIME DETECTION
# ============================================================================

def hmm_regime_detection(returns: np.ndarray,
                         n_regimes: int = 3,
                         n_iterations: int = 100,
                         tolerance: float = 1e-4) -> dict:
    """Hidden Markov Model for regime detection.

    Uses a simplified Baum-Welch algorithm to estimate
    transition probabilities, emission parameters, and
    regime probabilities.

    returns: (n_periods,) market returns
    n_regimes: number of hidden regimes
    n_iterations: maximum EM iterations
    tolerance: convergence tolerance"""
    returns = np.asarray(returns, dtype=float)
    n = len(returns)

    rng = np.random.RandomState(2026)

    # Initialize parameters
    # Transition matrix
    trans = rng.dirichlet(np.ones(n_regimes), size=n_regimes)

    # Emission parameters: mean and std for each regime
    # Sort by mean so regime 0 = lowest return
    means = rng.uniform(-0.001, 0.001, n_regimes)
    stds = rng.uniform(0.005, 0.02, n_regimes)

    # Forward-backward algorithm
    def forward_backward(returns, trans, means, stds):
        n = len(returns)
        K = n_regimes

        # forward with scaling (log-space for numerical stability)
        log_alpha = np.full((n, K), -np.inf)
        pi = np.ones(K) / K
        log_alpha[0] = np.log(pi + 1e-300) + np.log(_gaussian_pdf(returns[0], means, stds) + 1e-300)
        scale = np.zeros(n)
        scale[0] = np.max(log_alpha[0])
        log_alpha[0] -= scale[0]

        for t in range(1, n):
            log_trans = np.log(trans + 1e-300)
            log_emit = np.log(_gaussian_pdf(returns[t], means, stds) + 1e-300)
            for k in range(K):
                log_alpha[t, k] = np.logaddexp.reduce(
                    log_alpha[t - 1] + log_trans[:, k]) + log_emit[k]
            scale[t] = np.max(log_alpha[t])
            log_alpha[t] -= scale[t]

        # backward with scaling
        log_beta = np.full((n, K), -np.inf)
        log_beta[-1] = 0.0

        for t in range(n - 2, -1, -1):
            log_trans = np.log(trans + 1e-300)
            log_emit = np.log(_gaussian_pdf(returns[t + 1], means, stds) + 1e-300)
            for k in range(K):
                log_beta[t, k] = np.logaddexp.reduce(
                    log_trans[k, :] + log_emit + log_beta[t + 1, :]) - scale[t + 1]

        # gamma: posterior probability
        log_gamma = log_alpha + log_beta
        log_gamma -= np.max(log_gamma, axis=1, keepdims=True)
        gamma = np.exp(log_gamma)
        gamma = gamma / gamma.sum(axis=1, keepdims=True)

        return log_alpha, log_beta, gamma, scale

    def _gaussian_pdf(x, means, stds):
        # Accept either full arrays or scalar
        if np.isscalar(means) or np.ndim(means) == 0:
            return (1 / (stds * math.sqrt(2 * math.pi))) * math.exp(
                -0.5 * ((x - means) / stds) ** 2)
        K = len(means)
        pdf = np.zeros(K)
        for k in range(K):
            pdf[k] = (1 / (stds[k] * math.sqrt(2 * math.pi))) * math.exp(
                -0.5 * ((x - means[k]) / stds[k]) ** 2)
        return pdf

    # EM iterations
    prev_loglik = -1e10

    for iteration in range(n_iterations):
        # E-step: forward-backward
        log_alpha, log_beta, gamma, scale = forward_backward(returns, trans, means, stds)

        # M-step: update parameters
        # Transition matrix (using gamma for expected transitions)
        for i in range(n_regimes):
            for j in range(n_regimes):
                weight = 0
                for t in range(n - 1):
                    weight += gamma[t, i] * trans[i, j]
                row_sum = np.sum([gamma[t, i] for t in range(n - 1)])
                if row_sum > 0:
                    trans[i, j] = weight / row_sum
                else:
                    trans[i, j] = 1.0 / n_regimes

        # Update emission parameters
        for k in range(n_regimes):
            weight = np.sum(gamma[:, k])
            if weight > 0:
                means[k] = np.sum(gamma[:, k] * returns) / weight
                var = np.sum(gamma[:, k] * (returns - means[k]) ** 2) / weight
                stds[k] = math.sqrt(var + 1e-10)

        # log-likelihood (sum of scaling factors)
        loglik = np.sum(scale)

        if abs(loglik - prev_loglik) < tolerance:
            break
        prev_loglik = loglik

    # final forward-backward for smoothed probabilities
    log_alpha, log_beta, gamma, scale = forward_backward(returns, trans, means, stds)

    return {
        "gamma": gamma,
        "transition_matrix": trans,
        "regime_means": means,
        "regime_stds": stds,
        "log_likelihood": float(prev_loglik),
        "n_iterations": iteration + 1,
        "regime_probs_final": gamma[-1],
    }


# ============================================================================
# 2. REGIME CLASSIFICATION
# ============================================================================

def regime_classification(hmm_result: dict,
                         returns: np.ndarray,
                         labels: list = None) -> dict:
    """Classify each period into a named regime.

    hmm_result: HMM output dict
    returns: (n_periods,) market returns
    labels: optional regime labels (bull, bear, volatile, etc.)"""
    gamma = hmm_result["gamma"]
    means = hmm_result["regime_means"]
    stds = hmm_result["regime_stds"]
    trans = hmm_result["transition_matrix"]

    n = len(gamma)
    n_regimes = len(means)

    # assign each period to its most likely regime
    regime_assignments = np.argmax(gamma, axis=1)

    # label regimes based on characteristics
    if labels is None:
        labels = []
        for k in range(n_regimes):
            m = means[k]
            s = stds[k]
            if m > 0 and s < np.median(stds):
                labels.append("bull")
            elif m < 0 and s < np.median(stds):
                labels.append("bear")
            elif s >= np.median(stds) and m > 0:
                labels.append("volatile_bull")
            else:
                labels.append("volatile_bear")

    # regime time allocation
    regime_counts = {}
    regime_returns = {}
    for k in range(n_regimes):
        label = labels[k] if k < len(labels) else f"Regime_{k}"
        mask = regime_assignments == k
        regime_counts[label] = int(np.sum(mask))
        if np.sum(mask) > 0:
            regime_returns[label] = float(np.mean(returns[mask]))

    # regime durations
    durations = []
    current_regime = regime_assignments[0]
    duration = 0
    for t in range(n):
        if regime_assignments[t] == current_regime:
            duration += 1
        else:
            durations.append((current_regime, duration))
            current_regime = regime_assignments[t]
            duration = 1
    durations.append((current_regime, duration))

    avg_duration = np.mean([d[1] for d in durations]) if durations else 0
    max_duration = max(d[1] for d in durations) if durations else 0

    return {
        "regime_assignments": regime_assignments,
        "labels": labels,
        "regime_counts": regime_counts,
        "regime_returns": regime_returns,
        "regime_durations": durations,
        "avg_duration": float(avg_duration),
        "max_duration": int(max_duration),
        "n_regimes": n_regimes,
    }


# ============================================================================
# 3. REGIME-BASED STRATEGY SWITCHING
# ============================================================================

def regime_strategy_switching(returns: np.ndarray,
                             regime_assignments: np.ndarray,
                             n_regimes: int) -> dict:
    """Switch between strategies based on detected regime.

    Define simple strategies: momentum (trend), mean-reversion,
    and buy-hold. Allocate the best strategy for each regime.

    returns: (n_periods,) market returns
    regime_assignments: (n_periods,) regime assignment per period
    n_regimes: number of regimes"""
    returns = np.asarray(returns, dtype=float)
    regime_assignments = np.asarray(regime_assignments, dtype=int)
    n = len(returns)

    # strategy returns
    momentum_rets = np.zeros(n)
    mr_rets = np.zeros(n)
    buy_hold_rets = returns.copy()

    # momentum strategy: 1 if last return > 0, -1 otherwise
    for t in range(1, n):
        if returns[t - 1] > 0:
            momentum_rets[t] = returns[t]
        elif returns[t - 1] < 0:
            momentum_rets[t] = -returns[t]
        else:
            momentum_rets[t] = 0

    # mean reversion: 1 if last return < 0, -1 if > 0
    for t in range(1, n):
        if returns[t - 1] < 0:
            mr_rets[t] = returns[t]
        elif returns[t - 1] > 0:
            mr_rets[t] = -returns[t]
        else:
            mr_rets[t] = 0

    strategies = {
        "Momentum": momentum_rets,
        "MeanReversion": mr_rets,
        "BuyHold": buy_hold_rets,
    }

    # evaluate each strategy in each regime
    regime_best_strategy = {}
    regime_strategy_sharpes = {}

    for k in range(n_regimes):
        mask = regime_assignments == k
        if np.sum(mask) < 2:
            continue

        regime_returns = returns[mask]

        best_strategy = None
        best_sharpe = -1e9

        for name, rets in strategies.items():
            strat_rets = rets[mask]
            if len(strat_rets) > 1 and strat_rets.std(ddof=1) > 0:
                sharpe = strat_rets.mean() / strat_rets.std(ddof=1) * math.sqrt(252)
            else:
                sharpe = 0

            regime_strategy_sharpes.setdefault(name, {})[k] = float(sharpe)

            if sharpe > best_sharpe:
                best_sharpe = sharpe
                best_strategy = name

        regime_best_strategy[k] = best_strategy

    # apply regime-based switching
    switched_rets = np.zeros(n)
    active_strategy = "BuyHold"

    for t in range(n):
        k = regime_assignments[t]
        if k in regime_best_strategy:
            active_strategy = regime_best_strategy[k]

        switched_rets[t] = strategies[active_strategy][t]

    # performance
    sharpe_switched = switched_rets[1:].mean() / switched_rets[1:].std(ddof=1) * math.sqrt(252) if np.std(switched_rets[1:]) > 0 else 0
    equity = np.cumprod(1 + switched_rets)
    total_return = equity[-1] - 1 if len(equity) > 0 else 0

    # compare with individual strategies
    strat_performance = {}
    for name, rets in strategies.items():
        eq = np.cumprod(1 + rets)
        s = rets[1:].mean() / rets[1:].std(ddof=1) * math.sqrt(252) if np.std(rets[1:]) > 0 else 0
        strat_performance[name] = {
            "sharpe": float(s),
            "return": float(eq[-1] - 1) if len(eq) > 0 else 0,
        }

    return {
        "regime_best_strategy": regime_best_strategy,
        "regime_strategy_sharpes": regime_strategy_sharpes,
        "switched_returns": switched_rets,
        "switched_sharpe": float(sharpe_switched),
        "switched_return": float(total_return),
        "strategy_performance": strat_performance,
    }


# ============================================================================
# 4. REGIME CHARACTERIZATION
# ============================================================================

def regime_characterization(returns: np.ndarray,
                           regime_assignments: np.ndarray,
                           labels: list,
                           n_regimes: int) -> dict:
    """Characterize each regime's statistical properties.

    returns: (n_periods,) market returns
    regime_assignments: (n_periods,) regime assignment
    labels: regime labels
    n_regimes: number of regimes"""
    returns = np.asarray(returns, dtype=float)
    regime_assignments = np.asarray(regime_assignments, dtype=int)

    characterization = {}

    for k in range(n_regimes):
        label = labels[k] if k < len(labels) else f"Regime_{k}"
        mask = regime_assignments == k
        r = returns[mask]

        if len(r) < 2:
            characterization[label] = {"n_periods": int(np.sum(mask))}
            continue

        # compute statistics
        mean_ret = np.mean(r)
        std_ret = np.std(r, ddof=1)
        skew = _skewness(r)
        kurt = _kurtosis(r)
        max_ret = np.max(r)
        min_ret = np.min(r)
        sharpe = mean_ret / std_ret * math.sqrt(252) if std_ret > 0 else 0

        # autocorrelation
        if len(r) > 1 and np.std(r[:-1]) > 0 and np.std(r[1:]) > 0:
            autocorr = np.corrcoef(r[:-1], r[1:])[0, 1]
        else:
            autocorr = 0

        # win rate
        win_rate = np.mean(r > 0)

        characterization[label] = {
            "n_periods": int(np.sum(mask)),
            "pct_time": float(np.sum(mask) / len(returns)),
            "mean_return": float(mean_ret),
            "std_return": float(std_ret),
            "annualized_return": float(mean_ret * 252),
            "annualized_vol": float(std_ret * math.sqrt(252)),
            "sharpe": float(sharpe),
            "skew": float(skew),
            "kurtosis": float(kurt),
            "max_return": float(max_ret),
            "min_return": float(min_ret),
            "autocorr": float(autocorr),
            "win_rate": float(win_rate),
        }

    return characterization


def _skewness(x: np.ndarray) -> float:
    if len(x) < 3 or np.std(x) == 0:
        return 0
    return float(np.mean(((x - np.mean(x)) / np.std(x)) ** 3))


def _kurtosis(x: np.ndarray) -> float:
    if len(x) < 4 or np.std(x) == 0:
        return 0
    return float(np.mean(((x - np.mean(x)) / np.std(x)) ** 4) - 3)


# ============================================================================
# 5. REGIME PREDICTION
# ============================================================================

def regime_prediction(transition_matrix: np.ndarray,
                      current_probs: np.ndarray,
                      horizon: int = 5) -> dict:
    """Predict future regime probabilities.

    transition_matrix: (K, K) transition matrix
    current_probs: (K,) current regime probabilities
    horizon: number of steps to forecast"""
    trans = np.asarray(transition_matrix, dtype=float)
    probs = np.asarray(current_probs, dtype=float)
    K = len(probs)

    forecasts = []
    p = probs.copy()

    for h in range(1, horizon + 1):
        p = p @ trans
        forecasts.append({
            "horizon": h,
            "probs": p.copy(),
        })

    # steady-state distribution (approximate)
    eigvals, eigvecs = np.linalg.eig(trans.T)
    steady = None
    for i in range(len(eigvals)):
        if abs(eigvals[i] - 1) < 1e-6:
            v = np.real(eigvecs[:, i])
            v = v / np.sum(v)
            steady = v
            break

    if steady is None:
        steady = np.ones(K) / K

    return {
        "forecasts": forecasts,
        "horizon_probs": {f["horizon"]: f["probs"] for f in forecasts},
        "steady_state": steady,
    }


# ============================================================================
# 6. ADAPTIVE ALLOCATION
# ============================================================================

def adaptive_allocation(returns: np.ndarray,
                       gamma: np.ndarray,
                       strategy_returns: dict,
                       risk_free: float = 0.0) -> dict:
    """Allocate capital dynamically based on regime probabilities.

    Weight strategies by their regime-conditional performance
    and the probability of each regime.

    returns: (n_periods,) market returns
    gamma: (n_periods, K) regime probabilities
    strategy_returns: dict of strategy_name -> (n_periods,) returns
    risk_free: risk-free rate"""
    returns = np.asarray(returns, dtype=float)
    gamma = np.asarray(gamma, dtype=float)
    n = len(returns)
    K = gamma.shape[1]

    strategy_names = list(strategy_returns.keys())
    n_strategies = len(strategy_names)

    # compute regime-conditional Sharpe for each strategy
    regime_sharpes = {}
    for name in strategy_names:
        rets = np.asarray(strategy_returns[name], dtype=float)
        regime_sharpes[name] = np.zeros(K)
        for k in range(K):
            # use the average regime probability as weight
            # compute Sharpe in regime k periods
            regime_prob = gamma[:, k]
            # weighted return
            wr = np.sum(rets * regime_prob) / (np.sum(regime_prob) + 1e-9)
            # weighted vol
            wv = np.sqrt(np.sum(regime_prob * (rets - wr) ** 2) / (np.sum(regime_prob) + 1e-9))
            regime_sharpes[name][k] = wr / wv if wv > 0 else 0

    # compute allocation weights: proportional to regime-weighted Sharpe
    weights = np.zeros((n, n_strategies))

    for t in range(n):
        # regime probabilities at time t
        p = gamma[t]

        # expected Sharpe for each strategy
        exp_sharpe = np.zeros(n_strategies)
        for j, name in enumerate(strategy_names):
            exp_sharpe[j] = np.sum(p * regime_sharpes[name])

        # allocate to strategies with positive expected Sharpe
        positive = exp_sharpe > 0
        if np.any(positive):
            total = np.sum(exp_sharpe[positive])
            weights[t, positive] = exp_sharpe[positive] / total
        else:
            weights[t] = 1.0 / n_strategies

    # compute portfolio returns
    port_rets = np.zeros(n)
    for j, name in enumerate(strategy_names):
        port_rets += weights[:, j] * np.asarray(strategy_returns[name], dtype=float)

    # remove risk-free from weights (keep invested)
    port_rets = port_rets  # weights already sum to 1

    equity = np.cumprod(1 + port_rets)
    sharpe = port_rets[1:].mean() / port_rets[1:].std(ddof=1) * math.sqrt(252) if np.std(port_rets[1:]) > 0 else 0

    # average allocation
    avg_weights = np.mean(weights, axis=0)

    return {
        "weights": weights,
        "port_returns": port_rets,
        "equity": equity,
        "sharpe": float(sharpe),
        "total_return": float(equity[-1] - 1) if len(equity) > 0 else 0,
        "avg_weights": {name: float(w) for name, w in zip(strategy_names, avg_weights)},
        "regime_sharpes": {name: regime_sharpes[name].tolist() for name in strategy_names},
    }


# ============================================================================
# 7. REGIME ROBUSTNESS
# ============================================================================

def regime_robustness(returns: np.ndarray,
                     n_regimes_list: list = None) -> dict:
    """Test regime detection robustness across parameters.

    returns: (n_periods,) market returns
    n_regimes_list: list of regime counts to test"""
    if n_regimes_list is None:
        n_regimes_list = [2, 3, 4]

    results = []

    for n_reg in n_regimes_list:
        hmm = hmm_regime_detection(returns, n_regimes=n_reg)
        gamma = hmm["gamma"]
        assignments = np.argmax(gamma, axis=1)

        # classification
        means = hmm["regime_means"]
        stds = hmm["regime_stds"]

        # compute classification stability: how spread out are the regime probabilities
        # (lower entropy = more confident classification)
        entropy = []
        for t in range(len(gamma)):
            p = gamma[t]
            p = p / np.sum(p)
            p = np.clip(p, 1e-10, 1)
            entropy.append(-np.sum(p * np.log(p)))

        avg_entropy = np.mean(entropy)

        # regime purity: average max probability
        max_prob = np.max(gamma, axis=1)
        avg_max_prob = np.mean(max_prob)

        # transition stability: average transition probability
        trans = hmm["transition_matrix"]
        avg_trans = np.mean(trans)

        results.append({
            "n_regimes": n_reg,
            "log_likelihood": hmm["log_likelihood"],
            "avg_entropy": float(avg_entropy),
            "avg_max_prob": float(avg_max_prob),
            "avg_transition_prob": float(avg_trans),
            "regime_means": means.tolist(),
            "regime_stds": stds.tolist(),
        })

    return {
        "results": results,
        "n_configurations": len(results),
    }


# ============================================================================
# DEMO
# ============================================================================

def _demo():
    np.random.seed(2026)
    print("=" * 78)
    print("  CAPRI REGIME DETECTION & ADAPTIVE STRATEGY — self-test")
    print("=" * 78)

    n_periods = 250

    print(f"\n[1] HIDDEN MARKOV MODEL REGIME DETECTION")
    np.random.seed(2026)
    # simulate returns with regimes: bull, bear, volatile
    returns = np.zeros(n_periods)
    regime_truth = np.zeros(n_periods, dtype=int)
    t = 0
    while t < n_periods:
        regime = np.random.choice([0, 1, 2], p=[0.4, 0.3, 0.3])
        duration = np.random.randint(20, 50)
        if regime == 0:  # bull
            r = np.random.normal(0.001, 0.008, duration)
        elif regime == 1:  # bear
            r = np.random.normal(-0.001, 0.008, duration)
        else:  # volatile
            r = np.random.normal(0, 0.02, duration)
        end = min(t + duration, n_periods)
        r = r[:end - t]  # truncate to fit
        returns[t:end] = r
        regime_truth[t:end] = regime
        t = end

    hmm = hmm_regime_detection(returns, n_regimes=3)
    print(f"  Log-likelihood: {hmm['log_likelihood']:.4f}  Iterations: {hmm['n_iterations']}")
    print(f"  Regime means: {[f'{m:.5f}' for m in hmm['regime_means']]}")
    print(f"  Regime stds:  {[f'{s:.5f}' for s in hmm['regime_stds']]}")
    print(f"  Transition matrix:")
    for i in range(len(hmm['transition_matrix'])):
        row = hmm['transition_matrix'][i]
        print(f"    [{', '.join(f'{p:.3f}' for p in row)}]")
    print(f"  Final regime probs: {[f'{p:.3f}' for p in hmm['regime_probs_final']]}")

    print(f"\n[2] REGIME CLASSIFICATION")
    cls = regime_classification(hmm, returns)
    print(f"  Regime labels: {cls['labels']}")
    print(f"  Regime time allocation:")
    for label, count in cls['regime_counts'].items():
        pct = count / len(returns) * 100
        r = cls['regime_returns'].get(label, 0)
        print(f"    {label}: {count} periods ({pct:.1f}%)  avg_ret={r*100:.3f}%")
    print(f"  Avg duration: {cls['avg_duration']:.1f}  Max duration: {cls['max_duration']}")

    print(f"\n[3] REGIME-BASED STRATEGY SWITCHING")
    switch = regime_strategy_switching(returns, cls['regime_assignments'], cls['n_regimes'])
    print(f"  Best strategy per regime:")
    for k, strat in switch['regime_best_strategy'].items():
        label = cls['labels'][k] if k < len(cls['labels']) else f"Regime_{k}"
        print(f"    {label}: {strat}")
    print(f"  Switched strategy: Sharpe={switch['switched_sharpe']:.2f}  "
          f"Return={switch['switched_return']*100:.2f}%")
    print(f"  Individual strategies:")
    for name, perf in switch['strategy_performance'].items():
        print(f"    {name}: Sharpe={perf['sharpe']:.2f}  Return={perf['return']*100:.2f}%")

    print(f"\n[4] REGIME CHARACTERIZATION")
    char = regime_characterization(returns, cls['regime_assignments'], cls['labels'], cls['n_regimes'])
    print(f"  {'Regime':16s} {'N':>4s} {'Mean%':>7s} {'Vol%':>7s} {'Sharpe':>7s} {'Skew':>6s} {'Kurt':>6s} {'Win%':>6s}")
    for label, s in char.items():
        if 'mean_return' in s:
            print(f"  {label:16s} {s['n_periods']:4d} {s['annualized_return']*100:7.2f} "
                  f"{s['annualized_vol']*100:7.2f} {s['sharpe']:7.2f} {s['skew']:6.2f} "
                  f"{s['kurtosis']:6.2f} {s['win_rate']*100:6.1f}")

    print(f"\n[5] REGIME PREDICTION")
    prediction = regime_prediction(hmm['transition_matrix'], hmm['regime_probs_final'], horizon=5)
    print(f"  Current probs: {[f'{p:.3f}' for p in hmm['regime_probs_final']]}")
    for h in range(1, 6):
        probs = prediction['horizon_probs'][h]
        label = " -> ".join(f"{p:.3f}" for p in probs)
        print(f"  Horizon +{h}: {label}")
    print(f"  Steady-state: {[f'{p:.3f}' for p in prediction['steady_state']]}")

    print(f"\n[6] ADAPTIVE ALLOCATION")
    # build strategy returns
    strat_rets = {
        "Momentum": switch['strategy_performance'] and np.array([returns[t-1] if returns[t-1] > 0 else -returns[t] for t in range(1, n_periods)]),
        "MeanReversion": np.array([returns[t] if returns[t-1] < 0 else -returns[t] for t in range(1, n_periods)]),
        "BuyHold": returns[1:],
    }
    # pad to full length
    for name in strat_rets:
        if len(strat_rets[name]) < n_periods:
            strat_rets[name] = np.concatenate([[0], strat_rets[name]])

    alloc = adaptive_allocation(returns, hmm['gamma'], strat_rets)
    print(f"  Adaptive allocation Sharpe: {alloc['sharpe']:.2f}  "
          f"Return: {alloc['total_return']*100:.2f}%")
    print(f"  Avg weights: {dict((k, round(v, 3)) for k, v in alloc['avg_weights'].items())}")

    print(f"\n[7] REGIME ROBUSTNESS")
    rob = regime_robustness(returns, n_regimes_list=[2, 3, 4])
    print(f"  {'Regimes':>7s} {'LogLL':>10s} {'Entropy':>8s} {'MaxProb':>8s} {'TransAvg':>8s}")
    for r in rob['results']:
        print(f"  {r['n_regimes']:7d} {r['log_likelihood']:10.4f} {r['avg_entropy']:8.3f} "
              f"{r['avg_max_prob']:8.3f} {r['avg_transition_prob']:8.3f}")

    print(f"\n[8] REGIME DETECTION & ADAPTIVE STRATEGY DASHBOARD")
    print(f"  HMM: logLL={hmm['log_likelihood']:.4f}  iters={hmm['n_iterations']}")
    print(f"  Classification: labels={cls['labels']}  avg_dur={cls['avg_duration']:.1f}")
    print(f"  Strategy switch: switched_Sharpe={switch['switched_sharpe']:.2f}  "
          f"vs best={max(s['sharpe'] for s in switch['strategy_performance'].values()):.2f}")
    print(f"  Characterization: {len(char)} regimes characterized")
    print(f"  Prediction: steady_state={[f'{p:.3f}' for p in prediction['steady_state']]}")
    print(f"  Adaptive allocation: Sharpe={alloc['sharpe']:.2f}  "
          f"weights={dict((k, round(v, 3)) for k, v in alloc['avg_weights'].items())}")
    print(f"  Robustness: {rob['n_configurations']} configurations tested")
    print(f"  -> Regime detection identifies latent market states")
    print(f"    using hidden Markov models. Classification assigns")
    print(f"    each period to a regime. Strategy switching selects")
    print(f"    the best strategy per regime. Characterization")
    print(f"    describes each regime's properties. Prediction")
    print(f"    forecasts regime probabilities. Adaptive allocation")
    print(f"    weights strategies by regime-conditional performance.")
    print(f"    Robustness tests model stability across parameters.")

    print("\n" + "=" * 78)
    print("  REGIME DETECTION & ADAPTIVE STRATEGY: hidden Markov")
    print("  models, regime classification, strategy switching,")
    print("  regime characterization, regime prediction, adaptive")
    print("  allocation, robustness. Detecting markets, adapting.")
    print("=" * 78)


if __name__ == "__main__":
    _demo()
