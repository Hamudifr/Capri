import dataclasses

import pytest

from capri_runtime.fsharp_testing_patterns import (
    AREA_UNIT, AREA_ASSERTIONS, AREA_PROPERTY, AREA_MOCKING, AREA_INTEGRATION, AREA_ORGANIZATION,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    FSharpTestingReview, review_fsharp_testing_code, format_review,
)


class TestClassify:
    def test_areas(self):
        assert len(PATTERN_AREAS) == 6
        assert classify_pattern_area("unit test xunit fsunit basic test") == AREA_UNIT
        assert classify_pattern_area("unquote assertion quotation test <@") == AREA_ASSERTIONS
        assert classify_pattern_area("property-based fscheck property arbitrary generator") == AREA_PROPERTY
        assert classify_pattern_area("mock nsubstitute stub substitute dependency") == AREA_MOCKING
        assert classify_pattern_area("integration test webapplicationfactory testcontainers") == AREA_INTEGRATION
        assert classify_pattern_area("test organization test layout test folder") == AREA_ORGANIZATION

    def test_default(self):
        assert classify_pattern_area("unrelated") == AREA_UNIT


class TestIdioms:
    def test_all_have_idioms(self):
        for a in PATTERN_AREAS:
            assert IDIOMS[a]

    def test_default(self):
        assert select_idiom("bogus") == IDIOMS[AREA_UNIT]


class TestAntiPatterns:
    def test_registered(self):
        assert set(ANTI_PATTERNS) == {
            "testing_implementation_details", "mutable_shared_state", "thread_sleep_in_async",
            "asserting_sprintf_output", "ignoring_cancellation", "skipped_property_tests",
        }

    def test_clean(self):
        code = '[<Fact>]\nlet ``adds`` () = test <@ 1 + 1 = 2 @>'
        assert detect_anti_pattern(code) == []

    def test_each(self):
        assert "testing_implementation_details" in detect_anti_pattern('[<Fact>]\nlet t () =\n  private let x = 1\n  test <@ x = 1 @>')
        assert "mutable_shared_state" in detect_anti_pattern('[<Fact>]\nlet t () =\n  mutable x = 0\n  x <- 1')
        assert "thread_sleep_in_async" in detect_anti_pattern('[<Fact>]\nlet t () = task { Thread.Sleep(100) }')
        assert "asserting_sprintf_output" in detect_anti_pattern('let t () = sprintf "%d" 1 |> should equal "1"')
        assert "ignoring_cancellation" in detect_anti_pattern('[<Fact>]\nlet t () = task { do! Task.Run(fun () -> () ) }')
        assert "skipped_property_tests" in detect_anti_pattern('// skip property test for invariant\n[<Property>]\nlet t () = true')

    def test_negatives(self):
        assert "ignoring_cancellation" not in detect_anti_pattern('[<Fact>]\nlet t (ct: CancellationToken) = task { do! Task.Run(fun () -> (), ct) }')


class TestReview:
    def test_review_detects(self):
        r = review_fsharp_testing_code('[<Fact>]\nlet t () = task { Thread.Sleep(100) }')
        assert "thread_sleep_in_async" in r.anti_patterns

    def test_review_clean(self):
        r = review_fsharp_testing_code('[<Fact>]\nlet ``adds`` () = test <@ 1 + 1 = 2 @>')
        assert r.anti_patterns == ()

    def test_frozen(self):
        r = review_fsharp_testing_code("fscheck property")
        with pytest.raises(dataclasses.FrozenInstanceError):
            r.area = "x"


class TestFormat:
    def test_format(self):
        r = FSharpTestingReview(AREA_PROPERTY, ("thread_sleep_in_async",), IDIOMS[AREA_PROPERTY])
        t = format_review(r)
        assert "F# Testing Pattern Review" in t
        assert "property_based_testing" in t
        assert "thread_sleep_in_async" in t

    def test_format_none(self):
        r = FSharpTestingReview(AREA_UNIT, (), IDIOMS[AREA_UNIT])
        assert "anti-patterns: none" in format_review(r)


def test_fsharp_testing_patterns_unit_tests_decision():
    import capri_runtime.fsharp_testing_patterns as m
    r1 = m.fsharp_testing_patterns_unit_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fsharp_testing_patterns_unit_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fsharp_testing_patterns_assertions_decision():
    import capri_runtime.fsharp_testing_patterns as m
    r1 = m.fsharp_testing_patterns_assertions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fsharp_testing_patterns_assertions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fsharp_testing_patterns_property_based_testing_decision():
    import capri_runtime.fsharp_testing_patterns as m
    r1 = m.fsharp_testing_patterns_property_based_testing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fsharp_testing_patterns_property_based_testing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fsharp_testing_patterns_mocking_decision():
    import capri_runtime.fsharp_testing_patterns as m
    r1 = m.fsharp_testing_patterns_mocking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fsharp_testing_patterns_mocking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fsharp_testing_patterns_integration_tests_decision():
    import capri_runtime.fsharp_testing_patterns as m
    r1 = m.fsharp_testing_patterns_integration_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fsharp_testing_patterns_integration_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fsharp_testing_patterns_test_organization_decision():
    import capri_runtime.fsharp_testing_patterns as m
    r1 = m.fsharp_testing_patterns_test_organization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fsharp_testing_patterns_test_organization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fsharp_testing_patterns_anti_testing_implementation_details_decision():
    import capri_runtime.fsharp_testing_patterns as m
    r1 = m.fsharp_testing_patterns_anti_testing_implementation_details_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fsharp_testing_patterns_anti_testing_implementation_details_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fsharp_testing_patterns_anti_mutable_shared_state_decision():
    import capri_runtime.fsharp_testing_patterns as m
    r1 = m.fsharp_testing_patterns_anti_mutable_shared_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fsharp_testing_patterns_anti_mutable_shared_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fsharp_testing_patterns_anti_thread_sleep_in_async_decision():
    import capri_runtime.fsharp_testing_patterns as m
    r1 = m.fsharp_testing_patterns_anti_thread_sleep_in_async_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fsharp_testing_patterns_anti_thread_sleep_in_async_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fsharp_testing_patterns_anti_asserting_sprintf_output_decision():
    import capri_runtime.fsharp_testing_patterns as m
    r1 = m.fsharp_testing_patterns_anti_asserting_sprintf_output_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fsharp_testing_patterns_anti_asserting_sprintf_output_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fsharp_testing_patterns_anti_ignoring_cancellation_decision():
    import capri_runtime.fsharp_testing_patterns as m
    r1 = m.fsharp_testing_patterns_anti_ignoring_cancellation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fsharp_testing_patterns_anti_ignoring_cancellation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_fsharp_testing_patterns_anti_skipped_property_tests_decision():
    import capri_runtime.fsharp_testing_patterns as m
    r1 = m.fsharp_testing_patterns_anti_skipped_property_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.fsharp_testing_patterns_anti_skipped_property_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
