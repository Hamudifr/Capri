import dataclasses

import pytest

from capri_runtime.cpp_testing_patterns import (
    AREA_TDD, AREA_FIXTURES, AREA_MOCKS, AREA_CTEST, AREA_COVERAGE, AREA_SANITIZERS,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    CppTestingReview, review_cpp_testing_code, format_review,
)


class TestClassify:
    def test_areas(self):
        assert len(PATTERN_AREAS) == 6
        assert classify_pattern_area("tdd red-green-refactor red phase green phase") == AREA_TDD
        assert classify_pattern_area("fixture setUp teardown test fixture") == AREA_FIXTURES
        assert classify_pattern_area("mock gmock mock_method fake interaction") == AREA_MOCKS
        assert classify_pattern_area("ctest cmake gtest_discover test discovery") == AREA_CTEST
        assert classify_pattern_area("coverage gcov llvm-cov lcov") == AREA_COVERAGE
        assert classify_pattern_area("sanitizer asan ubsan tsan addresssanitizer") == AREA_SANITIZERS

    def test_default(self):
        assert classify_pattern_area("unrelated") == AREA_TDD


class TestIdioms:
    def test_all_have_idioms(self):
        for a in PATTERN_AREAS:
            assert IDIOMS[a]

    def test_default(self):
        assert select_idiom("bogus") == IDIOMS[AREA_TDD]


class TestAntiPatterns:
    def test_registered(self):
        assert set(ANTI_PATTERNS) == {
            "real_time_or_network_dependency", "sleeps_for_sync", "fixed_temp_paths",
            "over_mocking_value_objects", "brittle_string_matching", "non_deterministic_seeds",
        }

    def test_clean(self):
        code = 'TEST(Calc, Adds) { EXPECT_EQ(Add(2, 3), 5); }'
        assert detect_anti_pattern(code) == []

    def test_each(self):
        assert "real_time_or_network_dependency" in detect_anti_pattern('func TestX() { socket(AF_INET, 0, 0); }')
        assert "sleeps_for_sync" in detect_anti_pattern('std::this_thread::sleep_for(ms);')
        assert "fixed_temp_paths" in detect_anti_pattern('std::string temp = "/tmp/out";')
        assert "over_mocking_value_objects" in detect_anti_pattern('MOCK_METHOD(int, Size, ()); struct S { int x; };')
        assert "brittle_string_matching" in detect_anti_pattern('EXPECT_EQ(log, "done");')
        assert "non_deterministic_seeds" in detect_anti_pattern('srand(time(nullptr)); // seed')

    def test_negatives(self):
        assert "sleeps_for_sync" not in detect_anti_pattern('std::condition_variable cv;')
        assert "non_deterministic_seeds" not in detect_anti_pattern('mt19937 gen(42); // fixed seed')


class TestReview:
    def test_review_detects(self):
        r = review_cpp_testing_code('TEST(X, Y) { std::this_thread::sleep_for(ms); }')
        assert "sleeps_for_sync" in r.anti_patterns

    def test_review_clean(self):
        r = review_cpp_testing_code('TEST(Calc, Adds) { EXPECT_EQ(Add(2, 3), 5); }')
        assert r.anti_patterns == ()

    def test_frozen(self):
        r = review_cpp_testing_code("tdd red-green-refactor")
        with pytest.raises(dataclasses.FrozenInstanceError):
            r.area = "x"


class TestFormat:
    def test_format(self):
        r = CppTestingReview(AREA_COVERAGE, ("sleeps_for_sync",), IDIOMS[AREA_COVERAGE])
        t = format_review(r)
        assert "C++ Testing Pattern Review" in t
        assert "coverage" in t
        assert "sleeps_for_sync" in t

    def test_format_none(self):
        r = CppTestingReview(AREA_TDD, (), IDIOMS[AREA_TDD])
        assert "anti-patterns: none" in format_review(r)


def test_cpp_testing_patterns_tdd_workflow_decision():
    import capri_runtime.cpp_testing_patterns as m
    r1 = m.cpp_testing_patterns_tdd_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_testing_patterns_tdd_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_testing_patterns_fixtures_decision():
    import capri_runtime.cpp_testing_patterns as m
    r1 = m.cpp_testing_patterns_fixtures_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_testing_patterns_fixtures_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_testing_patterns_mocks_vs_fakes_decision():
    import capri_runtime.cpp_testing_patterns as m
    r1 = m.cpp_testing_patterns_mocks_vs_fakes_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_testing_patterns_mocks_vs_fakes_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_testing_patterns_ctest_discovery_decision():
    import capri_runtime.cpp_testing_patterns as m
    r1 = m.cpp_testing_patterns_ctest_discovery_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_testing_patterns_ctest_discovery_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_testing_patterns_coverage_decision():
    import capri_runtime.cpp_testing_patterns as m
    r1 = m.cpp_testing_patterns_coverage_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_testing_patterns_coverage_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_testing_patterns_sanitizers_decision():
    import capri_runtime.cpp_testing_patterns as m
    r1 = m.cpp_testing_patterns_sanitizers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_testing_patterns_sanitizers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_testing_patterns_anti_real_time_or_network_dependency_decision():
    import capri_runtime.cpp_testing_patterns as m
    r1 = m.cpp_testing_patterns_anti_real_time_or_network_dependency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_testing_patterns_anti_real_time_or_network_dependency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_testing_patterns_anti_sleeps_for_sync_decision():
    import capri_runtime.cpp_testing_patterns as m
    r1 = m.cpp_testing_patterns_anti_sleeps_for_sync_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_testing_patterns_anti_sleeps_for_sync_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_testing_patterns_anti_fixed_temp_paths_decision():
    import capri_runtime.cpp_testing_patterns as m
    r1 = m.cpp_testing_patterns_anti_fixed_temp_paths_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_testing_patterns_anti_fixed_temp_paths_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_testing_patterns_anti_over_mocking_value_objects_decision():
    import capri_runtime.cpp_testing_patterns as m
    r1 = m.cpp_testing_patterns_anti_over_mocking_value_objects_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_testing_patterns_anti_over_mocking_value_objects_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_testing_patterns_anti_brittle_string_matching_decision():
    import capri_runtime.cpp_testing_patterns as m
    r1 = m.cpp_testing_patterns_anti_brittle_string_matching_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_testing_patterns_anti_brittle_string_matching_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_cpp_testing_patterns_anti_non_deterministic_seeds_decision():
    import capri_runtime.cpp_testing_patterns as m
    r1 = m.cpp_testing_patterns_anti_non_deterministic_seeds_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.cpp_testing_patterns_anti_non_deterministic_seeds_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
