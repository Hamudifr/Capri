"""Tests for capri_runtime.quality_nonconformance (S353)."""
import pytest

from capri_runtime.quality_nonconformance import (
    western_electric_signals,
    capability,
    classify_severity,
    disposition,
    fault_tree_eval,
    capa_can_close,
    sampling_plan,
    inspection_switch,
    classify_lot,
)


# --- Western Electric rules ----------------------------------------

def test_rule1_point_beyond_3sigma():
    sig = western_electric_signals([10, 10, 10, 20], 10, 1)
    assert any(s["rule"] == 1 and s["index"] == 3 for s in sig)


def test_rule2_nine_consecutive_above_center():
    sig = western_electric_signals([11] * 9 + [10], 10, 1)
    assert any(s["rule"] == 2 and s["index"] == 0 for s in sig)


def test_rule2_nine_consecutive_below_center():
    sig = western_electric_signals([9] * 9 + [10], 10, 1)
    assert any(s["rule"] == 2 and s["index"] == 0 for s in sig)


def test_rule3_six_increasing():
    sig = western_electric_signals([1, 2, 3, 4, 5, 6, 1], 3.5, 1)
    assert any(s["rule"] == 3 and s["index"] == 0 for s in sig)


def test_rule3_six_decreasing():
    sig = western_electric_signals([6, 5, 4, 3, 2, 1, 6], 3.5, 1)
    assert any(s["rule"] == 3 and s["index"] == 0 for s in sig)


def test_rule4_fourteen_alternating():
    pts = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1, 2]
    sig = western_electric_signals(pts, 1.5, 1)
    assert any(s["rule"] == 4 and s["index"] == 0 for s in sig)


def test_stable_series_has_no_signals():
    assert western_electric_signals([10, 10, 10, 10], 10, 1) == []


def test_empty_or_zero_sigma():
    assert western_electric_signals([], 0, 1) == []
    assert western_electric_signals([1, 2, 3], 2, 0) == []


# --- capability ----------------------------------------------------

def test_capability_indices():
    c = capability(0, 1, 1, -3, 3)
    assert abs(c["Cp"] - 1.0) < 1e-9
    assert abs(c["Cpk"] - 1.0) < 1e-9
    assert abs(c["Pp"] - 1.0) < 1e-9
    assert abs(c["Ppk"] - 1.0) < 1e-9
    assert c["verdict"] == "marginal"


def test_capability_excellent():
    c = capability(0, 0.5, 0.5, -3, 3)
    assert abs(c["Cp"] - 2.0) < 1e-9
    assert c["verdict"] == "excellent"


def test_capability_off_center():
    # symmetric spread but mean shifted: Cp high, Cpk lower
    c = capability(1.0, 0.5, 0.5, -3, 3)
    assert c["Cp"] > c["Cpk"]
    assert c["centered"] is False


def test_capability_verdict_bands():
    assert capability(0, 1.0, 1.0, -3, 3)["verdict"] == "marginal"
    assert capability(0, 0.75, 0.75, -3, 3)["verdict"] == "capable"
    assert capability(0, 1.5, 1.5, -3, 3)["verdict"] == "incapable"


# --- severity ------------------------------------------------------

def test_classify_severity():
    assert classify_severity(True, False, False) == "critical"
    assert classify_severity(False, True, False) == "critical"
    assert classify_severity(False, False, True) == "major"
    assert classify_severity(False, False, False) == "minor"


# --- disposition ---------------------------------------------------

def test_use_as_is_requires_justification():
    assert disposition("use_as_is")["allowed"] is False


def test_use_as_is_safety_requires_customer_approval():
    assert disposition("use_as_is", engineering_justification=True)["allowed"] is True
    assert disposition("use_as_is", safety_critical=True,
                       engineering_justification=True)["allowed"] is False
    assert disposition("use_as_is", safety_critical=True,
                       engineering_justification=True,
                       customer_approval=True)["allowed"] is True


def test_rework_requires_procedure():
    assert disposition("rework")["allowed"] is False
    assert disposition("rework", rework_procedure=True)["allowed"] is True


def test_repair_requires_engineering():
    assert disposition("repair")["allowed"] is False
    assert disposition("repair", engineering_justification=True)["allowed"] is True


def test_return_to_vendor_requires_scar():
    assert disposition("return_to_vendor")["allowed"] is False
    assert disposition("return_to_vendor", scar=True)["allowed"] is True


def test_scrap_requires_approval():
    assert disposition("scrap")["allowed"] is False
    assert disposition("scrap", scrap_approval=True)["allowed"] is True


def test_unknown_disposition():
    assert disposition("explode")["allowed"] is False


# --- fault tree ----------------------------------------------------

def test_fault_tree_and_or():
    and_true = {"type": "AND", "children": [{"type": "event", "occurred": True},
                                            {"type": "event", "occurred": True}]}
    and_false = {"type": "AND", "children": [{"type": "event", "occurred": True},
                                             {"type": "event", "occurred": False}]}
    or_true = {"type": "OR", "children": [{"type": "event", "occurred": False},
                                          {"type": "event", "occurred": True}]}
    or_false = {"type": "OR", "children": [{"type": "event", "occurred": False},
                                           {"type": "event", "occurred": False}]}
    assert fault_tree_eval(and_true) is True
    assert fault_tree_eval(and_false) is False
    assert fault_tree_eval(or_true) is True
    assert fault_tree_eval(or_false) is False


def test_fault_tree_invalid_node():
    with pytest.raises(ValueError):
        fault_tree_eval({"type": "XOR", "children": []})


# --- CAPA closure --------------------------------------------------

def test_capa_can_close_met():
    ok, reason = capa_can_close(True, True, 90, 90, 3, 3)
    assert ok and reason == "closure criteria met"


def test_capa_not_implemented():
    assert not capa_can_close(False, True, 90, 90, 3, 3)[0]


def test_capa_not_effective():
    assert not capa_can_close(True, False, 90, 90, 3, 3)[0]


def test_capa_insufficient_monitoring():
    assert not capa_can_close(True, True, 30, 90, 3, 3)[0]
    assert not capa_can_close(True, True, 90, 90, 1, 3)[0]


# --- AQL sampling ---------------------------------------------------

def test_sampling_plan_levels():
    assert sampling_plan(10) == {"code_letter": "B", "sample_size": 3}
    assert sampling_plan(100) == {"code_letter": "F", "sample_size": 20}
    assert sampling_plan(1000) == {"code_letter": "J", "sample_size": 80}


def test_sampling_plan_large_lot():
    plan = sampling_plan(50000)
    assert plan["code_letter"] == "N"
    assert plan["sample_size"] == 500


def test_inspection_switch_tightened():
    assert inspection_switch(["accept", "accept", "reject", "reject", "accept"]) == "tightened"


def test_inspection_switch_reduced():
    assert inspection_switch(["accept"] * 10) == "reduced"


def test_inspection_switch_normal():
    assert inspection_switch(["accept", "accept", "accept"]) == "normal"


def test_classify_lot_critical():
    assert classify_lot(0, 20, 2.5, critical=True) == "accept"
    assert classify_lot(1, 20, 2.5, critical=True) == "reject"


def test_classify_lot_aql():
    assert classify_lot(0, 20, 2.5) == "accept"
    assert classify_lot(1, 20, 2.5) == "reject"
    assert classify_lot(1, 20, 6.5) == "accept"
