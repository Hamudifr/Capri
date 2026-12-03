"""Inventory Demand Planning patterns core (S693).

Deterministic, stdlib-only model of ECC's `inventory-demand-planning` skill: Demand planning expertise for multi-location retailers covering forecasting methods, ABC/XYZ segmentation, safety stock, reorder logic, promotions, and seasonal transitions The adoptable
deterministic core is the **classification, idiom selection, anti-pattern
detection, and review** machinery:

* ``PATTERN_AREAS`` / ``classify_pattern_area(concern)`` -> area;
* ``IDIOMS`` / ``select_idiom(area)`` -> recommended technique;
* ``ANTI_PATTERNS`` / ``detect_anti_pattern(code)`` -> documented anti-patterns
  (moving_avg_seasonal, mape_low_volume, bias_ignored, on_hand_reorder, overfit_promo, static_safety_stock);
* ``InventoryDemandPlanningReview`` / ``review_inventory_demand_planning_code(code)`` -> a deterministic review;
  ``format_review(review)`` renders it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

__all__ = [
"AREA_FORECAST", "AREA_METRICS", "AREA_SAFETY", "AREA_REORDER", "AREA_PROMO", "AREA_SEASONAL",
    "PATTERN_AREAS", "IDIOMS", "ANTI_PATTERNS",
    "classify_pattern_area", "select_idiom", "detect_anti_pattern",
    "InventoryDemandPlanningReview", "review_inventory_demand_planning_code", "format_review",
]

AREA_FORECAST = "forecasting_methods"
AREA_METRICS = "accuracy_metrics"
AREA_SAFETY = "safety_stock"
AREA_REORDER = "reorder_logic"
AREA_PROMO = "promotional_planning"
AREA_SEASONAL = "seasonal_transitions"

PATTERN_AREAS: Dict[str, str] = {
    AREA_FORECAST: 'Forecasting methods: moving averages, exponential smoothing, seasonal decomposition, and causal models',
    AREA_METRICS: 'Accuracy metrics: MAPE, WMAPE, bias, and tracking signal',
    AREA_SAFETY: 'Safety stock: calculation, service levels, lead time variability, and intermittent demand',
    AREA_REORDER: 'Reorder logic: inventory position, min/max, EOQ, and MOQ constraints',
    AREA_PROMO: 'Promotional planning: lift estimation, cannibalization, and post-promo dip',
    AREA_SEASONAL: 'Seasonal transitions: markdown timing, seasonal decomposition, and lifecycle',
}

IDIOMS: Dict[str, str] = {
    AREA_FORECAST: 'Select forecasting methods per SKU based on ABC/XYZ classification',
    AREA_METRICS: 'Track WMAPE, bias, and tracking signal for forecast accuracy',
    AREA_SAFETY: 'Calculate safety stock with demand and lead time variability',
    AREA_REORDER: 'Use inventory position for reorder decisions, not on-hand alone',
    AREA_PROMO: 'Estimate promotional lift and plan post-promo demand dip',
    AREA_SEASONAL: 'Plan seasonal transitions with markdown timing and decomposition',
}

ANTI_PATTERNS: Dict[str, str] = {
    'moving_avg_seasonal': 'Use moving averages on seasonal items',
    'mape_low_volume': 'Use MAPE on low-volume items',
    'bias_ignored': 'Ignore forecast bias',
    'on_hand_reorder': 'Reorder based on on-hand alone',
    'overfit_promo': 'Overfit promotional regression models',
    'static_safety_stock': 'Static safety stock without variability adjustment',
}

def _check_moving_avg_seasonal(code: str) -> bool:
    if not re.search(r"moving\ averages\ used\ on\ seasonal\ items\ that\ lag\ trend\ changes", code, re.IGNORECASE):
        return False
    return not re.search(r"\bseasonal\ decomposition\ or\ exponential\ smoothing\ used\ for\ seasonal\ items\b", code, re.IGNORECASE)

def _check_mape_low_volume(code: str) -> bool:
    if not re.search(r"mape\ used\ on\ low-volume\ items\ where\ division\ by\ near-zero\ inflates\ error", code, re.IGNORECASE):
        return False
    return not re.search(r"\bwmape\ or\ alternative\ metrics\ used\ for\ low-volume\ items\b", code, re.IGNORECASE)

def _check_bias_ignored(code: str) -> bool:
    if not re.search(r"forecast\ bias\ ignored\ without\ monitoring\ or\ intervention", code, re.IGNORECASE):
        return False
    return not re.search(r"\bforecast\ bias\ tracked\ and\ intervened\ when\ outside\ thresholds\b", code, re.IGNORECASE)

def _check_on_hand_reorder(code: str) -> bool:
    if not re.search(r"reorders\ based\ on\ on-hand\ alone\ ignoring\ in-transit\ orders", code, re.IGNORECASE):
        return False
    return not re.search(r"\breorders\ based\ on\ inventory\ position\ including\ on-order\b", code, re.IGNORECASE)

def _check_overfit_promo(code: str) -> bool:
    if not re.search(r"promotional\ regression\ models\ overfitted\ on\ sparse\ promo\ history", code, re.IGNORECASE):
        return False
    return not re.search(r"\bpromotional\ models\ regularized\ and\ validated\ out-of-time\b", code, re.IGNORECASE)

def _check_static_safety_stock(code: str) -> bool:
    if not re.search(r"static\ safety\ stock\ used\ without\ adjusting\ for\ demand\ variability", code, re.IGNORECASE):
        return False
    return not re.search(r"\bsafety\ stock\ calculated\ with\ demand\ and\ lead\ time\ variability\b", code, re.IGNORECASE)


_ANTI_CHECKS = {
    'moving_avg_seasonal': _check_moving_avg_seasonal,
    'mape_low_volume': _check_mape_low_volume,
    'bias_ignored': _check_bias_ignored,
    'on_hand_reorder': _check_on_hand_reorder,
    'overfit_promo': _check_overfit_promo,
    'static_safety_stock': _check_static_safety_stock
}

_CLASSIFY_SIGNALS = {
    AREA_FORECAST: ['forecasting methods', 'moving averages', 'exponential smoothing', 'causal models'],
    AREA_METRICS: ['accuracy metrics', 'mape', 'wmape', 'bias', 'tracking signal'],
    AREA_SAFETY: ['safety stock', 'service levels', 'lead time variability', 'intermittent demand'],
    AREA_REORDER: ['reorder logic', 'inventory position', 'min/max', 'eoq', 'moq constraints'],
    AREA_PROMO: ['promotional planning', 'lift estimation', 'cannibalization', 'post-promo dip'],
    AREA_SEASONAL: ['seasonal transitions', 'markdown timing', 'seasonal decomposition', 'lifecycle'],
}


def classify_pattern_area(concern: str) -> str:
    """Return the canonical area for a concern string."""
    c = concern.strip().lower()
    for area in (AREA_FORECAST, AREA_METRICS, AREA_SAFETY, AREA_REORDER, AREA_PROMO, AREA_SEASONAL):
        for sig in _CLASSIFY_SIGNALS[area]:
            if sig in c:
                return area
    return AREA_FORECAST


def select_idiom(area: str) -> str:
    return IDIOMS.get(area, IDIOMS[AREA_FORECAST])


def detect_anti_pattern(code: str) -> List[str]:
    """Return the sorted anti-pattern keys fired by the given text."""
    hits = []
    for name, check in _ANTI_CHECKS.items():
        if check(code):
            hits.append(name)
    return sorted(hits)


@dataclass(frozen=True)
class InventoryDemandPlanningReview:
    area: str
    anti_patterns: Tuple[str, ...]
    idiom: str


def review_inventory_demand_planning_code(code: str) -> InventoryDemandPlanningReview:
    area = classify_pattern_area(code)
    return InventoryDemandPlanningReview(
        area=area,
        anti_patterns=tuple(detect_anti_pattern(code)),
        idiom=select_idiom(area),
    )


def format_review(review: InventoryDemandPlanningReview) -> str:
    lines = ["# Inventory Demand Planning Review", ""]
    lines.append(f"area: {review.area}")
    if review.anti_patterns:
        lines.append("anti-patterns: " + ", ".join(review.anti_patterns))
    else:
        lines.append("anti-patterns: none")
    lines.append(f"idiom: {review.idiom}")
    return "\n".join(lines)
