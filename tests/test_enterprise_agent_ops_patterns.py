"""Tests for capri_runtime.enterprise_agent_ops_patterns (S589)."""

import dataclasses

import pytest

from capri_runtime.enterprise_agent_ops_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_CHANGE, AREA_INCIDENT, AREA_LIFECYCLE,
    AREA_METRICS, AREA_OBSERVABILITY, AREA_SAFETY, EnterpriseAgentOpsReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_enterprise_agent_ops_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("start pause stop restart controls", AREA_LIFECYCLE),
    ("instrument logs metrics and traces", AREA_OBSERVABILITY),
    ("scope agents and keep kill switch", AREA_SAFETY),
    ("rollout with rollback plan", AREA_CHANGE),
    ("track success rate and cost", AREA_METRICS),
    ("failure spike triggers freeze and isolation", AREA_INCIDENT),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_lifecycle():
    assert classify_pattern_area("unrelated") == AREA_LIFECYCLE


@pytest.mark.parametrize("area", [AREA_CHANGE, AREA_INCIDENT, AREA_LIFECYCLE, AREA_METRICS, AREA_OBSERVABILITY, AREA_SAFETY])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_LIFECYCLE)


@pytest.mark.parametrize("anti,code", [
    ("mutable_artifact", "deploy mutable artifact in place"),
    ("overprivileged_credentials", "grant credentials beyond least privilege"),
    ("no_timeout_budget", "run agent with no timeout budget"),
    ("no_audit_log", "audit log missing for high risk action"),
    ("no_rollback", "rollout without rollback plan"),
    ("no_failure_freeze", "failure spike with no rollout freeze"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "mutable_artifact": "immutable artifact pinned for deploy",
        "overprivileged_credentials": "least privilege applied to credentials",
        "no_timeout_budget": "timeout budget set for the agent",
        "no_audit_log": "audit log recorded for the action",
        "no_rollback": "rollback planned and rehearsed",
        "no_failure_freeze": "rollout frozen on the spike",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_enterprise_agent_ops_code("start pause stop restart controls")
    assert isinstance(review, EnterpriseAgentOpsReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_INCIDENT


def test_review_clean_code_no_anti_patterns():
    review = review_enterprise_agent_ops_code("immutable artifact pinned for deploy")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_enterprise_agent_ops_code("rollout without rollback plan")
    text = format_review(review)
    assert "Enterprise Agent Ops Review" in text
    assert review.area in text
    assert "no_rollback" in text


def test_enterprise_agent_ops_patterns_runtime_lifecycle_decision():
    import capri_runtime.enterprise_agent_ops_patterns as m
    r1 = m.enterprise_agent_ops_patterns_runtime_lifecycle_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.enterprise_agent_ops_patterns_runtime_lifecycle_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_enterprise_agent_ops_patterns_observability_decision():
    import capri_runtime.enterprise_agent_ops_patterns as m
    r1 = m.enterprise_agent_ops_patterns_observability_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.enterprise_agent_ops_patterns_observability_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_enterprise_agent_ops_patterns_safety_controls_decision():
    import capri_runtime.enterprise_agent_ops_patterns as m
    r1 = m.enterprise_agent_ops_patterns_safety_controls_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.enterprise_agent_ops_patterns_safety_controls_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_enterprise_agent_ops_patterns_change_management_decision():
    import capri_runtime.enterprise_agent_ops_patterns as m
    r1 = m.enterprise_agent_ops_patterns_change_management_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.enterprise_agent_ops_patterns_change_management_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_enterprise_agent_ops_patterns_metrics_decision():
    import capri_runtime.enterprise_agent_ops_patterns as m
    r1 = m.enterprise_agent_ops_patterns_metrics_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.enterprise_agent_ops_patterns_metrics_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_enterprise_agent_ops_patterns_incident_response_decision():
    import capri_runtime.enterprise_agent_ops_patterns as m
    r1 = m.enterprise_agent_ops_patterns_incident_response_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.enterprise_agent_ops_patterns_incident_response_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_enterprise_agent_ops_patterns_anti_mutable_artifact_decision():
    import capri_runtime.enterprise_agent_ops_patterns as m
    r1 = m.enterprise_agent_ops_patterns_anti_mutable_artifact_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.enterprise_agent_ops_patterns_anti_mutable_artifact_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_enterprise_agent_ops_patterns_anti_overprivileged_credentials_decision():
    import capri_runtime.enterprise_agent_ops_patterns as m
    r1 = m.enterprise_agent_ops_patterns_anti_overprivileged_credentials_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.enterprise_agent_ops_patterns_anti_overprivileged_credentials_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_enterprise_agent_ops_patterns_anti_no_timeout_budget_decision():
    import capri_runtime.enterprise_agent_ops_patterns as m
    r1 = m.enterprise_agent_ops_patterns_anti_no_timeout_budget_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.enterprise_agent_ops_patterns_anti_no_timeout_budget_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_enterprise_agent_ops_patterns_anti_no_audit_log_decision():
    import capri_runtime.enterprise_agent_ops_patterns as m
    r1 = m.enterprise_agent_ops_patterns_anti_no_audit_log_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.enterprise_agent_ops_patterns_anti_no_audit_log_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_enterprise_agent_ops_patterns_anti_no_rollback_decision():
    import capri_runtime.enterprise_agent_ops_patterns as m
    r1 = m.enterprise_agent_ops_patterns_anti_no_rollback_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.enterprise_agent_ops_patterns_anti_no_rollback_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_enterprise_agent_ops_patterns_anti_no_failure_freeze_decision():
    import capri_runtime.enterprise_agent_ops_patterns as m
    r1 = m.enterprise_agent_ops_patterns_anti_no_failure_freeze_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.enterprise_agent_ops_patterns_anti_no_failure_freeze_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
