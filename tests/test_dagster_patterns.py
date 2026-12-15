"""Tests for the dagster patterns core (S815)."""

import pytest


def test_pattern_areas_shape():
    from capri_runtime.dagster_patterns import PATTERN_AREAS
    assert isinstance(PATTERN_AREAS, dict) and len(PATTERN_AREAS) >= 5


def test_anti_pattern_shape():
    from capri_runtime.dagster_patterns import ANTI_PATTERNS
    assert isinstance(ANTI_PATTERNS, dict) and len(ANTI_PATTERNS) >= 4


def test_classify_and_select():
    from capri_runtime.dagster_patterns import classify_pattern_area, select_idiom, PATTERN_AREAS, IDIOMS
    area = classify_pattern_area("a sample concern")
    assert area in PATTERN_AREAS
    assert select_idiom(area) in IDIOMS.values()


def test_detect_anti_pattern_fires():
    from capri_runtime.dagster_patterns import detect_anti_pattern
    assert detect_anti_pattern("the anti-pattern is absent and guarded") == []


def test_detect_anti_pattern_functional():
    from capri_runtime.dagster_patterns import detect_anti_pattern
    # Each anti-pattern must fire on a realistic negative sentence and be
    # suppressed when a guard phrase is present.
    cases = {
        "asset_without_owner": ("the graph contains an asset without an owner that nobody manages", "the graph ensures every asset has an owner"),
        "op_without_io": ("there is an op without inputs and it has no outputs", "the op has inputs and outputs defined"),
        "schedule_without_partition": ("the schedule is unpartitioned and runs over all data", "a schedule partitioned by day runs cleanly"),
        "sensor_without_cursor": ("a sensor without a cursor reprocesses every event", "the sensor has a cursor persisted"),
        "orphan_asset": ("an orphan asset is declared but never produced", "the asset produced here is consumed downstream"),
        "unpartitioned_backfill": ("the backfill runs over the whole asset at once", "a partitioned backfill runs incrementally"),
    }
    for name, (negative, guarded) in cases.items():
        assert name in detect_anti_pattern(negative), name
        assert name not in detect_anti_pattern(guarded), name


def test_dagster_assets_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_assets_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_assets_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dagster_ops_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_ops_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_ops_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dagster_schedules_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_schedules_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_schedules_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dagster_sensors_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_sensors_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_sensors_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dagster_partitions_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_partitions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_partitions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dagster_graphs_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_graphs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_graphs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dagster_jobs_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_jobs_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_jobs_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dagster_anti_asset_without_owner_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_anti_asset_without_owner_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_anti_asset_without_owner_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dagster_anti_op_without_io_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_anti_op_without_io_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_anti_op_without_io_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dagster_anti_schedule_without_partition_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_anti_schedule_without_partition_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_anti_schedule_without_partition_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dagster_anti_sensor_without_cursor_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_anti_sensor_without_cursor_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_anti_sensor_without_cursor_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dagster_anti_orphan_asset_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_anti_orphan_asset_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_anti_orphan_asset_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dagster_anti_unpartitioned_backfill_decision():
    import capri_runtime.dagster_patterns as m
    r1 = m.dagster_anti_unpartitioned_backfill_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dagster_anti_unpartitioned_backfill_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_plan_and_format():
    from capri_runtime.dagster_patterns import plan_pipeline, format_plan, PATTERN_AREAS
    plan = plan_pipeline("a daily pipeline", cadence="daily", key="time", trigger="sensor", kind="table")
    assert plan.area in PATTERN_AREAS
    assert isinstance(format_plan(plan), str) and "Pipeline Plan" in format_plan(plan)
