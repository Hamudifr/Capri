"""Inventory demand planning core (S344).

Deterministic, offline, stdlib-only model of ECC's inventory-demand-planning
skill: the quantitative machinery of demand planning - ABC/XYZ classification,
safety-stock and reorder-point calculation, promotional lift and post-promo
dip estimation, and forecast-accuracy metrics.

The buildable core is the arithmetic, not the role-play:

* **ABC** classifies SKUs by value contribution (A = top 20% of SKUs, B = next
  30%, C = bottom 50%); **XYZ** classifies by demand predictability via the
  coefficient of variation (X < 0.5, Y 0.5-1.0, Z > 1.0).
* **Safety stock** is ``SS = Z * sigma_d * sqrt(LT + RP)`` for stationary
  demand, and ``SS = Z * sqrt(LT_avg * sigma_d^2 + d_avg^2 * sigma_LT^2)`` when
  lead times vary.
* **Reorder point** is average demand during lead time plus safety stock;
  **EOQ** is ``sqrt(2DS/H)``; **inventory position** is on-hand + on-order -
  backorders - committed.
* **Promotional lift** is a multiplicative layer on the baseline; the
  **post-promo dip** is a fraction of the incremental lift spread over the
  first weeks after the promo.
* **Forecast accuracy** is computed with MAPE, WMAPE, bias, MAD, and the
  tracking signal.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Dict, List, Mapping, Sequence, Tuple

__all__ = [
    "DemandError",
    "Z_SCORES",
    "z_for_service_level",
    "coefficient_of_variation",
    "classify_abc",
    "classify_xyz",
    "classify_segments",
    "policy_for",
    "safety_stock",
    "safety_stock_variability",
    "reorder_point",
    "eoq",
    "order_quantity",
    "inventory_position",
    "ReorderDecision",
    "replenish_decision",
    "promo_lift",
    "cannibalization_loss",
    "post_promo_dip",
    "mape",
    "wmape",
    "bias",
    "mad",
    "tracking_signal",
    "ForecastAccuracy",
    "forecast_accuracy",
    "ForecastStatus",
    "forecast_status",
]


class DemandError(Exception):
    """Raised when a demand-planning calculation is invalid or degenerate."""


# Service-level -> z-score for the common planning targets.
Z_SCORES: Mapping[float, float] = {
    0.85: 1.04,
    0.90: 1.28,
    0.92: 1.41,
    0.95: 1.65,
    0.975: 1.96,
    0.99: 2.33,
}


def z_for_service_level(service_level: float) -> float:
    """Return the z-score for a target service level."""
    for level, z in Z_SCORES.items():
        if math.isclose(service_level, level, abs_tol=1e-9):
            return z
    raise DemandError(
        f"no z-score table entry for service level {service_level}; "
        f"known levels: {sorted(Z_SCORES)}"
    )


def coefficient_of_variation(values: Sequence[float]) -> float:
    """Coefficient of variation (population std / mean) of a demand series.

    A constant series has CV 0; a series with a zero mean but non-zero spread
    is treated as infinitely variable (erratic).
    """
    if len(values) < 1:
        raise DemandError("demand series must not be empty")
    mean = statistics.fmean(values)
    spread = statistics.pstdev(values)
    if mean == 0:
        return 0.0 if spread == 0 else math.inf
    return spread / mean


def classify_abc(items: Sequence[Tuple[str, float]]) -> Dict[str, str]:
    """Classify SKUs into A/B/C by value contribution.

    ``items`` is a sequence of ``(id, value)`` pairs; they are sorted by value
    descending and split by count: A = top 20%, B = next 30%, C = bottom 50%.
    Returns an id -> class mapping.
    """
    if not items:
        return {}
    ordered = sorted(items, key=lambda pair: pair[1], reverse=True)
    n = len(ordered)
    n_a = max(1, int(round(0.20 * n)))
    n_b = max(1, int(round(0.30 * n))) if n > n_a else 0
    result: Dict[str, str] = {}
    for i, (sku_id, _value) in enumerate(ordered):
        if i < n_a:
            result[sku_id] = "A"
        elif i < n_a + n_b:
            result[sku_id] = "B"
        else:
            result[sku_id] = "C"
    return result


def classify_xyz(demand: Mapping[str, Sequence[float]]) -> Dict[str, str]:
    """Classify SKUs into X/Y/Z by demand predictability (CV of the series)."""
    result: Dict[str, str] = {}
    for sku_id, series in demand.items():
        cv = coefficient_of_variation(series)
        if math.isinf(cv) or cv > 1.0:
            result[sku_id] = "Z"
        elif cv >= 0.5:
            result[sku_id] = "Y"
        else:
            result[sku_id] = "X"
    return result


# The replenishment policy implied by each ABC/XYZ combination.
_POLICY_MATRIX: Mapping[str, str] = {
    "AX": "automated replenishment with tight safety stock",
    "AY": "automated replenishment, standard safety stock",
    "AZ": "human review every cycle (high value, erratic)",
    "BX": "automated replenishment, standard safety stock",
    "BY": "automated replenishment, standard safety stock",
    "BZ": "accept some stockout risk; manual review",
    "CX": "automated replenishment with generous review periods",
    "CY": "automated replenishment with generous review periods",
    "CZ": "candidate for discontinuation or make-to-order conversion",
}


def policy_for(segment: str) -> str:
    """Return the replenishment policy for an ABC/XYZ segment (e.g. ``"AX"``)."""
    if len(segment) != 2:
        raise DemandError(f"segment {segment!r} must be two letters, e.g. 'AX'")
    key = segment.upper()
    if key not in _POLICY_MATRIX:
        raise DemandError(f"no policy for segment {segment!r}")
    return _POLICY_MATRIX[key]


def classify_segments(
    skus: Sequence[Mapping[str, object]]
) -> Dict[str, str]:
    """Classify SKUs into full ABC/XYZ segments (e.g. ``"AX"``).

    Each SKU is a mapping with an ``id``, a ``value`` (for ABC), and a
    ``demand`` sequence (for XYZ). Returns an id -> segment mapping.
    """
    if not skus:
        return {}
    abc = classify_abc([(str(s["id"]), float(s["value"])) for s in skus])
    xyz = classify_xyz({str(s["id"]): s["demand"] for s in skus})
    return {str(s["id"]): abc[str(s["id"])] + xyz[str(s["id"])] for s in skus}


def safety_stock(
    z: float,
    sigma_d: float,
    lead_time: float,
    review_period: float = 0.0,
) -> float:
    """Safety stock for stationary, normally distributed demand.

    ``SS = Z * sigma_d * sqrt(LT + RP)``.
    """
    if z < 0:
        raise DemandError("z-score must be non-negative")
    if sigma_d < 0 or lead_time < 0 or review_period < 0:
        raise DemandError("sigma_d, lead_time, and review_period must be non-negative")
    return z * sigma_d * math.sqrt(lead_time + review_period)


def safety_stock_variability(
    z: float,
    lt_avg: float,
    sigma_d: float,
    d_avg: float,
    sigma_lt: float,
) -> float:
    """Safety stock accounting for lead-time variability.

    ``SS = Z * sqrt(LT_avg * sigma_d^2 + d_avg^2 * sigma_LT^2)``.
    """
    if z < 0:
        raise DemandError("z-score must be non-negative")
    if lt_avg < 0 or sigma_d < 0 or d_avg < 0 or sigma_lt < 0:
        raise DemandError("lt_avg, sigma_d, d_avg, and sigma_lt must be non-negative")
    inner = lt_avg * sigma_d ** 2 + d_avg ** 2 * sigma_lt ** 2
    return z * math.sqrt(inner)


def reorder_point(avg_demand: float, lead_time: float, safety: float) -> float:
    """Reorder point: average demand during lead time plus safety stock."""
    if avg_demand < 0 or lead_time < 0 or safety < 0:
        raise DemandError("avg_demand, lead_time, and safety stock must be non-negative")
    return avg_demand * lead_time + safety


def eoq(annual_demand: float, order_cost: float, holding_cost: float) -> float:
    """Economic order quantity: ``sqrt(2DS/H)``."""
    if annual_demand <= 0:
        raise DemandError("annual_demand must be positive")
    if order_cost <= 0 or holding_cost <= 0:
        raise DemandError("order_cost and holding_cost must be positive")
    return math.sqrt(2.0 * annual_demand * order_cost / holding_cost)


def order_quantity(
    annual_demand: float,
    order_cost: float,
    holding_cost: float,
    case_pack: int,
) -> int:
    """EOQ rounded up to the vendor's case pack."""
    if case_pack <= 0:
        raise DemandError("case_pack must be a positive integer")
    raw = eoq(annual_demand, order_cost, holding_cost)
    return math.ceil(raw / case_pack) * case_pack


