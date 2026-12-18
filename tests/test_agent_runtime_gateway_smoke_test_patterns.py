"""Tests for capri_runtime.agent_runtime_gateway_smoke_test_patterns (S475)."""

import dataclasses

import pytest

from capri_runtime.agent_runtime_gateway_smoke_test_patterns import (
    AREA_INPUTS, AREA_AUTH, AREA_PROBE, AREA_SWITCH, AREA_TASK, AREA_RESTORE,
    ANTI_PATTERNS, PATTERN_AREAS, AgentRuntimeGatewaySmokeTestReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_agent_runtime_gateway_smoke_test_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("required inputs", AREA_INPUTS),
    ("authorization and cleanup", AREA_AUTH),
    ("gateway probe", AREA_PROBE),
    ("route switch", AREA_SWITCH),
    ("tool-free task", AREA_TASK),
    ("route restore", AREA_RESTORE),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_inputs():
    assert classify_pattern_area("unrelated") == AREA_INPUTS


@pytest.mark.parametrize("area", [AREA_INPUTS, AREA_AUTH, AREA_PROBE, AREA_SWITCH, AREA_TASK, AREA_RESTORE])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_no_route_restore():
    code = "switch web app route for the gateway smoke test\n"
    assert "no_route_restore" in detect_anti_pattern(code)


def test_detect_no_auth_probe():
    code = "verify the gateway tunnel for the smoke test\n"
    assert "no_auth_probe" in detect_anti_pattern(code)


def test_detect_production_switch():
    code = "switch the production app to point at the local API\n"
    assert "production_app_switched" in detect_anti_pattern(code)


def test_detect_credentials_in_url():
    code = "curl $GATEWAY_URL?token=secret123\n"
    assert "credentials_in_url" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "collect inputs; scoped tunnel; anonymous probe 401 + local log; "
        "switch isolated web app; tool-free task terminal; restore route + health\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_agent_runtime_gateway_smoke_test_code("switch web app route for the gateway smoke test")
    assert isinstance(review, AgentRuntimeGatewaySmokeTestReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Agent Runtime Gateway Smoke Test Review" in out


def test_review_dataclass_is_frozen():
    review = review_agent_runtime_gateway_smoke_test_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_agent_runtime_gateway_smoke_test_patterns_required_inputs_decision():
    import capri_runtime.agent_runtime_gateway_smoke_test_patterns as m
    r1 = m.agent_runtime_gateway_smoke_test_patterns_required_inputs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_runtime_gateway_smoke_test_patterns_required_inputs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_runtime_gateway_smoke_test_patterns_authorization_cleanup_decision():
    import capri_runtime.agent_runtime_gateway_smoke_test_patterns as m
    r1 = m.agent_runtime_gateway_smoke_test_patterns_authorization_cleanup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_runtime_gateway_smoke_test_patterns_authorization_cleanup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_runtime_gateway_smoke_test_patterns_gateway_probe_decision():
    import capri_runtime.agent_runtime_gateway_smoke_test_patterns as m
    r1 = m.agent_runtime_gateway_smoke_test_patterns_gateway_probe_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_runtime_gateway_smoke_test_patterns_gateway_probe_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_runtime_gateway_smoke_test_patterns_route_switch_decision():
    import capri_runtime.agent_runtime_gateway_smoke_test_patterns as m
    r1 = m.agent_runtime_gateway_smoke_test_patterns_route_switch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_runtime_gateway_smoke_test_patterns_route_switch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_runtime_gateway_smoke_test_patterns_tool_free_task_decision():
    import capri_runtime.agent_runtime_gateway_smoke_test_patterns as m
    r1 = m.agent_runtime_gateway_smoke_test_patterns_tool_free_task_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_runtime_gateway_smoke_test_patterns_tool_free_task_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_runtime_gateway_smoke_test_patterns_route_restore_decision():
    import capri_runtime.agent_runtime_gateway_smoke_test_patterns as m
    r1 = m.agent_runtime_gateway_smoke_test_patterns_route_restore_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_runtime_gateway_smoke_test_patterns_route_restore_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_runtime_gateway_smoke_test_patterns_anti_no_route_restore_decision():
    import capri_runtime.agent_runtime_gateway_smoke_test_patterns as m
    r1 = m.agent_runtime_gateway_smoke_test_patterns_anti_no_route_restore_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_runtime_gateway_smoke_test_patterns_anti_no_route_restore_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_runtime_gateway_smoke_test_patterns_anti_no_auth_probe_decision():
    import capri_runtime.agent_runtime_gateway_smoke_test_patterns as m
    r1 = m.agent_runtime_gateway_smoke_test_patterns_anti_no_auth_probe_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_runtime_gateway_smoke_test_patterns_anti_no_auth_probe_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_runtime_gateway_smoke_test_patterns_anti_no_callback_check_decision():
    import capri_runtime.agent_runtime_gateway_smoke_test_patterns as m
    r1 = m.agent_runtime_gateway_smoke_test_patterns_anti_no_callback_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_runtime_gateway_smoke_test_patterns_anti_no_callback_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_runtime_gateway_smoke_test_patterns_anti_production_app_switched_decision():
    import capri_runtime.agent_runtime_gateway_smoke_test_patterns as m
    r1 = m.agent_runtime_gateway_smoke_test_patterns_anti_production_app_switched_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_runtime_gateway_smoke_test_patterns_anti_production_app_switched_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_runtime_gateway_smoke_test_patterns_anti_no_cleanup_decision():
    import capri_runtime.agent_runtime_gateway_smoke_test_patterns as m
    r1 = m.agent_runtime_gateway_smoke_test_patterns_anti_no_cleanup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_runtime_gateway_smoke_test_patterns_anti_no_cleanup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_agent_runtime_gateway_smoke_test_patterns_anti_credentials_in_url_decision():
    import capri_runtime.agent_runtime_gateway_smoke_test_patterns as m
    r1 = m.agent_runtime_gateway_smoke_test_patterns_anti_credentials_in_url_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.agent_runtime_gateway_smoke_test_patterns_anti_credentials_in_url_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
