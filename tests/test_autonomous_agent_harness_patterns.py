"""Tests for capri_runtime.autonomous_agent_harness_patterns (S484)."""

import dataclasses

import pytest

from capri_runtime.autonomous_agent_harness_patterns import (
    AREA_CONSENT, AREA_MEMORY, AREA_SCHEDULE, AREA_DISPATCH, AREA_QUEUE, AREA_DRYRUN,
    ANTI_PATTERNS, PATTERN_AREAS, AutonomousAgentHarnessReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_autonomous_agent_harness_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("consent boundaries", AREA_CONSENT),
    ("persistent memory", AREA_MEMORY),
    ("scheduled operations", AREA_SCHEDULE),
    ("dispatch remote agents", AREA_DISPATCH),
    ("task queue", AREA_QUEUE),
    ("dry-run plans", AREA_DRYRUN),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_consent():
    assert classify_pattern_area("unrelated") == AREA_CONSENT


@pytest.mark.parametrize("area", [AREA_CONSENT, AREA_MEMORY, AREA_SCHEDULE, AREA_DISPATCH, AREA_QUEUE, AREA_DRYRUN])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_detect_no_consent():
    code = "schedule remote dispatch and write memory autonomously\n"
    assert "no_consent_boundary" in detect_anti_pattern(code)


def test_detect_in_session_cron():
    code = "use the built-in cron to schedule recurring autonomous work\n"
    assert "in_session_cron" in detect_anti_pattern(code)


def test_detect_unauth_dispatch():
    code = "dispatch a remote agent via webhook without authentication\n"
    assert "unauth_dispatch" in detect_anti_pattern(code)


def test_detect_no_dry_run():
    code = "enable recurring autonomous actions immediately\n"
    assert "no_dry_run" in detect_anti_pattern(code)


def test_detect_clean():
    code = (
        "user-approved scoped consent; built-in memory + knowledge graph; external ci scheduler; "
        "authenticated dispatch; persistent task queue; dry-run plan before enabling\n"
    )
    assert detect_anti_pattern(code) == []


def test_review_and_format():
    review = review_autonomous_agent_harness_code("schedule remote dispatch and write memory autonomously")
    assert isinstance(review, AutonomousAgentHarnessReview)
    assert review.idiom == select_idiom(review.area)
    out = format_review(review)
    assert "# Autonomous Agent Harness Review" in out


def test_review_dataclass_is_frozen():
    review = review_autonomous_agent_harness_code("x = 1")
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = "other"


def test_anti_pattern_names_are_keys():
    for name in detect_anti_pattern("x = 1"):
        assert name in ANTI_PATTERNS


def test_autonomous_agent_harness_patterns_consent_boundaries_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_consent_boundaries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_consent_boundaries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_agent_harness_patterns_persistent_memory_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_persistent_memory_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_persistent_memory_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_agent_harness_patterns_scheduled_operations_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_scheduled_operations_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_scheduled_operations_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_agent_harness_patterns_dispatch_remote_agents_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_dispatch_remote_agents_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_dispatch_remote_agents_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_agent_harness_patterns_task_queue_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_task_queue_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_task_queue_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_agent_harness_patterns_dry_run_plans_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_dry_run_plans_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_dry_run_plans_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_agent_harness_patterns_anti_no_consent_boundary_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_anti_no_consent_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_anti_no_consent_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_agent_harness_patterns_anti_in_session_cron_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_anti_in_session_cron_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_anti_in_session_cron_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_agent_harness_patterns_anti_unauth_dispatch_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_anti_unauth_dispatch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_anti_unauth_dispatch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_agent_harness_patterns_anti_no_task_queue_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_anti_no_task_queue_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_anti_no_task_queue_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_agent_harness_patterns_anti_no_dry_run_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_anti_no_dry_run_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_anti_no_dry_run_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_agent_harness_patterns_anti_no_memory_persistence_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_anti_no_memory_persistence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_anti_no_memory_persistence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_autonomous_agent_harness_patterns_anti_computer_use_no_isolation_decision():
    import capri_runtime.autonomous_agent_harness_patterns as m
    r1 = m.autonomous_agent_harness_patterns_anti_computer_use_no_isolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.autonomous_agent_harness_patterns_anti_computer_use_no_isolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
