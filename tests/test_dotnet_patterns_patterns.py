"""Tests for dotnet_patterns_patterns."""

import pytest

from capri_runtime import dotnet_patterns_patterns as m


def test_pattern_areas_shape():
    assert len(m.PATTERN_AREAS) == 6
    assert len(m.IDIOMS) == 6
    assert len(m.ANTI_PATTERNS) == 6
    for area in (
        m.AREA_ASYNC, m.AREA_DI, m.AREA_DESIGN,
        m.AREA_ERRORS, m.AREA_CONCURRENCY, m.AREA_TESTING,
    ):
        assert area in m.PATTERN_AREAS


def test_area_constants_are_frozen_strings():
    for name in (
        "AREA_ASYNC", "AREA_DI", "AREA_DESIGN",
        "AREA_ERRORS", "AREA_CONCURRENCY", "AREA_TESTING",
    ):
        assert isinstance(getattr(m, name), str)


def test_classify_pattern_area():
    assert m.classify_pattern_area('Async patterns use async/await and return Task from async methods.') == m.AREA_ASYNC
    assert m.classify_pattern_area('Dependency injection injects services through constructors with proper lifetime management.') == m.AREA_DI
    assert m.classify_pattern_area('Object design uses properties with accessors and records for DTOs and LINQ composition.') == m.AREA_DESIGN
    assert m.classify_pattern_area('Error handling handles or rethrows exceptions with context and typed contracts.') == m.AREA_ERRORS
    assert m.classify_pattern_area('Concurrency uses concurrent collections and proper locking for thread safety.') == m.AREA_CONCURRENCY
    assert m.classify_pattern_area('Testing writes unit tests with mocks and integration test patterns.') == m.AREA_TESTING


def test_select_idiom_by_area():
    assert m.select_idiom(m.AREA_ASYNC) == m.IDIOMS[m.AREA_ASYNC]
    assert m.select_idiom(m.AREA_DI) == m.IDIOMS[m.AREA_DI]
    assert m.select_idiom(m.AREA_DESIGN) == m.IDIOMS[m.AREA_DESIGN]
    assert m.select_idiom(m.AREA_ERRORS) == m.IDIOMS[m.AREA_ERRORS]
    assert m.select_idiom(m.AREA_CONCURRENCY) == m.IDIOMS[m.AREA_CONCURRENCY]
    assert m.select_idiom(m.AREA_TESTING) == m.IDIOMS[m.AREA_TESTING]


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (('async void methods used instead of returning Task', ['async_void'])),
        (('sync over async with result or wait calls instead of await', ['sync_over_async'])),
        (('empty catch blocks that silently swallow exceptions', ['empty_catch'])),
        (('services instantiated directly in constructors instead of injected', ['new_in_constructor'])),
        (('public fields used instead of properties with accessors', ['public_fields'])),
        (('mutable static state used across the application', ['mutable_static'])),
    ],
)
def test_detect_anti_pattern(code, expected):
    assert m.detect_anti_pattern(code) == list(expected)


def test_detect_anti_pattern_clean_code():
    assert m.detect_anti_pattern('The .NET service uses async/await with constructor injection, types are annotated, exceptions are handled with context, and state is managed through DI scoping.') == []


def test_review_is_frozen_dataclass():
    review = m.review_dotnet_patterns_code('The .NET service uses async/await with constructor injection, types are annotated, exceptions are handled with context, and state is managed through DI scoping.')
    assert review.area == m.classify_pattern_area('The .NET service uses async/await with constructor injection, types are annotated, exceptions are handled with context, and state is managed through DI scoping.')
    assert review.anti_patterns == ()
    assert review.idiom == m.select_idiom(review.area)
    assert review.area in m.PATTERN_AREAS
    with pytest.raises(Exception):
        review.area = "nope"


def test_format_review_renders_deterministically():
    review = m.review_dotnet_patterns_code('The .NET service uses async/await with constructor injection, types are annotated, exceptions are handled with context, and state is managed through DI scoping.')
    out = m.format_review(review)
    assert "# .NET Patterns Review" in out
    assert review.area in out
    assert "anti-patterns: none" in out


def test_review_reports_every_detected_anti_pattern():
    code = " ".join(['async void methods used instead of returning Task', 'sync over async with result or wait calls instead of await', 'empty catch blocks that silently swallow exceptions', 'services instantiated directly in constructors instead of injected', 'public fields used instead of properties with accessors', 'mutable static state used across the application'])
    review = m.review_dotnet_patterns_code(code)
    assert set(review.anti_patterns) == {'public_fields', 'async_void', 'empty_catch', 'new_in_constructor', 'mutable_static', 'sync_over_async'}


def test_dotnet_patterns_patterns_async_patterns_decision():
    import capri_runtime.dotnet_patterns_patterns as m
    r1 = m.dotnet_patterns_patterns_async_patterns_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dotnet_patterns_patterns_async_patterns_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dotnet_patterns_patterns_dependency_injection_decision():
    import capri_runtime.dotnet_patterns_patterns as m
    r1 = m.dotnet_patterns_patterns_dependency_injection_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dotnet_patterns_patterns_dependency_injection_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dotnet_patterns_patterns_object_design_decision():
    import capri_runtime.dotnet_patterns_patterns as m
    r1 = m.dotnet_patterns_patterns_object_design_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dotnet_patterns_patterns_object_design_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dotnet_patterns_patterns_error_handling_decision():
    import capri_runtime.dotnet_patterns_patterns as m
    r1 = m.dotnet_patterns_patterns_error_handling_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dotnet_patterns_patterns_error_handling_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dotnet_patterns_patterns_concurrency_decision():
    import capri_runtime.dotnet_patterns_patterns as m
    r1 = m.dotnet_patterns_patterns_concurrency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dotnet_patterns_patterns_concurrency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dotnet_patterns_patterns_testing_decision():
    import capri_runtime.dotnet_patterns_patterns as m
    r1 = m.dotnet_patterns_patterns_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dotnet_patterns_patterns_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dotnet_patterns_patterns_anti_async_void_decision():
    import capri_runtime.dotnet_patterns_patterns as m
    r1 = m.dotnet_patterns_patterns_anti_async_void_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dotnet_patterns_patterns_anti_async_void_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dotnet_patterns_patterns_anti_sync_over_async_decision():
    import capri_runtime.dotnet_patterns_patterns as m
    r1 = m.dotnet_patterns_patterns_anti_sync_over_async_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dotnet_patterns_patterns_anti_sync_over_async_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dotnet_patterns_patterns_anti_empty_catch_decision():
    import capri_runtime.dotnet_patterns_patterns as m
    r1 = m.dotnet_patterns_patterns_anti_empty_catch_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dotnet_patterns_patterns_anti_empty_catch_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dotnet_patterns_patterns_anti_new_in_constructor_decision():
    import capri_runtime.dotnet_patterns_patterns as m
    r1 = m.dotnet_patterns_patterns_anti_new_in_constructor_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dotnet_patterns_patterns_anti_new_in_constructor_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dotnet_patterns_patterns_anti_public_fields_decision():
    import capri_runtime.dotnet_patterns_patterns as m
    r1 = m.dotnet_patterns_patterns_anti_public_fields_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dotnet_patterns_patterns_anti_public_fields_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_dotnet_patterns_patterns_anti_mutable_static_decision():
    import capri_runtime.dotnet_patterns_patterns as m
    r1 = m.dotnet_patterns_patterns_anti_mutable_static_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.dotnet_patterns_patterns_anti_mutable_static_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