def inventory_position(
    on_hand: float,
    on_order: float,
    backorders: float,
    committed: float,
) -> float:
    """Inventory position: on-hand + on-order - backorders - committed."""
    return on_hand + on_order - backorders - committed


@dataclass(frozen=True)
class ReorderDecision:
    """Outcome of a min/max replenishment check."""

    should_order: bool
    inventory_position: float
    reorder_point: float
    order_to: float


def replenish_decision(
    ip: float,
    reorder_point_value: float,
    max_level: float,
) -> ReorderDecision:
    """Decide whether to order: when IP drops to (or below) the ROP, order up
    to the max level; otherwise hold."""
    if max_level < reorder_point_value:
        raise DemandError("max_level must be at least the reorder point")
    should_order = ip <= reorder_point_value
    return ReorderDecision(
        should_order=should_order,
        inventory_position=ip,
        reorder_point=reorder_point_value,
        order_to=max_level if should_order else 0.0,
    )


def promo_lift(depth_pct: float, display: bool = False, circular: bool = False) -> float:
    """Estimate the promotional lift as a fraction of baseline demand.

    The depth (percent off) drives a base lift, with additive lift for a
    display and a circular feature; the result lands in the skill's documented
    ranges (TPR only ~15-40%, TPR + display + circular ~80-200%).
    """
    if depth_pct < 0:
        raise DemandError("promo depth must be non-negative")
    base = depth_pct / 100.0
    if display:
        base += 0.40
    if circular:
        base += 0.50
    return base


