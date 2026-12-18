"""Tests for swift_actor_persistence_patterns."""

import pytest

from capri_runtime import swift_actor_persistence_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_REPOSITORY, m.AREA_CACHE, m.AREA_FILE,
        m.AREA_ASYNC, m.AREA_VM, m.AREA_SENDABLE,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_REPOSITORY", "AREA_CACHE", "AREA_FILE",
        "AREA_ASYNC", "AREA_VM", "AREA_SENDABLE",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('design an actor repository for a persisted model') == m.AREA_REPOSITORY
    assert m.classify_pattern_area('key the internal cache dictionary by id for lookups') == m.AREA_CACHE
    assert m.classify_pattern_area('persist model data to a file with atomic writes') == m.AREA_FILE
    assert m.classify_pattern_area('make every public method callable with await') == m.AREA_ASYNC
    assert m.classify_pattern_area('wire an observable viewmodel to the stored data') == m.AREA_VM
    assert m.classify_pattern_area('share data across isolation boundaries as sendable values') == m.AREA_SENDABLE


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_REPOSITORY) == m.IDIOMS[m.AREA_REPOSITORY]
    assert m.select_idiom(m.AREA_CACHE) == m.IDIOMS[m.AREA_CACHE]
    assert m.select_idiom(m.AREA_FILE) == m.IDIOMS[m.AREA_FILE]
    assert m.select_idiom(m.AREA_ASYNC) == m.IDIOMS[m.AREA_ASYNC]
    assert m.select_idiom(m.AREA_VM) == m.IDIOMS[m.AREA_VM]
    assert m.select_idiom(m.AREA_SENDABLE) == m.IDIOMS[m.AREA_SENDABLE]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('concurrency uses DispatchQueue instead of actors for new code', ['dispatch_queue_instead'])),
        (('internal cache dictionary exposed beyond the boundary', ['cache_exposed'])),
        (('file URL configured without validation of the path', ['unvalidated_file_url'])),
        (('the code forgets await on the actor method call', ['forget_await'])),
        (('nonisolated bypasses actor isolation and defeats its purpose', ['nonisolated_bypass'])),
        (('persist writes happen without atomic safety', ['partial_write'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The actor repository keeps its own dictionary private and persists every mutation to a file with atomic writes.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_swift_actor_persistence_code('The actor repository keeps its own dictionary private and persists every mutation to a file with atomic writes.')
    assert review.area == m.classify_pattern_area('The actor repository keeps its own dictionary private and persists every mutation to a file with atomic writes.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_swift_actor_persistence_code('The actor repository keeps its own dictionary private and persists every mutation to a file with atomic writes.')
    out = m.format_review(review)
    assert "# Swift Actor Persistence Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['concurrency uses DispatchQueue instead of actors for new code', 'internal cache dictionary exposed beyond the boundary', 'file URL configured without validation of the path', 'the code forgets await on the actor method call', 'nonisolated bypasses actor isolation and defeats its purpose', 'persist writes happen without atomic safety'])
    review = m.review_swift_actor_persistence_code(code)
    assert set(review.anti_patterns) == {'partial_write', 'unvalidated_file_url', 'forget_await', 'dispatch_queue_instead', 'nonisolated_bypass', 'cache_exposed'}


def test_swift_actor_persistence_patterns_actor_repository_decision():
    import capri_runtime.swift_actor_persistence_patterns as m
    r1 = m.swift_actor_persistence_patterns_actor_repository_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_actor_persistence_patterns_actor_repository_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_actor_persistence_patterns_in_memory_cache_decision():
    import capri_runtime.swift_actor_persistence_patterns as m
    r1 = m.swift_actor_persistence_patterns_in_memory_cache_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_actor_persistence_patterns_in_memory_cache_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_actor_persistence_patterns_file_persistence_decision():
    import capri_runtime.swift_actor_persistence_patterns as m
    r1 = m.swift_actor_persistence_patterns_file_persistence_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_actor_persistence_patterns_file_persistence_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_actor_persistence_patterns_async_api_decision():
    import capri_runtime.swift_actor_persistence_patterns as m
    r1 = m.swift_actor_persistence_patterns_async_api_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_actor_persistence_patterns_async_api_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_actor_persistence_patterns_observable_viewmodel_decision():
    import capri_runtime.swift_actor_persistence_patterns as m
    r1 = m.swift_actor_persistence_patterns_observable_viewmodel_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_actor_persistence_patterns_observable_viewmodel_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_actor_persistence_patterns_sendable_boundary_decision():
    import capri_runtime.swift_actor_persistence_patterns as m
    r1 = m.swift_actor_persistence_patterns_sendable_boundary_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_actor_persistence_patterns_sendable_boundary_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_actor_persistence_patterns_anti_dispatch_queue_instead_decision():
    import capri_runtime.swift_actor_persistence_patterns as m
    r1 = m.swift_actor_persistence_patterns_anti_dispatch_queue_instead_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_actor_persistence_patterns_anti_dispatch_queue_instead_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_actor_persistence_patterns_anti_cache_exposed_decision():
    import capri_runtime.swift_actor_persistence_patterns as m
    r1 = m.swift_actor_persistence_patterns_anti_cache_exposed_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_actor_persistence_patterns_anti_cache_exposed_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_actor_persistence_patterns_anti_unvalidated_file_url_decision():
    import capri_runtime.swift_actor_persistence_patterns as m
    r1 = m.swift_actor_persistence_patterns_anti_unvalidated_file_url_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_actor_persistence_patterns_anti_unvalidated_file_url_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_actor_persistence_patterns_anti_forget_await_decision():
    import capri_runtime.swift_actor_persistence_patterns as m
    r1 = m.swift_actor_persistence_patterns_anti_forget_await_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_actor_persistence_patterns_anti_forget_await_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_actor_persistence_patterns_anti_nonisolated_bypass_decision():
    import capri_runtime.swift_actor_persistence_patterns as m
    r1 = m.swift_actor_persistence_patterns_anti_nonisolated_bypass_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_actor_persistence_patterns_anti_nonisolated_bypass_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_actor_persistence_patterns_anti_partial_write_decision():
    import capri_runtime.swift_actor_persistence_patterns as m
    r1 = m.swift_actor_persistence_patterns_anti_partial_write_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_actor_persistence_patterns_anti_partial_write_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
