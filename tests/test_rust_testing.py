"""Tests for capri_runtime.rust_testing (S370: rust-testing)."""

import dataclasses

import pytest

from capri_runtime.rust_testing import (
    ASSERT_BOOL,
    ASSERT_EQ,
    ASSERT_FLOAT,
    ASSERT_NE,
    ASSERT_PANIC,
    COVERAGE_TARGETS,
    TDD_GREEN,
    TDD_REFACTOR,
    TDD_REPEAT,
    TDD_RED,
    TDDPhase,
    TYPE_ASYNC,
    TYPE_BENCHMARK,
    TYPE_DOC,
    TYPE_INTEGRATION,
    TYPE_PROPERTY,
    TYPE_UNIT,
    CoverageResult,
    TestCase,
    TestType,
    check_coverage,
    classify_assertion,
    classify_test,
    format_plan,
    next_phase,
    organize_tests,
    plan_test,
)


class TestClassifyTest:
    def test_async(self):
        assert classify_test("#[tokio::test]\nasync fn fetches() {}").kind == TYPE_ASYNC

    def test_property(self):
        assert classify_test("proptest! { #[test] fn roundtrip() {} }").kind == TYPE_PROPERTY

    def test_benchmark(self):
        assert classify_test("criterion_group!(benches, bench_fib);").kind == TYPE_BENCHMARK

    def test_doc(self):
        assert classify_test("/// ```\n/// assert_eq!(add(2,3), 5);\n/// ```").kind == TYPE_DOC

    def test_unit(self):
        assert classify_test("#[cfg(test)]\nmod tests {\n#[test]\nfn t() {} }").kind == TYPE_UNIT

    def test_integration(self):
        assert classify_test("// tests/api_test.rs\n#[test]\nfn lifecycle() {}").kind == TYPE_INTEGRATION

    def test_returns_test_type(self):
        assert isinstance(classify_test("#[test] fn t() {}"), TestType)


class TestNextPhase:
    def test_red_to_green(self):
        assert next_phase(TDD_RED) == TDD_GREEN

    def test_green_to_refactor(self):
        assert next_phase(TDD_GREEN) == TDD_REFACTOR

    def test_refactor_to_repeat(self):
        assert next_phase(TDD_REFACTOR) == TDD_REPEAT

    def test_repeat_to_red(self):
        assert next_phase(TDD_REPEAT) == TDD_RED

    def test_invalid_defaults_red(self):
        assert next_phase("bogus") == TDD_RED


class TestClassifyAssertion:
    def test_equality(self):
        assert classify_assertion("assert_eq!(a, b)") == ASSERT_EQ

    def test_inequality(self):
        assert classify_assertion("assert_ne!(a, b)") == ASSERT_NE

    def test_boolean(self):
        assert classify_assertion("assert!(x.is_ok())") == ASSERT_BOOL

    def test_float(self):
        assert classify_assertion("assert!((0.1 + 0.2 - 0.3).abs() < f64::EPSILON)") == ASSERT_FLOAT

    def test_panic(self):
        assert classify_assertion("#[should_panic]") == ASSERT_PANIC


class TestCoverage:
    def test_general_pass(self):
        assert check_coverage(85, "general").passed is True

    def test_general_fail(self):
        assert check_coverage(70, "general").passed is False

    def test_public_api(self):
        assert check_coverage(95, "public_api").passed is True
        assert check_coverage(85, "public_api").passed is False

    def test_critical_needs_100(self):
        assert check_coverage(99, "critical").passed is False
        assert check_coverage(100, "critical").passed is True

    def test_generated_excluded(self):
        assert check_coverage(50, "generated").passed is True

    def test_targets_table(self):
        assert COVERAGE_TARGETS["critical"] == 100
        assert COVERAGE_TARGETS["generated"] is None

    def test_returns_coverage_result(self):
        assert isinstance(check_coverage(80, "general"), CoverageResult)


class TestPlanTest:
    def test_basic(self):
        tc = plan_test("test_add", TYPE_UNIT, ["assert_eq!(add(2,3), 5)"])
        assert tc.name == "test_add"
        assert tc.test_type == TYPE_UNIT
        assert tc.phase == TDD_RED

    def test_invalid_type_fallback(self):
        tc = plan_test("bad", "bogus", [])
        assert tc.test_type == TYPE_UNIT

    def test_invalid_phase_fallback(self):
        tc = plan_test("bad", TYPE_UNIT, [], phase="bogus")
        assert tc.phase == TDD_RED

    def test_custom_phase(self):
        tc = plan_test("t", TYPE_UNIT, [], phase=TDD_GREEN)
        assert tc.phase == TDD_GREEN


class TestOrganize:
    def test_groups_by_type(self):
        tcs = [
            plan_test("a", TYPE_UNIT, []),
            plan_test("b", TYPE_INTEGRATION, []),
            plan_test("c", TYPE_UNIT, []),
        ]
        groups = organize_tests(tcs)
        assert set(groups) == {TYPE_UNIT, TYPE_INTEGRATION}
        assert groups[TYPE_UNIT] == ["a", "c"]


class TestFormatPlan:
    def test_structure(self):
        tcs = [
            plan_test("test_add", TYPE_UNIT, []),
            plan_test("test_lifecycle", TYPE_INTEGRATION, []),
        ]
        text = format_plan(tcs)
        assert "Rust Test Plan" in text
        assert "## unit" in text
        assert "## integration" in text
        assert "test_add" in text

    def test_ordering(self):
        tcs = [
            plan_test("p", TYPE_PROPERTY, []),
            plan_test("u", TYPE_UNIT, []),
            plan_test("i", TYPE_INTEGRATION, []),
        ]
        text = format_plan(tcs)
        assert text.index("## unit") < text.index("## integration") < text.index("## property")

    def test_empty(self):
        assert "(no tests)" in format_plan([])


class TestFrozen:
    def test_test_type_frozen(self):
        tt = classify_test("#[test] fn t() {}")
        with pytest.raises(dataclasses.FrozenInstanceError):
            tt.kind = "changed"

    def test_coverage_frozen(self):
        c = check_coverage(80, "general")
        with pytest.raises(dataclasses.FrozenInstanceError):
            c.passed = True

    def test_testcase_frozen(self):
        tc = plan_test("t", TYPE_UNIT, [])
        with pytest.raises(dataclasses.FrozenInstanceError):
            tc.name = "changed"
