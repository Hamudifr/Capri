"""Tests for capri_runtime.agent_payment_x402_patterns (S474)."""

import dataclasses

import pytest

from capri_runtime.agent_payment_x402_patterns import (
    AREA_PATH, AREA_POLICY, AREA_WALLET, AREA_MCP, AREA_SETTLE, AREA_AUDIT,
    ANTI_PATTERNS, PATTERN_AREAS, AgentPaymentX402Review,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_agent_payment_x402_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("integration path", AREA_PATH),
    ("spending controls", AREA_POLICY),
    ("non-custodial wallet", AREA_WALLET),
    ("mcp payment tools", AREA_MCP),
    ("settlement flow", AREA_SETTLE),
    ("audit trail", AREA_AUDIT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_path():
    assert classify_pattern_area("unrelated") == AREA_PATH


@pytest.mark.parametrize("area", [AREA_PATH, AREA_POLICY, AREA_WALLET, AREA_MCP, AREA_SETTLE, AREA_AUDIT])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_unpinned_package():
    code = "npx agentwallet-sdk\n"
    assert "unpinned_package" in detect_anti_pattern(code)


def test_detect_agent_set_policy():
    code = "agent calls set_policy to raise its own budget\n"
    assert "agent_set_spending_policy" in detect_anti_pattern(code)


def test_detect_no_user_confirmation():
    code = "send_payment(to, amount)\n"
    assert "no_user_confirmation" in detect_anti_pattern(code)


def test_detect_custodial_wallet():
    code = "custodial pooled hot wallet holds the agent keys\n"
    assert "custodial_wallet" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "agentwallet-sdk@6.0.0\norchestrator set_policy before delegation\n"
        "require user confirm; non-custodial erc-4337; list_transactions audit\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_agent_payment_x402_code("npx agentwallet-sdk")
    assert isinstance(review, AgentPaymentX402Review)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Agent Payment x402 Review" in out


def test_review_dataclass_is_frozen():
    review = review_agent_payment_x402_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS
