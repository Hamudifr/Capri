"""Tests for swift_concurrency_6_2_patterns."""

import pytest

from capri_runtime import swift_concurrency_6_2_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_DEFAULT, m.AREA_STAYS, m.AREA_CONFORMANCE,
        m.AREA_GLOBALS, m.AREA_OFFLOAD, m.AREA_MIGRATION,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_DEFAULT", "AREA_STAYS", "AREA_CONFORMANCE",
        "AREA_GLOBALS", "AREA_OFFLOAD", "AREA_MIGRATION",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('keep code single-threaded by default and opt into concurrency') == m.AREA_DEFAULT
    assert m.classify_pattern_area('let async functions stay on the calling actor') == m.AREA_STAYS
    assert m.classify_pattern_area('conform mainactor types to nonisolated protocols safely') == m.AREA_CONFORMANCE
    assert m.classify_pattern_area('protect global and static state with mainactor') == m.AREA_GLOBALS
    assert m.classify_pattern_area('offload cpu-intensive work with concurrent') == m.AREA_OFFLOAD
    assert m.classify_pattern_area('migrate incrementally by enabling one feature at a time') == m.AREA_MIGRATION


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_DEFAULT) == m.IDIOMS[m.AREA_DEFAULT]
    assert m.select_idiom(m.AREA_STAYS) == m.IDIOMS[m.AREA_STAYS]
    assert m.select_idiom(m.AREA_CONFORMANCE) == m.IDIOMS[m.AREA_CONFORMANCE]
    assert m.select_idiom(m.AREA_GLOBALS) == m.IDIOMS[m.AREA_GLOBALS]
    assert m.select_idiom(m.AREA_OFFLOAD) == m.IDIOMS[m.AREA_OFFLOAD]
    assert m.select_idiom(m.AREA_MIGRATION) == m.IDIOMS[m.AREA_MIGRATION]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('@concurrent applied to every async function instead of hot paths', ['concurrent_everything'])),
        (('nonisolated is applied as a workaround to silence the compiler error', ['nonisolated_suppress'])),
        (('legacy DispatchQueue patterns kept when actors provide the same safety', ['legacy_dispatchqueue'])),
        (('model availability check skipped in Foundation Models concurrency code', ['skip_availability_check'])),
        (("fighting the compiler's data race check instead of fixing the code", ['fight_compiler'])),
        (('all async code assumed to run in the background instead of staying on the actor', ['assume_background'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == tuple(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('Async functions stay on the calling actor while the compiler tracks isolation for the whole module.') == ()


def test_review_is_frozen_dataclass():
    review = m.review_swift_concurrency_6_2_code('Async functions stay on the calling actor while the compiler tracks isolation for the whole module.')
    assert review.area == m.classify_pattern_area('Async functions stay on the calling actor while the compiler tracks isolation for the whole module.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_swift_concurrency_6_2_code('Async functions stay on the calling actor while the compiler tracks isolation for the whole module.')
    out = m.format_review(review)
    assert "# Swift 6.2 Concurrency Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['@concurrent applied to every async function instead of hot paths', 'nonisolated is applied as a workaround to silence the compiler error', 'legacy DispatchQueue patterns kept when actors provide the same safety', 'model availability check skipped in Foundation Models concurrency code', "fighting the compiler's data race check instead of fixing the code", 'all async code assumed to run in the background instead of staying on the actor'])
    review = m.review_swift_concurrency_6_2_code(code)
    assert set(review.anti_patterns) == {'skip_availability_check', 'nonisolated_suppress', 'fight_compiler', 'legacy_dispatchqueue', 'assume_background', 'concurrent_everything'}


def test_swift_concurrency_6_2_patterns_single_threaded_default_decision():
    import capri_runtime.swift_concurrency_6_2_patterns as m
    r1 = m.swift_concurrency_6_2_patterns_single_threaded_default_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_concurrency_6_2_patterns_single_threaded_default_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_concurrency_6_2_patterns_async_stays_on_actor_decision():
    import capri_runtime.swift_concurrency_6_2_patterns as m
    r1 = m.swift_concurrency_6_2_patterns_async_stays_on_actor_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_concurrency_6_2_patterns_async_stays_on_actor_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_concurrency_6_2_patterns_isolated_conformance_decision():
    import capri_runtime.swift_concurrency_6_2_patterns as m
    r1 = m.swift_concurrency_6_2_patterns_isolated_conformance_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_concurrency_6_2_patterns_isolated_conformance_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_concurrency_6_2_patterns_main_actor_globals_decision():
    import capri_runtime.swift_concurrency_6_2_patterns as m
    r1 = m.swift_concurrency_6_2_patterns_main_actor_globals_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_concurrency_6_2_patterns_main_actor_globals_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_concurrency_6_2_patterns_concurrent_offload_decision():
    import capri_runtime.swift_concurrency_6_2_patterns as m
    r1 = m.swift_concurrency_6_2_patterns_concurrent_offload_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_concurrency_6_2_patterns_concurrent_offload_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_concurrency_6_2_patterns_incremental_migration_decision():
    import capri_runtime.swift_concurrency_6_2_patterns as m
    r1 = m.swift_concurrency_6_2_patterns_incremental_migration_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_concurrency_6_2_patterns_incremental_migration_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_concurrency_6_2_patterns_anti_concurrent_everything_decision():
    import capri_runtime.swift_concurrency_6_2_patterns as m
    r1 = m.swift_concurrency_6_2_patterns_anti_concurrent_everything_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_concurrency_6_2_patterns_anti_concurrent_everything_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_concurrency_6_2_patterns_anti_nonisolated_suppress_decision():
    import capri_runtime.swift_concurrency_6_2_patterns as m
    r1 = m.swift_concurrency_6_2_patterns_anti_nonisolated_suppress_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_concurrency_6_2_patterns_anti_nonisolated_suppress_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_concurrency_6_2_patterns_anti_legacy_dispatchqueue_decision():
    import capri_runtime.swift_concurrency_6_2_patterns as m
    r1 = m.swift_concurrency_6_2_patterns_anti_legacy_dispatchqueue_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_concurrency_6_2_patterns_anti_legacy_dispatchqueue_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_concurrency_6_2_patterns_anti_skip_availability_check_decision():
    import capri_runtime.swift_concurrency_6_2_patterns as m
    r1 = m.swift_concurrency_6_2_patterns_anti_skip_availability_check_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_concurrency_6_2_patterns_anti_skip_availability_check_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_concurrency_6_2_patterns_anti_fight_compiler_decision():
    import capri_runtime.swift_concurrency_6_2_patterns as m
    r1 = m.swift_concurrency_6_2_patterns_anti_fight_compiler_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_concurrency_6_2_patterns_anti_fight_compiler_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_swift_concurrency_6_2_patterns_anti_assume_background_decision():
    import capri_runtime.swift_concurrency_6_2_patterns as m
    r1 = m.swift_concurrency_6_2_patterns_anti_assume_background_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.swift_concurrency_6_2_patterns_anti_assume_background_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