def cannibalization_loss(lifted_volume: float, rate: float = 0.20) -> float:
    """Volume lost by a close substitute when a SKU is promoted.

    The skill estimates 10-30% of the lifted volume for close substitutes.
    """
    if not 0.0 <= rate <= 1.0:
        raise DemandError("cannibalization rate must be between 0 and 1")
    if lifted_volume < 0:
        raise DemandError("lifted_volume must be non-negative")
    return lifted_volume * rate


def post_promo_dip(lift_fraction: float, weeks: int = 3) -> List[float]:
    """Post-promo dip as a fraction of baseline demand, per week.

    The dip is 40% of the incremental lift, concentrated 60/30/10 across the
    first three weeks after the promo (extra weeks get zero dip).
    """
    if weeks < 0:
        raise DemandError("weeks must be non-negative")
    weights = (0.60, 0.30, 0.10)
    total_dip = 0.40 * lift_fraction
    dips: List[float] = []
    for week in range(weeks):
        weight = weights[week] if week < len(weights) else 0.0
        dips.append(-total_dip * weight)
    return dips


# --- forecast accuracy -----------------------------------------------

def _check_pairs(actual: Sequence[float], forecast: Sequence[float]) -> None:
    if len(actual) != len(forecast):
        raise DemandError("actual and forecast must have the same length")
    if not actual:
        raise DemandError("actual and forecast must not be empty")


def mape(actual: Sequence[float], forecast: Sequence[float]) -> float:
    """Mean absolute percentage error. Raises if any actual is zero."""
    _check_pairs(actual, forecast)
    if any(a == 0 for a in actual):
        raise DemandError("MAPE is undefined when any actual value is zero")
    return sum(
        abs(f - a) / abs(a) for a, f in zip(actual, forecast)
    ) / len(actual)


def wmape(actual: Sequence[float], forecast: Sequence[float]) -> float:
    """Weighted MAPE: sum of absolute errors divided by sum of actuals."""
    _check_pairs(actual, forecast)
    total_actual = sum(actual)
    if total_actual == 0:
        raise DemandError("WMAPE is undefined when the sum of actuals is zero")
    return sum(abs(f - a) for a, f in zip(actual, forecast)) / total_actual


def bias(actual: Sequence[float], forecast: Sequence[float]) -> float:
    """Average signed error (forecast - actual) as a fraction of actual."""
    _check_pairs(actual, forecast)
    if any(a == 0 for a in actual):
        raise DemandError("bias is undefined when any actual value is zero")
    return sum((f - a) / abs(a) for a, f in zip(actual, forecast)) / len(actual)


def mad(actual: Sequence[float], forecast: Sequence[float]) -> float:
    """Mean absolute deviation."""
    _check_pairs(actual, forecast)
    return sum(abs(f - a) for a, f in zip(actual, forecast)) / len(actual)


def tracking_signal(actual: Sequence[float], forecast: Sequence[float]) -> float:
    """Cumulative error divided by MAD."""
    _check_pairs(actual, forecast)
    denom = mad(actual, forecast)
    if denom == 0:
        return 0.0
    return sum(f - a for a, f in zip(actual, forecast)) / denom


@dataclass(frozen=True)
class ForecastAccuracy:
    """Forecast accuracy metrics for an actual vs. forecast series."""

    mape: float
    wmape: float
    bias: float
    mad: float
    tracking_signal: float


def forecast_accuracy(
    actual: Sequence[float], forecast: Sequence[float]
) -> ForecastAccuracy:
    """Compute the full set of forecast-accuracy metrics."""
    _check_pairs(actual, forecast)
    if any(a == 0 for a in actual):
        raise DemandError(
            "forecast_accuracy is undefined when any actual value is zero; "
            "use non-zero-volume series"
        )
    return ForecastAccuracy(
        mape=mape(actual, forecast),
        wmape=wmape(actual, forecast),
        bias=bias(actual, forecast),
        mad=mad(actual, forecast),
        tracking_signal=tracking_signal(actual, forecast),
    )


@dataclass(frozen=True)
class ForecastStatus:
    """Readiness flags derived from the accuracy metrics."""

    wmape: float
    bias: float
    tracking_signal: float
    wmape_ok: bool
    bias_ok: bool
    tracking_ok: bool


def forecast_status(
    actual: Sequence[float], forecast: Sequence[float]
) -> ForecastStatus:
    """Flag a forecast against the skill's thresholds.

    WMAPE < 25% is healthy; bias within +/-5% (per the accuracy table) or
    +/-10% over four weeks is the escalation bound; tracking signal within
    +/-4 is healthy.
    """
    acc = forecast_accuracy(actual, forecast)
    return ForecastStatus(
        wmape=acc.wmape,
        bias=acc.bias,
        tracking_signal=acc.tracking_signal,
        wmape_ok=acc.wmape < 0.25,
        bias_ok=abs(acc.bias) <= 0.10,
        tracking_ok=abs(acc.tracking_signal) <= 4.0,
    )
