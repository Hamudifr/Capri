import dataclasses

import pytest

from capri_runtime.csharp_testing_patterns import (
    AREA_AAA, AREA_PARAMETERIZED, AREA_MOCKING, AREA_INTEGRATION, AREA_BUILDERS, AREA_ORGANIZATION,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    CSharpTestingReview, review_csharp_testing_code, format_review,
)


class TestClassify:
    def test_areas(self):
        assert len(PATTERN_AREAS) == 6
        assert classify_pattern_area("arrange act assert aaa unit test structure") == AREA_AAA
        assert classify_pattern_area("theory inlinedata memberdata parameterized") == AREA_PARAMETERIZED
        assert classify_pattern_area("mock nsubstitute moq substitute mocking") == AREA_MOCKING
        assert classify_pattern_area("integration test webapplicationfactory testcontainers webhost") == AREA_INTEGRATION
        assert classify_pattern_area("test data builder builder fluent builder") == AREA_BUILDERS
        assert classify_pattern_area("test organization test project test layout unit/integration") == AREA_ORGANIZATION

    def test_default(self):
        assert classify_pattern_area("unrelated") == AREA_AAA


class TestIdioms:
    def test_all_have_idioms(self):
        for a in PATTERN_AREAS:
            assert IDIOMS[a]

    def test_default(self):
        assert select_idiom("bogus") == IDIOMS[AREA_AAA]


class TestAntiPatterns:
    def test_registered(self):
        assert set(ANTI_PATTERNS) == {
            "testing_implementation_details", "shared_mutable_state", "thread_sleep_in_async",
            "ignoring_cancellation", "over_mocking", "brittle_assertions",
        }

    def test_clean(self):
        code = '[Fact] public void PlaceOrder_ReturnsSuccess() { result.IsSuccess.Should().BeTrue(); }'
        assert detect_anti_pattern(code) == []

    def test_each(self):
        assert "testing_implementation_details" in detect_anti_pattern('[Fact] public void T() { private int x = 1; }')
        assert "shared_mutable_state" in detect_anti_pattern('static List<Order> orders = new(); [Fact] public void T() {}')
        assert "thread_sleep_in_async" in detect_anti_pattern('async Task T() { Thread.Sleep(100); }')
        assert "ignoring_cancellation" in detect_anti_pattern('async Task T() { await Task.Run(() => Work()); }')
        assert "over_mocking" in detect_anti_pattern('var m = Substitute.For<int>(); m.Should().Be(1);')
        assert "brittle_assertions" in detect_anti_pattern('log.Should().Be("done");')

    def test_negatives(self):
        assert "ignoring_cancellation" not in detect_anti_pattern('async Task T(CancellationToken ct) { await Task.Run(() => Work(), ct); }')


class TestReview:
    def test_review_detects(self):
        r = review_csharp_testing_code('async Task T() { Thread.Sleep(100); }')
        assert "thread_sleep_in_async" in r.anti_patterns

    def test_review_clean(self):
        r = review_csharp_testing_code('[Fact] public void T() { result.IsSuccess.Should().BeTrue(); }')
        assert r.anti_patterns == ()

    def test_frozen(self):
        r = review_csharp_testing_code("theory inlinedata")
        with pytest.raises(dataclasses.FrozenInstanceError):
            r.area = "x"


class TestFormat:
    def test_format(self):
        r = CSharpTestingReview(AREA_MOCKING, ("thread_sleep_in_async",), IDIOMS[AREA_MOCKING])
        t = format_review(r)
        assert "C# Testing Pattern Review" in t
        assert "mocking" in t
        assert "thread_sleep_in_async" in t

    def test_format_none(self):
        r = CSharpTestingReview(AREA_AAA, (), IDIOMS[AREA_AAA])
        assert "anti-patterns: none" in format_review(r)


def test_csharp_testing_patterns_arrange_act_assert_decision():
    import capri_runtime.csharp_testing_patterns as m
    r1 = m.csharp_testing_patterns_arrange_act_assert_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.csharp_testing_patterns_arrange_act_assert_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_csharp_testing_patterns_parameterized_tests_decision():
    import capri_runtime.csharp_testing_patterns as m
    r1 = m.csharp_testing_patterns_parameterized_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.csharp_testing_patterns_parameterized_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_csharp_testing_patterns_mocking_decision():
    import capri_runtime.csharp_testing_patterns as m
    r1 = m.csharp_testing_patterns_mocking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.csharp_testing_patterns_mocking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_csharp_testing_patterns_integration_tests_decision():
    import capri_runtime.csharp_testing_patterns as m
    r1 = m.csharp_testing_patterns_integration_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.csharp_testing_patterns_integration_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_csharp_testing_patterns_test_data_builders_decision():
    import capri_runtime.csharp_testing_patterns as m
    r1 = m.csharp_testing_patterns_test_data_builders_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.csharp_testing_patterns_test_data_builders_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_csharp_testing_patterns_test_organization_decision():
    import capri_runtime.csharp_testing_patterns as m
    r1 = m.csharp_testing_patterns_test_organization_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.csharp_testing_patterns_test_organization_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_csharp_testing_patterns_anti_testing_implementation_details_decision():
    import capri_runtime.csharp_testing_patterns as m
    r1 = m.csharp_testing_patterns_anti_testing_implementation_details_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.csharp_testing_patterns_anti_testing_implementation_details_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_csharp_testing_patterns_anti_shared_mutable_state_decision():
    import capri_runtime.csharp_testing_patterns as m
    r1 = m.csharp_testing_patterns_anti_shared_mutable_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.csharp_testing_patterns_anti_shared_mutable_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_csharp_testing_patterns_anti_thread_sleep_in_async_decision():
    import capri_runtime.csharp_testing_patterns as m
    r1 = m.csharp_testing_patterns_anti_thread_sleep_in_async_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.csharp_testing_patterns_anti_thread_sleep_in_async_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_csharp_testing_patterns_anti_ignoring_cancellation_decision():
    import capri_runtime.csharp_testing_patterns as m
    r1 = m.csharp_testing_patterns_anti_ignoring_cancellation_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.csharp_testing_patterns_anti_ignoring_cancellation_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_csharp_testing_patterns_anti_over_mocking_decision():
    import capri_runtime.csharp_testing_patterns as m
    r1 = m.csharp_testing_patterns_anti_over_mocking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.csharp_testing_patterns_anti_over_mocking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_csharp_testing_patterns_anti_brittle_assertions_decision():
    import capri_runtime.csharp_testing_patterns as m
    r1 = m.csharp_testing_patterns_anti_brittle_assertions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.csharp_testing_patterns_anti_brittle_assertions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
