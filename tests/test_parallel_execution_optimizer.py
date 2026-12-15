"""Tests for capri_runtime.parallel_execution_optimizer (S351)."""
import pytest

from capri_runtime.parallel_execution_optimizer import (
    Lane,
    can_parallel,
    validate_lanes,
    topological_order,
    compute_schedule,
    critical_path,
    lane_matrix,
    verification_table,
    schedule_summary,
    planner_state,
    apply_outcome,
    reconcile,
    version_conflict,
    conditional_write_allowed,
)


# --- can_parallel ---------------------------------------------------

def test_can_parallel_distinct_surfaces():
    a = Lane("a", write_surface="src/api")
    b = Lane("b", write_surface="app")
    assert can_parallel(a, b) is True


def test_can_parallel_same_surface_collides():
    a = Lane("a", write_surface="src/api")
    b = Lane("b", write_surface="src/api")
    assert can_parallel(a, b) is False


def test_can_parallel_empty_surface_collides_with_nothing():
    a = Lane("a", write_surface="src/api")
    empty = Lane("e", write_surface="")
    assert can_parallel(a, empty) is True


def test_can_parallel_gated_or_sequential_never_parallel():
    gated = Lane("g", write_surface="other", kind="gated")
    seq = Lane("s", write_surface="other", kind="sequential")
    p = Lane("p", write_surface="different")
    assert can_parallel(gated, p) is False
    assert can_parallel(seq, p) is False


# --- validation -----------------------------------------------------

def test_validate_lanes_dangling_dep():
    problems = validate_lanes([Lane("x", depends_on=("z",)), Lane("y")])
    assert any("unknown lane" in p for p in problems)


def test_validate_lanes_invalid_kind():
    problems = validate_lanes([Lane("x", kind="weird")])
    assert any("invalid kind" in p for p in problems)


def test_validate_lanes_valid():
    assert validate_lanes([Lane("a"), Lane("b", depends_on=("a",))]) == []


def test_topological_order_cycle():
    cyc = [Lane("x", depends_on=("y",)), Lane("y", depends_on=("x",))]
    with pytest.raises(ValueError):
        topological_order(cyc)


def test_topological_order_ordering():
    lanes = [Lane("c", depends_on=("b",)), Lane("b", depends_on=("a",)), Lane("a")]
    assert topological_order(lanes) == ["a", "b", "c"]


# --- schedule / critical path ---------------------------------------

def test_compute_schedule_basic():
    lanes = [
        Lane("L1", write_surface="src/api"),
        Lane("L2", write_surface="app"),
        Lane("L3", write_surface="src/api", depends_on=("L1",)),
    ]
    assert compute_schedule(lanes) == {"L1": 0, "L2": 0, "L3": 1}


def test_compute_schedule_write_surface_collision():
    lanes = [Lane("A", write_surface="x"), Lane("B", write_surface="x")]
    assert compute_schedule(lanes) == {"A": 0, "B": 1}


def test_compute_schedule_gated_lane_own_round():
    lanes = [Lane("G", kind="gated"), Lane("P")]
    assert compute_schedule(lanes) == {"G": 0, "P": 1}


def test_critical_path():
    lanes = [Lane("A"), Lane("B", depends_on=("A",)), Lane("C", depends_on=("B",))]
    assert critical_path(lanes) == ["A", "B", "C"]


def test_critical_path_single():
    assert critical_path([Lane("solo")]) == ["solo"]


# --- matrix / table / summary -------------------------------------

def test_lane_matrix():
    lanes = [Lane("L1", write_surface="src/api", risk="medium", verification="unit tests")]
    matrix = lane_matrix(lanes)
    assert matrix[0] == {
        "lane": "L1", "parallel": "yes", "write_surface": "src/api",
        "risk": "medium", "verification": "unit tests",
    }


def test_verification_table_no_duplicates():
    lanes = [
        Lane("L1", write_surface="src/api"),
        Lane("L2", write_surface="app"),
        Lane("L3", write_surface="src/api", depends_on=("L1",)),
    ]
    sched = compute_schedule(lanes)
    vt = verification_table(lanes, sched)
    # exactly one row per lane, grouped by round
    assert [row["lane"] for row in vt] == ["L1", "L2", "L3"]
    assert [row["round"] for row in vt] == [0, 0, 1]


def test_schedule_summary():
    lanes = [
        Lane("L1", write_surface="src/api"),
        Lane("L2", write_surface="app"),
        Lane("L3", write_surface="src/api", depends_on=("L1",)),
    ]
    summary = schedule_summary(lanes)
    assert summary["round_count"] == 2
    assert summary["critical_path"] == ["L1", "L3"]
    assert set(summary.keys()) == {"rounds", "round_count", "critical_path", "verification_table"}


# --- bounded planner state -----------------------------------------

def test_planner_state_initial():
    st = planner_state(["A", "B"], "M1")
    assert st["group"] == ["A", "B"]
    assert st["mapping_version"] == "M1"
    assert st["verified"] == {}
    assert st["remaining"] == ["A", "B"]


def test_apply_outcome_success():
    st = planner_state(["A", "B"], "M1")
    st = apply_outcome(st, "A", "success")
    assert st["verified"] == {"A": "success"}
    assert st["remaining"] == ["B"]


def test_apply_outcome_failed_and_uncertain_stay_unresolved():
    st = planner_state(["A", "B", "C"], "M1")
    st = apply_outcome(st, "A", "failed")
    assert st["remaining"] == ["A", "B", "C"]
    assert "A" not in st["verified"]
    st = apply_outcome(st, "B", "uncertain")
    assert st["remaining"] == ["A", "B", "C"]


def test_apply_outcome_unknown_raises():
    st = planner_state(["A"], "M1")
    with pytest.raises(ValueError):
        apply_outcome(st, "A", "weird")


def test_reconcile_success_removes():
    st = planner_state(["A", "B"], "M1")
    st = apply_outcome(st, "A", "uncertain")
    st = reconcile(st, "A", "success")
    assert st["verified"] == {"A": "success"}
    assert st["remaining"] == ["B"]


def test_reconcile_failure_stays_unresolved():
    st = planner_state(["A"], "M1")
    st = reconcile(st, "A", "failed")
    assert st["remaining"] == ["A"]
    assert st["verified"] == {}


# --- version conflict / conditional write ---------------------------

def test_version_conflict():
    assert version_conflict("1.0", "1.0") is False
    assert version_conflict("1.0", "2.0") is True


def test_conditional_write_allowed():
    assert conditional_write_allowed("1.0", "1.0", True) is True
    assert conditional_write_allowed("1.0", "1.0", False) is False
    assert conditional_write_allowed("1.0", "2.0", True) is False
