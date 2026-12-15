"""Tests for capri_runtime.llm_trading_agent_security_patterns (S616)."""

import dataclasses

import pytest

from capri_runtime.llm_trading_agent_security_patterns import (
    ANTI_PATTERNS,
    PATTERN_AREAS,
    LlmTradingAgentSecurityReview,
    classify_pattern_area,
    detect_anti_pattern,
    format_review,
    review_llm_trading_agent_security_code,
    select_idiom,
    AREA_INJECTION,
    AREA_SPEND,
    AREA_SIMULATION,
    AREA_BREAKER,
    AREA_MEV,
    AREA_KEYS
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("injection hygiene for the prompt", AREA_INJECTION),
        ("spend limits for the tx", AREA_SPEND),
        ("pre send simulation for the transaction", AREA_SIMULATION),
        ("circuit breakers for the halt", AREA_BREAKER),
        ("mev protection for the mempool", AREA_MEV),
        ("key handling for the wallet", AREA_KEYS),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_first_area():
    assert classify_pattern_area("unrelated") == AREA_INJECTION


@pytest.mark.parametrize("area", [AREA_INJECTION, AREA_SPEND, AREA_SIMULATION, AREA_BREAKER, AREA_MEV, AREA_KEYS])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_INJECTION)


@pytest.mark.parametrize("anti,code", [
    ("injection_unsanitized", "injection not sanitized with unsanitized onchain data"),
        ("no_spend_limit", "no spend limit so the spend limit missing"),
        ("send_without_simulation", "send without simulation and no pre send simulation"),
        ("no_circuit_breaker", "no circuit breaker so the breaker missing"),
        ("mev_ignored", "mev ignored with a public mempool used"),
        ("key_in_code", "key in code and the private key hardcoded"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "injection_unsanitized": "sanitize the data and check for injection",
                "no_spend_limit": "enforce the spend limit and set a limit",
                "send_without_simulation": "simulate before send and require min_amount_out",
                "no_circuit_breaker": "configure the circuit breaker and halt on drawdown",
                "mev_ignored": "route through a private mempool and bound the slippage",
                "key_in_code": "load the key from env via a secret manager",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_llm_trading_agent_security_code("injection hygiene for the prompt")
    assert isinstance(review, LlmTradingAgentSecurityReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_INJECTION


def test_format_review_contains_area_and_anti_patterns():
    review = review_llm_trading_agent_security_code("injection not sanitized with unsanitized onchain data")
    out = format_review(review)
    assert "LLM Trading Agent Security Review" in out
    assert review.area in out
    for anti in review.anti_patterns:
        assert anti in out


def test_llm_trading_agent_security_patterns_injection_hygiene_decision():
    import capri_runtime.llm_trading_agent_security_patterns as m
    r1 = m.llm_trading_agent_security_patterns_injection_hygiene_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_trading_agent_security_patterns_injection_hygiene_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_llm_trading_agent_security_patterns_spend_limits_decision():
    import capri_runtime.llm_trading_agent_security_patterns as m
    r1 = m.llm_trading_agent_security_patterns_spend_limits_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_trading_agent_security_patterns_spend_limits_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_llm_trading_agent_security_patterns_pre_send_simulation_decision():
    import capri_runtime.llm_trading_agent_security_patterns as m
    r1 = m.llm_trading_agent_security_patterns_pre_send_simulation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_trading_agent_security_patterns_pre_send_simulation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_llm_trading_agent_security_patterns_circuit_breakers_decision():
    import capri_runtime.llm_trading_agent_security_patterns as m
    r1 = m.llm_trading_agent_security_patterns_circuit_breakers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_trading_agent_security_patterns_circuit_breakers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_llm_trading_agent_security_patterns_mev_protection_decision():
    import capri_runtime.llm_trading_agent_security_patterns as m
    r1 = m.llm_trading_agent_security_patterns_mev_protection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_trading_agent_security_patterns_mev_protection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_llm_trading_agent_security_patterns_key_handling_decision():
    import capri_runtime.llm_trading_agent_security_patterns as m
    r1 = m.llm_trading_agent_security_patterns_key_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_trading_agent_security_patterns_key_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_llm_trading_agent_security_patterns_anti_injection_unsanitized_decision():
    import capri_runtime.llm_trading_agent_security_patterns as m
    r1 = m.llm_trading_agent_security_patterns_anti_injection_unsanitized_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_trading_agent_security_patterns_anti_injection_unsanitized_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_llm_trading_agent_security_patterns_anti_no_spend_limit_decision():
    import capri_runtime.llm_trading_agent_security_patterns as m
    r1 = m.llm_trading_agent_security_patterns_anti_no_spend_limit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_trading_agent_security_patterns_anti_no_spend_limit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_llm_trading_agent_security_patterns_anti_send_without_simulation_decision():
    import capri_runtime.llm_trading_agent_security_patterns as m
    r1 = m.llm_trading_agent_security_patterns_anti_send_without_simulation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_trading_agent_security_patterns_anti_send_without_simulation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_llm_trading_agent_security_patterns_anti_no_circuit_breaker_decision():
    import capri_runtime.llm_trading_agent_security_patterns as m
    r1 = m.llm_trading_agent_security_patterns_anti_no_circuit_breaker_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_trading_agent_security_patterns_anti_no_circuit_breaker_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_llm_trading_agent_security_patterns_anti_mev_ignored_decision():
    import capri_runtime.llm_trading_agent_security_patterns as m
    r1 = m.llm_trading_agent_security_patterns_anti_mev_ignored_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_trading_agent_security_patterns_anti_mev_ignored_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_llm_trading_agent_security_patterns_anti_key_in_code_decision():
    import capri_runtime.llm_trading_agent_security_patterns as m
    r1 = m.llm_trading_agent_security_patterns_anti_key_in_code_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.llm_trading_agent_security_patterns_anti_key_in_code_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
