"""Tests for capri_runtime.inventory_demand_planning (S344)."""
import math
import pytest

from capri_runtime.inventory_demand_planning import (
    DemandError,
    z_for_service_level,
    coefficient_of_variation,
    classify_abc,
    classify_xyz,
    classify_segments,
    policy_for,
    safety_stock,
    safety_stock_variability,
    reorder_point,
    eoq,
    order_quantity,
    inventory_position,
    replenish_decision,
    promo_lift,
    cannibalization_loss,
    post_promo_dip,
    mape,
    wmape,
    bias,
    mad,
    tracking_signal,
    forecast_accuracy,
    forecast_status,
)


# --- z-scores --------------------------------------------------------

def test_z_scores():
    assert z_for_service_level(0.85) == 1.04
    assert z_for_service_level(0.90) == 1.28
    assert z_for_service_level(0.92) == 1.41
    assert z_for_service_level(0.95) == 1.65
    assert z_for_service_level(0.975) == 1.96
    assert z_for_service_level(0.99) == 2.33


def test_z_score_unknown():
    with pytest.raises(DemandError):
        z_for_service_level(0.80)


# --- CV / XYZ -------------------------------------------------------

def test_cv_constant():
    assert coefficient_of_variation([10, 10, 10, 10]) == 0.0


def test_cv_value():
    cv = coefficient_of_variation([2, 4, 6, 8])
    assert abs(cv - (5 ** 0.5) / 5.0) < 1e-9


def test_cv_zero_mean_constant():
    assert coefficient_of_variation([0, 0, 0]) == 0.0


def test_cv_zero_mean_spread():
    assert coefficient_of_variation([-10, 10]) == math.inf


def test_cv_empty():
    with pytest.raises(DemandError):
        coefficient_of_variation([])


def test_xyz_classes():
    assert classify_xyz({"s": [10, 10, 10]}) == {"s": "X"}
    assert classify_xyz({"s": [10, 11, 9, 10, 11, 9]}) == {"s": "X"}
    assert classify_xyz({"s": [5, 15, 5, 15, 5, 15]}) == {"s": "Y"}  # cv=0.5
    assert classify_xyz({"s": [0, 30, 0, 0, 0, 0]}) == {"s": "Z"}  # cv>1


def test_xyz_multiple():
    out = classify_xyz({"a": [10, 10], "b": [0, 30, 0]})
    assert out == {"a": "X", "b": "Z"}


# --- ABC / segments / policy ---------------------------------------

def test_classify_abc():
    items = [("s1", 100), ("s2", 90), ("s3", 80), ("s4", 10), ("s5", 5)]
    abc = classify_abc(items)
    assert abc["s1"] == "A"
    assert abc["s3"] == "B"
    assert abc["s4"] == "C"
    assert abc["s5"] == "C"


def test_classify_abc_empty():
    assert classify_abc([]) == {}


def test_classify_abc_order_independent():
    a = classify_abc([("s1", 10), ("s2", 100)])
    b = classify_abc([("s2", 100), ("s1", 10)])
    assert a == b


def test_segments():
    skus = [
        {"id": "s1", "value": 100, "demand": [10, 10, 10, 10]},
        {"id": "s2", "value": 50, "demand": [5, 15, 5, 15, 5, 15]},
        {"id": "s3", "value": 1, "demand": [0, 30, 0, 0]},
    ]
    seg = classify_segments(skus)
    assert seg["s1"] == "AX"
    assert seg["s2"] == "BY"
    assert seg["s3"] == "CZ"


def test_segments_empty():
    assert classify_segments([]) == {}


def test_policy_matrix():
    assert "automated" in policy_for("AX")
    assert "review" in policy_for("AZ")
    assert "discontinuation" in policy_for("CZ")


def test_policy_bad_segment():
    with pytest.raises(DemandError):
        policy_for("A")
    with pytest.raises(DemandError):
        policy_for("QQ")


# --- safety stock ---------------------------------------------------

def test_safety_stock():
    ss = safety_stock(1.65, 10, 2, 1)
    assert abs(ss - 1.65 * 10 * (3 ** 0.5)) < 1e-9


def test_safety_stock_zero_lead():
    assert safety_stock(1.65, 10, 0, 0) == 0.0


def test_safety_stock_variability():
    ssv = safety_stock_variability(1.65, 2, 10, 50, 1)
    expected = 1.65 * (2 * 100 + 2500 * 1) ** 0.5
    assert abs(ssv - expected) < 1e-9


def test_safety_stock_bad_z():
    with pytest.raises(DemandError):
        safety_stock(-1, 1, 1)


def test_safety_stock_variability_bad():
    with pytest.raises(DemandError):
        safety_stock_variability(1.65, -1, 1, 1, 1)


# --- reorder / EOQ / inventory position ----------------------------

def test_reorder_point():
    assert reorder_point(100, 2, 50) == 250


