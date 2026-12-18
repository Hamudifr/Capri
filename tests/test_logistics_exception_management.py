"""Tests for capri_runtime.logistics_exception_management (S347)."""
import pytest

from capri_runtime.logistics_exception_management import (
    LogisticsError,
    ExceptionRecord,
    financial_level,
    customer_elevation,
    time_elevation,
    classify_severity,
    eat_or_fight,
    escalation_triggers,
    priority_rank,
    prioritize,
)


# --- ExceptionRecord ------------------------------------------------

def test_record_defaults():
    r = ExceptionRecord("P1", "delay", 1000)
    assert r.ref == "P1" and r.type == "delay" and r.value == 1000
    assert r.customer_tier == "standard" and r.time_sensitivity == "standard"


def test_record_bad_type():
    with pytest.raises(LogisticsError):
        ExceptionRecord("X", "nope", 100)


def test_record_bad_tier():
    with pytest.raises(LogisticsError):
        ExceptionRecord("X", "delay", 100, customer_tier="vip")


def test_record_bad_sensitivity():
    with pytest.raises(LogisticsError):
        ExceptionRecord("X", "delay", 100, time_sensitivity="soon")


def test_record_negative_value():
    with pytest.raises(LogisticsError):
        ExceptionRecord("X", "delay", -5)


# --- severity classification ---------------------------------------

def test_financial_level():
    assert financial_level(500) == 1
    assert financial_level(1000) == 2
    assert financial_level(4999) == 2
    assert financial_level(5000) == 3
    assert financial_level(24999) == 3
    assert financial_level(25000) == 4
    assert financial_level(99999) == 4
    assert financial_level(100000) == 5


def test_customer_elevation():
    assert customer_elevation("standard") == 0
    assert customer_elevation("key") == 1
    assert customer_elevation("enterprise") == 2
    assert customer_elevation("production") == 4


def test_time_elevation():
    assert time_elevation("standard") == 0
    assert time_elevation("48h") == 1
    assert time_elevation("critical") == 4


def test_classify_severity_max():
    assert classify_severity(500, "standard", "standard") == 1
    assert classify_severity(5000, "key", "standard") == 3
    assert classify_severity(500, "enterprise", "standard") == 2
    assert classify_severity(500, "standard", "critical") == 4
    assert classify_severity(500, "production", "standard") == 4
    assert classify_severity(200000, "standard", "standard") == 5


# --- eat-the-cost vs fight-the-claim --------------------------------

def test_eat_or_fight_absorb():
    d = eat_or_fight(400, True)
    assert d.action == "absorb"
    assert d.settlement_floor is None


def test_eat_or_fight_absorb_needs_strong():
    # Not a strong relationship -> claim, not absorb.
    assert eat_or_fight(400, False).action == "file_claim"


def test_eat_or_fight_file_claim():
    d = eat_or_fight(2000)
    assert d.action == "file_claim"
    assert d.settlement_floor == 0.70


def test_eat_or_fight_full_claim():
    d = eat_or_fight(5000)
    assert d.action == "full_claim"
    assert d.settlement_floor == 0.80


def test_eat_or_fight_vp_level():
    d = eat_or_fight(20000)
    assert d.action == "vp_level"
    assert d.settlement_floor == 0.90


def test_eat_or_fight_repeat():
    d = eat_or_fight(400, True, 3)
    assert d.action == "carrier_performance"
    assert d.settlement_floor is None


def test_eat_or_fight_negative():
    with pytest.raises(LogisticsError):
        eat_or_fight(-1)


# --- escalation triggers --------------------------------------------

def test_escalation_value():
    rec = ExceptionRecord("P1", "delay", 30000)
    assert escalation_triggers(rec) == ("notify_vp_supply_chain",)


def test_escalation_enterprise_and_response():
    rec = ExceptionRecord("P2", "delay", 1000, customer_tier="enterprise",
                          hours_elapsed=5)
    trig = escalation_triggers(rec)
    assert "assign_dedicated_handler" in trig
    assert "escalate_to_carrier_account_manager" in trig


def test_escalation_repeat():
    rec = ExceptionRecord("P2", "delay", 1000, repeat_count_30d=3)
    assert "carrier_performance_review" in escalation_triggers(rec)


def test_escalation_temperature():
    rec = ExceptionRecord("P3", "damage_temperature", 100, temperature_regulated=True)
    assert "notify_quality_regulatory" in escalation_triggers(rec)


def test_escalation_trace():
    rec = ExceptionRecord("P4", "lost_full", 60000, high_value_no_scan=True,
                          hours_elapsed=25)
    assert "initiate_trace_protocol" in escalation_triggers(rec)


def test_escalation_legal():
    rec = ExceptionRecord("P5", "damage_visible", 20000, claim_denied=True)
    assert "legal_review" in escalation_triggers(rec)


def test_escalation_none():
    assert escalation_triggers(ExceptionRecord("P6", "delay", 100)) == ()


# --- priority sequencing --------------------------------------------

def test_priority_rank():
    assert priority_rank(ExceptionRecord("a", "delay", 100, temperature_regulated=True)) == 1
    assert priority_rank(ExceptionRecord("a", "delay", 100, customer_tier="production")) == 2
    assert priority_rank(ExceptionRecord("a", "delay", 100, perishable_hours=24)) == 3
    assert priority_rank(ExceptionRecord("a", "delay", 100)) == 4


def test_prioritize_rank_order():
    records = [
        ExceptionRecord("std", "delay", 5000),
        ExceptionRecord("reg", "damage_temperature", 100, temperature_regulated=True),
        ExceptionRecord("prod", "delay", 100, customer_tier="production"),
        ExceptionRecord("perish", "delay", 100, perishable_hours=12),
    ]
    order = [r.ref for r in prioritize(records)]
    assert order == ["reg", "prod", "perish", "std"]


def test_prioritize_value_then_age():
    records = [
        ExceptionRecord("low", "delay", 100, hours_elapsed=10),
        ExceptionRecord("high", "delay", 5000, hours_elapsed=10),
        ExceptionRecord("old", "delay", 100, hours_elapsed=40),
    ]
    order = [r.ref for r in prioritize(records)]
    assert order == ["high", "old", "low"]


def test_prioritize_empty():
    assert prioritize([]) == []
