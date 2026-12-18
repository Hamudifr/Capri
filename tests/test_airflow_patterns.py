"""Tests for the airflow patterns core (S816)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.airflow_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.airflow_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.airflow_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.airflow_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.airflow_patterns import detect_anti_pattern
    cases = {
        "unbounded_catchup": ("the dag sets catchup enabled without bounds and floods the scheduler", "the dag keeps catchup bounded to a recent window"),
        "blocking_sensor": ("the sensor blocks the worker instead of polling", "the sensor pokes on a timer and never blocks"),
        "hardcoded_connection": ("the dag leaves the connection hardcoded in the file", "the dag keeps the connection managed via settings"),
        "task_without_retry": ("the dag leaves no retry on the task for transient errors", "the dag ensures a retry policy set on the task"),
        "orphan_task": ("the dag defines an orphan task with no dependencies", "every task connected to the dag has dependencies"),
        "dag_without_schedule": ("the dag is created dag without a schedule and never runs", "the dag has a schedule set to a daily interval"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_airflow_dags_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_dags_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_dags_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_airflow_tasks_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_tasks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_tasks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_airflow_operators_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_operators_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_operators_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_airflow_sensors_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_sensors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_sensors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_airflow_hooks_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_hooks_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_hooks_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_airflow_scheduling_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_scheduling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_scheduling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_airflow_dependencies_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_dependencies_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_dependencies_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_airflow_anti_unbounded_catchup_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_anti_unbounded_catchup_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_anti_unbounded_catchup_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_airflow_anti_blocking_sensor_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_anti_blocking_sensor_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_anti_blocking_sensor_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_airflow_anti_hardcoded_connection_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_anti_hardcoded_connection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_anti_hardcoded_connection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_airflow_anti_task_without_retry_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_anti_task_without_retry_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_anti_task_without_retry_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_airflow_anti_orphan_task_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_anti_orphan_task_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_anti_orphan_task_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_airflow_anti_dag_without_schedule_decision():
    import capri_runtime.airflow_patterns as m
    r1 = m.airflow_anti_dag_without_schedule_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.airflow_anti_dag_without_schedule_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.airflow_patterns import plan_pipeline, format_plan, PATTERN_AREAS
    plan = plan_pipeline("a nightly pipeline", dag="batch", task="compute", operator="python", sensor="file", hook="db", schedule="cron", dependency="linear")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "Airflow Pipeline Plan" in format_plan(plan)
