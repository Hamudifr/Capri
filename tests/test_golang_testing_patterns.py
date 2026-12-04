import dataclasses

import pytest

from capri_runtime.golang_testing_patterns import (
    AREA_TDD, AREA_TABLE_DRIVEN, AREA_SUBTESTS, AREA_HELPERS, AREA_GOLDEN, AREA_MOCKING, AREA_BENCHMARKS,
    PATTERN_AREAS, IDIOMS, ANTI_PATTERNS,
    classify_pattern_area, select_idiom, detect_anti_pattern,
    GoTestingReview, review_golang_testing_code, format_review,
)


class TestClassify:
    def test_areas(self):
        assert len(PATTERN_AREAS) == 7
        assert classify_pattern_area("tdd red-green-refactor red phase green phase") == AREA_TDD
        assert classify_pattern_area("table-driven table driven t.run") == AREA_TABLE_DRIVEN
        assert classify_pattern_area("subtest sub-test t.parallel parallel subtest") == AREA_SUBTESTS
        assert classify_pattern_area("test helper t.helper t.cleanup helper function") == AREA_HELPERS
        assert classify_pattern_area("golden file golden testdata") == AREA_GOLDEN
        assert classify_pattern_area("mock interface fake stub") == AREA_MOCKING
        assert classify_pattern_area("benchmark fuzz fuzzing b.run") == AREA_BENCHMARKS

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
            "real_time_or_network_dependency", "sleeps_for_sync", "shared_state",
            "testing_implementation_details", "brittle_assertions", "non_deterministic_seeds",
        }

    def test_clean(self):
        code = 'func TestAdd(t *testing.T) { if Add(2, 3) != 5 { t.Error("bad") } }'
        assert detect_anti_pattern(code) == []

    def test_each(self):
        assert "real_time_or_network_dependency" in detect_anti_pattern('func TestX(t *testing.T) { http.Get("http://x") }')
        assert "sleeps_for_sync" in detect_anti_pattern('func TestX(t *testing.T) { time.Sleep(time.Millisecond) }')
        assert "shared_state" in detect_anti_pattern('var shared int\nfunc TestX(t *testing.T) {}')
        assert "testing_implementation_details" in detect_anti_pattern('// unexported field\nfunc TestX(t *testing.T) {}')
        assert "brittle_assertions" in detect_anti_pattern('func TestX(t *testing.T) { t.Errorf("log %s", out) }')
        assert "non_deterministic_seeds" in detect_anti_pattern('import "math/rand"\nfunc TestX(t *testing.T) { rand.Seed(time.Now().UnixNano()) }')

    def test_negatives(self):
        assert "non_deterministic_seeds" not in detect_anti_pattern('r := rand.New(rand.NewSource(42))\nfunc TestX(t *testing.T) {}')


class TestReview:
    def test_review_detects(self):
        r = review_golang_testing_code('func TestX(t *testing.T) { time.Sleep(time.Millisecond) }')
        assert "sleeps_for_sync" in r.anti_patterns

    def test_review_clean(self):
        r = review_golang_testing_code('func TestAdd(t *testing.T) { if Add(2, 3) != 5 { t.Error("bad") } }')
        assert r.anti_patterns == ()

    def test_frozen(self):
        r = review_golang_testing_code("table-driven t.run")
        with pytest.raises(dataclasses.FrozenInstanceError):
            r.area = "x"


class TestFormat:
    def test_format(self):
        r = GoTestingReview(AREA_GOLDEN, ("sleeps_for_sync",), IDIOMS[AREA_GOLDEN])
        t = format_review(r)
        assert "Go Testing Pattern Review" in t
        assert "golden_files" in t
        assert "sleeps_for_sync" in t

    def test_format_none(self):
        r = GoTestingReview(AREA_TDD, (), IDIOMS[AREA_TDD])
        assert "anti-patterns: none" in format_review(r)


def test_golang_testing_patterns_tdd_workflow_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_tdd_workflow_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_tdd_workflow_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_testing_patterns_table_driven_tests_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_table_driven_tests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_table_driven_tests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_testing_patterns_subtests_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_subtests_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_subtests_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_testing_patterns_test_helpers_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_test_helpers_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_test_helpers_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_testing_patterns_golden_files_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_golden_files_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_golden_files_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_testing_patterns_mocking_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_mocking_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_mocking_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_testing_patterns_benchmarks_fuzzing_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_benchmarks_fuzzing_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_benchmarks_fuzzing_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_testing_patterns_anti_real_time_or_network_dependency_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_anti_real_time_or_network_dependency_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_anti_real_time_or_network_dependency_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_testing_patterns_anti_sleeps_for_sync_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_anti_sleeps_for_sync_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_anti_sleeps_for_sync_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_testing_patterns_anti_shared_state_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_anti_shared_state_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_anti_shared_state_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_testing_patterns_anti_testing_implementation_details_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_anti_testing_implementation_details_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_anti_testing_implementation_details_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_testing_patterns_anti_brittle_assertions_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_anti_brittle_assertions_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_anti_brittle_assertions_decision(False)
    assert isinstance(r2, dict) and "reason" in r2


def test_golang_testing_patterns_anti_non_deterministic_seeds_decision():
    import capri_runtime.golang_testing_patterns as m
    r1 = m.golang_testing_patterns_anti_non_deterministic_seeds_decision(True)
    assert isinstance(r1, dict) and "reason" in r1
    r2 = m.golang_testing_patterns_anti_non_deterministic_seeds_decision(False)
    assert isinstance(r2, dict) and "reason" in r2
