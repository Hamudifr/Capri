"""Tests for parallel_execution_optimizer_patterns."""

import pytest

from capri_runtime import parallel_execution_optimizer_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_GRAPH, m.AREA_LANES, m.AREA_BATCH,
        m.AREA_ISOLATION, m.AREA_VERIFY, m.AREA_BOUNDED,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_GRAPH", "AREA_LANES", "AREA_BATCH",
        "AREA_ISOLATION", "AREA_VERIFY", "AREA_BOUNDED",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Dependency graph constructs a dependency graph of parallel lanes.') == m.AREA_GRAPH
    assert m.classify_pattern_area('Lane matrix defines a lane matrix with work assignments.') == m.AREA_LANES
    assert m.classify_pattern_area('Batched reads batch reads and checks across lanes.') == m.AREA_BATCH
    assert m.classify_pattern_area('Write isolation isolates write surfaces by file, worktree, branch, or service.') == m.AREA_ISOLATION
    assert m.classify_pattern_area('Verification table verifies all lanes with a final verification table.') == m.AREA_VERIFY
    assert m.classify_pattern_area('Bounded work bounds homogeneous work with shared preparation.') == m.AREA_BOUNDED


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_GRAPH) == m.IDIOMS[m.AREA_GRAPH]
    assert m.select_idiom(m.AREA_LANES) == m.IDIOMS[m.AREA_LANES]
    assert m.select_idiom(m.AREA_BATCH) == m.IDIOMS[m.AREA_BATCH]
    assert m.select_idiom(m.AREA_ISOLATION) == m.IDIOMS[m.AREA_ISOLATION]
    assert m.select_idiom(m.AREA_VERIFY) == m.IDIOMS[m.AREA_VERIFY]
    assert m.select_idiom(m.AREA_BOUNDED) == m.IDIOMS[m.AREA_BOUNDED]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('parallel work executed without a dependency graph', ['no_graph'])),
        (('parallel lanes defined without a lane matrix or work assignment', ['no_lane_matrix'])),
        (('reads and checks executed without batching across lanes', ['no_batching'])),
        (('write surfaces shared across lanes causing conflicts', ['shared_writes'])),
        (('parallel lanes completed without a final verification table', ['no_verification'])),
        (('homogeneous work executed without bounds or shared preparation', ['unbounded_work'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Parallel execution builds a dependency graph of lanes, defines a lane matrix, batches reads and checks, isolates write surfaces by file or worktree, verifies with a final table, and bounds homogeneous work.') == []


def test_review_is_frozen_dataclass():
    review = m.review_parallel_execution_optimizer_code('Parallel execution builds a dependency graph of lanes, defines a lane matrix, batches reads and checks, isolates write surfaces by file or worktree, verifies with a final table, and bounds homogeneous work.')
    assert review.area == m.classify_pattern_area('Parallel execution builds a dependency graph of lanes, defines a lane matrix, batches reads and checks, isolates write surfaces by file or worktree, verifies with a final table, and bounds homogeneous work.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_parallel_execution_optimizer_code('Parallel execution builds a dependency graph of lanes, defines a lane matrix, batches reads and checks, isolates write surfaces by file or worktree, verifies with a final table, and bounds homogeneous work.')
    out = m.format_review(review)
    assert "# Parallel Execution Optimizer Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['parallel work executed without a dependency graph', 'parallel lanes defined without a lane matrix or work assignment', 'reads and checks executed without batching across lanes', 'write surfaces shared across lanes causing conflicts', 'parallel lanes completed without a final verification table', 'homogeneous work executed without bounds or shared preparation'])
    review = m.review_parallel_execution_optimizer_code(code)
    assert set(review.anti_patterns) == {'no_verification', 'no_lane_matrix', 'unbounded_work', 'no_graph', 'no_batching', 'shared_writes'}


def test_parallel_execution_optimizer_patterns_dependency_graph_decision():
    import capri_runtime.parallel_execution_optimizer_patterns as m
    r1 = m.parallel_execution_optimizer_patterns_dependency_graph_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_execution_optimizer_patterns_dependency_graph_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_execution_optimizer_patterns_lane_matrix_decision():
    import capri_runtime.parallel_execution_optimizer_patterns as m
    r1 = m.parallel_execution_optimizer_patterns_lane_matrix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_execution_optimizer_patterns_lane_matrix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_execution_optimizer_patterns_batched_reads_decision():
    import capri_runtime.parallel_execution_optimizer_patterns as m
    r1 = m.parallel_execution_optimizer_patterns_batched_reads_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_execution_optimizer_patterns_batched_reads_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_execution_optimizer_patterns_write_isolation_decision():
    import capri_runtime.parallel_execution_optimizer_patterns as m
    r1 = m.parallel_execution_optimizer_patterns_write_isolation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_execution_optimizer_patterns_write_isolation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_execution_optimizer_patterns_verification_table_decision():
    import capri_runtime.parallel_execution_optimizer_patterns as m
    r1 = m.parallel_execution_optimizer_patterns_verification_table_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_execution_optimizer_patterns_verification_table_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_execution_optimizer_patterns_bounded_work_decision():
    import capri_runtime.parallel_execution_optimizer_patterns as m
    r1 = m.parallel_execution_optimizer_patterns_bounded_work_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_execution_optimizer_patterns_bounded_work_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_execution_optimizer_patterns_anti_no_graph_decision():
    import capri_runtime.parallel_execution_optimizer_patterns as m
    r1 = m.parallel_execution_optimizer_patterns_anti_no_graph_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_execution_optimizer_patterns_anti_no_graph_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_execution_optimizer_patterns_anti_no_lane_matrix_decision():
    import capri_runtime.parallel_execution_optimizer_patterns as m
    r1 = m.parallel_execution_optimizer_patterns_anti_no_lane_matrix_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_execution_optimizer_patterns_anti_no_lane_matrix_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_execution_optimizer_patterns_anti_no_batching_decision():
    import capri_runtime.parallel_execution_optimizer_patterns as m
    r1 = m.parallel_execution_optimizer_patterns_anti_no_batching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_execution_optimizer_patterns_anti_no_batching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_execution_optimizer_patterns_anti_shared_writes_decision():
    import capri_runtime.parallel_execution_optimizer_patterns as m
    r1 = m.parallel_execution_optimizer_patterns_anti_shared_writes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_execution_optimizer_patterns_anti_shared_writes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_execution_optimizer_patterns_anti_no_verification_decision():
    import capri_runtime.parallel_execution_optimizer_patterns as m
    r1 = m.parallel_execution_optimizer_patterns_anti_no_verification_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_execution_optimizer_patterns_anti_no_verification_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_parallel_execution_optimizer_patterns_anti_unbounded_work_decision():
    import capri_runtime.parallel_execution_optimizer_patterns as m
    r1 = m.parallel_execution_optimizer_patterns_anti_unbounded_work_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.parallel_execution_optimizer_patterns_anti_unbounded_work_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
