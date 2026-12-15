"""Tests for inventory_demand_planning_patterns."""

import pytest

from capri_runtime import inventory_demand_planning_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_FORECAST, m.AREA_METRICS, m.AREA_SAFETY,
        m.AREA_REORDER, m.AREA_PROMO, m.AREA_SEASONAL,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_FORECAST", "AREA_METRICS", "AREA_SAFETY",
        "AREA_REORDER", "AREA_PROMO", "AREA_SEASONAL",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Forecasting methods selects forecasting methods per SKU including moving averages and exponential smoothing.') == m.AREA_FORECAST
    assert m.classify_pattern_area('Accuracy metrics tracks WMAPE, bias, and tracking signal for forecast accuracy.') == m.AREA_METRICS
    assert m.classify_pattern_area('Safety stock calculates safety stock with demand and lead time variability.') == m.AREA_SAFETY
    assert m.classify_pattern_area('Reorder logic uses inventory position for reorder decisions and EOQ.') == m.AREA_REORDER
    assert m.classify_pattern_area('Promotional planning estimates promotional lift and plans post-promo demand dip.') == m.AREA_PROMO
    assert m.classify_pattern_area('Seasonal transitions plans seasonal transitions with markdown timing and decomposition.') == m.AREA_SEASONAL


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_FORECAST) == m.IDIOMS[m.AREA_FORECAST]
    assert m.select_idiom(m.AREA_METRICS) == m.IDIOMS[m.AREA_METRICS]
    assert m.select_idiom(m.AREA_SAFETY) == m.IDIOMS[m.AREA_SAFETY]
    assert m.select_idiom(m.AREA_REORDER) == m.IDIOMS[m.AREA_REORDER]
    assert m.select_idiom(m.AREA_PROMO) == m.IDIOMS[m.AREA_PROMO]
    assert m.select_idiom(m.AREA_SEASONAL) == m.IDIOMS[m.AREA_SEASONAL]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('moving averages used on seasonal items that lag trend changes', ['moving_avg_seasonal'])),
        (('mape used on low-volume items where division by near-zero inflates error', ['mape_low_volume'])),
        (('forecast bias ignored without monitoring or intervention', ['bias_ignored'])),
        (('reorders based on on-hand alone ignoring in-transit orders', ['on_hand_reorder'])),
        (('promotional regression models overfitted on sparse promo history', ['overfit_promo'])),
        (('static safety stock used without adjusting for demand variability', ['static_safety_stock'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Forecasting methods are chosen per SKU by ABC/XYZ class, WMAPE and bias are tracked, safety stock accounts for variability, and reorders use inventory position.') == []


def test_review_is_frozen_dataclass():
    review = m.review_inventory_demand_planning_code('Forecasting methods are chosen per SKU by ABC/XYZ class, WMAPE and bias are tracked, safety stock accounts for variability, and reorders use inventory position.')
    assert review.area == m.classify_pattern_area('Forecasting methods are chosen per SKU by ABC/XYZ class, WMAPE and bias are tracked, safety stock accounts for variability, and reorders use inventory position.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_inventory_demand_planning_code('Forecasting methods are chosen per SKU by ABC/XYZ class, WMAPE and bias are tracked, safety stock accounts for variability, and reorders use inventory position.')
    out = m.format_review(review)
    assert "# Inventory Demand Planning Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['moving averages used on seasonal items that lag trend changes', 'mape used on low-volume items where division by near-zero inflates error', 'forecast bias ignored without monitoring or intervention', 'reorders based on on-hand alone ignoring in-transit orders', 'promotional regression models overfitted on sparse promo history', 'static safety stock used without adjusting for demand variability'])
    review = m.review_inventory_demand_planning_code(code)
    assert set(review.anti_patterns) == {'bias_ignored', 'on_hand_reorder', 'mape_low_volume', 'static_safety_stock', 'moving_avg_seasonal', 'overfit_promo'}


def test_inventory_demand_planning_patterns_forecasting_methods_decision():
    import capri_runtime.inventory_demand_planning_patterns as m
    r1 = m.inventory_demand_planning_patterns_forecasting_methods_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inventory_demand_planning_patterns_forecasting_methods_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inventory_demand_planning_patterns_accuracy_metrics_decision():
    import capri_runtime.inventory_demand_planning_patterns as m
    r1 = m.inventory_demand_planning_patterns_accuracy_metrics_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inventory_demand_planning_patterns_accuracy_metrics_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inventory_demand_planning_patterns_safety_stock_decision():
    import capri_runtime.inventory_demand_planning_patterns as m
    r1 = m.inventory_demand_planning_patterns_safety_stock_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inventory_demand_planning_patterns_safety_stock_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inventory_demand_planning_patterns_reorder_logic_decision():
    import capri_runtime.inventory_demand_planning_patterns as m
    r1 = m.inventory_demand_planning_patterns_reorder_logic_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inventory_demand_planning_patterns_reorder_logic_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inventory_demand_planning_patterns_promotional_planning_decision():
    import capri_runtime.inventory_demand_planning_patterns as m
    r1 = m.inventory_demand_planning_patterns_promotional_planning_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inventory_demand_planning_patterns_promotional_planning_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inventory_demand_planning_patterns_seasonal_transitions_decision():
    import capri_runtime.inventory_demand_planning_patterns as m
    r1 = m.inventory_demand_planning_patterns_seasonal_transitions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inventory_demand_planning_patterns_seasonal_transitions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inventory_demand_planning_patterns_anti_moving_avg_seasonal_decision():
    import capri_runtime.inventory_demand_planning_patterns as m
    r1 = m.inventory_demand_planning_patterns_anti_moving_avg_seasonal_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inventory_demand_planning_patterns_anti_moving_avg_seasonal_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inventory_demand_planning_patterns_anti_mape_low_volume_decision():
    import capri_runtime.inventory_demand_planning_patterns as m
    r1 = m.inventory_demand_planning_patterns_anti_mape_low_volume_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inventory_demand_planning_patterns_anti_mape_low_volume_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inventory_demand_planning_patterns_anti_bias_ignored_decision():
    import capri_runtime.inventory_demand_planning_patterns as m
    r1 = m.inventory_demand_planning_patterns_anti_bias_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inventory_demand_planning_patterns_anti_bias_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inventory_demand_planning_patterns_anti_on_hand_reorder_decision():
    import capri_runtime.inventory_demand_planning_patterns as m
    r1 = m.inventory_demand_planning_patterns_anti_on_hand_reorder_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inventory_demand_planning_patterns_anti_on_hand_reorder_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inventory_demand_planning_patterns_anti_overfit_promo_decision():
    import capri_runtime.inventory_demand_planning_patterns as m
    r1 = m.inventory_demand_planning_patterns_anti_overfit_promo_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inventory_demand_planning_patterns_anti_overfit_promo_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_inventory_demand_planning_patterns_anti_static_safety_stock_decision():
    import capri_runtime.inventory_demand_planning_patterns as m
    r1 = m.inventory_demand_planning_patterns_anti_static_safety_stock_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.inventory_demand_planning_patterns_anti_static_safety_stock_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
