"""Tests for capri_runtime.django_celery_patterns (S585)."""

import dataclasses

import pytest

from capri_runtime.django_celery_patterns import (
    ANTI_PATTERNS, PATTERN_AREAS, AREA_CANVAS, AREA_MONITORING, AREA_RETRY,
    AREA_SCHEDULING, AREA_SETUP, AREA_TASK_DESIGN, DjangoCeleryReview,
    classify_pattern_area, detect_anti_pattern, format_review,
    review_django_celery_code, select_idiom,
)


def test_pattern_areas_have_descriptions():
    assert len(PATTERN_AREAS) == 6
    for area, desc in PATTERN_AREAS.items():
        assert isinstance(area, str) and area
        assert isinstance(desc, str) and desc


@pytest.mark.parametrize("concern,expected", [
    ("configure the celery app and broker", AREA_SETUP),
    ("design an idempotent task with pk args", AREA_TASK_DESIGN),
    ("set retry backoff and jitter", AREA_RETRY),
    ("define a periodic beat schedule", AREA_SCHEDULING),
    ("compose a chain group and chord", AREA_CANVAS),
    ("inspect workers and capture failure signals", AREA_MONITORING),
])
def test_classify_pattern_area(concern, expected):
    assert classify_pattern_area(concern) == expected


def test_classify_defaults_to_setup():
    assert classify_pattern_area("unrelated") == AREA_SETUP


@pytest.mark.parametrize("area", [AREA_CANVAS, AREA_MONITORING, AREA_RETRY, AREA_SCHEDULING, AREA_SETUP, AREA_TASK_DESIGN])
def test_select_idiom_known(area):
    idiom = select_idiom(area)
    assert isinstance(idiom, str) and idiom


def test_select_idiom_unknown_returns_default():
    assert select_idiom("nope") == select_idiom(AREA_SETUP)


@pytest.mark.parametrize("anti,code", [
    ("orm_object_passed", "delay the user object to the task"),
    ("sync_call_in_view", "call task apply in production view"),
    ("non_idempotent_task", "non idempotent task without guard"),
    ("missing_on_commit", "publish task inside transaction without on_commit"),
    ("overlap_schedule", "periodic schedule overlap without lease"),
    ("no_time_limit", "task with no time limit"),
])
def test_detect_anti_pattern_finds_each(anti, code):
    assert anti in detect_anti_pattern(code)


@pytest.mark.parametrize("anti", list(ANTI_PATTERNS))
def test_detect_anti_pattern_false_negative(anti):
    trigger = {
        "orm_object_passed": "pass user pk to the task delay",
        "sync_call_in_view": "use delay in the production view",
        "non_idempotent_task": "task has an idempotency key",
        "missing_on_commit": "publish with delay_on_commit after commit",
        "overlap_schedule": "lease claimed to prevent schedule overlap",
        "no_time_limit": "task with soft_time_limit set",
    }[anti]
    assert anti not in detect_anti_pattern(trigger)


def test_review_fields_and_frozen():
    review = review_django_celery_code("configure the celery app and broker")
    assert isinstance(review, DjangoCeleryReview)
    assert dataclasses.is_dataclass(review)
    with pytest.raises(dataclasses.FrozenInstanceError):
        review.area = AREA_CANVAS


def test_review_clean_code_no_anti_patterns():
    review = review_django_celery_code("pass user pk to the task delay")
    assert review.anti_patterns == ()


def test_format_review_contains_fields():
    review = review_django_celery_code("task with no time limit")
    text = format_review(review)
    assert "Django Celery Review" in text
    assert review.area in text
    assert "no_time_limit" in text


def test_django_celery_patterns_project_setup_decision():
    import capri_runtime.django_celery_patterns as m
    r1 = m.django_celery_patterns_project_setup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_celery_patterns_project_setup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_celery_patterns_task_design_decision():
    import capri_runtime.django_celery_patterns as m
    r1 = m.django_celery_patterns_task_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_celery_patterns_task_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_celery_patterns_retry_behavior_decision():
    import capri_runtime.django_celery_patterns as m
    r1 = m.django_celery_patterns_retry_behavior_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_celery_patterns_retry_behavior_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_celery_patterns_beat_scheduling_decision():
    import capri_runtime.django_celery_patterns as m
    r1 = m.django_celery_patterns_beat_scheduling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_celery_patterns_beat_scheduling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_celery_patterns_canvas_workflows_decision():
    import capri_runtime.django_celery_patterns as m
    r1 = m.django_celery_patterns_canvas_workflows_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_celery_patterns_canvas_workflows_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_celery_patterns_monitoring_decision():
    import capri_runtime.django_celery_patterns as m
    r1 = m.django_celery_patterns_monitoring_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_celery_patterns_monitoring_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_celery_patterns_anti_orm_object_passed_decision():
    import capri_runtime.django_celery_patterns as m
    r1 = m.django_celery_patterns_anti_orm_object_passed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_celery_patterns_anti_orm_object_passed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_celery_patterns_anti_sync_call_in_view_decision():
    import capri_runtime.django_celery_patterns as m
    r1 = m.django_celery_patterns_anti_sync_call_in_view_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_celery_patterns_anti_sync_call_in_view_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_celery_patterns_anti_non_idempotent_task_decision():
    import capri_runtime.django_celery_patterns as m
    r1 = m.django_celery_patterns_anti_non_idempotent_task_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_celery_patterns_anti_non_idempotent_task_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_celery_patterns_anti_missing_on_commit_decision():
    import capri_runtime.django_celery_patterns as m
    r1 = m.django_celery_patterns_anti_missing_on_commit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_celery_patterns_anti_missing_on_commit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_celery_patterns_anti_overlap_schedule_decision():
    import capri_runtime.django_celery_patterns as m
    r1 = m.django_celery_patterns_anti_overlap_schedule_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_celery_patterns_anti_overlap_schedule_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_django_celery_patterns_anti_no_time_limit_decision():
    import capri_runtime.django_celery_patterns as m
    r1 = m.django_celery_patterns_anti_no_time_limit_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.django_celery_patterns_anti_no_time_limit_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