def test_reorder_point_bad():
    with pytest.raises(DemandError):
        reorder_point(-1, 2, 50)


def test_eoq():
    e = eoq(1000, 50, 2)
    assert abs(e - (2 * 1000 * 50 / 2) ** 0.5) < 1e-9


def test_eoq_bad_demand():
    with pytest.raises(DemandError):
        eoq(0, 50, 2)


def test_eoq_bad_cost():
    with pytest.raises(DemandError):
        eoq(1000, 0, 2)
    with pytest.raises(DemandError):
        eoq(1000, 50, 0)


def test_order_quantity():
    assert order_quantity(1000, 50, 2, 24) == 240


def test_order_quantity_bad_pack():
    with pytest.raises(DemandError):
        order_quantity(1000, 50, 2, 0)


def test_inventory_position():
    assert inventory_position(100, 50, 20, 30) == 100


def test_replenish_decision_order():
    d = replenish_decision(80, 100, 300)
    assert d.should_order and d.order_to == 300


def test_replenish_decision_hold():
    d = replenish_decision(150, 100, 300)
    assert not d.should_order and d.order_to == 0.0


def test_replenish_decision_bad():
    with pytest.raises(DemandError):
        replenish_decision(10, 20, 10)


# --- promotional planning -------------------------------------------

def test_promo_lift_tpr_only():
    assert abs(promo_lift(30) - 0.30) < 1e-9


def test_promo_lift_with_features():
    assert abs(promo_lift(30, True, True) - 1.20) < 1e-9


def test_promo_lift_bad_depth():
    with pytest.raises(DemandError):
        promo_lift(-5)


def test_cannibalization():
    assert cannibalization_loss(100) == 20
    assert cannibalization_loss(100, 0.30) == 30


def test_cannibalization_bad_rate():
    with pytest.raises(DemandError):
        cannibalization_loss(100, 2)


def test_post_promo_dip():
    dip = post_promo_dip(1.20, 3)
    assert abs(sum(dip) - (-0.40 * 1.20)) < 1e-9
    assert dip[0] < dip[1] < dip[2] < 0


def test_post_promo_dip_extra_weeks():
    dip = post_promo_dip(1.0, 5)
    assert len(dip) == 5
    assert dip[3] == 0.0 and dip[4] == 0.0


def test_post_promo_dip_bad():
    with pytest.raises(DemandError):
        post_promo_dip(1.0, -1)


# --- forecast accuracy ---------------------------------------------

ACTUAL = [100, 120, 110, 130]
FORECAST = [110, 100, 120, 140]


def test_mad():
    assert abs(mad(ACTUAL, FORECAST) - 12.5) < 1e-9


def test_wmape():
    assert abs(wmape(ACTUAL, FORECAST) - (50 / 460)) < 1e-9


def test_bias():
    expected = (10 / 100 - 20 / 120 + 10 / 110 + 10 / 130) / 4
    assert abs(bias(ACTUAL, FORECAST) - expected) < 1e-9


def test_tracking_signal():
    ts = tracking_signal(ACTUAL, FORECAST)
    assert abs(ts - (10 / 12.5)) < 1e-9


def test_mape():
    m = mape(ACTUAL, FORECAST)
    expected = (10 / 100 + 20 / 120 + 10 / 110 + 10 / 130) / 4
    assert abs(m - expected) < 1e-9


def test_mape_zero_actual():
    with pytest.raises(DemandError):
        mape([0, 1], [1, 1])


def test_wmape_zero_sum():
    with pytest.raises(DemandError):
        wmape([0, 0], [1, 1])


def test_bias_zero_actual():
    with pytest.raises(DemandError):
        bias([0, 1], [1, 1])


def test_length_mismatch():
    with pytest.raises(DemandError):
        forecast_accuracy([1, 2], [1])


def test_forecast_accuracy_empty():
    with pytest.raises(DemandError):
        forecast_accuracy([], [])


def test_forecast_accuracy_zero_actual():
    with pytest.raises(DemandError):
        forecast_accuracy([0, 1], [1, 1])


def test_forecast_accuracy_metrics():
    acc = forecast_accuracy(ACTUAL, FORECAST)
    assert abs(acc.mape - mape(ACTUAL, FORECAST)) < 1e-9
    assert abs(acc.wmape - wmape(ACTUAL, FORECAST)) < 1e-9
    assert abs(acc.bias - bias(ACTUAL, FORECAST)) < 1e-9


def test_forecast_status_healthy():
    st = forecast_status(ACTUAL, FORECAST)
    assert st.wmape_ok and st.bias_ok and st.tracking_ok


def test_forecast_status_bad_wmape():
    # forecast far off -> high wmape.
    st = forecast_status([100, 100], [200, 50])
    assert not st.wmape_ok


def test_forecast_status_bad_tracking():
    # constant large over-forecast over 6 periods -> tracking signal = 6 > 4.
    st = forecast_status([100] * 6, [200] * 6)
    assert not st.tracking_ok
