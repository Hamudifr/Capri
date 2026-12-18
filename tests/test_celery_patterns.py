"""Tests for the celery patterns core (S816)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.celery_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.celery_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.celery_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.celery_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.celery_patterns import detect_anti_pattern
    cases = {
        "task_without_idempotency": ("the queue runs a task not idempotent on retry", "the queue runs an idempotent task on retry"),
        "unbounded_retry": ("the task retries without a bound and spins forever", "the task has max_retries set to three"),
        "sync_in_worker": ("the worker performs a blocking call in a task", "the task is async and offloads the work"),
        "missing_result_backend": ("the task needs a result but result backend missing", "the app has result backend enabled for tasks"),
        "unrouted_task": ("the client publishes a task without routing to any queue", "the client publishes a task routed to a queue"),
        "large_payload": ("the message carries a large payload in task args", "the message keeps payload bounded to a small size"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_celery_tasks_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_tasks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_tasks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_celery_routing_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_routing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_routing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_celery_workers_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_workers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_workers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_celery_beat_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_beat_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_beat_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_celery_results_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_results_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_results_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_celery_retries_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_retries_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_retries_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_celery_canvas_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_canvas_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_canvas_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_celery_anti_task_without_idempotency_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_anti_task_without_idempotency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_anti_task_without_idempotency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_celery_anti_unbounded_retry_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_anti_unbounded_retry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_anti_unbounded_retry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_celery_anti_sync_in_worker_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_anti_sync_in_worker_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_anti_sync_in_worker_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_celery_anti_missing_result_backend_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_anti_missing_result_backend_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_anti_missing_result_backend_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_celery_anti_unrouted_task_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_anti_unrouted_task_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_anti_unrouted_task_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_celery_anti_large_payload_decision():
    import capri_runtime.celery_patterns as m
    r1 = m.celery_anti_large_payload_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.celery_anti_large_payload_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.celery_patterns import plan_queue, format_plan, PATTERN_AREAS
    plan = plan_queue("a background job", kind="compute", queue="priority", worker="prefork", schedule="cron", backend="redis", retry="exponential", composition="chain")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "Celery Queue Plan" in format_plan(plan)
